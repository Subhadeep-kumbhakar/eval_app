"""Create a tracked TaskJob and hand the work to Celery (the 202 + polling pattern)."""
import logging
from typing import Any, Dict

from sqlalchemy.orm import Session

from api.models import TaskJob
from api.services.errors import ServiceUnavailable

logger = logging.getLogger("eval_app.services.task_dispatch")


def create_job(db: Session, task_type: str, message: str, metadata: Dict[str, Any]) -> TaskJob:
    job = TaskJob(
        task_type=task_type,
        status="QUEUED",
        progress=0,
        message=message,
        result_metadata=metadata,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def dispatch(db: Session, job: TaskJob, celery_task, **task_kwargs) -> TaskJob:
    """Queue `celery_task` with task_job_id=job.id. Marks the job FAILED and raises 503
    when the broker is unreachable."""
    try:
        async_result = celery_task.delay(task_job_id=job.id, **task_kwargs)
    except Exception as exc:
        logger.error("Could not dispatch %s for job %s: %s", getattr(celery_task, "name", celery_task), job.id, exc)
        job.status = "FAILED"
        job.error = "Failed to dispatch task to message broker. Ensure Redis is running."
        db.commit()
        raise ServiceUnavailable("Message broker unavailable. Task could not be queued.")
    job.celery_task_id = async_result.id
    db.commit()
    return job
