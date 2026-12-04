import os
import json
import re
import logging
from pathlib import Path
from google import genai
from google.genai import types
from dotenv import load_dotenv
from generation.llm_client import candidate_models

logger = logging.getLogger("eval_app.generation.gemini")

# Load .env file
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)


from typing import Optional, Dict, Any


def build_pattern_profile_instructions(pattern_profile: Optional[Dict[str, Any]]) -> str:
    """Turn a UniversityPatternProfile payload into prompt instructions.

    Accepts either the task's wrapper ({"university", "subject", "profile_data": {...}})
    or the bare profile_data dict. Returns "" when there is nothing to apply.
    """
    if not pattern_profile or not isinstance(pattern_profile, dict):
        return ""
    data = pattern_profile.get("profile_data") or pattern_profile
    if not isinstance(data, dict):
        return ""

    university = pattern_profile.get("university") or data.get("university") or "the university"
    subject = pattern_profile.get("subject") or data.get("subject") or "this subject"
    lines = [f"- Mirror the examination style of {university} for {subject}."]

    def _fmt_dist(dist):
        if not isinstance(dist, dict) or not dist:
            return ""
        return ", ".join(f"{k}: {v}%" for k, v in sorted(dist.items(), key=lambda kv: -float(kv[1] or 0)))

    if data.get("overall_university_style"):
        lines.append(f"- Overall style: {data['overall_university_style']}")
    qtypes = _fmt_dist(data.get("question_type_distribution"))
    if qtypes:
        lines.append(f"- Question type mix to approximate: {qtypes}.")
    diffs = _fmt_dist(data.get("difficulty_distribution"))
    if diffs:
        lines.append(f"- Difficulty mix to approximate: {diffs}.")
    blooms = _fmt_dist(data.get("cognitive_level_distribution"))
    if blooms:
        lines.append(f"- Cognitive (Bloom) level mix to approximate: {blooms}.")
    ratio = data.get("theory_vs_problem_ratio") or {}
    if isinstance(ratio, dict) and ratio:
        lines.append(
            f"- Theory vs problem-solving balance: {ratio.get('theory_percentage', 50)}% theory, "
            f"{ratio.get('problem_solving_percentage', 50)}% problem-solving."
        )
    topics = data.get("frequently_asked_topics") or []
    topic_names = [t.get("topic") for t in topics if isinstance(t, dict) and t.get("topic")][:8]
    if topic_names:
        lines.append(f"- Prioritise frequently examined topics when the material covers them: {', '.join(topic_names)}.")
    for pattern in (data.get("recurring_conceptual_patterns") or [])[:5]:
        lines.append(f"- Recurring pattern: {pattern}")
    if data.get("internal_choice_patterns"):
        lines.append(f"- Internal choice: {data['internal_choice_patterns']}")
    sections = data.get("section_structure") or []
    for sec in sections[:6]:
        if isinstance(sec, dict) and sec.get("section_name"):
            lines.append(
                f"- Section '{sec.get('section_name')}': {sec.get('instructions', '')} "
                f"({sec.get('question_count', '?')} questions x {sec.get('marks_per_question', '?')} marks)."
            )
    lines.append("- Learn only the style and structure; never copy questions from past papers.")
    return "\n".join(lines)


FALLBACK_SOURCE = "fallback_template"


def is_fallback_question(q: Dict[str, Any]) -> bool:
    return isinstance(q, dict) and q.get("generation_source") == FALLBACK_SOURCE


def generate_exam_from_text(
    context_text: str,
    title: str = "Midterm Exam",
    num_mcq: int = 3,
    num_fill: int = 2,
    num_sub: int = 2,
    strictness: str = "medium",
    blueprint: Optional[Dict[str, Any]] = None,
    pattern_profile: Optional[Dict[str, Any]] = None,
    structured_doc: Optional[Any] = None,
    **kwargs,
) -> list:
    """Uses Gemini to synthesize structured exam questions from PDF text and multimodal elements.
    If a blueprint is supplied, it strictly adheres to the requested archetypes, topics, and constraints.
    If a university pattern profile is supplied, it mirrors that university's exam style.
    Otherwise, it falls back to standard MCQ, fill-in-the-blanks, and subjective distributions.
    """
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY is missing; cannot generate an exam")
        return []

    try:
        client = genai.Client(api_key=api_key)
        if structured_doc and hasattr(structured_doc, "to_prompt_context"):
            sample_context = structured_doc.to_prompt_context(max_chars=20000)
        else:
            sample_context = context_text[:15000] if context_text else "General Course Material"

        pattern_str = build_pattern_profile_instructions(pattern_profile)
        pattern_section = (
            f"""
            UNIVERSITY EXAM PATTERN (from analysed previous-year papers):
            {pattern_str}
            The explicit question counts, types and marks above take priority over this pattern.
            """
            if pattern_str
            else ""
        )

        if blueprint and blueprint.get("question_requirements"):
            # Construct blueprint-driven prompt
            q_reqs = blueprint.get("question_requirements", [])
            global_reqs = blueprint.get("global_requirements", {})
            
            blueprint_instructions = []
            for i, q in enumerate(q_reqs, 1):
                cnt = q.get("count") or 1
                tp = q.get("topic") or "General"
                qtype = q.get("question_type") or "subjective"
                diff = q.get("difficulty") or strictness
                m = q.get("marks") or (10.0 if "10" in str(q) else 5.0)
                unit_info = f" from Unit {q.get('unit')}" if q.get("unit") else ""
                bloom_info = f" at {q.get('bloom_level')} cognitive level" if q.get("bloom_level") else ""
                blueprint_instructions.append(
                    f"- Item {i}: Generate {cnt} question(s) on topic '{tp}'{unit_info}. Archetype/Type: '{qtype}'{bloom_info}. Difficulty: '{diff}'. Marks per question: {m}."
                )

            global_constraints = []
            if global_reqs.get("university_style"):
                global_constraints.append("- Format paper in standard university academic style with rigorous wording.")
            if global_reqs.get("application_based"):
                global_constraints.append("- Use practical, scenario-based application contexts.")
            if global_reqs.get("avoid_direct_definitions"):
                global_constraints.append("- Strictly avoid shallow or direct definition-only questions. Focus on analysis, construction, and problem-solving.")
            if global_reqs.get("avoid_simple_questions"):
                global_constraints.append("- Avoid overly simple or basic questions.")
            if global_reqs.get("numerical_heavy"):
                global_constraints.append("- Emphasize numerical and computation-heavy questions.")
            if global_reqs.get("theory_heavy"):
                global_constraints.append("- Emphasize theoretical proofs and in-depth conceptual formulations.")
            if global_reqs.get("unit_notes"):
                for u, note in global_reqs.get("unit_notes", {}).items():
                    global_constraints.append(f"- Note for Unit {u}: {note}.")

            reqs_str = "\n".join(blueprint_instructions)
            constraints_str = "\n".join(global_constraints)

            prompt = f"""
            You are a university professor creating an examination paper from this course material:
            \"\"\"{sample_context}\"\"\"

            EXAMINATION BLUEPRINT REQUIREMENTS:
            - Exam Title: {title}
            - Overall Evaluation Strictness: {strictness}
            
            SPECIFIC QUESTION SPECIFICATIONS:
            {reqs_str}

            GLOBAL PAPER CONSTRAINTS:
            {constraints_str}
            {pattern_section}

            CRITICAL RULES:
            - For any MCQ archetype, provide exactly 4 options prefixed with letters A, B, C, D and indicate the single correct answer.
            - For any fill_blanks archetype, the question text MUST contain '______'.
            - For construction, design, ambiguity, proof, conversion, derivation, tracing, or subjective problems, include detailed model answer keys.
            - Provide appropriate question_type matching either 'mcq', 'fill_blanks', 'subjective', or the requested archetype.

            You MUST return ONLY a valid JSON array of question objects matching this schema:
            [
              {{
                "question_type": "mcq|fill_blanks|subjective|construction|conversion|ambiguity|...",
                "question_text": "Detailed question text...",
                "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
                "correct_answer": "Model answer / correct key...",
                "marks": 5.0,
                "topic": "Topic Name",
                "difficulty": "medium",
                "question_number": 1
              }}
            ]
            """
        else:
            # Legacy generation prompt
            prompt = f"""
            You are a university professor creating an exam paper from this course material:
            \"\"\"{sample_context}\"\"\"

            EXAM REQUIREMENTS:
            - Exam Title: {title}
            - Generate exactly {num_mcq} Multiple Choice Questions (MCQ) [2 marks each, exactly 4 options with letters A, B, C, D, and 1 correct answer]
            - Generate exactly {num_fill} Fill in the Blanks questions [3 marks each, question MUST contain '______']
            - Generate exactly {num_sub} Subjective questions [5 marks each, with model answer key]
            - Difficulty / Strictness: {strictness}
            {pattern_section}

            You MUST return ONLY a valid JSON array of question objects matching this schema:
            [
              {{
                "question_type": "mcq",
                "question_text": "What is ...?",
                "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
                "correct_answer": "A. ...",
                "marks": 2.0,
                "topic": "Topic Name",
                "difficulty": "{strictness}",
                "question_number": 1
              }},
              {{
                "question_type": "fill_blanks",
                "question_text": "... is defined as ______.",
                "options": [],
                "correct_answer": "Exact Term",
                "marks": 3.0,
                "topic": "Topic Name",
                "difficulty": "{strictness}",
                "question_number": 2
              }},
              {{
                "question_type": "subjective",
                "question_text": "Explain in detail ...",
                "options": [],
                "correct_answer": "Model answer explanation...",
                "marks": 5.0,
                "topic": "Topic Name",
                "difficulty": "{strictness}",
                "question_number": 3
              }}
            ]
            """


        questions = None
        for model_name in candidate_models():
            try:
                logger.info("Requesting Gemini model %s for exam synthesis", model_name)
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        temperature=0.2,
                    ),
                )
                if response and response.text:
                    text = response.text.strip()
                    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
                    text = re.sub(r"\s*```$", "", text, flags=re.MULTILINE)
                    parsed = json.loads(text)
                    if isinstance(parsed, list) and len(parsed) > 0:
                        questions = parsed
                        logger.info("Generated %s AI questions via %s", len(questions), model_name)
                        break
            except Exception as e:
                logger.warning("Gemini model %s failed: %s", model_name, e)

        if questions:
            return questions

        logger.warning("All Gemini candidate models failed or exhausted quota; using template fallback questions")
        return generate_deterministic_fallback_questions(
            sample_context=sample_context,
            title=title,
            num_mcq=num_mcq,
            num_fill=num_fill,
            num_sub=num_sub,
            strictness=strictness,
            blueprint=blueprint,
        )

    except Exception as e:
        logger.exception("Gemini generation error: %s", e)
        return generate_deterministic_fallback_questions(
            sample_context=context_text,
            title=title,
            num_mcq=num_mcq,
            num_fill=num_fill,
            num_sub=num_sub,
            strictness=strictness,
            blueprint=blueprint,
        )


def generate_deterministic_fallback_questions(
    sample_context: str,
    title: str,
    num_mcq: int = 3,
    num_fill: int = 2,
    num_sub: int = 2,
    strictness: str = "medium",
    blueprint: Optional[Dict[str, Any]] = None,
) -> list:
    """Deterministic fallback questions generation when Gemini quota is exhausted.

    Every question is tagged generation_source="fallback_template" so callers can
    tell the teacher these are templates, not AI-generated from their material.
    """
    questions = []
    q_num = 1

    # Extract some topic keywords from sample_context
    raw_words = re.findall(r"\b[A-Z][a-z]{3,}\b", sample_context or "")
    topics = list(dict.fromkeys(raw_words))[:8] or ["Core Concept", "Architecture", "Algorithm", "State Transition"]

    # 1. MCQs
    for i in range(num_mcq):
        tp = topics[i % len(topics)]
        questions.append({
            "question_type": "mcq",
            "question_text": f"Which of the following statements correctly characterizes the fundamental operation of {tp}?",
            "options": [
                f"A. {tp} performs deterministic execution under bounded state constraints.",
                f"B. {tp} requires unbounded exponential time for all input domains.",
                f"C. {tp} operates exclusively on randomized approximations.",
                f"D. {tp} cannot be represented through formal state transitions.",
            ],
            "correct_answer": f"A. {tp} performs deterministic execution under bounded state constraints.",
            "marks": 2.0,
            "topic": tp,
            "difficulty": strictness,
            "question_number": q_num,
        })
        q_num += 1

    # 2. Fill in the blanks
    for i in range(num_fill):
        tp = topics[(i + 2) % len(topics)]
        questions.append({
            "question_type": "fill_blanks",
            "question_text": f"In theoretical foundations of {tp}, the primary transition condition is defined by ______.",
            "options": [],
            "correct_answer": "state transition mapping",
            "marks": 3.0,
            "topic": tp,
            "difficulty": strictness,
            "question_number": q_num,
        })
        q_num += 1

    # 3. Subjective
    for i in range(num_sub):
        tp = topics[(i + 4) % len(topics)]
        questions.append({
            "question_type": "subjective",
            "question_text": f"Provide a comprehensive technical analysis of {tp}. Detail its formal specification, transition equations, and proofs of correctness.",
            "options": [],
            "correct_answer": f"Model Answer: 1. Definition and formal specification of {tp}.\n2. State transition diagram and governing equations.\n3. Detailed proof of correctness and boundary constraints.",
            "marks": 5.0,
            "topic": tp,
            "difficulty": strictness,
            "question_number": q_num,
        })
        q_num += 1

    for q in questions:
        q["generation_source"] = FALLBACK_SOURCE
    return questions
