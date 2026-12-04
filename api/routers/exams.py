"""Exam endpoints. HTTP only: business rules live in api.services.exam_service."""
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.pagination import Page, pagination
from api.schemas import (
    ExamAssignmentCreate,
    ExamAssignmentOut,
    ExamOut,
    ParseRequirementsRequest,
    ParseRequirementsResponse,
    TaskCreateResponse,
)
from api.security import get_current_user
from api.services import exam_service
from api.services.errors import BadRequest, require_role
from generation.requirement_parser import parse_exam_requirements

router = APIRouter(prefix="/exams", tags=["Exams"])
student_exams_router = APIRouter(prefix="/student", tags=["Student"])


def _queued(job, message: str) -> TaskCreateResponse:
    return TaskCreateResponse(task_id=job.id, celery_task_id=job.celery_task_id, status="QUEUED", message=message)


# ============================================================
# Background processing (202 + poll /tasks/{task_id})
# ============================================================

@router.post("/process-pdf", response_model=TaskCreateResponse, status_code=status.HTTP_202_ACCEPTED)
@router.post("/upload-pdf", response_model=TaskCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def upload_and_process_pdf(
    pdf_file: UploadFile = File(...),
    collection_name: Optional[str] = Form(None),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save a PDF and queue extraction + embedding."""
    require_role(current_user, "teacher", "Only teachers can upload and process exam materials")
    job = exam_service.queue_pdf_pipeline(db, pdf_file.filename, pdf_file.file.read(), collection_name)
    return _queued(job, "PDF background processing started. Poll /tasks/{task_id} for progress.")


@router.post("/extract-pdf", response_model=TaskCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def extract_pdf(
    pdf_file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save a PDF and queue text extraction."""
    require_role(current_user, "teacher", "Only teachers can extract exam documents")
    job = exam_service.queue_pdf_extraction(db, pdf_file.filename, pdf_file.file.read())
    return _queued(job, "PDF extraction queued. Poll /tasks/{task_id} for progress.")


@router.post("/requirements/parse", response_model=ParseRequirementsResponse, status_code=status.HTTP_200_OK)
def parse_requirements(
    data: ParseRequirementsRequest,
    current_user: dict = Depends(get_current_user),
):
    """Parse natural-language exam requirements into a structured blueprint."""
    require_role(current_user, "teacher", "Only teachers can parse exam requirements")
    if not data.requirements or not data.requirements.strip():
        raise BadRequest("Requirements text cannot be empty")
    return parse_exam_requirements(
        requirements=data.requirements,
        subject=data.subject,
        total_marks=data.total_marks,
        duration_minutes=data.duration_minutes,
    )


@router.post("/generate-ai", response_model=TaskCreateResponse, status_code=status.HTTP_202_ACCEPTED)
def generate_ai_exam(
    title: str = Form("AI Generated Exam"),
    total_marks: float = Form(50.0),
    num_mcq: int = Form(3),
    num_fill_blanks: int = Form(2),
    num_subjective: int = Form(2),
    strictness: str = Form("medium"),
    blueprint: Optional[str] = Form(None),
    pattern_profile_id: Optional[int] = Form(None),
    duration_minutes: int = Form(45),
    max_attempts: int = Form(1),
    pdf_file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Queue AI exam generation from a course PDF (optionally a blueprint and pattern profile)."""
    require_role(current_user, "teacher", "Only teachers can generate exams")
    job = exam_service.queue_ai_generation(
        db,
        teacher_id=current_user["id"],
        filename=pdf_file.filename,
        file_bytes=pdf_file.file.read(),
        title=title,
        total_marks=total_marks,
        num_mcq=num_mcq,
        num_fill_blanks=num_fill_blanks,
        num_subjective=num_subjective,
        strictness=strictness,
        blueprint_json=blueprint,
        pattern_profile_id=pattern_profile_id,
        duration_minutes=duration_minutes,
        max_attempts=max_attempts,
    )
    return _queued(job, "AI exam generation queued. Poll /tasks/{task_id} for progress.")


# ============================================================
# Assignment to classes (teacher only)
# ============================================================

def _assignment_out(assignment, class_name, exam_title) -> ExamAssignmentOut:
    return ExamAssignmentOut(
        id=assignment.id,
        exam_id=assignment.exam_id,
        class_id=assignment.class_id,
        assigned_at=assignment.assigned_at,
        due_date=assignment.due_date,
        is_active=assignment.is_active,
        class_name=class_name,
        exam_title=exam_title,
    )


@router.post("/{exam_id}/assign/{class_id}", response_model=ExamAssignmentOut, status_code=status.HTTP_201_CREATED)
def assign_exam_to_class(
    exam_id: int,
    class_id: int,
    data: Optional[ExamAssignmentCreate] = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can assign exams to classrooms")
    assignment = exam_service.assign_to_class(
        db, current_user["id"], exam_id, class_id,
        due_date=data.due_date if data else None,
        is_active=data.is_active if data else None,
    )
    return _assignment_out(assignment, assignment.classroom.name, assignment.exam.title)


@router.delete("/{exam_id}/assign/{class_id}")
def unassign_exam_from_class(
    exam_id: int,
    class_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can unassign exams")
    exam_service.unassign_from_class(db, current_user["id"], exam_id, class_id)
    return {"message": "Exam unassigned successfully"}


@router.get("/{exam_id}/assignments", response_model=List[ExamAssignmentOut])
def get_exam_assignments(
    exam_id: int,
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can view exam assignments")
    exam, assignments = exam_service.list_assignments(db, current_user["id"], exam_id, page)
    return [
        _assignment_out(a, a.classroom.name if a.classroom else None, exam.title)
        for a in assignments
    ]


# ============================================================
# Reading exams
# ============================================================

@student_exams_router.get("/exams", response_model=List[ExamOut])
def get_student_assigned_exams(
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Active exams assigned to classes the student is enrolled in."""
    require_role(current_user, "student", "Only students can access student exams")
    return exam_service.list_for_student(db, current_user["id"], page)


@router.get("/student/exams", response_model=List[ExamOut])
def get_student_assigned_exams_alias(
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Alias for GET /student/exams within the /exams prefix."""
    return get_student_assigned_exams(page=page, current_user=current_user, db=db)


@router.get("", response_model=List[ExamOut])
@router.get("/", response_model=List[ExamOut])
def list_exams(
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Teachers: exams they own. Students: active exams assigned to their classes."""
    return exam_service.list_for_user(db, current_user, page)


@router.get("/{exam_id}", response_model=ExamOut)
def get_exam(
    exam_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Owner teacher or an assigned student; everyone else gets 404."""
    return exam_service.get_for_user(db, current_user, exam_id)


@router.delete("/{exam_id}")
def delete_exam(
    exam_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an exam with its questions, assignments and submissions."""
    require_role(current_user, "teacher", "Only teachers can delete exams")
    removed = exam_service.delete_exam(db, current_user["id"], exam_id)
    return {"message": "Exam deleted successfully", "deleted_submissions": removed}
