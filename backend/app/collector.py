import asyncio
from datetime import datetime, timezone
from sqlalchemy import select
from .database import SessionLocal
from .models import JobSource, JobPosting, CollectionRun, CollectionError
from .connectors import fetch_remoteok, fetch_remotive, fetch_greenhouse, fetch_lever, normalize_job
from .scoring import classify, score

async def _fetch(source):
    if source.kind == "remoteok": return await fetch_remoteok()
    if source.kind == "remotive": return await fetch_remotive()
    if source.kind == "greenhouse" and source.board_token: return await fetch_greenhouse(source.board_token)
    if source.kind == "lever" and source.board_token: return await fetch_lever(source.board_token)
    return []

def collect_all():
    db = SessionLocal()
    run = CollectionRun()
    db.add(run); db.commit(); db.refresh(run)
    try:
        sources = db.scalars(select(JobSource).where(JobSource.enabled == True)).all()
        for source in sources:
            source.last_run_at = datetime.now(timezone.utc)
            try:
                raw_jobs = asyncio.run(_fetch(source))
                run.fetched += len(raw_jobs)
                for raw in raw_jobs:
                    item = normalize_job(raw, source.name)
                    if not item["original_url"]:
                        continue
                    category, skills = classify(item["title"], item["description"])
                    item["category"] = category
                    item["required_skills"] = skills
                    item["eligible_states"] = []
                    item["lead_score"], item["lead_priority"] = score(
                        item["posted_at"], item["remote_status"], skills,
                        item["application_url"], item["salary_text"], item["company_name"]
                    )
                    existing = db.scalar(select(JobPosting).where(JobPosting.dedupe_key == item["dedupe_key"]))
                    if existing:
                        links = list(existing.source_links or [])
                        link = {"source": source.name, "url": item["original_url"]}
                        if link not in links: links.append(link)
                        existing.source_links = links
                        existing.last_verified_at = datetime.now(timezone.utc)
                        existing.is_active = True
                        run.updated += 1
                    else:
                        item["source_links"] = [{"source": source.name, "url": item["original_url"]}]
                        db.add(JobPosting(**item))
                        run.inserted += 1
                source.last_success_at = datetime.now(timezone.utc)
                source.last_status = "success"
            except Exception as exc:
                source.last_status = "error"
                run.errors += 1
                db.add(CollectionError(source_name=source.name, message=str(exc)[:4000]))
            db.commit()
        run.status = "success" if run.errors == 0 else "partial"
    except Exception as exc:
        run.status = "failed"
        run.errors += 1
        db.add(CollectionError(source_name="collector", message=str(exc)[:4000]))
    finally:
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        result = {"run_id": run.id, "status": run.status, "fetched": run.fetched,
                  "inserted": run.inserted, "updated": run.updated, "errors": run.errors}
        db.close()
    return result
