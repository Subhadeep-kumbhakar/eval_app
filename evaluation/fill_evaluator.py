from rapidfuzz import fuzz
from config.settings import STRICTNESS_THRESHOLDS


def evaluate_fill_blank(student_answer: str, correct_answer: str,
                        max_marks: float, strictness: str = "medium") -> dict:
    """Evaluate a fill-in-the-blank answer using fuzzy string matching.

    Args:
        student_answer: The student's answer.
        correct_answer: The correct answer.
        max_marks: Maximum marks for this question.
        strictness: Evaluation strictness level.

    Returns:
        Dict with marks_awarded, feedback, confidence.
    """
    student_clean = " ".join((student_answer or "").strip().lower().split())
    correct_clean = " ".join((correct_answer or "").strip().lower().split())

    if not student_clean:
        return {
            "marks_awarded": 0.0,
            "feedback": f"No answer provided. The correct answer is: {correct_answer}",
            "confidence": 1.0,
        }

    # Exact match
    if student_clean == correct_clean:
        return {
            "marks_awarded": max_marks,
            "feedback": "Correct!",
            "confidence": 1.0,
        }

    # Fuzzy matching. partial_ratio is deliberately not used: it scores 100 whenever
    # one string is a substring of the other, so a fragment such as "state" would
    # earn full marks against "state transition mapping".
    ratio = fuzz.ratio(student_clean, correct_clean)
    token_sort = fuzz.token_sort_ratio(student_clean, correct_clean)

    best_score = round(max(ratio, token_sort), 1)
    level = (strictness or "medium").strip().lower()
    thresholds = STRICTNESS_THRESHOLDS.get(level, STRICTNESS_THRESHOLDS["medium"])
    threshold = thresholds["fill_blank_threshold"]

    if best_score >= threshold:
        # Scale marks based on how close the match is
        marks = max_marks * (best_score / 100.0)
        marks = round(marks * 2) / 2  # Round to nearest 0.5
        return {
            "marks_awarded": min(marks, max_marks),
            "feedback": f"Close match (score: {best_score}%). Expected: {correct_answer}",
            "confidence": best_score / 100.0,
        }
    else:
        return {
            "marks_awarded": 0.0,
            "feedback": f"Incorrect. Your answer: '{student_answer}'. Expected: '{correct_answer}' (match: {best_score}%).",
            "confidence": 1.0 - (best_score / 100.0),
        }
