import hashlib, re
from datetime import datetime, timezone
from dateutil import parser as dateparser
import httpx

UA = {"User-Agent": "USA-Remote-IT-Job-Intelligence/1.0 (public job feed client)"}

def clean_html(value):
    return re.sub(r"<[^>]+>", " ", value or "").replace("&nbsp;", " ").strip()

def parse_date(value):
    if not value:
        return None, False
    try:
        dt = dateparser.parse(str(value))
        if not dt.tzinfo:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc), True
    except Exception:
        return None, False

def normalize_job(raw, source):
    title = (raw.get("title") or raw.get("position") or raw.get("text") or "Untitled role").strip()
    company = (raw.get("company") or raw.get("company_name") or "Unknown company").strip()
    description = clean_html(raw.get("description") or raw.get("description_text") or raw.get("body") or "")
    url = raw.get("url") or raw.get("job_url") or raw.get("apply_url") or ""
    apply_url = raw.get("apply_url") or raw.get("url") or url
    posted, verified = parse_date(raw.get("date") or raw.get("publication_date") or raw.get("created_at") or raw.get("posted_at"))
    location = raw.get("location") or raw.get("candidate_required_location") or "USA remote"
    remote_hint = f"{location} {description[:1200]}".lower()
    if "remote" in remote_hint and ("united states" in remote_hint or "usa" in remote_hint or "us only" in remote_hint or location.lower() in ("usa", "us", "united states", "anywhere in the us")):
        remote = "Fully remote USA"
    elif "remote" in remote_hint:
        remote = "Remote - eligibility unclear"
    else:
        remote = "Unverified"
    company_site = raw.get("company_url") or raw.get("company_website")
    salary = raw.get("salary") or raw.get("salary_text")
    stable = raw.get("id") or raw.get("ats_id") or url or f"{company}|{title}|{location}"
    dedupe = hashlib.sha256(f"{company.lower()}|{title.lower()}|{str(stable).lower()}".encode()).hexdigest()
    return {
        "dedupe_key": dedupe, "title": title, "company_name": company,
        "company_website": company_site, "description": description,
        "location_text": location, "posted_at": posted, "posting_date_verified": verified,
        "remote_status": remote, "salary_text": salary, "original_url": url,
        "application_url": apply_url, "source_name": source,
        "employment_type": raw.get("job_type") or raw.get("employment_type"),
    }

async def fetch_remoteok():
    async with httpx.AsyncClient(timeout=30, headers=UA) as client:
        r = await client.get("https://remoteok.com/api")
        r.raise_for_status()
        data = r.json()
    return [x for x in data if isinstance(x, dict) and x.get("position")]

async def fetch_remotive():
    async with httpx.AsyncClient(timeout=30, headers=UA) as client:
        r = await client.get("https://remotive.com/api/remote-jobs", params={"category": "software-dev"})
        r.raise_for_status()
        data = r.json()
    return data.get("jobs", [])

async def fetch_greenhouse(token):
    async with httpx.AsyncClient(timeout=30, headers=UA) as client:
        r = await client.get(f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs", params={"content": "true"})
        r.raise_for_status()
        data = r.json()
    out = []
    for j in data.get("jobs", []):
        out.append({"id": j.get("id"), "title": j.get("title"), "company": token,
                    "location": (j.get("location") or {}).get("name", ""),
                    "description": j.get("content", ""), "url": j.get("absolute_url"),
                    "date": None})
    return out

async def fetch_lever(token):
    async with httpx.AsyncClient(timeout=30, headers=UA) as client:
        r = await client.get(f"https://api.lever.co/v0/postings/{token}", params={"mode": "json"})
        r.raise_for_status()
        data = r.json()
    out = []
    for j in data:
        cats = j.get("categories") or {}
        out.append({"id": j.get("id"), "title": j.get("text"), "company": token,
                    "location": cats.get("location", ""), "description": j.get("descriptionPlain", ""),
                    "url": j.get("hostedUrl"), "date": j.get("createdAt")})
    return out
