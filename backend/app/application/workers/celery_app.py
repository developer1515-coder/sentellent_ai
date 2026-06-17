from celery import Celery
from app.config import settings

celery_app = Celery(
    "sentellent",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.application.workers.email_ingestion",
        "app.application.workers.memory_extraction",
        "app.application.workers.embedding_generation",
        "app.application.workers.scheduled_sync",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "workers.generate_embedding": {"queue": "embeddings"},
        "workers.extract_facts": {"queue": "memory"},
        "workers.ingest_email": {"queue": "ingestion"},
        "workers.sync_all_gmail": {"queue": "sync"},
    },
    beat_schedule={
        "sync-gmail-every-15min": {
            "task": "app.application.workers.scheduled_sync.sync_all_gmail",
            "schedule": settings.GMAIL_SYNC_INTERVAL_SECONDS,
        },
    },
)
