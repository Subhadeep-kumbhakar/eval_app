"""Background task status lookups for polling clients."""
import logging
from typing import Any, Dict

from celery.result import AsyncResult
from sqlalchemy.orm import Session

from api.models import TaskJob
from api.services.errors import NotFound
from tasks.celery_app import celery_app

logger = logging.getLogger("eval_app.services.tasks")

CELERY_STATUS_MAP = {
    "PENDING": "QUEUED",
    "STARTED": "PROCESSING",
    "SUCCESS": "COMPLETED",
    "FAILURE": "FAILED",
    "RETRY": "PROCESSING",
}


def get_status(db: Session, task_id: str) -> Dict[str, Any]:
    """Look up by TaskJob id or Celery UUID; fall back to Celery's own state."""
    job = None
    if task_id.isdigit():
        job = db.query(TaskJob).filter(TaskJob.id == int(task_id)).first()
    if not job:
        job = db.query(TaskJob).filter(TaskJob.celery_task_id == task_id).first()

    if job:
        return {
            "task_id": job.id,
            "celery_task_id": job.celery_task_id,
            "task_type": job.task_type,
            "status": job.status,
            "progress": job.progress,
            "message": job.message or "",
            "error": job.error,
            "result_metadata": job.result_metadata or {},
            "created_at": job.created_at,
            "started_at": job.started_at,
            "completed_at": job.completed_at,
        }

    try:
        res = AsyncResult(task_id, app=celery_app)
        if res and res.state and res.state != "PENDING":
            return {
                "task_id": 0,
                "celery_task_id": task_id,
                "task_type": "celery_task",
                "status": CELERY_STATUS_MAP.get(res.state, res.state),
                "progress": 100 if res.state == "SUCCESS" else 50,
                "message": f"Celery task in state: {res.state}",
                "error": str(res.result) if res.state == "FAILURE" else None,
            }
    except Exception as e:
        logger.warning("Celery state lookup failed for %s: %s", task_id, e)

    raise NotFound(f"Task with id '{task_id}' not found")
