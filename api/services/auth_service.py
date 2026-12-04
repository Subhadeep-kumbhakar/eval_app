"""Registration, login and profile lookups."""
from typing import Optional, Tuple

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from api.models import Student, Teacher
from api.security import create_access_token, hash_password, verify_password
from api.services.errors import BadRequest, NotFound, Unauthorized

ROLE_MODELS = {"teacher": Teacher, "student": Student}


def register_teacher(db: Session, name: str, email: str, password: str, subject: str = "") -> Teacher:
    if db.query(Teacher).filter(Teacher.email == email).first():
        raise BadRequest("Email already registered")
    teacher = Teacher(name=name, email=email, password_hash=hash_password(password), subject=subject)
    db.add(teacher)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BadRequest("Email already registered")
    db.refresh(teacher)
    return teacher


def register_student(db: Session, name: str, email: str, roll_number: str, password: str) -> Student:
    if db.query(Student).filter(Student.email == email).first():
        raise BadRequest("Email already registered")
    if db.query(Student).filter(Student.roll_number == roll_number).first():
        raise BadRequest("Roll number already registered")
    student = Student(name=name, email=email, roll_number=roll_number, password_hash=hash_password(password))
    db.add(student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise BadRequest("Email or roll number already registered")
    db.refresh(student)
    return student


def issue_token(user, role: str) -> str:
    return create_access_token({"sub": str(user.id), "role": role, "email": user.email})


def authenticate(db: Session, role: str, email: str, password: str):
    """Check credentials for a specific role. Returns the user or raises."""
    model = ROLE_MODELS.get(role)
    if model is None:
        raise BadRequest("Invalid role")
    user = db.query(model).filter(model.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        raise Unauthorized("Invalid email or password")
    return user


def authenticate_any_role(db: Session, email: str, password: str) -> Tuple[object, str]:
    """Try teacher first, then student (used by the Swagger OAuth2 form)."""
    for role, model in ROLE_MODELS.items():
        user = db.query(model).filter(model.email == email).first()
        if user and verify_password(password, user.password_hash):
            return user, role
    raise Unauthorized("Invalid email or password", headers={"WWW-Authenticate": "Bearer"})


def get_profile(db: Session, current_user: dict) -> dict:
    role = current_user.get("role")
    model: Optional[type] = ROLE_MODELS.get(role)
    user = db.query(model).filter(model.id == current_user["id"]).first() if model else None
    if not user:
        raise NotFound("User not found")
    profile = {"id": user.id, "name": user.name, "email": user.email, "role": role}
    if role == "teacher":
        profile["subject"] = user.subject
    else:
        profile["roll_number"] = user.roll_number
    return profile
