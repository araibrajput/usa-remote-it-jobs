from celery import Celery
from celery.schedules import crontab
from .config import settings
from .collector import collect_all

celery_app = Celery("jobintel", broker=settings.redis_url, backend=settings.redis_url)
hours = [int(x.strip()) for x in settings.collection_hours_utc.split(",") if x.strip().isdigit()]
celery_app.conf.beat_schedule = {
    f"collect-jobs-{hour}": {
        "task": "app.worker.collect_jobs",
        "schedule": crontab(minute=0, hour=hour),
    } for hour in hours
}
celery_app.conf.timezone = "UTC"

@celery_app.task(name="app.worker.collect_jobs", autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def collect_jobs():
    return collect_all()
