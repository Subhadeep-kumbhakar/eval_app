import pytest
from unittest.mock import patch, MagicMock
from api.models import Teacher, Exam, Question, UniversityPatternProfile, TaskJob
from tasks.exam_tasks import generate_ai_exam_task
from pdf_processing.multimodal_extractor import MultimodalDocument


def test_generate_ai_exam_task_phase3(db_session, tmp_path):
    # Setup teacher
    teacher = Teacher(
        name="Phase 3 Teacher",
        email="p3teacher@example.com",
        password_hash="fakehash"
    )
    db_session.add(teacher)
    db_session.commit()
    db_session.refresh(teacher)

    # Setup Pattern Profile
    profile = UniversityPatternProfile(
        teacher_id=teacher.id,
        university="VTU",
        subject="Automata Theory",
        paper_count=1,
        paper_ids=[1],
        profile_data={
            "exam_duration": "3 Hours",
            "total_marks": 100,
            "section_structure": [{"name": "Part A", "questions_to_answer": 5, "total_questions": 5, "marks_per_question": 20}],
        }
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    # Create dummy PDF
    dummy_pdf = tmp_path / "automata_notes.pdf"
    dummy_pdf.write_text("%PDF-1.4 dummy content with formula $\\delta(q_0, 0) = q_1$ and DFA table")

    # Create TaskJob
    job = TaskJob(task_type="ai_exam_generation", status="QUEUED", progress=0)
    db_session.add(job)
    db_session.commit()
    db_session.refresh(job)

    # Mock multimodal doc
    mock_doc = MultimodalDocument(filename="automata_notes.pdf", total_pages=3)
    mock_doc.add_page({
        "page_number": 1,
        "text": "Automata theory introduction with state transitions",
        "tables": [{"table_index": 1, "markdown": "| q0 | q1 |"}],
        "images": [],
        "diagrams": [{"diagram_type": "State Machine", "description": "DFA transition diagram"}],
        "equations": ["\\delta(q_0, 0) = q_1"],
        "code_snippets": [],
    })

    mock_raw_questions = [
        {
            "question_text": "Explain DFA with a neat transition table and state diagram.",
            "question_type": "subjective",
            "marks": 10,
            "difficulty": "medium",
            "correct_answer": "Model answer: DFA has 5 tuples Q, Sigma, delta, q0, F.",
            "topic": "Finite Automata",
            "options": [],
        },
        {
            "question_text": "State and prove the Pumping Lemma for Regular Languages.",
            "question_type": "subjective",
            "marks": 10,
            "difficulty": "hard",
            "correct_answer": "Model answer: Let L be a regular language with pumping length p.",
            "topic": "Regular Languages",
            "options": [],
        }
    ]

    with patch("tasks.exam_tasks.extract_multimodal_pdf") as mock_extract, \
         patch("tasks.exam_tasks.generate_exam_from_text") as mock_generate, \
         patch("generation.question_validator.validate_question_with_gemini") as mock_val:

        mock_extract.return_value = mock_doc
        mock_generate.return_value = mock_raw_questions
        mock_val.return_value = {"valid": True, "score": 0.95, "issues": [], "suggestions": []}

        # Celery task arguments:
        # (task_job_id, teacher_id, title, total_marks, num_mcq, num_fill_blanks, num_subjective,
        #  strictness, file_path, source_filename, blueprint, pattern_profile_id)
        async_res = generate_ai_exam_task.apply(args=[
            job.id,
            teacher.id,
            "Automata Midterm Exam",
            20.0,
            0,
            0,
            2,
            "medium",
            str(dummy_pdf),
            "automata_notes.pdf",
            None,
            profile.id,
        ])

        result = async_res.get()
        assert result["exam_id"] is not None
        assert result["question_count"] == 2

        db_session.refresh(job)
        assert job.status == "COMPLETED"

        exam_id = result["exam_id"]
        exam = db_session.query(Exam).filter(Exam.id == exam_id).first()
        assert exam is not None
        assert exam.pattern_profile_id == profile.id
        assert exam.multimodal_metadata is not None
        assert exam.multimodal_metadata["total_tables"] == 1
        assert exam.multimodal_metadata["total_diagrams"] == 1

        questions = db_session.query(Question).filter(Question.exam_id == exam_id).all()
        assert len(questions) == 2
        for q in questions:
            assert q.validation_status in ["VALID", "REGENERATED", "FLAGGED"]
            assert q.validation_score is not None
            assert q.validation_score >= 0.0
            assert q.validation_details is not None


def test_api_generate_ai_exam_accepts_pattern_profile(client, teacher_auth_headers, db_session, tmp_path):
    pdf_file = tmp_path / "test.pdf"
    pdf_file.write_text("%PDF-1.4 test")

    teacher = db_session.query(Teacher).filter(Teacher.email == "test_teacher@test.com").first()
    profile = UniversityPatternProfile(
        teacher_id=teacher.id,
        university="Anna University",
        subject="Operating Systems",
        paper_count=1,
        paper_ids=[1],
        profile_data={"total_marks": 100}
    )
    db_session.add(profile)
    db_session.commit()
    db_session.refresh(profile)

    with patch("tasks.exam_tasks.generate_ai_exam_task.delay") as mock_delay:
        mock_task = MagicMock()
        mock_task.id = "mock-task-id-123"
        mock_delay.return_value = mock_task

        with open(pdf_file, "rb") as f:
            response = client.post(
                "/exams/generate-ai",
                headers=teacher_auth_headers,
                data={
                    "title": "OS Final Exam",
                    "total_marks": 50,
                    "pattern_profile_id": str(profile.id),
                    "natural_requirements": "Focus on deadlock and CPU scheduling",
                },
                files={"pdf_file": ("test.pdf", f, "application/pdf")},
            )

        assert response.status_code == 202
        data = response.json()
        assert "task_id" in data
        assert data["status"] == "QUEUED"
        mock_delay.assert_called_once()
