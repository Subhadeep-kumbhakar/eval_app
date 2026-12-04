"""Authentication endpoints. HTTP only: rules live in api.services.auth_service."""
from fastapi import APIRouter, Depends, Form, status
from sqlalchemy.orm import Session

from api.database import get_db
from api.schemas import LoginRequest, StudentRegister, TeacherRegister, TokenResponse
from api.security import get_current_user
from api.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register/teacher", status_code=status.HTTP_201_CREATED)
def register_teacher(data: TeacherRegister, db: Session = Depends(get_db)):
    auth_service.register_teacher(db, data.name, data.email, data.password, data.subject)
    return {"message": "Teacher registered successfully"}


@router.post("/register/student", status_code=status.HTTP_201_CREATED)
def register_student(data: StudentRegister, db: Session = Depends(get_db)):
    auth_service.register_student(db, data.name, data.email, data.roll_number, data.password)
    return {"message": "Student registered successfully"}


@router.post("/login", response_model=TokenResponse)
def login(data: LoginRequest, db: Session = Depends(get_db)):
    user = auth_service.authenticate(db, data.role, data.email, data.password)
    return TokenResponse(
        access_token=auth_service.issue_token(user, data.role),
        role=data.role,
        user_id=user.id,
        name=user.name,
    )


@router.post("/token")
def login_for_swagger(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """OAuth2 password-form login for Swagger UI (username = email)."""
    user, role = auth_service.authenticate_any_role(db, username, password)
    return {"access_token": auth_service.issue_token(user, role), "token_type": "bearer"}


@router.get("/me")
def get_current_user_profile(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return auth_service.get_profile(db, current_user)
