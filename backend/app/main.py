from datetime import datetime, timezone, timedelta
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from io import BytesIO, StringIO
import csv
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from .database import Base, engine, get_db, SessionLocal
from .models import JobPosting, JobSource, CollectionRun, CollectionError
from .schemas import JobOut, JobPatch, SourceCreate, SourceOut
from .collector import collect_all

Base.metadata.create_all(bind=engine)
app = FastAPI(title="USA Remote IT Jobs Intelligence API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def seed_sources():
    db = SessionLocal()
    defaults = [("RemoteOK public feed", "remoteok"), ("Remotive software jobs API", "remotive")]
    for name, kind in defaults:
        if not db.scalar(select(JobSource).where(JobSource.kind == kind)):
            db.add(JobSource(name=name, kind=kind, enabled=True))
    db.commit(); db.close()

@app.get("/health")
def health():
    return {"status": "ok", "service": "job-intelligence-api"}

@app.get("/api/dashboard")
def dashboard(db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    jobs = db.query(JobPosting)
    total = jobs.count()
    def since(hours):
        return db.query(JobPosting).filter(JobPosting.posted_at >= now - timedelta(hours=hours)).count()
    return {
        "total_jobs": total, "posted_24h": since(24), "posted_48h": since(48),
        "posted_72h": since(72),
        "fully_remote": jobs.filter(JobPosting.remote_status == "Fully remote USA").count(),
        "high_priority": jobs.filter(JobPosting.lead_score >= 75).count(),
        "with_salary": jobs.filter(JobPosting.salary_text.is_not(None)).count(),
        "active_jobs": jobs.filter(JobPosting.is_active == True).count(),
        "companies": db.query(func.count(func.distinct(JobPosting.company_name))).scalar() or 0,
        "sources": db.query(JobSource).count(),
        "latest_collection": db.scalar(select(CollectionRun).order_by(CollectionRun.started_at.desc())),
    }

@app.get("/api/jobs", response_model=list[JobOut])
def list_jobs(q: str | None = None, date_range: str = "all", remote: str | None = None,
              category: str | None = None, source: str | None = None, status: str | None = None,
              min_score: int = 0, limit: int = Query(100, ge=1, le=500), offset: int = 0,
              db: Session = Depends(get_db)):
    stmt = select(JobPosting).where(JobPosting.is_active == True)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(JobPosting.title.ilike(like), JobPosting.company_name.ilike(like),
                              JobPosting.description.ilike(like)))
    if date_range != "all":
        hours = {"24h":24, "48h":48, "72h":72, "7d":168, "30d":720}.get(date_range)
        if hours: stmt = stmt.where(JobPosting.posted_at >= datetime.now(timezone.utc)-timedelta(hours=hours))
    if remote: stmt = stmt.where(JobPosting.remote_status == remote)
    if category: stmt = stmt.where(JobPosting.category == category)
    if source: stmt = stmt.where(JobPosting.source_name == source)
    if status: stmt = stmt.where(JobPosting.lead_status == status)
    stmt = stmt.where(JobPosting.lead_score >= min_score).order_by(JobPosting.posted_at.desc().nullslast(), JobPosting.discovered_at.desc()).offset(offset).limit(limit)
    return db.scalars(stmt).all()

@app.get("/api/jobs/{job_id}", response_model=JobOut)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.get(JobPosting, job_id)
    if not job: raise HTTPException(404, "Job not found")
    return job

@app.patch("/api/jobs/{job_id}", response_model=JobOut)
def patch_job(job_id: int, payload: JobPatch, db: Session = Depends(get_db)):
    job = db.get(JobPosting, job_id)
    if not job: raise HTTPException(404, "Job not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(job, key, value)
    db.commit(); db.refresh(job)
    return job

@app.post("/api/jobs/{job_id}/notes")
def add_note(job_id: int, payload: dict, db: Session = Depends(get_db)):
    job = db.get(JobPosting, job_id)
    if not job: raise HTTPException(404, "Job not found")
    note = str(payload.get("note", "")).strip()
    if not note: raise HTTPException(400, "Note cannot be empty")
    stamp = datetime.now(timezone.utc).isoformat()
    job.notes = (job.notes + "\n" if job.notes else "") + f"[{stamp}] {note}"
    db.commit()
    return {"ok": True}

@app.get("/api/sources", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    return db.scalars(select(JobSource).order_by(JobSource.id)).all()

@app.post("/api/sources", response_model=SourceOut)
def create_source(payload: SourceCreate, db: Session = Depends(get_db)):
    if payload.kind not in {"greenhouse", "lever"}:
        raise HTTPException(400, "Configurable sources currently support greenhouse and lever.")
    source = JobSource(**payload.model_dump())
    db.add(source); db.commit(); db.refresh(source)
    return source

@app.patch("/api/sources/{source_id}", response_model=SourceOut)
def update_source(source_id: int, payload: dict, db: Session = Depends(get_db)):
    source = db.get(JobSource, source_id)
    if not source: raise HTTPException(404, "Source not found")
    for key in ("name", "board_token", "enabled"):
        if key in payload: setattr(source, key, payload[key])
    db.commit(); db.refresh(source)
    return source

@app.post("/api/collection/run")
def run_collection():
    return collect_all()

@app.get("/api/collection/runs")
def collection_runs(db: Session = Depends(get_db)):
    rows = db.scalars(select(CollectionRun).order_by(CollectionRun.started_at.desc()).limit(50)).all()
    return [{"id":x.id,"started_at":x.started_at,"finished_at":x.finished_at,"status":x.status,
             "fetched":x.fetched,"inserted":x.inserted,"updated":x.updated,"errors":x.errors} for x in rows]

def filtered_export_jobs(db, date_range, min_score):
    stmt = select(JobPosting).where(JobPosting.is_active == True, JobPosting.lead_score >= min_score)
    hours = {"24h":24,"48h":48,"72h":72,"7d":168,"10d":240,"15d":360,"30d":720}.get(date_range)
    if hours: stmt = stmt.where(JobPosting.posted_at >= datetime.now(timezone.utc)-timedelta(hours=hours))
    return db.scalars(stmt.order_by(JobPosting.posted_at.desc().nullslast())).all()

EXPORT_FIELDS = ["id","title","company_name","category","seniority","required_skills","salary_text","employment_type",
"remote_status","eligible_states","posted_at","discovered_at","source_name","original_url","application_url",
"company_website","lead_score","lead_status","notes","last_verified_at"]

@app.get("/api/exports/jobs.csv")
def export_csv(date_range: str = "all", min_score: int = 0, db: Session = Depends(get_db)):
    rows = filtered_export_jobs(db, date_range, min_score)
    output = StringIO()
    writer = csv.writer(output); writer.writerow(EXPORT_FIELDS)
    for job in rows:
        writer.writerow([", ".join(map(str, getattr(job,f) or [])) if f in ("required_skills","eligible_states") else getattr(job,f) for f in EXPORT_FIELDS])
    return StreamingResponse(iter([output.getvalue()]), media_type="text/csv",
        headers={"Content-Disposition":"attachment; filename=remote-it-jobs.csv"})

@app.get("/api/exports/jobs.xlsx")
def export_xlsx(date_range: str = "all", min_score: int = 0, db: Session = Depends(get_db)):
    rows = filtered_export_jobs(db, date_range, min_score)
    wb = Workbook(); ws = wb.active; ws.title = "Remote IT Jobs"
    headers = ["ID","Job Title","Company","Category","Seniority","Required Skills","Salary","Employment Type","Remote Status","Eligible States","Posted Date","Discovered Date","Source","Original Job URL","Application URL","Company Website","Lead Score","Lead Status","Notes","Last Verified"]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="172554")
    for j in rows:
        values = [j.id,j.title,j.company_name,j.category,j.seniority,", ".join(j.required_skills or []),j.salary_text,j.employment_type,j.remote_status,", ".join(j.eligible_states or []),j.posted_at.isoformat() if j.posted_at else "",j.discovered_at.isoformat(),j.source_name,j.original_url,j.application_url,j.company_website,j.lead_score,j.lead_status,j.notes,j.last_verified_at.isoformat() if j.last_verified_at else ""]
        ws.append(values)
        for col in (14,15,16):
            cell = ws.cell(ws.max_row, col)
            if cell.value and str(cell.value).startswith("http"):
                cell.hyperlink = cell.value; cell.style = "Hyperlink"
    for col in ws.columns:
        letter = col[0].column_letter
        ws.column_dimensions[letter].width = min(max(max(len(str(c.value or "")) for c in col)+2, 12), 42)
    bio = BytesIO(); wb.save(bio); bio.seek(0)
    return StreamingResponse(bio, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition":"attachment; filename=remote-it-jobs.xlsx"})
