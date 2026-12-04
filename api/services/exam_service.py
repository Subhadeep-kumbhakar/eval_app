"""Exams: upload/generation dispatch, assignment to classes, access control, deletion."""
import json
import logging
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, selectinload

from api.models import ClassRoom, Enrollment, Exam, ExamAssignment, UniversityPatternProfile
from api.pagination import Page
from api.services import task_dispatch
from api.services.errors import BadRequest, Conflict, Forbidden, NotFound
from storage.local import default_storage
from tasks.embedding_tasks import process_pdf_and_embed_pipeline_task
from tasks.exam_tasks import generate_ai_exam_task
from tasks.pdf_tasks import extract_pdf_task

logger = logging.getLogger("eval_app.services.exams")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def clean_exam_options(exam: Exam) -> Exam:
    """Ensure every question's options is a list so JSON serialization never fails."""
    for q in getattr(exam, "questions", None) or []:
        if isinstance(q.options, str):
            try:
                q.options = json.loads(q.options)
            except Exception:
                q.options = []
        elif q.options is None:
            q.options = []
    return exam


def _clean_all(exams: List[Exam]) -> List[Exam]:
    for exam in exams:
        clean_exam_options(exam)
    return exams


def save_pdf_upload(filename: Optional[str], file_bytes: bytes, default_name: str = "uploaded_document.pdf") -> tuple:
    """Validate a PDF upload and persist it. Returns (filename, stored_path)."""
    filename = filename or default_name
    if not filename.lower().endswith(".pdf"):
        raise BadRequest("Only PDF documents are supported")
    if not file_bytes:
        raise BadRequest("Uploaded file is empty")
    return filename, default_storage.save_file(file_bytes, filename)


def get_owned_exam(db: Session, exam_id: int, teacher_id: int) -> Exam:
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam or exam.teacher_id != teacher_id:
        raise NotFound("Exam not found or you do not own it")
    return exam


def _student_exam_ids(db: Session, student_id: int):
    """Subquery of exam ids actively assigned to any class the student is enrolled in."""
    return (
        db.query(ExamAssignment.exam_id)
        .join(Enrollment, Enrollment.class_id == ExamAssignment.class_id)
        .filter(Enrollment.student_id == student_id, ExamAssignment.is_active == True)  # noqa: E712
        .distinct()
    )


def student_has_access(db: Session, exam_id: int, student_id: int) -> bool:
    return (
        db.query(ExamAssignment)
        .join(Enrollment, Enrollment.class_id == ExamAssignment.class_id)
        .filter(
            ExamAssignment.exam_id == exam_id,
            ExamAssignment.is_active == True,  # noqa: E712
            Enrollment.student_id == student_id,
        )
        .first()
        is not None
    )


# ---------------------------------------------------------------------------
# Background work dispatch
# ---------------------------------------------------------------------------

def queue_pdf_pipeline(db: Session, filename: Optional[str], file_bytes: bytes, collection_name: Optional[str]):
    filename, stored_path = save_pdf_upload(filename, file_bytes)
    if not collection_name or not collection_name.strip():
        collection_name = f"exam_{uuid.uuid4().hex[:12]}"
    job = task_dispatch.create_job(
        db, "full_pdf_pipeline", "PDF processing and embedding task queued",
        {"original_filename": filename, "collection_name": collection_name},
    )
    return task_dispatch.dispatch(
        db, job, process_pdf_and_embed_pipeline_task,
        file_path=stored_path, collection_name=collection_name, source_name=filename,
    )


def queue_pdf_extraction(db: Session, filename: Optional[str], file_bytes: bytes):
    filename, stored_path = save_pdf_upload(filename, file_bytes)
    job = task_dispatch.create_job(db, "pdf_processing", "PDF extraction task queued", {"original_filename": filename})
    return task_dispatch.dispatch(db, job, extract_pdf_task, file_path=stored_path)


def queue_ai_generation(
    db: Session,
    teacher_id: int,
    filename: Optional[str],
    file_bytes: bytes,
    title: str,
    total_marks: float,
    num_mcq: int,
    num_fill_blanks: int,
    num_subjective: int,
    strictness: str,
    blueprint_json: Optional[str] = None,
    pattern_profile_id: Optional[int] = None,
    duration_minutes: int = 45,
    max_attempts: int = 1,
):
    if not (1 <= duration_minutes <= 600):
        raise BadRequest("duration_minutes must be between 1 and 600")
    if not (1 <= max_attempts <= 20):
        raise BadRequest("max_attempts must be between 1 and 20")

    parsed_blueprint: Optional[Dict[str, Any]] = None
    if blueprint_json:
        try:
            parsed_blueprint = json.loads(blueprint_json) if isinstance(blueprint_json, str) else blueprint_json
        except Exception as parse_err:
            logger.warning("Could not deserialize blueprint JSON: %s", parse_err)

    metadata: Dict[str, Any] = {"title": title}
    if parsed_blueprint:
        metadata["has_blueprint"] = True
        metadata["blueprint_summary"] = {
            "questions": len(parsed_blueprint.get("question_requirements", [])),
            "difficulty": parsed_blueprint.get("global_requirements", {}).get("difficulty", strictness),
        }

    if pattern_profile_id:
        prof = (
            db.query(UniversityPatternProfile)
            .filter(UniversityPatternProfile.id == pattern_profile_id, UniversityPatternProfile.teacher_id == teacher_id)
            .first()
        )
        if not prof:
            raise NotFound("University pattern profile not found or access denied")
        metadata["pattern_profile_id"] = prof.id
        metadata["university_pattern"] = f"{prof.university} - {prof.subject}"

    filename, stored_path = save_pdf_upload(filename, file_bytes)
    metadata["original_filename"] = filename

    job = task_dispatch.create_job(db, "ai_exam_generation", "AI exam generation task queued", metadata)
    return task_dispatch.dispatch(
        db, job, generate_ai_exam_task,
        teacher_id=teacher_id,
        title=title,
        total_marks=total_marks,
        num_mcq=num_mcq,
        num_fill_blanks=num_fill_blanks,
        num_subjective=num_subjective,
        strictness=strictness,
        file_path=stored_path,
        source_filename=filename,
        blueprint=parsed_blueprint,
        pattern_profile_id=pattern_profile_id,
        duration_minutes=duration_minutes,
        max_attempts=max_attempts,
    )


# ---------------------------------------------------------------------------
# Assignment
# ---------------------------------------------------------------------------

def assign_to_class(db: Session, teacher_id: int, exam_id: int, class_id: int,
                    due_date=None, is_active: Optional[bool] = None) -> ExamAssignment:
    get_owned_exam(db, exam_id, teacher_id)
    classroom = db.query(ClassRoom).filter(ClassRoom.id == class_id).first()
    if not classroom or classroom.teacher_id != teacher_id:
        raise NotFound("Classroom not found or you do not own it")
    exists = (
        db.query(ExamAssignment)
        .filter(ExamAssignment.exam_id == exam_id, ExamAssignment.class_id == class_id)
        .first()
    )
    if exists:
        raise Conflict("Exam is already assigned to this classroom")
    assignment = ExamAssignment(
        exam_id=exam_id,
        class_id=class_id,
        due_date=due_date,
        is_active=True if is_active is None else is_active,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return assignment


def unassign_from_class(db: Session, teacher_id: int, exam_id: int, class_id: int) -> None:
    get_owned_exam(db, exam_id, teacher_id)
    assignment = (
        db.query(ExamAssignment)
        .filter(ExamAssignment.exam_id == exam_id, ExamAssignment.class_id == class_id)
        .first()
    )
    if not assignment:
        raise NotFound("Exam assignment not found")
    db.delete(assignment)
    db.commit()


def list_assignments(db: Session, teacher_id: int, exam_id: int, page: Page):
    exam = get_owned_exam(db, exam_id, teacher_id)
    assignments = (
        db.query(ExamAssignment)
        .options(selectinload(ExamAssignment.classroom))
        .filter(ExamAssignment.exam_id == exam_id)
        .order_by(ExamAssignment.id.desc())
        .offset(page.skip).limit(page.limit).all()
    )
    return exam, assignments


# ---------------------------------------------------------------------------
# Reading exams
# ---------------------------------------------------------------------------

def list_for_student(db: Session, student_id: int, page: Page) -> List[Exam]:
    exams = (
        db.query(Exam)
        .options(selectinload(Exam.questions))
        .filter(Exam.id.in_(_student_exam_ids(db, student_id)))
        .order_by(Exam.id.desc())
        .offset(page.skip).limit(page.limit).all()
    )
    return _clean_all(exams)


def list_for_teacher(db: Session, teacher_id: int, page: Page) -> List[Exam]:
    exams = (
        db.query(Exam)
        .options(selectinload(Exam.questions))
        .filter(Exam.teacher_id == teacher_id)
        .order_by(Exam.id.desc())
        .offset(page.skip).limit(page.limit).all()
    )
    return _clean_all(exams)


def list_for_user(db: Session, current_user: dict, page: Page) -> List[Exam]:
    role = current_user.get("role")
    if role == "teacher":
        return list_for_teacher(db, current_user["id"], page)
    if role == "student":
        return list_for_student(db, current_user["id"], page)
    raise Forbidden("Unauthorized role")


def get_for_user(db: Session, current_user: dict, exam_id: int) -> Exam:
    """Teachers see their own exams; students see actively assigned ones. Others get 404."""
    role = current_user.get("role")
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise NotFound("Exam not found")
    if role == "teacher":
        if exam.teacher_id != current_user["id"]:
            raise NotFound("Exam not found")
    elif role == "student":
        if not student_has_access(db, exam_id, current_user["id"]):
            raise NotFound("Exam not found or not assigned to your classes")
    else:
        raise Forbidden("Unauthorized role")
    return clean_exam_options(exam)


def delete_exam(db: Session, teacher_id: int, exam_id: int) -> int:
    """Delete an exam with its questions, assignments and submissions. Returns the
    number of submissions removed."""
    exam = get_owned_exam(db, exam_id, teacher_id)
    collection_name = exam.collection_name
    submission_count = len(exam.submissions)

    db.delete(exam)
    db.commit()

    if collection_name and collection_name.startswith("exam_"):
        try:
            from rag.vector_store import delete_collection
            delete_collection(collection_name)
        except Exception as cleanup_err:
            logger.warning("Could not delete vector collection %s: %s", collection_name, cleanup_err)
    return submission_count
