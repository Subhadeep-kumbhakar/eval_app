"""University exam pattern endpoints. HTTP only: rules live in api.services.pattern_service."""
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.pagination import Page, pagination
from api.schemas import (
    AnalyzePapersRequest,
    PaperAnalysisOut,
    PreviousPaperOut,
    TaskCreateResponse,
    UniversityPatternProfileOut,
)
from api.security import get_current_user
from api.services import pattern_service
from api.services.errors import require_role

router = APIRouter(prefix="/patterns", tags=["University Exam Patterns"])


def _teacher(current_user: dict, db: Session, detail: str):
    require_role(current_user, "teacher", detail)
    return pattern_service.get_teacher(db, current_user)


@router.post("/papers/upload", response_model=PreviousPaperOut, status_code=status.HTTP_201_CREATED)
def upload_previous_paper(
    subject: str = Form(...),
    university: str = Form(...),
    title: Optional[str] = Form(None),
    semester: Optional[str] = Form(None),
    year: Optional[int] = Form(None),
    exam_type: Optional[str] = Form("Final"),
    pdf_file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    teacher = _teacher(current_user, db, "Only teachers can upload previous exam papers")
    return pattern_service.upload_paper(
        db, teacher, pdf_file.filename, pdf_file.file.read(),
        subject=subject, university=university, title=title,
        semester=semester, year=year, exam_type=exam_type,
    )


@router.get("/papers", response_model=List[PreviousPaperOut], status_code=status.HTTP_200_OK)
def list_previous_papers(
    subject: Optional[str] = Query(None),
    university: Optional[str] = Query(None),
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    teacher = _teacher(current_user, db, "Only teachers can access previous papers")
    return pattern_service.list_papers(db, teacher, subject, university, page)


@router.delete("/papers/{paper_id}", status_code=status.HTTP_200_OK)
def delete_previous_paper(
    paper_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    teacher = _teacher(current_user, db, "Only teachers can delete papers")
    pattern_service.delete_paper(db, teacher, paper_id)
    return {"status": "success", "message": "Previous paper deleted successfully"}


@router.post("/analyze", response_model=TaskCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def start_paper_analysis(
    req: AnalyzePapersRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    teacher = _teacher(current_user, db, "Only teachers can trigger exam pattern analysis")
    job = pattern_service.start_analysis(db, teacher, req.subject, req.university, req.paper_ids)
    count = (job.result_metadata or {}).get("paper_count", 0)
    return TaskCreateResponse(
        task_id=job.id,
        celery_task_id=job.celery_task_id,
        status="QUEUED",
        message=f"Paper pattern analysis started for {count} paper(s). Poll /tasks/{job.id} for progress.",
    )


@router.get("/profiles", response_model=List[UniversityPatternProfileOut], status_code=status.HTTP_200_OK)
def list_pattern_profiles(
    subject: Optional[str] = Query(None),
    university: Optional[str] = Query(None),
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    teacher = _teacher(current_user, db, "Only teachers can view pattern profiles")
    return pattern_service.list_profiles(db, teacher, subject, university, page)


@router.get("/profiles/{profile_id}", response_model=UniversityPatternProfileOut, status_code=status.HTTP_200_OK)
def get_pattern_profile(
    profile_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    teacher = _teacher(current_user, db, "Only teachers can view pattern profiles")
    return pattern_service.get_profile(db, teacher, profile_id)


@router.get("/papers/{paper_id}/analysis", response_model=PaperAnalysisOut, status_code=status.HTTP_200_OK)
def get_paper_analysis(
    paper_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    teacher = _teacher(current_user, db, "Only teachers can view paper analysis")
    return pattern_service.get_paper_analysis(db, teacher, paper_id)
