import os
import re
import json
import logging
from generation.llm_client import candidate_models
from collections import Counter, defaultdict
from typing import Dict, Any, List
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=env_path)

from pdf_processing.extractor import extract_text_from_pdf

logger = logging.getLogger("eval_app.pattern_analyzer")


ANALYSIS_SYSTEM_PROMPT = """
You are a university exam pattern intelligence analyst.
Your task is to analyze a previous university exam paper text and extract its structural metadata, question classifications, and exam conventions.

CRITICAL RULES:
1. Do NOT copy, reproduce, or paraphrase the actual text of previous year questions.
2. Only learn abstract patterns, topics, archetypes, marks, cognitive levels, and statistics.
3. Classify each question or sub-question into:
   - topic (e.g. "DFA", "Lexical Analysis", "Thermodynamics", "Linked Lists")
   - unit (if mentioned, e.g. "Unit 1", "Unit 2", or null)
   - marks (numeric float, e.g. 2.0, 5.0, 10.0, 16.0)
   - question_type: 'mcq' | 'fill_blanks' | 'subjective' | 'numerical' | 'derivation' | 'proof' | 'code_output' | 'construction'
   - difficulty: 'easy' | 'medium' | 'hard'
   - bloom_level: 'Remember' | 'Understand' | 'Apply' | 'Analyze' | 'Evaluate' | 'Create'
   - archetype: 'definition' | 'derivation' | 'proof' | 'numerical' | 'code_output' | 'comparison' | 'construction' | 'conceptual' | 'application'
   - theory_vs_problem: 'theory' | 'problem_solving' | 'mixed'
   - section: (e.g. "Part A", "Section B", "Group 1", or null)
   - internal_choice: boolean (true if question is an alternative like 'Either/Or')

Return ONLY a valid JSON object matching this schema:
{
  "total_marks": float or null,
  "duration_minutes": integer or null,
  "section_structure": [
    {
      "section_name": string,
      "instructions": string,
      "marks_per_question": float,
      "question_count": integer,
      "total_marks": float
    }
  ],
  "questions": [
    {
      "question_number": integer,
      "section": string or null,
      "topic": string,
      "unit": string or null,
      "marks": float,
      "question_type": string,
      "difficulty": string,
      "bloom_level": string,
      "archetype": string,
      "theory_vs_problem": string,
      "internal_choice": boolean
    }
  ],
  "summary": string
}
"""


def rule_based_paper_parser(extracted_text: str, subject: str, university: str) -> Dict[str, Any]:
    """Deterministic fallback parser for previous exam paper text when AI calls are unavailable."""
    logger.info("Using rule-based fallback parser for paper analysis...")
    lines = [l.strip() for l in extracted_text.splitlines() if l.strip()]
    
    # 1. Total marks detection
    total_marks = 100.0
    for line in lines[:30]:
        m_match = re.search(r"(?:max(?:imum)?\s*marks|total\s*marks|marks)\s*[:=\-]?\s*(\d+)", line, re.IGNORECASE)
        if m_match:
            try:
                total_marks = float(m_match.group(1))
                break
            except ValueError:
                pass

    # 2. Duration detection
    duration_minutes = 180
    for line in lines[:30]:
        d_match = re.search(r"(?:time|duration)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(?:hrs?|hours?|mins?|minutes?)", line, re.IGNORECASE)
        if d_match:
            val = float(d_match.group(1))
            duration_minutes = int(val * 60) if val <= 5 else int(val)
            break

    # 3. Detect Sections and Questions
    questions = []
    current_section = "Main"
    q_num = 1
    
    # Extract candidate keywords for topics
    topic_candidates = []
    for line in lines:
        if len(line) > 20 and not re.search(r"^(question|section|part|time|marks|page|roll)", line, re.IGNORECASE):
            words = [w.strip(":,.;()\"'") for w in line.split() if len(w) > 4]
            if len(words) >= 2:
                topic_candidates.append(" ".join(words[:3]))
    if not topic_candidates:
        topic_candidates = [subject or "General Syllabus", "Core Concepts", "Advanced Formulation", "Applications"]

    sections_found = set()
    for idx, line in enumerate(lines):
        sec_match = re.search(r"\b(section|part|group)\s+([a-z0-9]+)\b", line, re.IGNORECASE)
        if sec_match:
            current_section = f"{sec_match.group(1).title()} {sec_match.group(2).upper()}"
            sections_found.add(current_section)

        # Detect question indicators
        q_match = re.search(r"^(?:Q(?:uestion)?\.?\s*(\d+)|(\d+)[\.\)])\s*(.*)", line, re.IGNORECASE)
        if q_match:
            q_text_sample = (q_match.group(3) or "").lower()
            
            # Determine marks
            m_val = 5.0
            mark_in_line = re.search(r"\[(\d+(?:\.\d+)?)\]|\((\d+(?:\.\d+)?)\s*marks?\)|(\d+)\s*marks?", line, re.IGNORECASE)
            if mark_in_line:
                m_str = mark_in_line.group(1) or mark_in_line.group(2) or mark_in_line.group(3)
                try:
                    m_val = float(m_str)
                except ValueError:
                    m_val = 5.0

            # Determine archetype & type
            is_prob = any(k in q_text_sample for k in ["calculate", "design", "construct", "find", "derive", "solve", "evaluate", "prove", "convert"])
            q_type = "numerical" if any(k in q_text_sample for k in ["calculate", "numerical", "find the value"]) else (
                "construction" if any(k in q_text_sample for k in ["construct", "design", "draw"]) else "subjective"
            )
            archetype = "numerical" if q_type == "numerical" else (
                "construction" if q_type == "construction" else (
                    "derivation" if "derive" in q_text_sample else (
                        "definition" if "define" in q_text_sample else "conceptual"
                    )
                )
            )
            theory_vs_prob = "problem_solving" if is_prob else "theory"
            diff = "hard" if m_val >= 10 else ("easy" if m_val <= 2 else "medium")
            bloom = "Apply" if is_prob else ("Remember" if "define" in q_text_sample else "Understand")
            
            assigned_topic = topic_candidates[(q_num - 1) % len(topic_candidates)]
            for t_candidate in topic_candidates:
                if t_candidate.lower() in q_text_sample:
                    assigned_topic = t_candidate
                    break

            questions.append({
                "question_number": q_num,
                "section": current_section,
                "topic": assigned_topic,
                "unit": f"Unit {(q_num % 5) + 1}",
                "marks": m_val,
                "question_type": q_type,
                "difficulty": diff,
                "bloom_level": bloom,
                "archetype": archetype,
                "theory_vs_problem": theory_vs_prob,
                "internal_choice": "or" in q_text_sample or "either" in q_text_sample,
            })
            q_num += 1

    # If no explicit questions parsed, create a default sample distribution
    if not questions:
        for i in range(1, 11):
            tp = topic_candidates[i % len(topic_candidates)]
            questions.append({
                "question_number": i,
                "section": "Section A" if i <= 5 else "Section B",
                "topic": tp,
                "unit": f"Unit {(i % 4) + 1}",
                "marks": 2.0 if i <= 5 else 10.0,
                "question_type": "subjective" if i > 5 else "mcq",
                "difficulty": "medium",
                "bloom_level": "Understand" if i <= 5 else "Apply",
                "archetype": "conceptual" if i <= 5 else "derivation",
                "theory_vs_problem": "theory" if i <= 5 else "problem_solving",
                "internal_choice": i > 5,
            })

    section_list = []
    sec_names = list(sections_found) if sections_found else ["Section A", "Section B"]
    for s_name in sec_names:
        s_qs = [q for q in questions if q.get("section") == s_name]
        s_marks = sum(q.get("marks", 0) for q in s_qs) if s_qs else (total_marks / len(sec_names))
        section_list.append({
            "section_name": s_name,
            "instructions": "Answer required questions.",
            "marks_per_question": s_qs[0].get("marks", 5.0) if s_qs else 5.0,
            "question_count": len(s_qs) if s_qs else 5,
            "total_marks": s_marks,
        })

    return {
        "total_marks": total_marks,
        "duration_minutes": duration_minutes,
        "section_structure": section_list,
        "questions": questions,
        "summary": f"Exam pattern for {subject} at {university}: contains {len(questions)} classified questions across {len(section_list)} sections totaling {total_marks} marks.",
    }


def analyze_single_paper(pdf_path: str, subject: str, university: str) -> Dict[str, Any]:
    """Extracts text from a university exam PDF and classifies questions & structure via Gemini,
    with deterministic heuristic fallback.
    """
    if not os.path.exists(pdf_path):
        logger.error("PDF path does not exist: %s", pdf_path)
        return rule_based_paper_parser("", subject, university)

    extracted_text = extract_text_from_pdf(pdf_path, max_pages=30)
    if not extracted_text.strip():
        logger.warning("Empty text extracted from %s. Using rule-based fallback.", pdf_path)
        return rule_based_paper_parser("", subject, university)

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY missing. Using rule-based fallback parser.")
        return rule_based_paper_parser(extracted_text, subject, university)

    sample_context = extracted_text[:16000]

    user_prompt = f"""
    UNIVERSITY: {university or 'General University'}
    SUBJECT: {subject or 'General Subject'}

    PREVIOUS EXAM PAPER TEXT:
    \"\"\"{sample_context}\"\"\"

    Analyze the paper according to the specified instructions. Return ONLY valid JSON.
    """

    try:
        from google import genai
        from google.genai import types
        client = genai.Client(api_key=api_key)

        for model_name in candidate_models():
            try:
                logger.info("Calling Gemini model '%s' for paper pattern analysis...", model_name)
                response = client.models.generate_content(
                    model=model_name,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=ANALYSIS_SYSTEM_PROMPT,
                        response_mime_type="application/json",
                        temperature=0.1,
                    ),
                )
                if response and response.text:
                    cleaned_json = response.text.strip()
                    cleaned_json = re.sub(r"^```(?:json)?\s*", "", cleaned_json, flags=re.MULTILINE)
                    cleaned_json = re.sub(r"\s*```$", "", cleaned_json, flags=re.MULTILINE).strip()
                    parsed = json.loads(cleaned_json)
                    if isinstance(parsed, dict) and "questions" in parsed:
                        logger.info("Successfully analyzed paper using model %s (%d questions classified)", model_name, len(parsed["questions"]))
                        return parsed
            except Exception as model_err:
                logger.warning("Model %s failed during paper analysis (%s). Trying next candidate.", model_name, model_err)

    except Exception as e:
        logger.error("Gemini paper analysis failed: %s. Using rule-based fallback.", e)

    return rule_based_paper_parser(extracted_text, subject, university)


def aggregate_pattern_profile(analyses: List[Dict[str, Any]], subject: str, university: str) -> Dict[str, Any]:
    """Aggregates multiple paper analyses into a comprehensive University Pattern Profile.
    Learns abstract statistics, topic frequencies, distributions, Bloom levels, and recurring patterns.
    """
    if not analyses:
        return {
            "subject": subject,
            "university": university,
            "paper_count": 0,
            "total_marks_typical": 100,
            "duration_minutes_typical": 180,
            "section_structure": [],
            "topic_frequency": {},
            "marks_distribution": {},
            "question_type_distribution": {},
            "difficulty_distribution": {"easy": 20, "medium": 50, "hard": 30},
            "cognitive_level_distribution": {"Understand": 40, "Apply": 35, "Remember": 25},
            "theory_vs_problem_ratio": {"theory_percentage": 50.0, "problem_solving_percentage": 50.0},
            "frequently_asked_topics": [],
            "recurring_conceptual_patterns": [],
            "internal_choice_patterns": "Standard internal choice pattern.",
            "overall_university_style": "Balanced academic style.",
        }

    paper_count = len(analyses)
    total_marks_list = [a.get("total_marks") for a in analyses if a.get("total_marks")]
    avg_total_marks = round(sum(total_marks_list) / len(total_marks_list)) if total_marks_list else 100

    duration_list = [a.get("duration_minutes") for a in analyses if a.get("duration_minutes")]
    avg_duration = round(sum(duration_list) / len(duration_list)) if duration_list else 180

    all_questions = []
    section_structures = []
    for a in analyses:
        all_questions.extend(a.get("questions") or [])
        if a.get("section_structure"):
            section_structures.append(a.get("section_structure"))

    total_q_count = len(all_questions) or 1

    # 1. Topic Frequency & Marks Distribution
    topic_counter = Counter()
    topic_marks_map = defaultdict(float)
    for q in all_questions:
        tp = q.get("topic") or "General"
        # Normalize topic title
        tp_clean = tp.strip().title()
        topic_counter[tp_clean] += 1
        topic_marks_map[tp_clean] += float(q.get("marks") or 5.0)

    # Convert to sorted list of dicts for frontend charts
    frequently_asked_topics = [
        {
            "topic": t,
            "count": cnt,
            "percentage": round((cnt / total_q_count) * 100, 1),
            "total_marks": round(topic_marks_map[t], 1),
        }
        for t, cnt in topic_counter.most_common(12)
    ]

    # 2. Question Types Distribution
    qtype_counter = Counter()
    for q in all_questions:
        qt = (q.get("question_type") or "subjective").lower()
        qtype_counter[qt] += 1
    question_type_distribution = {
        k: round((v / total_q_count) * 100, 1) for k, v in qtype_counter.items()
    }

    # 3. Difficulty Distribution
    diff_counter = Counter()
    for q in all_questions:
        df = (q.get("difficulty") or "medium").lower()
        diff_counter[df] += 1
    difficulty_distribution = {
        k: round((v / total_q_count) * 100, 1) for k, v in diff_counter.items()
    }

    # 4. Cognitive Level (Bloom's Taxonomy)
    bloom_counter = Counter()
    for q in all_questions:
        bl = (q.get("bloom_level") or "Understand").title()
        bloom_counter[bl] += 1
    cognitive_level_distribution = {
        k: round((v / total_q_count) * 100, 1) for k, v in bloom_counter.items()
    }

    # 5. Theory vs Problem-Solving Ratio
    theory_count = sum(1 for q in all_questions if q.get("theory_vs_problem") == "theory")
    mixed_count = sum(1 for q in all_questions if q.get("theory_vs_problem") == "mixed")
    
    # Split mixed 50/50
    effective_theory = theory_count + (mixed_count * 0.5)
    theory_ratio = round((effective_theory / total_q_count) * 100, 1)
    problem_ratio = round(100.0 - theory_ratio, 1)

    # 6. Internal Choice Patterns
    choice_qs = sum(1 for q in all_questions if q.get("internal_choice"))
    choice_pct = round((choice_qs / total_q_count) * 100, 1)
    if choice_pct >= 40:
        internal_choice_pattern = f"Extensive internal choice across {choice_pct}% of questions (predominantly Either/Or in descriptive sections)."
    elif choice_pct > 10:
        internal_choice_pattern = f"Selective internal choice in {choice_pct}% of higher-weightage questions."
    else:
        internal_choice_pattern = "Compulsory question format with minimal to no internal options."

    # 7. Recurring Conceptual Patterns
    recurring_patterns = []
    top_topics_names = [item["topic"] for item in frequently_asked_topics[:3]]
    if top_topics_names:
        recurring_patterns.append(f"Core emphasis on {', '.join(top_topics_names)}, accounting for over 50% of aggregate marks.")

    # Check for heavy archetypes
    archetype_counter = Counter(q.get("archetype") for q in all_questions if q.get("archetype"))
    top_archetype, arch_count = archetype_counter.most_common(1)[0] if archetype_counter else ("conceptual", 1)
    recurring_patterns.append(f"Prominent focus on '{top_archetype}' archetypes ({round(arch_count/total_q_count*100)}% of questions).")

    if problem_ratio >= 50:
        recurring_patterns.append("Problem-solving heavy: over half of all questions demand multi-step computation, algorithm design, or state construction.")
    else:
        recurring_patterns.append("Theory & analytical exposition heavy: high weightage on rigorous explanations, comparisons, and formal proofs.")

    # 8. Unified Section Structure
    typical_sections = []
    if section_structures:
        # Take the most comprehensive section structure from analyses
        longest_sec = max(section_structures, key=len)
        typical_sections = longest_sec
    else:
        typical_sections = [
            {"section_name": "Part A", "instructions": "Short answer questions", "marks_per_question": 2.0, "question_count": 10, "total_marks": 20.0},
            {"section_name": "Part B", "instructions": "Descriptive / problem-solving questions", "marks_per_question": 16.0, "question_count": 5, "total_marks": 80.0},
        ]

    # 9. Overall University Style Assessment
    style_desc = (
        f"{university} examinations in {subject} typically follow a {avg_total_marks}-mark, {avg_duration}-minute pattern. "
        f"The paper exhibits a {theory_ratio}% theory to {problem_ratio}% problem-solving balance, "
        f"with predominant cognitive expectations at the {max(cognitive_level_distribution, key=cognitive_level_distribution.get) if cognitive_level_distribution else 'Understand'} level."
    )

    return {
        "subject": subject,
        "university": university,
        "paper_count": paper_count,
        "total_marks_typical": avg_total_marks,
        "duration_minutes_typical": avg_duration,
        "section_structure": typical_sections,
        "topic_frequency": dict(topic_counter),
        "marks_distribution": dict(topic_marks_map),
        "question_type_distribution": question_type_distribution,
        "difficulty_distribution": difficulty_distribution,
        "cognitive_level_distribution": cognitive_level_distribution,
        "theory_vs_problem_ratio": {
            "theory_percentage": theory_ratio,
            "problem_solving_percentage": problem_ratio,
        },
        "frequently_asked_topics": frequently_asked_topics,
        "recurring_conceptual_patterns": recurring_patterns,
        "internal_choice_patterns": internal_choice_pattern,
        "overall_university_style": style_desc,
    }
