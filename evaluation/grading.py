"""Shared submission grading used by the submissions router and the Celery evaluation task.

Keeping one implementation avoids the two copies drifting apart.
"""
from typing import Any, Dict, Iterable, Optional, Tuple

from evaluation.mcq_evaluator import evaluate_mcq
from evaluation.fill_evaluator import evaluate_fill_blank
from evaluation.subjective_evaluator import evaluate_subjective

MCQ_TYPES = {"mcq", "multiple_choice", "multiple-choice", "multiplechoice", "objective"}
FILL_TYPES = {"fill_blank", "fill_blanks", "fill", "fill_in_the_blank", "fill_in_the_blanks", "fib", "blank"}


def normalize_question_type(raw_type: Optional[str], options: Any = None) -> str:
    """Map any stored question type onto one of the three graders: 'mcq', 'fill' or 'subjective'.

    AI generation can emit archetypes such as 'construction', 'proof', 'numerical' or
    'short answer'. Those are open-ended answers and are graded as subjective.
    """
    t = (raw_type or "").strip().lower().replace(" ", "_")
    if t in MCQ_TYPES or t.startswith("mcq"):
        return "mcq"
    if t in FILL_TYPES or "blank" in t:
        return "fill"
    if not t and options:
        return "mcq"
    return "subjective"


def _lookup_answer(answers: Dict[Any, Any], question) -> str:
    ans = answers.get(str(question.id))
    if ans is None:
        ans = answers.get(question.id)
    if ans is None:
        ans = answers.get(str(question.question_number))
    if ans is None:
        ans = ""
    return str(ans).strip()


def _pct(marks: float, max_marks: float) -> float:
    return round((marks / max_marks) * 100, 1) if max_marks > 0 else 0.0


def grade_question(question, student_ans: str, strictness: str, collection_name: Optional[str]) -> Dict[str, Any]:
    """Grade a single question and return its evaluation record."""
    q_type = normalize_question_type(question.question_type, question.options)
    max_marks = float(question.marks or 1.0)
    correct_ans = question.correct_answer or ""

    if not student_ans:
        marks_awarded = 0.0
        feedback = f"No answer provided. Expected: {correct_ans}" if correct_ans else "No answer provided."
        res_detail = {
            "score": 0.0,
            "max_score": max_marks,
            "percentage": 0.0,
            "confidence": 1.0,
            "overall_assessment": "No answer provided",
            "criteria": [{
                "criterion": "Response submission",
                "status": "missing",
                "score": 0.0,
                "max_score": max_marks,
                "feedback": "No answer was provided by the student.",
            }],
            "strengths": [],
            "missing_points": ["Complete answer was not submitted."],
            "improvement_suggestion": "Please provide an answer explaining the required concepts.",
            "evaluation_method": "empty_guard",
        }
    elif q_type == "mcq":
        res = evaluate_mcq(student_ans, correct_ans, max_marks)
        marks_awarded = float(res.get("marks_awarded", 0.0))
        feedback = res.get("feedback", "")
        is_full = marks_awarded >= max_marks
        res_detail = {
            "score": marks_awarded,
            "max_score": max_marks,
            "percentage": _pct(marks_awarded, max_marks),
            "confidence": 1.0,
            "overall_assessment": "Correct option selected" if is_full else "Incorrect option selected",
            "criteria": [{
                "criterion": "Correct option selection",
                "status": "satisfied" if is_full else "incorrect",
                "score": marks_awarded,
                "max_score": max_marks,
                "feedback": feedback,
            }],
            "strengths": ["Selected the correct answer choice."] if is_full else [],
            "missing_points": [f"Correct option: {correct_ans}"] if not is_full else [],
            "improvement_suggestion": "Review the relevant topic material." if not is_full else "",
            "evaluation_method": "rule_based",
        }
    elif q_type == "fill":
        res = evaluate_fill_blank(student_ans, correct_ans, max_marks, strictness)
        marks_awarded = float(res.get("marks_awarded", 0.0))
        feedback = res.get("feedback", "")
        is_full = marks_awarded >= max_marks
        res_detail = {
            "score": marks_awarded,
            "max_score": max_marks,
            "percentage": _pct(marks_awarded, max_marks),
            "confidence": float(res.get("confidence", 0.9)),
            "overall_assessment": "Exact or fuzzy match" if is_full else ("Partially correct" if marks_awarded > 0 else "Incorrect term"),
            "criteria": [{
                "criterion": "Accurate term or concept match",
                "status": "satisfied" if is_full else ("partially_satisfied" if marks_awarded > 0 else "incorrect"),
                "score": marks_awarded,
                "max_score": max_marks,
                "feedback": feedback,
            }],
            "strengths": ["Correct term provided."] if is_full else [],
            "missing_points": [f"Expected term: {correct_ans}"] if not is_full else [],
            "improvement_suggestion": "Review terminology in the textbook." if not is_full else "",
            "evaluation_method": "fuzzy_matching",
        }
    else:
        res = evaluate_subjective(
            question_text=question.question_text,
            student_answer=student_ans,
            correct_answer=correct_ans,
            max_marks=max_marks,
            strictness=strictness,
            collection_name=collection_name or None,
        )
        marks_awarded = float(res.get("score", res.get("marks_awarded", 0.0)))
        feedback = res.get("feedback", "")
        res_detail = res

    return {
        "question_id": question.id,
        "question_number": question.question_number,
        "question_text": question.question_text,
        "question_type": question.question_type,
        "student_answer": student_ans,
        "correct_answer": correct_ans,
        "marks_awarded": marks_awarded,
        "max_marks": max_marks,
        "feedback": feedback,
        "score": res_detail.get("score", marks_awarded),
        "percentage": res_detail.get("percentage", _pct(marks_awarded, max_marks)),
        "confidence": res_detail.get("confidence", 0.9),
        "overall_assessment": res_detail.get("overall_assessment", "Evaluated"),
        "criteria": res_detail.get("criteria", []),
        "strengths": res_detail.get("strengths", []),
        "missing_points": res_detail.get("missing_points", []),
        "improvement_suggestion": res_detail.get("improvement_suggestion", ""),
        "evaluation_method": res_detail.get("evaluation_method", "ai_rubric"),
        "semantic_similarity": res_detail.get("semantic_similarity", None),
    }


def grade_submission(
    exam,
    answers: Dict[Any, Any],
    questions: Optional[Iterable] = None,
    on_progress=None,
) -> Tuple[Dict[str, Dict[str, Any]], float]:
    """Grade every question of an exam. Returns (evaluations keyed by question id, total score).

    on_progress, if given, is called as on_progress(done, total) after each question.
    """
    questions = list(questions if questions is not None else exam.questions)
    answers = answers or {}
    strictness = exam.evaluation_strictness or "medium"
    evaluations: Dict[str, Dict[str, Any]] = {}
    total_score = 0.0

    for i, q in enumerate(questions):
        record = grade_question(q, _lookup_answer(answers, q), strictness, exam.collection_name)
        evaluations[str(q.id)] = record
        total_score += record["marks_awarded"]
        if on_progress:
            on_progress(i + 1, len(questions))

    return evaluations, round(total_score, 1)
