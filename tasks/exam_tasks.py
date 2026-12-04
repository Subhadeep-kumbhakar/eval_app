import json
import logging
import os
import time
import uuid

from tasks.celery_app import celery_app
from tasks.helpers import update_job_status

from api.database import get_task_db_session
from api.models import Exam, Question, UniversityPatternProfile

from pdf_processing.extractor import extract_text_from_pdf
from pdf_processing.multimodal_extractor import extract_multimodal_pdf
from generation.gemini_generator import generate_exam_from_text, is_fallback_question
from generation.question_validator import validate_and_refine_exam_questions

from storage.local import default_storage


logger = logging.getLogger("eval_app.tasks.exam")

RETRYABLE_ERRORS = (ConnectionError, TimeoutError)


def _index_exam_context(text: str, source_name: str) -> str:
    """Chunk and embed the exam's source text into its own ChromaDB collection.

    Returns the collection name, or "" when indexing fails. Subjective grading uses
    this collection for RAG context, so it must be a real collection, not a file name.
    """
    try:
        from pdf_processing.chunker import chunk_text
        from rag.vector_store import add_documents

        chunks = chunk_text(text or "")
        if not chunks:
            return ""
        collection_name = f"exam_{uuid.uuid4().hex[:12]}"
        add_documents(
            collection_name,
            [{"text": c, "source": source_name, "chunk_index": i} for i, c in enumerate(chunks)],
        )
        return collection_name
    except Exception as exc:
        logger.warning("Could not index exam context for RAG grading: %s", exc)
        return ""


@celery_app.task(
    bind=True,
    name="tasks.exam_tasks.generate_ai_exam_task",
    autoretry_for=(ConnectionError, TimeoutError),
    max_retries=3,
    retry_backoff=True,
    retry_backoff_max=30,
)
def generate_ai_exam_task(
    self,
    task_job_id: int,
    teacher_id: int,
    title: str,
    total_marks: float,
    num_mcq: int,
    num_fill_blanks: int,
    num_subjective: int,
    strictness: str,
    file_path: str,
    source_filename: str,
    blueprint: dict = None,
    pattern_profile_id: int = None,
    duration_minutes: int = 45,
    max_attempts: int = 1,
) -> dict:

    celery_task_id = self.request.id
    start_time = time.time()
    # The source PDF is deleted only once the task will not run again.
    # A retryable error with retries left keeps it so the retry can read it.
    keep_file_for_retry = False

    logger.info(
        "Starting AI exam generation | task_job_id=%s | celery_task_id=%s",
        task_job_id,
        celery_task_id,
    )

    update_job_status(
        task_job_id,
        status="PROCESSING",
        progress=5,
        message="Starting AI exam generation...",
    )

    try:
        # ---------------------------------------------------------
        # 1. Validate PDF
        # ---------------------------------------------------------
        if not file_path or not os.path.exists(file_path):
            raise FileNotFoundError(
                f"PDF file not found: {file_path}"
            )

        update_job_status(
            task_job_id,
            status="PROCESSING",
            progress=10,
            message="Analyzing multimodal PDF (tables, diagrams, equations, code)...",
        )

        # ---------------------------------------------------------
        # 2. Multimodal PDF Extraction (Phase 3)
        # ---------------------------------------------------------
        multimodal_doc = extract_multimodal_pdf(file_path)
        extracted_text = multimodal_doc.to_prompt_context()

        if not extracted_text or not extracted_text.strip():
            # Fallback to simple extractor
            raw_text = extract_text_from_pdf(file_path)
            if not raw_text or not raw_text.strip():
                raise ValueError("Could not extract text from the uploaded PDF.")
            extracted_text = raw_text

        logger.info(
            "Multimodal PDF extraction completed | pages=%s | tables=%s | diagrams=%s | equations=%s",
            multimodal_doc.total_pages,
            multimodal_doc.summary.get("total_tables", 0),
            multimodal_doc.summary.get("total_diagrams", 0),
            multimodal_doc.summary.get("total_equations", 0),
        )

        update_job_status(
            task_job_id,
            status="PROCESSING",
            progress=30,
            message=(
                f"Content analyzed ({multimodal_doc.total_pages} pgs, "
                f"{multimodal_doc.summary.get('total_tables', 0)} tables, "
                f"{multimodal_doc.summary.get('total_diagrams', 0)} diagrams). "
                f"Preparing exam context..."
            ),
        )

        # ---------------------------------------------------------
        # 3. Retrieve University Pattern Profile (Phase 2 Integration)
        # ---------------------------------------------------------
        pattern_profile_data = None
        if pattern_profile_id:
            with get_task_db_session() as db:
                prof = (
                    db.query(UniversityPatternProfile)
                    .filter(
                        UniversityPatternProfile.id == pattern_profile_id,
                        UniversityPatternProfile.teacher_id == teacher_id,
                    )
                    .first()
                )
                if prof:
                    pattern_profile_data = {
                        "id": prof.id,
                        "subject": prof.subject,
                        "university": prof.university,
                        "profile_data": prof.profile_data,
                    }
                    logger.info("Applying University Pattern Profile id=%s (%s - %s)", prof.id, prof.university, prof.subject)

        update_job_status(
            task_job_id,
            status="PROCESSING",
            progress=60,
            message="Synthesizing exam questions with Gemini AI...",
        )

        # ---------------------------------------------------------
        # 4. Generate questions using Gemini with Multimodal & Pattern Context
        # ---------------------------------------------------------
        raw_questions = generate_exam_from_text(
            context_text=extracted_text,
            title=title,
            num_mcq=num_mcq,
            num_fill=num_fill_blanks,
            num_sub=num_subjective,
            strictness=strictness,
            blueprint=blueprint,
            pattern_profile=pattern_profile_data,
            structured_doc=multimodal_doc,
        )

        if not raw_questions:
            raise ValueError("AI failed to generate questions.")

        fallback_count = sum(1 for q in raw_questions if is_fallback_question(q))
        used_fallback = fallback_count > 0
        if used_fallback:
            logger.warning(
                "Gemini unavailable; %s/%s questions are generic templates | task_job_id=%s",
                fallback_count, len(raw_questions), task_job_id,
            )

        logger.info("AI generated %s candidate questions. Starting Phase 3 validation...", len(raw_questions))

        update_job_status(
            task_job_id,
            status="PROCESSING",
            progress=80,
            message="Running AI validation, semantic duplicate check, and question quality refinement...",
        )

        # ---------------------------------------------------------
        # 5. Question Validation, Duplicate Detection & Regeneration (Phase 3)
        # ---------------------------------------------------------
        validated_questions = validate_and_refine_exam_questions(
            questions=raw_questions,
            source_context=extracted_text,
            blueprint=blueprint,
            strictness=strictness,
            max_retries=2,
        )

        # Compute validation summary stats
        valid_cnt = sum(1 for q in validated_questions if q.get("validation_status") == "VALID")
        regen_cnt = sum(1 for q in validated_questions if q.get("validation_status") == "REGENERATED")
        flagged_cnt = sum(1 for q in validated_questions if q.get("validation_status") == "FLAGGED")

        logger.info(
            "Validation finished: %s Valid, %s Regenerated, %s Flagged",
            valid_cnt,
            regen_cnt,
            flagged_cnt,
        )

        update_job_status(
            task_job_id,
            status="PROCESSING",
            progress=95,
            message="Persisting verified examination paper...",
        )

        # ---------------------------------------------------------
        # 6. Index source material for RAG-assisted grading
        # ---------------------------------------------------------
        collection_name = _index_exam_context(extracted_text, source_filename)

        # ---------------------------------------------------------
        # 7. Save exam + validated questions
        # ---------------------------------------------------------
        with get_task_db_session() as db:

            exam = Exam(
                title=title,
                teacher_id=teacher_id,
                total_marks=total_marks,
                num_mcq=num_mcq,
                num_fill_blanks=num_fill_blanks,
                num_subjective=num_subjective,
                evaluation_strictness=strictness,
                collection_name=collection_name,
                blueprint=blueprint or {},
                requirements_text=(blueprint.get("raw_requirements", "") if isinstance(blueprint, dict) else ""),
                multimodal_metadata=multimodal_doc.summary,
                pattern_profile_id=pattern_profile_id,
                duration_minutes=duration_minutes or 45,
                max_attempts=max_attempts or 1,
            )

            db.add(exam)
            db.flush()

            for idx, q in enumerate(validated_questions):

                options = q.get("options", [])
                if isinstance(options, str):
                    try:
                        options = json.loads(options)
                    except Exception:
                        options = []

                question = Question(
                    exam_id=exam.id,
                    question_text=q.get("question_text", q.get("question", "")),
                    question_type=q.get("question_type", q.get("type", "subjective")),
                    options=options,
                    correct_answer=q.get("correct_answer", q.get("answer", "")),
                    marks=float(q.get("marks", 1.0)),
                    topic=q.get("topic", "General"),
                    difficulty=q.get("difficulty", strictness),
                    question_number=idx + 1,
                    validation_status=q.get("validation_status", "VALID"),
                    validation_score=float(q.get("validation_score", 1.0)),
                    validation_details=q.get("validation_details", {}),
                    regeneration_attempts=int(q.get("regeneration_attempts", 0)),
                    detected_duplicates=q.get("detected_duplicates", []),
                )

                db.add(question)

            db.flush()
            exam_id = exam.id

        # ---------------------------------------------------------
        # 8. Complete
        # ---------------------------------------------------------
        duration = round(time.time() - start_time, 2)

        metadata = {
            "exam_id": exam_id,
            "question_count": len(validated_questions),
            "source_filename": source_filename,
            "collection_name": collection_name,
            "duration_seconds": duration,
            "multimodal_summary": multimodal_doc.summary,
            "used_fallback_templates": used_fallback,
            "fallback_question_count": fallback_count,
            "validation_summary": {
                "valid_count": valid_cnt,
                "regenerated_count": regen_cnt,
                "flagged_count": flagged_cnt,
            },
        }

        update_job_status(
            task_job_id,
            status="COMPLETED",
            progress=100,
            message=(
                "Exam created from generic TEMPLATE questions because Gemini was unavailable. "
                "Review and edit every question before assigning it."
                if used_fallback
                else "AI exam generated and validated successfully."
            ),
            result_metadata=metadata,
        )

        logger.info(
            "AI exam generation completed | exam_id=%s | duration=%ss | valid=%s regen=%s",
            exam_id,
            duration,
            valid_cnt,
            regen_cnt,
        )

        return metadata

    except RETRYABLE_ERRORS as exc:

        if self.request.retries < self.max_retries:
            keep_file_for_retry = True
            logger.warning(
                "Transient error during AI exam generation (retry %s/%s): %s",
                self.request.retries + 1,
                self.max_retries,
                exc,
            )
            update_job_status(
                task_job_id,
                status="PROCESSING",
                message=f"Transient error, retrying ({self.request.retries + 1}/{self.max_retries})...",
            )
        else:
            logger.error("AI exam generation failed after retries: %s", exc)
            update_job_status(
                task_job_id,
                status="FAILED",
                progress=0,
                message="AI exam generation failed after retries.",
                error=str(exc),
            )

        raise

    except (FileNotFoundError, ValueError) as exc:

        logger.error(
            "AI exam generation failed: %s",
            exc,
        )

        update_job_status(
            task_job_id,
            status="FAILED",
            progress=0,
            message="AI exam generation failed.",
            error=str(exc),
        )

        raise

    except Exception as exc:

        logger.exception(
            "Unexpected error during AI exam generation"
        )

        update_job_status(
            task_job_id,
            status="FAILED",
            progress=0,
            message="AI exam generation failed unexpectedly.",
            error=str(exc),
        )

        raise

    finally:

        # Delete temporary PDF once no retry will need it
        try:
            if file_path and not keep_file_for_retry:
                default_storage.delete_file(file_path)
        except Exception:
            logger.warning(
                "Could not delete temporary PDF: %s",
                file_path,
            )