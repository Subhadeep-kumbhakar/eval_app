"""Regression tests for the Q-1 .. Q-10 bug fixes."""
import uuid

import pytest
from types import SimpleNamespace
from unittest.mock import patch

from api.models import Exam, Question, Student, Submission, Teacher
from evaluation.fill_evaluator import evaluate_fill_blank
from evaluation.grading import grade_submission, normalize_question_type
from generation.gemini_generator import build_pattern_profile_instructions


# Q-5: archetype question types are graded, not scored 0
def test_archetype_types_route_to_subjective():
    for t in ["construction", "proof", "numerical", "short answer", "derivation", "conversion"]:
        assert normalize_question_type(t) == "subjective"
    assert normalize_question_type("MCQ") == "mcq"
    assert normalize_question_type("fill_blanks") == "fill"
    assert normalize_question_type("Fill in the blank") == "fill"


def test_archetype_question_gets_marks():
    q = SimpleNamespace(
        id=1, question_number=1, question_type="construction",
        question_text="Construct a DFA for strings ending in 01.",
        options=[], correct_answer="States q0,q1,q2 with transitions ...", marks=5.0,
    )
    exam = SimpleNamespace(evaluation_strictness="medium", collection_name="", questions=[q])
    fake = {"score": 4.0, "feedback": "Good", "evaluation_method": "ai_rubric"}
    with patch("evaluation.grading.evaluate_subjective", return_value=fake) as m:
        evals, total = grade_submission(exam, {"1": "q0 -> q1 -> q2 ..."})
    m.assert_called_once()
    assert total == 4.0
    assert evals["1"]["marks_awarded"] == 4.0


# Q-6: a substring fragment no longer earns full marks
def test_fill_blank_substring_not_full_marks():
    res = evaluate_fill_blank("state", "state transition mapping", 3.0, "medium")
    assert res["marks_awarded"] < 3.0


def test_fill_blank_exact_and_reordered():
    assert evaluate_fill_blank("State Transition  Mapping", "state transition mapping", 3.0)["marks_awarded"] == 3.0
    assert evaluate_fill_blank("mapping transition state", "state transition mapping", 3.0)["marks_awarded"] == 3.0


# Q-7: unknown strictness falls back to medium instead of crashing
def test_fill_blank_unknown_strictness():
    res = evaluate_fill_blank("photosynthesis", "photosynthesis.", 2.0, "ultra")
    assert res["marks_awarded"] > 0
    assert evaluate_fill_blank("x", "y", 2.0, None)["marks_awarded"] == 0.0
    assert evaluate_fill_blank("abc", "abc", 2.0, "HARD")["marks_awarded"] == 2.0


# Q-8: pattern profile produces prompt instructions
def test_pattern_profile_instructions():
    text = build_pattern_profile_instructions({
        "university": "Test Uni", "subject": "TOC",
        "profile_data": {
            "question_type_distribution": {"mcq": 30, "subjective": 70},
            "frequently_asked_topics": [{"topic": "DFA"}, {"topic": "Pumping Lemma"}],
            "theory_vs_problem_ratio": {"theory_percentage": 40, "problem_solving_percentage": 60},
        },
    })
    assert "Test Uni" in text and "DFA" in text and "subjective: 70%" in text
    assert build_pattern_profile_instructions(None) == ""


def test_pattern_profile_reaches_prompt(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    captured = {}

    class FakeModels:
        def generate_content(self, model, contents, config):
            captured["prompt"] = contents
            raise RuntimeError("stop")

    class FakeClient:
        def __init__(self, api_key):
            self.models = FakeModels()

    with patch("generation.gemini_generator.genai.Client", FakeClient):
        from generation.gemini_generator import generate_exam_from_text
        generate_exam_from_text(
            "Some course text", num_mcq=1, num_fill=0, num_sub=0,
            pattern_profile={"university": "Pattern Uni", "subject": "OS", "profile_data": {}},
        )
    assert "Pattern Uni" in captured["prompt"]


# Q-4 / Q-1: deleting an exam that has submissions succeeds
def test_delete_exam_with_submissions(client, db_session, teacher_auth_headers):
    teacher = db_session.query(Teacher).filter(Teacher.email == "test_teacher@test.com").first()
    tag = uuid.uuid4().hex[:8]
    student = Student(name="S", email=f"s_{tag}@t.com", roll_number=f"R{tag}", password_hash="x")
    exam = Exam(title="Del", teacher_id=teacher.id, collection_name="")
    db_session.add_all([student, exam])
    db_session.flush()
    db_session.add(Question(exam_id=exam.id, question_type="mcq", question_text="Q", correct_answer="A", marks=1))
    db_session.add(Submission(exam_id=exam.id, student_id=student.id, answers={}, evaluations={}))
    db_session.commit()
    exam_id = exam.id

    resp = client.delete(f"/exams/{exam_id}", headers=teacher_auth_headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["deleted_submissions"] == 1
    db_session.expire_all()
    assert db_session.query(Submission).filter(Submission.exam_id == exam_id).count() == 0


# Q-3: a retryable failure keeps the PDF for the retry
def test_retryable_error_keeps_pdf(tmp_path):
    from tasks.exam_tasks import generate_ai_exam_task

    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    with patch("tasks.exam_tasks.extract_multimodal_pdf", side_effect=ConnectionError("net")), \
         patch("tasks.exam_tasks.update_job_status"), \
         patch("tasks.exam_tasks.default_storage.delete_file") as mock_delete, \
         patch.object(generate_ai_exam_task, "retry", side_effect=ConnectionError("retry")):
        with pytest.raises(ConnectionError):
            generate_ai_exam_task.apply(kwargs=dict(
                task_job_id=0, teacher_id=1, title="t", total_marks=10, num_mcq=1,
                num_fill_blanks=0, num_subjective=0, strictness="medium",
                file_path=str(pdf), source_filename="doc.pdf",
            ))
    mock_delete.assert_not_called()


# ---------------------------------------------------------------------------
# Q-11 .. Q-26
# ---------------------------------------------------------------------------

# Q-24: MCQ grading compares the option, not just the first character
def test_mcq_not_first_character_only():
    from evaluation.mcq_evaluator import evaluate_mcq
    assert evaluate_mcq("Berlin", "B. Paris", 1)["marks_awarded"] == 0.0
    assert evaluate_mcq("B", "B. Paris", 1)["marks_awarded"] == 1
    assert evaluate_mcq("Paris", "B. Paris", 1)["marks_awarded"] == 1
    assert evaluate_mcq("A. Paris", "B. Paris", 1)["marks_awarded"] == 0.0


# Q-12: template fallback is flagged, not reported as plain success
def test_fallback_questions_are_flagged():
    from generation.gemini_generator import generate_deterministic_fallback_questions, is_fallback_question
    qs = generate_deterministic_fallback_questions("Some Text About Graphs", "T", 1, 1, 1)
    assert qs and all(is_fallback_question(q) for q in qs)


def test_exam_task_reports_fallback(db_session, tmp_path):
    from generation.gemini_generator import generate_deterministic_fallback_questions
    from tasks.exam_tasks import generate_ai_exam_task
    from api.models import TaskJob

    pdf = tmp_path / "doc.pdf"
    pdf.write_bytes(b"%PDF-1.4 fake")
    job = TaskJob(task_type="ai_exam_generation", status="QUEUED", progress=0)
    teacher = db_session.query(Teacher).first() or Teacher(name="T", email=f"t_{uuid.uuid4().hex[:6]}@t.com", password_hash="x")
    db_session.add_all([job, teacher])
    db_session.commit()

    fake_doc = SimpleNamespace(
        to_prompt_context=lambda **kw: "Graph Theory text", total_pages=1,
        summary={"total_tables": 0, "total_diagrams": 0, "total_equations": 0},
    )
    with patch("tasks.exam_tasks.extract_multimodal_pdf", return_value=fake_doc), \
         patch("tasks.exam_tasks.generate_exam_from_text",
               return_value=generate_deterministic_fallback_questions("Graph Theory", "T", 1, 0, 0)), \
         patch("tasks.exam_tasks.validate_and_refine_exam_questions", side_effect=lambda questions, **kw: questions), \
         patch("tasks.exam_tasks._index_exam_context", return_value=""):
        generate_ai_exam_task.apply(kwargs=dict(
            task_job_id=job.id, teacher_id=teacher.id, title="t", total_marks=10, num_mcq=1,
            num_fill_blanks=0, num_subjective=0, strictness="medium",
            file_path=str(pdf), source_filename="doc.pdf",
        )).get()
    db_session.refresh(job)
    assert job.status == "COMPLETED"
    assert job.result_metadata["used_fallback_templates"] is True
    assert "TEMPLATE" in job.message


# Q-21: pattern task does not retry on non-transient errors
def test_pattern_task_retries_only_transient():
    from tasks.pattern_tasks import analyze_papers_task
    assert set(analyze_papers_task.autoretry_for) == {ConnectionError, TimeoutError}


# Q-11: list endpoints accept skip/limit
def test_list_exams_pagination(client, db_session, teacher_auth_headers):
    teacher = db_session.query(Teacher).filter(Teacher.email == "test_teacher@test.com").first()
    for i in range(3):
        db_session.add(Exam(title=f"Pg{i}", teacher_id=teacher.id))
    db_session.commit()
    r = client.get("/exams/?limit=2", headers=teacher_auth_headers)
    assert r.status_code == 200 and len(r.json()) == 2
    assert client.get("/exams/?limit=0", headers=teacher_auth_headers).status_code == 422


# Q-17: every response carries a request ID
def test_request_id_header(client):
    r = client.get("/health", headers={"X-Request-ID": "abc123"})
    assert r.headers["X-Request-ID"] == "abc123"
    assert client.get("/health").headers.get("X-Request-ID")


# Q-13: column migrations add missing columns to an old schema
def test_column_migrations(tmp_path):
    from sqlalchemy import create_engine, inspect, text
    from api.migrations import apply_column_migrations
    eng = create_engine(f"sqlite:///{(tmp_path / 'old.db').as_posix()}")
    with eng.begin() as c:
        c.execute(text("CREATE TABLE exams (id INTEGER PRIMARY KEY, title VARCHAR(255))"))
    added = apply_column_migrations(eng)
    cols = {c["name"] for c in inspect(eng).get_columns("exams")}
    assert "exams.duration_minutes" in added and {"duration_minutes", "max_attempts", "blueprint"} <= cols
    assert apply_column_migrations(eng) == []


# Q-18: model candidates come from one place and honour GEMINI_MODEL
def test_candidate_models_env(monkeypatch):
    from generation.llm_client import candidate_models
    monkeypatch.setenv("GEMINI_MODEL", "my-model")
    assert candidate_models()[0] == "my-model"
