from datetime import datetime, timezone

SKILL_TERMS = {
    "python", "fastapi", "django", "javascript", "typescript", "react", "next.js",
    "node.js", "php", "wordpress", "laravel", "ai", "machine learning", "llm",
    "generative ai", "rag", "automation", "aws", "azure", "docker", "kubernetes",
    "postgresql", "sql", "devops", "api"
}
ROLE_TERMS = {
    "software", "developer", "engineer", "wordpress", "python", "ai", "machine learning",
    "full stack", "backend", "frontend", "devops", "cloud", "platform", "technical lead"
}

def classify(title: str, description: str):
    text = f"{title} {description}".lower()
    if any(x in text for x in ("machine learning", "generative ai", "llm", "artificial intelligence", "rag")):
        category = "AI & Machine Learning"
    elif any(x in text for x in ("devops", "cloud engineer", "platform engineer", "sre")):
        category = "Cloud & DevOps"
    elif any(x in text for x in ("engineering manager", "cto", "technical lead", "director of engineering")):
        category = "Technical Leadership"
    elif any(x in text for x in ("wordpress", "php", "laravel", "react", "frontend", "backend", "software engineer", "developer")):
        category = "Software Development"
    else:
        category = "Other IT"
    skills = sorted({term for term in SKILL_TERMS if term in text})
    return category, skills

def score(posted_at, remote_status, skills, application_url, salary_text, company_name):
    points = 0
    if posted_at:
        age_hours = (datetime.now(timezone.utc) - posted_at).total_seconds() / 3600
        if age_hours <= 24: points += 25
        elif age_hours <= 48: points += 20
        elif age_hours <= 72: points += 15
        elif age_hours <= 168: points += 10
    if remote_status == "Fully remote USA": points += 20
    elif remote_status == "Remote - eligibility unclear": points += 10
    points += min(20, len(set(skills)) * 2)
    if salary_text: points += 5
    if application_url: points += 5
    if company_name: points += 5
    points = min(100, points)
    priority = "Excellent" if points >= 90 else "High" if points >= 75 else "Medium" if points >= 60 else "Low"
    return points, priority
