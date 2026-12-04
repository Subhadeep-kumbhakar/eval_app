"""Classrooms, enrollment and the class -> exam view."""
from typing import List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from api.models import ClassRoom, Enrollment, Exam, ExamAssignment, Student
from api.pagination import Page
from api.services.errors import BadRequest, Conflict, Forbidden, NotFound
from api.services.exam_service import clean_exam_options


def class_summary(classroom: ClassRoom) -> dict:
    """Fields for ClassOut, including the student and exam counts."""
    return {
        "id": classroom.id,
        "name": classroom.name,
        "description": classroom.description or "",
        "teacher_id": classroom.teacher_id,
        "created_at": classroom.created_at,
        "student_count": len(classroom.enrollments or []),
        "exam_count": len(classroom.assignments or []),
    }


def get_owned_class(db: Session, teacher_id: int, class_id: int,
                    detail: str = "Classroom not found or you do not own it") -> ClassRoom:
    classroom = (
        db.query(ClassRoom)
        .filter(ClassRoom.id == class_id, ClassRoom.teacher_id == teacher_id)
        .first()
    )
    if not classroom:
        raise NotFound(detail)
    return classroom


def create_class(db: Session, teacher_id: int, name: str, description: Optional[str]) -> ClassRoom:
    name = (name or "").strip()
    if not name:
        raise BadRequest("Classroom name cannot be empty")
    classroom = ClassRoom(name=name, description=(description or "").strip(), teacher_id=teacher_id)
    db.add(classroom)
    db.commit()
    db.refresh(classroom)
    return classroom


def list_teacher_classes(db: Session, teacher_id: int, page: Page) -> List[ClassRoom]:
    return (
        db.query(ClassRoom)
        .options(selectinload(ClassRoom.enrollments), selectinload(ClassRoom.assignments))
        .filter(ClassRoom.teacher_id == teacher_id)
        .order_by(ClassRoom.id.desc())
        .offset(page.skip).limit(page.limit).all()
    )


def list_student_classes(db: Session, student_id: int, page: Page) -> List[ClassRoom]:
    return (
        db.query(ClassRoom)
        .options(selectinload(ClassRoom.enrollments), selectinload(ClassRoom.assignments))
        .join(Enrollment, Enrollment.class_id == ClassRoom.id)
        .filter(Enrollment.student_id == student_id)
        .order_by(ClassRoom.name.asc())
        .offset(page.skip).limit(page.limit).all()
    )


def search_students(db: Session, q: Optional[str], page: Page) -> List[Student]:
    query = db.query(Student)
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            Student.name.ilike(pattern) | Student.email.ilike(pattern) | Student.roll_number.ilike(pattern)
        )
    return query.order_by(Student.name.asc()).offset(page.skip).limit(page.limit).all()


def delete_class(db: Session, teacher_id: int, class_id: int) -> None:
    classroom = get_owned_class(
        db, teacher_id, class_id, "Classroom not found or you do not have permission to delete it"
    )
    db.delete(classroom)
    db.commit()


def enroll_student(db: Session, teacher_id: int, class_id: int, student_id: int) -> Enrollment:
    get_owned_class(db, teacher_id, class_id)
    if not db.query(Student).filter(Student.id == student_id).first():
        raise NotFound("Student not found")
    exists = (
        db.query(Enrollment)
        .filter(Enrollment.class_id == class_id, Enrollment.student_id == student_id)
        .first()
    )
    if exists:
        raise Conflict("Student is already enrolled in this class")
    enrollment = Enrollment(class_id=class_id, student_id=student_id)
    db.add(enrollment)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("Student is already enrolled in this class")
    db.refresh(enrollment)
    return enrollment


def remove_student(db: Session, teacher_id: int, class_id: int, student_id: int) -> None:
    get_owned_class(db, teacher_id, class_id)
    enrollment = (
        db.query(Enrollment)
        .filter(Enrollment.class_id == class_id, Enrollment.student_id == student_id)
        .first()
    )
    if not enrollment:
        raise NotFound("Student is not enrolled in this class")
    db.delete(enrollment)
    db.commit()


def list_enrolled_students(db: Session, teacher_id: int, class_id: int, page: Page) -> List[Student]:
    get_owned_class(db, teacher_id, class_id)
    return (
        db.query(Student)
        .join(Enrollment, Enrollment.student_id == Student.id)
        .filter(Enrollment.class_id == class_id)
        .order_by(Student.name.asc())
        .offset(page.skip).limit(page.limit).all()
    )


def list_class_exams(db: Session, current_user: dict, class_id: int, page: Page) -> List[Exam]:
    """Teachers (class owner) see every assigned exam; enrolled students see active ones."""
    role = current_user.get("role")
    user_id = current_user.get("id")
    query = (
        db.query(Exam)
        .options(selectinload(Exam.questions))
        .join(ExamAssignment, ExamAssignment.exam_id == Exam.id)
        .filter(ExamAssignment.class_id == class_id)
    )
    if role == "teacher":
        get_owned_class(db, user_id, class_id)
    elif role == "student":
        enrolled = (
            db.query(Enrollment)
            .filter(Enrollment.class_id == class_id, Enrollment.student_id == user_id)
            .first()
        )
        if not enrolled:
            raise Forbidden("You are not enrolled in this classroom")
        query = query.filter(ExamAssignment.is_active == True)  # noqa: E712
    else:
        raise Forbidden("Unauthorized role")

    exams = query.order_by(Exam.id.desc()).offset(page.skip).limit(page.limit).all()
    for exam in exams:
        clean_exam_options(exam)
    return exams
