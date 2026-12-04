"""Task status polling endpoint."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.database import get_db
from api.schemas import TaskStatusResponse
from api.services import task_service

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.get("/{task_id}", response_model=TaskStatusResponse)
def get_task_status(task_id: str, db: Session = Depends(get_db)):
    """Status and progress of a background task, by TaskJob id or Celery UUID."""
    return TaskStatusResponse(**task_service.get_status(db, task_id))
