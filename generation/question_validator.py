import os
import re
import json
import logging
from generation.llm_client import candidate_models
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types

logger = logging.getLogger("eval_app.generation.validator")



def _stem_word(w: str) -> str:
    for suffix in ("ing", "tion", "tions", "ies", "es", "ed", "s"):
        if w.endswith(suffix) and len(w) > len(suffix) + 2:
            return w[: -len(suffix)]
    return w


def tokenize_question_signature(text: str) -> set:
    """Normalizes and extracts core semantic tokens from question text,
    stripping punctuation, stop words, and common instructional stems.
    """
    cleaned = text.lower()
    # Remove instructional stems e.g. "explain in detail", "write a note on", "what is", "construct a"
    stems = [
        "explain in detail", "explain", "describe", "discuss", "what is", "what are",
        "define", "state and prove", "construct a", "design a", "write a program",
        "calculate the", "find the", "determine the", "with neat diagrams", "illustrate"
    ]
    for st in stems:
        cleaned = cleaned.replace(st, " ")

    # Tokenize words of length >= 2 (captures formulas, alphabets like 01, q0, nfa, dfa)
    raw_tokens = set(re.findall(r"\b[a-z0-9_]{2,}\b", cleaned))
    stop_words = {
        "the", "and", "for", "with", "that", "this", "from", "which", "are",
        "were", "have", "has", "can", "will", "would", "following", "given",
        "over"
    }
    filtered = raw_tokens - stop_words
    return {_stem_word(t) for t in filtered}


def compute_question_similarity(q1_text: str, q2_text: str) -> float:
    """Computes semantic overlap score (0.0 to 1.0) between two questions."""
    tokens1 = tokenize_question_signature(q1_text)
    tokens2 = tokenize_question_signature(q2_text)

    if not tokens1 or not tokens2:
        return 0.0

    intersection = tokens1.intersection(tokens2)
    union = tokens1.union(tokens2)

    jaccard = len(intersection) / float(len(union)) if union else 0.0

    # Check for specific phrase or structural signature overlap
    q1_clean = re.sub(r"[^a-zA-Z0-9\s]", " ", q1_text.lower())
    q2_clean = re.sub(r"[^a-zA-Z0-9\s]", " ", q2_text.lower())

    words1 = q1_clean.split()
    words2 = q2_clean.split()
    bigrams1 = set(zip(words1, words1[1:]))
    bigrams2 = set(zip(words2, words2[1:]))

    bigram_jaccard = (
        len(bigrams1.intersection(bigrams2)) / float(len(bigrams1.union(bigrams2)))
        if (bigrams1 and bigrams2)
        else 0.0
    )

    combined_score = max(jaccard, (0.7 * jaccard) + (0.3 * bigram_jaccard))
    return round(combined_score, 3)


def detect_semantic_duplicates(questions: List[Dict[str, Any]], threshold: float = 0.40) -> Dict[int, List[int]]:
    """Identifies pairwise duplicates among generated questions.
    Returns a dict mapping duplicate_question_index -> list of original_question_indices.
    """
    duplicates_map = {}

    for i in range(len(questions)):
        q_i_text = questions[i].get("question_text") or questions[i].get("text") or ""
        for j in range(i + 1, len(questions)):
            q_j_text = questions[j].get("question_text") or questions[j].get("text") or ""
            score = compute_question_similarity(q_i_text, q_j_text)

            if score >= threshold:
                logger.warning(
                    "Semantic duplicate detected | Q%s and Q%s (Similarity: %s)",
                    i + 1,
                    j + 1,
                    score,
                )
                if j not in duplicates_map:
                    duplicates_map[j] = []
                duplicates_map[j].append(i)

    return duplicates_map


def rule_based_validate_question(
    q: Dict[str, Any],
    source_context: str = "",
    blueprint: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Deterministic validation fallback when Gemini API is unavailable."""
    issues = []
    suggestions = []
    score = 1.0

    q_text = (q.get("question_text") or q.get("text") or "").strip()
    q_type = q.get("question_type", "subjective").lower()
    correct_ans = str(q.get("correct_answer", "")).strip()
    options = q.get("options", [])
    marks = float(q.get("marks", 0.0) or 0.0)

    # 1. Question text checks
    if len(q_text) < 15:
        issues.append("Question text is too brief or ambiguous.")
        suggestions.append("Expand question text with detailed problem context.")
        score -= 0.35

    if "?" not in q_text and "." not in q_text and "_" not in q_text:
        issues.append("Question does not terminate with proper punctuation or prompt structure.")
        score -= 0.1

    # 2. Type specific checks
    if "mcq" in q_type:
        if len(options) < 4:
            issues.append(f"MCQ has only {len(options)} options; exactly 4 required.")
            suggestions.append("Add 4 distinct options prefixed with A, B, C, D.")
            score -= 0.4
        if not correct_ans:
            issues.append("MCQ missing correct answer key.")
            score -= 0.3
    elif "fill" in q_type or "blank" in q_type:
        if "______" not in q_text and "____" not in q_text:
            issues.append("Fill in the blanks question text is missing blank placeholder '______'.")
            suggestions.append("Insert '______' where the missing term belongs.")
            score -= 0.25
        if not correct_ans:
            issues.append("Missing expected fill-in-the-blank keyword.")
            score -= 0.3
    else:
        # Subjective
        if len(correct_ans) < 20:
            issues.append("Model answer is too short for a subjective evaluation standard.")
            suggestions.append("Provide a comprehensive step-by-step model answer key.")
            score -= 0.2

    # 3. Marks check
    if marks <= 0.0:
        issues.append("Marks assigned is 0 or negative.")
        suggestions.append("Assign appropriate marks matching question weightage.")
        score -= 0.2

    # 4. Source context relevance check
    if source_context:
        tokens = tokenize_question_signature(q_text)
        context_lower = source_context.lower()
        matched = [t for t in tokens if t in context_lower]
        if tokens and len(matched) == 0:
            issues.append("Question concepts do not appear in the uploaded source study material.")
            suggestions.append("Anchor question around key topics from the source document.")
            score -= 0.3

    score = max(0.1, min(1.0, round(score, 2)))
    is_valid = len(issues) == 0 and score >= 0.70

    return {
        "valid": is_valid,
        "score": score,
        "issues": issues,
        "suggestions": suggestions,
    }


def validate_question_with_gemini(
    q: Dict[str, Any],
    source_context: str = "",
    blueprint: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Validates individual exam question against source material,
    mathematical correctness, formatting rules, and blueprint compliance using Gemini.
    """
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return rule_based_validate_question(q, source_context)

    client = genai.Client(api_key=api_key)
    sample_context = source_context[:10000] if source_context else "Course study material."

    prompt = f"""
    You are an expert university examination quality auditor and academic reviewer.
    Audit the following examination question against the provided study material and assessment standards.

    STUDY MATERIAL EXCERPT:
    \"\"\"{sample_context}\"\"\"

    QUESTION TO AUDIT:
    - Type: {q.get('question_type')}
    - Topic: {q.get('topic')}
    - Difficulty: {q.get('difficulty')}
    - Marks: {q.get('marks')}
    - Question Text: {q.get('question_text')}
    - Options: {json.dumps(q.get('options', []))}
    - Correct Answer / Model Key: {q.get('correct_answer')}

    EVALUATION CRITERIA:
    1. Relevance to study material: Is the question grounded in the source text?
    2. Correctness: Is the answer/key technically and factually accurate?
    3. Mathematical/Logical correctness: Are formulas, equations, or automata transitions mathematically consistent?
    4. Format conformity: If MCQ, are there 4 distinct plausible options? If fill_blanks, does it have '______'?
    5. Ambiguity or missing data: Can a student solve this without unstated assumptions?
    6. Appropriate marks and difficulty: Does the mark allocation fit the effort required?

    You MUST respond with ONLY a valid JSON object matching this schema:
    {{
      "valid": true/false,
      "score": 0.0 to 1.0,
      "issues": ["list of identified issues or errors if any"],
      "suggestions": ["list of actionable improvement recommendations if any"]
    }}
    """

    for model_name in candidate_models():
        try:
            res = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                ),
            )
            if res and res.text:
                cleaned = re.sub(r"^```(?:json)?\s*", "", res.text.strip(), flags=re.MULTILINE)
                cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE)
                result = json.loads(cleaned)
                return {
                    "valid": bool(result.get("valid", False)),
                    "score": float(result.get("score", 0.5)),
                    "issues": list(result.get("issues", [])),
                    "suggestions": list(result.get("suggestions", [])),
                }
        except Exception as err:
            logger.warning("Gemini question validation failed on %s: %s", model_name, err)

    return rule_based_validate_question(q, source_context)


def regenerate_single_question(
    bad_question: Dict[str, Any],
    issues: List[str],
    source_context: str = "",
    blueprint: Optional[Dict[str, Any]] = None,
    strictness: str = "medium",
) -> Dict[str, Any]:
    """Synthesizes a replacement question addressing specific validation issues or duplicate conflicts."""
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    q_type = bad_question.get("question_type", "subjective")
    tp = bad_question.get("topic", "General Core Concepts")
    marks = bad_question.get("marks", 5.0)

    if not api_key:
        # Deterministic regeneration fallback
        new_q = dict(bad_question)
        replacement_text = f"Analyze and derive the solution for {tp} under strict boundary conditions. Provide full step-by-step formulations."
        new_q["question_text"] = replacement_text
        new_q["text"] = replacement_text
        if "mcq" in q_type.lower():
            new_q["options"] = [
                f"A. Primary operational definition of {tp}.",
                f"B. Non-terminating unbounded execution.",
                f"C. Random heuristic with high error variance.",
                f"D. Equivalent identity transformation.",
            ]
            new_q["correct_answer"] = f"A. Primary operational definition of {tp}."
        elif "fill" in q_type.lower():
            blank_text = f"The primary operational boundary for {tp} is specified by the ______ condition."
            new_q["question_text"] = blank_text
            new_q["text"] = blank_text
            new_q["correct_answer"] = "Convergence"
        else:
            new_q["correct_answer"] = f"Model Answer: Comprehensive technical derivation and proof for {tp} covering state transitions, governing equations, and correctness constraints."
        return new_q

    client = genai.Client(api_key=api_key)
    issues_str = "\n".join(f"- {iss}" for iss in issues)

    prompt = f"""
    You are an expert exam setter. A previously generated question failed quality audit with the following issues:
    {issues_str}

    ORIGINAL DEFECTIVE QUESTION:
    - Type: {bad_question.get('question_type')}
    - Topic: {tp}
    - Marks: {marks}
    - Question: {bad_question.get('question_text') or bad_question.get('text')}

    STUDY MATERIAL EXCERPT:
    \"\"\"{source_context[:8000]}\"\"\"

    REGENERATION INSTRUCTIONS:
    - Generate a fresh, high-quality replacement question on topic '{tp}'.
    - It MUST completely resolve all listed issues.
    - If it was a duplicate, generate a distinct, non-overlapping question testing a different aspect of '{tp}'.
    - Match requested type '{q_type}' and marks '{marks}'.
    - Ensure mathematical rigor, clear wording, and full model answer.

    Return ONLY a single valid JSON object matching this schema:
    {{
      "question_type": "{q_type}",
      "question_text": "...",
      "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
      "correct_answer": "...",
      "marks": {marks},
      "topic": "{tp}",
      "difficulty": "{strictness}",
      "question_number": {bad_question.get('question_number', 1)}
    }}
    """

    for model_name in candidate_models():
        try:
            res = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.3,
                ),
            )
            if res and res.text:
                cleaned = re.sub(r"^```(?:json)?\s*", "", res.text.strip(), flags=re.MULTILINE)
                cleaned = re.sub(r"\s*```$", "", cleaned, flags=re.MULTILINE)
                regenerated = json.loads(cleaned)
                return regenerated
        except Exception as err:
            logger.warning("Question regeneration failed on model %s: %s", model_name, err)

    # Fallback
    fallback = dict(bad_question)
    fallback["question_text"] = f"Provide a rigorous technical analysis of {tp}, explaining governing theorems, equations, and illustrative examples."
    return fallback


def validate_and_refine_exam_questions(
    questions: List[Dict[str, Any]],
    source_context: str = "",
    blueprint: Optional[Dict[str, Any]] = None,
    strictness: str = "medium",
    max_retries: int = 2,
) -> List[Dict[str, Any]]:
    """Complete Phase 3 Validation & Quality Pipeline:
    1. Semantic duplicate detection across all generated questions.
    2. Multi-factor quality & correctness validation.
    3. Automated question regeneration for invalid or duplicate questions.
    4. Attaches validation_status, validation_score, validation_details, and regeneration_attempts.
    """
    logger.info("Starting Phase 3 Question Validation Pipeline on %s questions...", len(questions))
    refined_questions = [dict(q) for q in questions]

    # Step 1: Detect semantic duplicates
    duplicates_map = detect_semantic_duplicates(refined_questions)

    # Step 2: Validate and regenerate invalid/duplicate questions
    for idx in range(len(refined_questions)):
        q = refined_questions[idx]
        attempts = 0
        is_duplicate = idx in duplicates_map

        # Initial validation
        val_result = validate_question_with_gemini(q, source_context, blueprint)

        if is_duplicate:
            val_result["valid"] = False
            orig_indices = [str(x + 1) for x in duplicates_map[idx]]
            val_result["issues"].append(f"Semantic duplicate of Question(s) {', '.join(orig_indices)}.")
            val_result["suggestions"].append("Regenerate question on a distinct aspect of the topic.")

        # Regeneration loop
        while not val_result["valid"] and attempts < max_retries:
            attempts += 1
            logger.info(
                "Regenerating Question %s (Attempt %s/%s) due to: %s",
                idx + 1,
                attempts,
                max_retries,
                val_result["issues"],
            )
            q = regenerate_single_question(
                bad_question=q,
                issues=val_result["issues"],
                source_context=source_context,
                blueprint=blueprint,
                strictness=strictness,
            )
            # Re-validate replacement
            val_result = validate_question_with_gemini(q, source_context, blueprint)

        # Set final Phase 3 validation fields
        if val_result["valid"]:
            status_val = "REGENERATED" if attempts > 0 else "VALID"
        else:
            status_val = "FLAGGED"

        q["validation_status"] = status_val
        q["validation_score"] = float(val_result.get("score", 0.95 if status_val == "VALID" else 0.65))
        q["validation_details"] = {
            "valid": val_result["valid"],
            "score": q["validation_score"],
            "issues": val_result["issues"],
            "suggestions": val_result["suggestions"],
        }
        q["regeneration_attempts"] = attempts
        q["detected_duplicates"] = [int(x + 1) for x in duplicates_map.get(idx, [])]
        q["question_number"] = idx + 1

        refined_questions[idx] = q

    logger.info("Phase 3 Question Validation Pipeline completed successfully.")
    return refined_questions
