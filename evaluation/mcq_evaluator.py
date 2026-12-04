import re

_LETTER_RE = re.compile(r"^\s*\(?([A-Za-z])\s*[\).:\-]?(?:\s|$)")


def _normalize_text(value: str) -> str:
    return " ".join(re.sub(r"[^\w\s]", " ", (value or "").lower()).split())


def _split_option(value: str):
    """Return (letter or None, option text without its label)."""
    value = (value or "").strip()
    m = _LETTER_RE.match(value)
    if m:
        return m.group(1).upper(), value[m.end():].strip()
    return None, value


def evaluate_mcq(student_answer: str, correct_answer: str, max_marks: float) -> dict:
    """Evaluate an MCQ answer.

    Accepts a bare letter ("B"), a labelled option ("B. Paris", "(b) Paris") or the
    option text alone ("Paris"). A single-letter answer compares letters; otherwise
    the option texts must match. Comparing only the first character would mark
    "Berlin" correct when the key is "B".
    """
    s_letter, s_text = _split_option(student_answer)
    c_letter, c_text = _split_option(correct_answer)

    student_is_letter_only = s_letter is not None and not s_text
    if student_is_letter_only and c_letter is not None:
        is_correct = s_letter == c_letter
    elif s_letter is not None and c_letter is not None and s_letter != c_letter:
        is_correct = False
    else:
        s_norm = _normalize_text(s_text)
        c_norm = _normalize_text(c_text)
        is_correct = bool(s_norm) and s_norm == c_norm
        if not is_correct and s_letter is not None and c_letter is not None and not c_text:
            is_correct = s_letter == c_letter

    correct_label = c_letter or correct_answer.strip()
    shown = s_letter or (student_answer or "").strip()
    if is_correct:
        return {
            "marks_awarded": max_marks,
            "feedback": f"Correct! The answer is {correct_label}.",
            "confidence": 1.0,
        }
    return {
        "marks_awarded": 0.0,
        "feedback": f"Incorrect. You answered {shown}, the correct answer is {correct_label}.",
        "confidence": 1.0,
    }
