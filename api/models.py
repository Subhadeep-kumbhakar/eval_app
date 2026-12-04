from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, ForeignKey, DateTime, Text, JSON, Boolean, UniqueConstraint
)
from sqlalchemy.orm import relationship
from api.database import Base


class Teacher(Base):
    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    subject = Column(String(255), default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    exams = relationship("Exam", back_populates="teacher", cascade="all, delete-orphan")
    classrooms = relationship("ClassRoom", back_populates="teacher", cascade="all, delete-orphan")
    previous_papers = relationship("PreviousPaper", back_populates="teacher", cascade="all, delete-orphan")
    pattern_profiles = relationship("UniversityPatternProfile", back_populates="teacher", cascade="all, delete-orphan")


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    roll_number = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    submissions = relationship("Submission", back_populates="student")
    enrollments = relationship("Enrollment", back_populates="student", cascade="all, delete-orphan")


class ClassRoom(Base):
    __tablename__ = "classrooms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="", nullable=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    teacher = relationship("Teacher", back_populates="classrooms")
    enrollments = relationship("Enrollment", back_populates="classroom", cascade="all, delete-orphan")
    assignments = relationship("ExamAssignment", back_populates="classroom", cascade="all, delete-orphan")


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("class_id", "student_id", name="uq_class_student"),
    )

    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer, ForeignKey("classrooms.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    classroom = relationship("ClassRoom", back_populates="enrollments")
    student = relationship("Student", back_populates="enrollments")


class ExamAssignment(Base):
    __tablename__ = "exam_assignments"
    __table_args__ = (
        UniqueConstraint("exam_id", "class_id", name="uq_exam_class"),
    )

    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("exams.id", ondelete="CASCADE"), nullable=False, index=True)
    class_id = Column(Integer, ForeignKey("classrooms.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_at = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    exam = relationship("Exam", back_populates="assignments")
    classroom = relationship("ClassRoom", back_populates="assignments")


class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id"), nullable=False)
    title = Column(String(255), nullable=False)
    total_marks = Column(Float, default=0.0)
    num_mcq = Column(Integer, default=0)
    num_fill_blanks = Column(Integer, default=0)
    num_subjective = Column(Integer, default=0)
    marks_per_mcq = Column(Float, default=1.0)
    marks_per_fill = Column(Float, default=2.0)
    marks_per_subjective = Column(Float, default=5.0)
    topic_weightage = Column(JSON, default=dict)
    evaluation_strictness = Column(String(50), default="medium")  # easy, medium, hard
    collection_name = Column(String(255), default="")
    blueprint = Column(JSON, default=dict, nullable=True)
    requirements_text = Column(Text, default="", nullable=True)
    multimodal_metadata = Column(JSON, default=dict, nullable=True)
    pattern_profile_id = Column(Integer, ForeignKey("university_pattern_profiles.id", ondelete="SET NULL"), nullable=True)
    duration_minutes = Column(Integer, default=45, nullable=True)  # enforced server-side via ExamAttempt
    max_attempts = Column(Integer, default=1, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    teacher = relationship("Teacher", back_populates="exams")
    questions = relationship("Question", back_populates="exam", cascade="all, delete-orphan")
    submissions = relationship("Submission", back_populates="exam", cascade="all, delete-orphan")
    assignments = relationship("ExamAssignment", back_populates="exam", cascade="all, delete-orphan")
    attempts = relationship("ExamAttempt", back_populates="exam", cascade="all, delete-orphan")
    pattern_profile = relationship("UniversityPatternProfile")


class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    question_type = Column(String(50), nullable=False)  # 'mcq', 'fill_blanks', 'subjective'
    question_text = Column(Text, nullable=False)
    options = Column(JSON, default=list)  # ["A", "B", "C", "D"]
    correct_answer = Column(Text, default="")
    marks = Column(Float, default=0.0)
    topic = Column(String(255), default="")
    difficulty = Column(String(50), default="medium")
    question_number = Column(Integer, default=0)

    # Phase 3: Validation & Duplicate Tracking
    validation_status = Column(String(50), default="VALID", nullable=True)  # 'VALID', 'FLAGGED', 'REGENERATED'
    validation_score = Column(Float, default=1.0, nullable=True)
    validation_details = Column(JSON, default=dict, nullable=True)  # {"valid": bool, "score": float, "issues": [], "suggestions": []}
    regeneration_attempts = Column(Integer, default=0, nullable=True)
    detected_duplicates = Column(JSON, default=list, nullable=True)

    exam = relationship("Exam", back_populates="questions")


class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    total_score = Column(Float, default=0.0)
    status = Column(String(50), default="submitted")  # submitted, evaluated
    answers = Column(JSON, default=dict)  # {question_id: student_answer}
    evaluations = Column(JSON, default=dict)  # {question_id: {score: x, feedback: y}}
    submitted_at = Column(DateTime, default=datetime.utcnow)
    evaluated_at = Column(DateTime, nullable=True)

    exam = relationship("Exam", back_populates="submissions")
    student = relationship("Student", back_populates="submissions")


class ExamAttempt(Base):
    """A student's timed sitting of an exam. The server deadline is what counts, not the client timer."""
    __tablename__ = "exam_attempts"

    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("exams.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    deadline = Column(DateTime, nullable=False)
    submitted_at = Column(DateTime, nullable=True)
    submission_id = Column(Integer, ForeignKey("submissions.id", ondelete="SET NULL"), nullable=True)

    exam = relationship("Exam", back_populates="attempts")


class TaskJob(Base):
    __tablename__ = "task_jobs"

    id = Column(Integer, primary_key=True, index=True)
    celery_task_id = Column(String(255), unique=True, index=True, nullable=True)
    task_type = Column(String(100), nullable=False)  # 'pdf_processing', 'embedding_generation', 'full_pdf_pipeline'
    status = Column(String(50), default="QUEUED", index=True)  # QUEUED, PROCESSING, COMPLETED, FAILED
    progress = Column(Integer, default=0)  # 0 to 100
    message = Column(String(255), default="Task queued")
    error = Column(Text, nullable=True)
    result_metadata = Column(JSON, default=dict)  # stores collection_name, chunk_count, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)


# =============================================================================
# PHASE 2: UNIVERSITY EXAM PATTERN ANALYZER MODELS
# =============================================================================

class PreviousPaper(Base):
    __tablename__ = "previous_papers"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    subject = Column(String(255), nullable=False, index=True)
    university = Column(String(255), nullable=False, index=True)
    semester = Column(String(50), nullable=True)
    year = Column(Integer, nullable=True)
    exam_type = Column(String(100), default="Final")  # Midterm, Final, Supplementary, Unit Test
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    status = Column(String(50), default="UPLOADED", index=True)  # UPLOADED, ANALYZING, ANALYZED, FAILED
    created_at = Column(DateTime, default=datetime.utcnow)

    teacher = relationship("Teacher", back_populates="previous_papers")
    analysis = relationship("PaperAnalysis", back_populates="paper", uselist=False, cascade="all, delete-orphan")


class PaperAnalysis(Base):
    __tablename__ = "paper_analyses"

    id = Column(Integer, primary_key=True, index=True)
    paper_id = Column(Integer, ForeignKey("previous_papers.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    total_marks = Column(Float, default=0.0)
    duration_minutes = Column(Integer, default=180)
    section_structure = Column(JSON, default=list)  # list of section objects
    questions_data = Column(JSON, default=list)  # list of classified question dicts
    summary = Column(Text, default="")
    raw_extracted_text_preview = Column(Text, default="")
    analyzed_at = Column(DateTime, default=datetime.utcnow)

    paper = relationship("PreviousPaper", back_populates="analysis")


class UniversityPatternProfile(Base):
    __tablename__ = "university_pattern_profiles"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, ForeignKey("teachers.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(255), nullable=False, index=True)
    university = Column(String(255), nullable=False, index=True)
    paper_count = Column(Integer, default=0)
    paper_ids = Column(JSON, default=list)
    profile_data = Column(JSON, default=dict)  # structured distributions and patterns
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    teacher = relationship("Teacher", back_populates="pattern_profiles")
