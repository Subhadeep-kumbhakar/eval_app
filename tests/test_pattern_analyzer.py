import pytest
from generation.pattern_analyzer import rule_based_paper_parser, aggregate_pattern_profile, analyze_single_paper
from tasks.celery_app import celery_app
from tasks.pattern_tasks import analyze_papers_task
from api.models import Teacher, PreviousPaper, PaperAnalysis, UniversityPatternProfile, TaskJob

SAMPLE_EXAM_TEXT = """
ANNA UNIVERSITY CHENNAI
B.E. DEGREE EXAMINATIONS - NOVEMBER / DECEMBER 2023
FIFTH SEMESTER
CS8501 - THEORY OF COMPUTATION
Time: 3 Hours                                                    Maximum Marks: 100

PART A - (10 x 2 = 20 Marks)
Answer ALL Questions
1. Define a Deterministic Finite Automaton (DFA) with its formal 5-tuple notation. [2]
2. What is the difference between NFA and DFA? [2]
3. State the pumping lemma for regular languages. [2]
4. Construct a DFA accepting all strings over {0, 1} ending with 01. [2]
5. Define Context-Free Grammar (CFG). [2]
6. What is an ambiguous grammar? Give an example. [2]
7. Differentiate between DPDA and NPDA. [2]
8. Define Chomsky Normal Form (CNF). [2]
9. What is a Turing Machine? [2]
10. State Rice's Theorem on undecidability. [2]

PART B - (5 x 16 = 80 Marks)
Answer ALL Questions (Either / Or pattern)
11. (a) Construct a minimum state DFA for the following regular expression: (a|b)*abb. [16]
    OR
    (b) Convert the given NFA with epsilon transitions into an equivalent DFA. [16]

12. (a) Show that the grammar S -> aSb | SS | epsilon is ambiguous. Find an unambiguous grammar. [16]
    OR
    (b) Convert the following CFG to Chomsky Normal Form (CNF). [16]

13. (a) Design a Pushdown Automaton (PDA) for accepting the language L = {w c w^R | w in {a,b}*}. [16]
    OR
    (b) State and prove the equivalence of PDA acceptance by final state and empty stack. [16]

14. (a) Design a Turing Machine to compute the 2's complement of a binary number. [16]
    OR
    (b) Explain the Post Correspondence Problem (PCP) and prove its undecidability. [16]

15. (a) Discuss in detail the Chomsky hierarchy of formal languages and automata. [16]
    OR
    (b) Write short notes on: (i) Halting Problem (ii) Recursively Enumerable Languages. [16]
"""


def test_rule_based_paper_parser():
    analysis = rule_based_paper_parser(
        extracted_text=SAMPLE_EXAM_TEXT,
        subject="Theory of Computation",
        university="Anna University",
    )

    assert analysis is not None
    assert analysis["total_marks"] == 100.0
    assert analysis["duration_minutes"] == 180
    assert len(analysis["questions"]) >= 10

    # Verify classification fields are present
    q1 = analysis["questions"][0]
    assert "topic" in q1
    assert "marks" in q1
    assert "question_type" in q1
    assert "difficulty" in q1
    assert "bloom_level" in q1
    assert "theory_vs_problem" in q1


def test_aggregate_pattern_profile_calculation():
    analysis1 = rule_based_paper_parser(SAMPLE_EXAM_TEXT, "Theory of Computation", "Anna University")
    
    # Create second synthetic analysis with more problem solving
    analysis2 = {
        "total_marks": 100.0,
        "duration_minutes": 180,
        "section_structure": analysis1["section_structure"],
        "questions": [
            {
                "question_number": 1,
                "section": "Section A",
                "topic": "DFA",
                "unit": "Unit 1",
                "marks": 2.0,
                "question_type": "mcq",
                "difficulty": "easy",
                "bloom_level": "Remember",
                "archetype": "definition",
                "theory_vs_problem": "theory",
                "internal_choice": False,
            },
            {
                "question_number": 2,
                "section": "Section B",
                "topic": "CFG",
                "unit": "Unit 2",
                "marks": 16.0,
                "question_type": "construction",
                "difficulty": "hard",
                "bloom_level": "Apply",
                "archetype": "construction",
                "theory_vs_problem": "problem_solving",
                "internal_choice": True,
            },
        ],
        "summary": "Sample paper 2",
    }

    profile = aggregate_pattern_profile(
        analyses=[analysis1, analysis2],
        subject="Theory of Computation",
        university="Anna University",
    )

    assert profile["paper_count"] == 2
    assert profile["total_marks_typical"] == 100
    assert profile["duration_minutes_typical"] == 180
    assert len(profile["frequently_asked_topics"]) > 0
    assert "theory_percentage" in profile["theory_vs_problem_ratio"]
    assert "problem_solving_percentage" in profile["theory_vs_problem_ratio"]
    assert profile["theory_vs_problem_ratio"]["theory_percentage"] + profile["theory_vs_problem_ratio"]["problem_solving_percentage"] == 100.0
    assert len(profile["recurring_conceptual_patterns"]) > 0
    assert "Anna University" in profile["overall_university_style"]


def test_aggregate_empty_analyses():
    profile = aggregate_pattern_profile([], "Compiler Design", "VTU")
    assert profile["paper_count"] == 0
    assert profile["subject"] == "Compiler Design"
    assert profile["university"] == "VTU"
    assert "theory_percentage" in profile["theory_vs_problem_ratio"]


def test_analyze_papers_celery_task_eager(db_session):
    celery_app.conf.task_always_eager = True
    celery_app.conf.task_eager_propagates = True

    teacher = db_session.query(Teacher).filter(Teacher.email == "teacher_pattern_test@test.com").first()
    if not teacher:
        teacher = Teacher(
            name="Pattern Teacher",
            email="teacher_pattern_test@test.com",
            password_hash="fakehash",
            subject="Theory of Computation",
        )
        db_session.add(teacher)
        db_session.commit()
        db_session.refresh(teacher)

    # 1. Create a dummy previous paper file
    from pathlib import Path
    import tempfile
    uploads_dir = Path(__file__).resolve().parent.parent / "uploads"
    with tempfile.NamedTemporaryFile(suffix=".txt", dir=str(uploads_dir), delete=False) as f:
        f.write(SAMPLE_EXAM_TEXT.encode("utf-8"))
        dummy_path = f.name

    paper = PreviousPaper(
        teacher_id=teacher.id,
        title="TOC Nov 2023",
        subject="Theory of Computation",
        university="Anna University",
        semester="5",
        year=2023,
        exam_type="Final",
        filename="toc_2023.pdf",
        file_path=dummy_path,
        status="UPLOADED",
    )
    db_session.add(paper)

    job = TaskJob(
        task_type="paper_pattern_analysis",
        status="QUEUED",
        progress=0,
    )
    db_session.add(job)
    db_session.commit()

    # Run celery task
    result = analyze_papers_task(
        task_job_id=job.id,
        paper_ids=[paper.id],
        teacher_id=teacher.id,
        subject="Theory of Computation",
        university="Anna University",
    )

    assert result["status"] == "COMPLETED"

    # Verify PaperAnalysis created
    analysis = db_session.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper.id).first()
    assert analysis is not None
    assert analysis.total_marks > 0
    assert len(analysis.questions_data) > 0

    # Verify UniversityPatternProfile created
    pattern = db_session.query(UniversityPatternProfile).filter(
        UniversityPatternProfile.teacher_id == teacher.id,
        UniversityPatternProfile.subject == "Theory of Computation",
    ).first()
    assert pattern is not None
    assert pattern.paper_count == 1
    assert "theory_vs_problem_ratio" in pattern.profile_data

    # Verify task job completed
    db_session.refresh(job)
    assert job.status == "COMPLETED"
    assert job.progress == 100
