import time
import logging
from datetime import datetime
from types import SimpleNamespace
from tasks.celery_app import celery_app
from tasks.helpers import update_job_status
from api.database import get_task_db_session
from api.models import Submission, Exam
from evaluation.grading import grade_submission

logger = logging.getLogger("eval_app.tasks.evaluation")


@celery_app.task(
    bind=True,
    name="tasks.evaluation_tasks.evaluate_submission_task",
    autoretry_for=(ConnectionError, TimeoutError),
    max_retries=2,
    retry_backoff=True,
)
def evaluate_submission_task(self, task_job_id: int, submission_id: int) -> dict:
    """Asynchronously evaluate a student submission via Celery background worker.

    Args:
        task_job_id: The database TaskJob ID for progress tracking.
        submission_id: The Submission ID to evaluate.

    Returns:
        Summary dict containing score, percentage, and evaluation status.
    """
    start_time = time.time()
    celery_task_id = self.request.id
    logger.info(f"Starting async evaluation | task_job_id={task_job_id} | submission_id={submission_id}")

    update_job_status(
        task_job_id=task_job_id,
        celery_task_id=celery_task_id,
        status="PROCESSING",
        progress=10,
        message="Loading submission data...",
    )

    # Phase 1: read a plain snapshot, then release the DB connection. Grading can make
    # slow LLM calls and must not hold a pooled session open while it waits.
    with get_task_db_session() as db:
        submission = db.query(Submission).filter(Submission.id == submission_id).first()
        if not submission:
            err_msg = f"Submission id={submission_id} not found."
            logger.error(err_msg)
            update_job_status(task_job_id=task_job_id, status="FAILED", progress=0, error=err_msg)
            raise ValueError(err_msg)

        exam = db.query(Exam).filter(Exam.id == submission.exam_id).first()
        if not exam:
            err_msg = f"Exam id={submission.exam_id} not found."
            logger.error(err_msg)
            update_job_status(task_job_id=task_job_id, status="FAILED", progress=0, error=err_msg)
            raise ValueError(err_msg)

        exam_snapshot = SimpleNamespace(
            id=exam.id,
            evaluation_strictness=exam.evaluation_strictness,
            collection_name=exam.collection_name,
        )
        questions = [
            SimpleNamespace(
                id=q.id,
                question_number=q.question_number,
                question_type=q.question_type,
                question_text=q.question_text,
                options=q.options,
                correct_answer=q.correct_answer,
                marks=q.marks,
            )
            for q in exam.questions
        ]
        answers = dict(submission.answers or {})

    total_questions = len(questions)
    update_job_status(
        task_job_id=task_job_id,
        status="PROCESSING",
        progress=25,
        message=f"Evaluating {total_questions} questions...",
    )

    def _report(done, total):
        update_job_status(task_job_id=task_job_id, progress=int(25 + (done / total) * 65))

    evaluations, total_score = grade_submission(
        exam_snapshot, answers, questions=questions, on_progress=_report
    )

    # Phase 2: short write transaction.
    with get_task_db_session() as db:
        submission = db.query(Submission).filter(Submission.id == submission_id).first()
        if not submission:
            err_msg = f"Submission id={submission_id} was deleted during evaluation."
            update_job_status(task_job_id=task_job_id, status="FAILED", progress=0, error=err_msg)
            raise ValueError(err_msg)
        submission.total_score = total_score
        submission.status = "evaluated"
        submission.evaluations = evaluations
        submission.evaluated_at = datetime.utcnow()

    elapsed = round(time.time() - start_time, 2)
    meta = {
        "submission_id": submission_id,
        "exam_id": exam_snapshot.id,
        "total_score": total_score,
        "questions_evaluated": total_questions,
        "duration_seconds": elapsed,
    }

    update_job_status(
        task_job_id=task_job_id,
        status="COMPLETED",
        progress=100,
        message="Submission evaluation completed successfully",
        result_metadata=meta,
    )

    return {"status": "COMPLETED", "result_metadata": meta}
