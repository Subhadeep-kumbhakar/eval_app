import logging
from typing import List
from datetime import datetime

from tasks.celery_app import celery_app
from tasks.helpers import update_job_status
from api.database import get_task_db_session
from api.models import PreviousPaper, PaperAnalysis, UniversityPatternProfile
from generation.pattern_analyzer import analyze_single_paper, aggregate_pattern_profile

logger = logging.getLogger("eval_app.tasks.patterns")


RETRYABLE_ERRORS = (ConnectionError, TimeoutError)


# Only transient errors are retried. A bad PDF or a logic error fails once and is reported.
@celery_app.task(
    bind=True,
    name="tasks.pattern_tasks.analyze_papers_task",
    autoretry_for=RETRYABLE_ERRORS,
    max_retries=2,
    retry_backoff=True,
    retry_backoff_max=30,
)
def analyze_papers_task(
    self,
    task_job_id: int,
    paper_ids: List[int],
    teacher_id: int,
    subject: str,
    university: str,
):
    """Celery task to asynchronously analyze previous university papers and synthesize
    a University Pattern Profile.
    """
    celery_task_id = self.request.id
    logger.info(
        "Starting paper pattern analysis task | job_id=%s | celery_id=%s | papers=%s",
        task_job_id,
        celery_task_id,
        paper_ids,
    )

    update_job_status(
        task_job_id,
        status="PROCESSING",
        progress=10,
        message=f"Starting analysis of {len(paper_ids)} university paper(s)...",
        celery_task_id=celery_task_id,
    )

    analyses_data = []

    try:
        with get_task_db_session() as db:
            # Retrieve all target papers belonging to this teacher
            papers = (
                db.query(PreviousPaper)
                .filter(
                    PreviousPaper.id.in_(paper_ids),
                    PreviousPaper.teacher_id == teacher_id,
                )
                .all()
            )

            if not papers:
                raise ValueError("No valid papers found to analyze for this teacher.")

            total_papers = len(papers)
            for idx, paper in enumerate(papers, 1):
                paper.status = "ANALYZING"
                db.commit()

                step_progress = int(10 + (idx / total_papers) * 65)  # 10% to 75%
                update_job_status(
                    task_job_id,
                    status="PROCESSING",
                    progress=step_progress,
                    message=f"Analyzing paper {idx} of {total_papers}: '{paper.title}'...",
                )

                # Extract and classify questions
                analysis_dict = analyze_single_paper(
                    pdf_path=paper.file_path,
                    subject=paper.subject or subject,
                    university=paper.university or university,
                )
                analyses_data.append(analysis_dict)

                # Upsert PaperAnalysis record
                existing_analysis = (
                    db.query(PaperAnalysis)
                    .filter(PaperAnalysis.paper_id == paper.id)
                    .first()
                )

                if existing_analysis:
                    existing_analysis.total_marks = analysis_dict.get("total_marks", 100.0)
                    existing_analysis.duration_minutes = analysis_dict.get("duration_minutes", 180)
                    existing_analysis.section_structure = analysis_dict.get("section_structure", [])
                    existing_analysis.questions_data = analysis_dict.get("questions", [])
                    existing_analysis.summary = analysis_dict.get("summary", "")
                    existing_analysis.analyzed_at = datetime.utcnow()
                else:
                    new_analysis = PaperAnalysis(
                        paper_id=paper.id,
                        total_marks=analysis_dict.get("total_marks", 100.0),
                        duration_minutes=analysis_dict.get("duration_minutes", 180),
                        section_structure=analysis_dict.get("section_structure", []),
                        questions_data=analysis_dict.get("questions", []),
                        summary=analysis_dict.get("summary", ""),
                        analyzed_at=datetime.utcnow(),
                    )
                    db.add(new_analysis)

                paper.status = "ANALYZED"
                db.commit()

        # Step 2: Aggregate into comprehensive UniversityPatternProfile
        update_job_status(
            task_job_id,
            status="PROCESSING",
            progress=85,
            message="Aggregating university exam patterns and computing distributions...",
        )

        aggregated_profile = aggregate_pattern_profile(
            analyses=analyses_data,
            subject=subject,
            university=university,
        )

        with get_task_db_session() as db:
            profile = (
                db.query(UniversityPatternProfile)
                .filter(
                    UniversityPatternProfile.teacher_id == teacher_id,
                    UniversityPatternProfile.subject == subject,
                    UniversityPatternProfile.university == university,
                )
                .first()
            )

            if profile:
                profile.paper_count = len(paper_ids)
                profile.paper_ids = paper_ids
                profile.profile_data = aggregated_profile
                profile.updated_at = datetime.utcnow()
            else:
                profile = UniversityPatternProfile(
                    teacher_id=teacher_id,
                    subject=subject,
                    university=university,
                    paper_count=len(paper_ids),
                    paper_ids=paper_ids,
                    profile_data=aggregated_profile,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow(),
                )
                db.add(profile)

            db.commit()
            db.refresh(profile)
            profile_id = profile.id

        # Step 3: Complete Job
        update_job_status(
            task_job_id,
            status="COMPLETED",
            progress=100,
            message=f"University pattern analysis completed for {university} ({subject})!",
            result_metadata={
                "profile_id": profile_id,
                "subject": subject,
                "university": university,
                "paper_count": len(paper_ids),
            },
        )

        logger.info(
            "Pattern analysis completed successfully | job_id=%s | profile_id=%s",
            task_job_id,
            profile_id,
        )
        return {"status": "COMPLETED", "profile_id": profile_id}

    except RETRYABLE_ERRORS as e:
        if self.request.retries < self.max_retries:
            logger.warning("Transient error in pattern analysis job %s, retrying: %s", task_job_id, e)
            update_job_status(task_job_id, status="PROCESSING", message="Transient error, retrying...")
            raise
        _fail_pattern_job(task_job_id, paper_ids, teacher_id, e)
        raise

    except Exception as e:
        _fail_pattern_job(task_job_id, paper_ids, teacher_id, e)
        raise


def _fail_pattern_job(task_job_id: int, paper_ids: List[int], teacher_id: int, e: Exception) -> None:
    logger.error("Pattern analysis failed for job %s: %s", task_job_id, e, exc_info=True)
    try:
        with get_task_db_session() as db:
            (
                db.query(PreviousPaper)
                .filter(
                    PreviousPaper.id.in_(paper_ids),
                    PreviousPaper.teacher_id == teacher_id,
                    PreviousPaper.status == "ANALYZING",
                )
                .update({PreviousPaper.status: "FAILED"}, synchronize_session=False)
            )
    except Exception:
        logger.exception("Could not mark papers FAILED for job %s", task_job_id)
    update_job_status(
        task_job_id,
        status="FAILED",
        progress=0,
        message="Pattern analysis failed.",
        error=str(e),
    )
