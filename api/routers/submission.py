"""Submission endpoints. HTTP only: rules live in api.services.submission_service."""
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.pagination import Page, pagination
from api.schemas import ExamAttemptOut, SubmissionCreate, SubmissionOut
from api.security import get_current_user
from api.services import submission_service
from api.services.errors import require_role

router = APIRouter(prefix="/submissions", tags=["Submissions"])


@router.post("/start/{exam_id}", response_model=ExamAttemptOut)
def start_exam_attempt(
    exam_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Start (or resume) a timed attempt. The server-side deadline is authoritative."""
    require_role(current_user, "student", "Only students can start exams")
    return submission_service.start_attempt(db, exam_id, current_user["id"])


@router.post("/", response_model=SubmissionOut, status_code=status.HTTP_201_CREATED)
def submit_answers(
    data: SubmissionCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "student", "Only students can submit exams")
    return submission_service.submit(db, data.exam_id, current_user["id"], data.answers)


@router.get("/student", response_model=List[SubmissionOut])
def get_student_submissions(
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "student", "Only students can view their submission history")
    return submission_service.list_for_student(db, current_user["id"], page)


@router.get("", response_model=List[SubmissionOut])
@router.get("/", response_model=List[SubmissionOut])
def list_submissions(
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Teachers: submissions for their exams. Students: their own."""
    return submission_service.list_for_user(db, current_user, page)


@router.get("/exam/{exam_id}", response_model=List[SubmissionOut])
def get_exam_submissions(
    exam_id: int,
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return submission_service.list_for_exam(db, current_user, exam_id, page)


@router.get("/{submission_id}", response_model=SubmissionOut)
def get_single_submission(
    submission_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return submission_service.get_for_user(db, current_user, submission_id)
