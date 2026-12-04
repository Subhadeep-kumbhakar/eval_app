"""Timed attempts, grading on submit, and submission access control."""
from datetime import datetime, timedelta
from typing import Any, Dict, List

from sqlalchemy.orm import Session, selectinload

from api.models import Exam, ExamAttempt, Submission
from api.pagination import Page
from api.services.errors import BadRequest, Conflict, Forbidden, NotFound
from api.services.exam_service import student_has_access
from evaluation.grading import grade_submission

# Network latency allowance between the client timer hitting zero and the POST arriving.
SUBMISSION_GRACE_SECONDS = 60
DEFAULT_DURATION_MINUTES = 45


def _assigned_exam(db: Session, exam_id: int, student_id: int) -> Exam:
    exam = db.query(Exam).filter(Exam.id == exam_id).first()
    if not exam:
        raise NotFound("Exam not found")
    if not student_has_access(db, exam_id, student_id):
        raise Forbidden(
            "You are not authorized to submit this exam. It is not assigned to your enrolled classes."
        )
    return exam


def _attempts_used(db: Session, exam_id: int, student_id: int) -> int:
    return (
        db.query(Submission)
        .filter(Submission.exam_id == exam_id, Submission.student_id == student_id)
        .count()
    )


def _expired_unsubmitted(db: Session, exam_id: int, student_id: int) -> int:
    return (
        db.query(ExamAttempt)
        .filter(
            ExamAttempt.exam_id == exam_id,
            ExamAttempt.student_id == student_id,
            ExamAttempt.submission_id.is_(None),
            ExamAttempt.submitted_at.isnot(None),
        )
        .count()
    )


def _open_attempt(db: Session, exam_id: int, student_id: int):
    return (
        db.query(ExamAttempt)
        .filter(
            ExamAttempt.exam_id == exam_id,
            ExamAttempt.student_id == student_id,
            ExamAttempt.submitted_at.is_(None),
        )
        .order_by(ExamAttempt.id.desc())
        .first()
    )


def _is_expired(attempt: ExamAttempt, now: datetime) -> bool:
    return now > attempt.deadline + timedelta(seconds=SUBMISSION_GRACE_SECONDS)


def start_attempt(db: Session, exam_id: int, student_id: int) -> Dict[str, Any]:
    """Start or resume a timed attempt. The server-side deadline is authoritative."""
    exam = _assigned_exam(db, exam_id, student_id)
    max_attempts = exam.max_attempts or 1
    duration = exam.duration_minutes or DEFAULT_DURATION_MINUTES
    used = _attempts_used(db, exam_id, student_id)
    now = datetime.utcnow()

    attempt = _open_attempt(db, exam_id, student_id)
    if attempt and _is_expired(attempt, now):
        # Expired without a submission: it still counts as a used sitting.
        attempt.submitted_at = attempt.deadline
        db.commit()
        attempt = None

    if attempt is None:
        if used + _expired_unsubmitted(db, exam_id, student_id) >= max_attempts:
            raise Conflict(f"Attempt limit reached ({max_attempts}).")
        attempt = ExamAttempt(
            exam_id=exam_id,
            student_id=student_id,
            started_at=now,
            deadline=now + timedelta(minutes=duration),
        )
        db.add(attempt)
        db.commit()
        db.refresh(attempt)

    return {
        "attempt_id": attempt.id,
        "exam_id": exam_id,
        "started_at": attempt.started_at,
        "deadline": attempt.deadline,
        "duration_minutes": duration,
        "remaining_seconds": max(0, int((attempt.deadline - now).total_seconds())),
        "attempts_used": used,
        "max_attempts": max_attempts,
    }


def submit(db: Session, exam_id: int, student_id: int, answers: Dict[str, Any]) -> Submission:
    """Grade and store a submission for the student's open, unexpired attempt."""
    exam = _assigned_exam(db, exam_id, student_id)
    max_attempts = exam.max_attempts or 1
    if _attempts_used(db, exam.id, student_id) >= max_attempts:
        raise Conflict(f"Attempt limit reached ({max_attempts}).")

    attempt = _open_attempt(db, exam.id, student_id)
    if attempt is None:
        raise BadRequest("No active attempt. Start the exam before submitting.")
    now = datetime.utcnow()
    if _is_expired(attempt, now):
        attempt.submitted_at = attempt.deadline
        db.commit()
        raise Forbidden("Time limit exceeded. This attempt has expired.")

    evaluations, total_score = grade_submission(exam, answers)

    submission = Submission(
        exam_id=exam_id,
        student_id=student_id,
        answers=answers,
        total_score=total_score,
        status="evaluated",
        evaluations=evaluations,
        submitted_at=now,
        evaluated_at=datetime.utcnow(),
    )
    db.add(submission)
    db.flush()
    attempt.submitted_at = now
    attempt.submission_id = submission.id
    db.commit()
    db.refresh(submission)
    return submission


def _with_student(db: Session):
    return db.query(Submission).options(selectinload(Submission.student))


def list_for_student(db: Session, student_id: int, page: Page) -> List[Submission]:
    return (
        _with_student(db)
        .filter(Submission.student_id == student_id)
        .order_by(Submission.id.desc())
        .offset(page.skip).limit(page.limit).all()
    )


def list_for_user(db: Session, current_user: dict, page: Page) -> List[Submission]:
    role = current_user.get("role")
    if role == "teacher":
        return (
            _with_student(db)
            .join(Exam, Submission.exam_id == Exam.id)
            .filter(Exam.teacher_id == current_user["id"])
            .order_by(Submission.id.desc())
            .offset(page.skip).limit(page.limit).all()
        )
    if role == "student":
        return list_for_student(db, current_user["id"], page)
    raise Forbidden("Unauthorized")


def list_for_exam(db: Session, current_user: dict, exam_id: int, page: Page) -> List[Submission]:
    role = current_user.get("role")
    query = _with_student(db).filter(Submission.exam_id == exam_id)
    if role == "teacher":
        owned = db.query(Exam).filter(Exam.id == exam_id, Exam.teacher_id == current_user["id"]).first()
        if not owned:
            raise NotFound("Exam not found or you do not own it")
    elif role == "student":
        query = query.filter(Submission.student_id == current_user["id"])
    else:
        raise Forbidden("Unauthorized")
    return query.order_by(Submission.id.desc()).offset(page.skip).limit(page.limit).all()


def get_for_user(db: Session, current_user: dict, submission_id: int) -> Submission:
    role = current_user.get("role")
    sub = db.query(Submission).filter(Submission.id == submission_id).first()
    if not sub:
        raise NotFound("Submission not found")
    if role == "teacher":
        if not sub.exam or sub.exam.teacher_id != current_user["id"]:
            raise NotFound("Submission not found or you do not own the exam")
    elif role == "student":
        if sub.student_id != current_user["id"]:
            raise Forbidden("Unauthorized to view this submission")
    else:
        raise Forbidden("Unauthorized")
    return sub
