"""Classroom endpoints. HTTP only: rules live in api.services.class_service."""
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.pagination import Page, pagination
from api.schemas import ClassCreate, ClassOut, EnrollmentOut, ExamOut, StudentOut
from api.security import get_current_user
from api.services import class_service
from api.services.errors import require_role

router = APIRouter(tags=["Classrooms"])


def _out(classroom) -> ClassOut:
    return ClassOut(**class_service.class_summary(classroom))


# ============================================================
# Teacher class APIs
# ============================================================

@router.post("/classes", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(
    data: ClassCreate,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can create classrooms")
    return _out(class_service.create_class(db, current_user["id"], data.name, data.description))


@router.get("/classes", response_model=List[ClassOut])
def list_teacher_classes(
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can list teacher classrooms")
    return [_out(c) for c in class_service.list_teacher_classes(db, current_user["id"], page)]


@router.get("/classes/available-students", response_model=List[StudentOut])
@router.get("/students", response_model=List[StudentOut])
def list_available_students(
    q: Optional[str] = Query(None, description="Search term for student name, email, or roll number"),
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can view student directory")
    return class_service.search_students(db, q, page)


@router.get("/classes/{class_id}", response_model=ClassOut)
def get_class_details(
    class_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can view classroom details")
    return _out(class_service.get_owned_class(
        db, current_user["id"], class_id, "Classroom not found or you do not have permission to view it"
    ))


@router.delete("/classes/{class_id}")
def delete_class(
    class_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can delete classrooms")
    class_service.delete_class(db, current_user["id"], class_id)
    return {"message": "Classroom deleted successfully"}


# ============================================================
# Enrollment (teacher only)
# ============================================================

@router.post("/classes/{class_id}/students/{student_id}", response_model=EnrollmentOut,
             status_code=status.HTTP_201_CREATED)
def enroll_student(
    class_id: int,
    student_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can enroll students into classrooms")
    return class_service.enroll_student(db, current_user["id"], class_id, student_id)


@router.delete("/classes/{class_id}/students/{student_id}")
def remove_student_from_class(
    class_id: int,
    student_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can remove students from classrooms")
    class_service.remove_student(db, current_user["id"], class_id, student_id)
    return {"message": "Student removed from class successfully"}


@router.get("/classes/{class_id}/students", response_model=List[StudentOut])
def get_enrolled_students(
    class_id: int,
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "teacher", "Only teachers can view classroom student rosters")
    return class_service.list_enrolled_students(db, current_user["id"], class_id, page)


# ============================================================
# Student class APIs
# ============================================================

@router.get("/student/classes", response_model=List[ClassOut])
def get_student_classes(
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_role(current_user, "student", "Only students can view their enrolled classes")
    return [_out(c) for c in class_service.list_student_classes(db, current_user["id"], page)]


@router.get("/classes/{class_id}/exams", response_model=List[ExamOut])
def get_class_exams(
    class_id: int,
    page: Page = Depends(pagination),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Owner teacher sees every assigned exam; enrolled students see active ones."""
    return class_service.list_class_exams(db, current_user, class_id, page)
