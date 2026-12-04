import pytest
from fastapi.testclient import TestClient
from api.models import Teacher, Student, PreviousPaper, PaperAnalysis, UniversityPatternProfile
from api.security import hash_password, create_access_token
from tasks.celery_app import celery_app


@pytest.fixture
def student_auth_headers(db_session):
    student = db_session.query(Student).filter(Student.email == "student_test_patterns@test.com").first()
    if not student:
        student = Student(
            name="Pattern Student",
            email="student_test_patterns@test.com",
            roll_number="STU-PATTERNS",
            password_hash=hash_password("StudentPass123!"),
        )
        db_session.add(student)
        db_session.commit()
        db_session.refresh(student)

    token = create_access_token({"sub": str(student.id), "role": "student", "email": student.email})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_teacher_b(db_session):
    t = db_session.query(Teacher).filter(Teacher.email == "teacher_b@example.com").first()
    if not t:
        t = Teacher(
            name="Teacher B",
            email="teacher_b@example.com",
            password_hash="fakehash",
            subject="Mathematics",
        )
        db_session.add(t)
        db_session.commit()
        db_session.refresh(t)
    return t


def test_upload_previous_paper_teacher(client: TestClient, teacher_auth_headers: dict):
    response = client.post(
        "/patterns/papers/upload",
        headers=teacher_auth_headers,
        data={
            "subject": "Theory of Computation",
            "university": "Anna University",
            "title": "TOC 2023 Paper",
            "semester": "5",
            "year": 2023,
            "exam_type": "Final",
        },
        files={"pdf_file": ("toc_2023.pdf", b"%PDF-1.4 Mock exam paper content", "application/pdf")},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["subject"] == "Theory of Computation"
    assert data["university"] == "Anna University"
    assert data["status"] == "UPLOADED"
    assert "id" in data


def test_upload_previous_paper_student_forbidden(client: TestClient, student_auth_headers: dict):
    response = client.post(
        "/patterns/papers/upload",
        headers=student_auth_headers,
        data={
            "subject": "Theory of Computation",
            "university": "Anna University",
        },
        files={"pdf_file": ("paper.pdf", b"%PDF-1.4 dummy", "application/pdf")},
    )
    assert response.status_code == 403


def test_list_previous_papers_teacher_data_isolation(
    client: TestClient,
    teacher_auth_headers: dict,
    test_teacher_b: Teacher,
    db_session,
):
    teacher_a = db_session.query(Teacher).filter(Teacher.email == "test_teacher@test.com").first()

    # Paper belonging to Teacher A
    paper_a = PreviousPaper(
        teacher_id=teacher_a.id,
        title="Teacher A Paper",
        subject="Theory of Computation",
        university="Anna University",
        filename="paper_a.pdf",
        file_path="/tmp/paper_a.pdf",
        status="UPLOADED",
    )
    # Paper belonging to Teacher B
    paper_b = PreviousPaper(
        teacher_id=test_teacher_b.id,
        title="Teacher B Paper",
        subject="Discrete Mathematics",
        university="VTU",
        filename="paper_b.pdf",
        file_path="/tmp/paper_b.pdf",
        status="UPLOADED",
    )
    db_session.add_all([paper_a, paper_b])
    db_session.commit()

    # Query with Teacher A token
    res_a = client.get("/patterns/papers", headers=teacher_auth_headers)
    assert res_a.status_code == 200
    papers_a = res_a.json()
    ids_a = [p["id"] for p in papers_a]
    assert paper_a.id in ids_a
    assert paper_b.id not in ids_a


def test_delete_paper_data_isolation(
    client: TestClient,
    teacher_auth_headers: dict,
    test_teacher_b: Teacher,
    db_session,
):
    # Create paper belonging to Teacher B
    paper_b = PreviousPaper(
        teacher_id=test_teacher_b.id,
        title="Teacher B Paper to delete",
        subject="Mathematics",
        university="VTU",
        filename="paper_b.pdf",
        file_path="/tmp/fake_paper_b.pdf",
        status="UPLOADED",
    )
    db_session.add(paper_b)
    db_session.commit()

    # Teacher A attempts to delete Teacher B's paper
    res = client.delete(
        f"/patterns/papers/{paper_b.id}",
        headers=teacher_auth_headers,
    )
    # Must be 404 to prevent unauthorized mutation
    assert res.status_code == 404

    # Ensure paper still exists in DB
    remaining = db_session.query(PreviousPaper).filter(PreviousPaper.id == paper_b.id).first()
    assert remaining is not None


def test_start_paper_analysis_endpoint(
    client: TestClient,
    teacher_auth_headers: dict,
    db_session,
):
    celery_app.conf.task_always_eager = True
    teacher_a = db_session.query(Teacher).filter(Teacher.email == "test_teacher@test.com").first()

    paper = PreviousPaper(
        teacher_id=teacher_a.id,
        title="TOC Paper",
        subject="Theory of Computation",
        university="Anna University",
        filename="paper.pdf",
        file_path="/tmp/non_existent.pdf",
        status="UPLOADED",
    )
    db_session.add(paper)
    db_session.commit()

    res = client.post(
        "/patterns/analyze",
        headers=teacher_auth_headers,
        json={
            "subject": "Theory of Computation",
            "university": "Anna University",
            "paper_ids": [paper.id],
        },
    )
    assert res.status_code == 202
    data = res.json()
    assert "task_id" in data
    assert data["status"] == "QUEUED"


def test_get_pattern_profile_data_isolation(
    client: TestClient,
    teacher_auth_headers: dict,
    test_teacher_b: Teacher,
    db_session,
):
    profile_b = UniversityPatternProfile(
        teacher_id=test_teacher_b.id,
        subject="Discrete Mathematics",
        university="VTU",
        paper_count=2,
        profile_data={"overall_style": "VTU Math Style"},
    )
    db_session.add(profile_b)
    db_session.commit()

    # Teacher A attempts to fetch Teacher B's profile
    res = client.get(
        f"/patterns/profiles/{profile_b.id}",
        headers=teacher_auth_headers,
    )
    assert res.status_code == 404

