import pytest
from unittest.mock import patch
from generation.question_validator import (
    tokenize_question_signature,
    compute_question_similarity,
    detect_semantic_duplicates,
    rule_based_validate_question,
    validate_and_refine_exam_questions,
)


def test_tokenize_and_similarity():
    q1 = "Construct a DFA that accepts all binary strings ending with 01."
    q2 = "Design a Deterministic Finite Automaton (DFA) which accepts binary strings ending in 01."
    q3 = "Explain the difference between Prim's and Kruskal's minimum spanning tree algorithms."

    sim_1_2 = compute_question_similarity(q1, q2)
    sim_1_3 = compute_question_similarity(q1, q3)

    assert sim_1_2 >= 0.50
    assert sim_1_3 < 0.20


def test_detect_semantic_duplicates():
    questions = [
        {
            "id": 1,
            "question_text": "Design a DFA that accepts all strings ending with substring 01 over alphabet {0, 1}.",
            "marks": 5,
        },
        {
            "id": 2,
            "question_text": "What is the time complexity of QuickSort in the worst case?",
            "marks": 2,
        },
        {
            "id": 3,
            "question_text": "Construct a DFA accepting binary strings whose suffix is 01 over alphabet {0, 1}.",
            "marks": 5,
        },
    ]

    duplicates = detect_semantic_duplicates(questions, threshold=0.40)
    assert len(duplicates) >= 1
    assert 2 in duplicates
    assert 0 in duplicates[2]


def test_rule_based_validate_question_pass():
    q = {
        "question_text": "Calculate the determinant of matrix $A = \\begin{pmatrix} 1 & 2 \\\\ 3 & 4 \\end{pmatrix}$.",
        "question_type": "subjective",
        "correct_answer": "Model answer: The determinant is calculated as 1*4 - 2*3 = 4 - 6 = -2.",
        "marks": 4,
        "difficulty": "medium",
    }
    result = rule_based_validate_question(q)
    assert result["valid"] is True
    assert result["score"] >= 0.70
    assert len(result["issues"]) == 0


def test_rule_based_validate_question_mcq_invalid():
    q = {
        "question_text": "Which of the following is an NP-complete problem?",
        "question_type": "mcq",
        "options": ["A. Only one option"],
        "correct_answer": "A. Only one option",
        "marks": 1,
    }
    result = rule_based_validate_question(q)
    assert result["valid"] is False
    assert any("options" in iss.lower() for iss in result["issues"])


def test_validate_and_refine_exam_questions_flow():
    questions = [
        {
            "question_text": "Explain the architecture of a Turing machine with a tape and transition function.",
            "question_type": "subjective",
            "correct_answer": "Model answer: A Turing machine consists of an infinite tape divided into cells and a read/write head.",
            "marks": 5,
            "difficulty": "medium",
            "topic": "Turing Machines",
        },
        {
            "question_text": "Explain the architecture of a Turing machine with a tape and transition function.",  # Exact duplicate
            "question_type": "subjective",
            "correct_answer": "Model answer: A Turing machine consists of an infinite tape divided into cells and a read/write head.",
            "marks": 5,
            "difficulty": "medium",
            "topic": "Turing Machines",
        },
        {
            "question_text": "Prove that the language $L = \\{0^n 1^n \\mid n \\ge 0\\}$ is not regular using the Pumping Lemma.",
            "question_type": "subjective",
            "correct_answer": "Model answer: Assume L is regular, apply pumping lemma with string s = 0^p 1^p.",
            "marks": 7,
            "difficulty": "hard",
            "topic": "Pumping Lemma",
        }
    ]

    def mock_regenerate(bad_question, issues, source_context="", blueprint=None, strictness="medium"):
        new_q = dict(bad_question)
        new_q["question_text"] = "Describe the difference between deterministic and nondeterministic automata."
        new_q["correct_answer"] = "Model answer: Deterministic automata have exactly one transition per symbol."
        return new_q

    with patch("generation.question_validator.validate_question_with_gemini", side_effect=rule_based_validate_question), \
         patch("generation.question_validator.regenerate_single_question", side_effect=mock_regenerate):
        refined_questions = validate_and_refine_exam_questions(
            questions=questions,
            max_retries=2,
        )

    assert len(refined_questions) == 3
    for q in refined_questions:
        assert "validation_status" in q
        assert "validation_score" in q
        assert "validation_details" in q
        assert q["validation_score"] >= 0.0
