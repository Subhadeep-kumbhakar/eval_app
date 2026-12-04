"""Previous-year papers and university pattern profiles."""
import logging
from typing import List, Optional

from sqlalchemy.orm import Session

from api.models import PaperAnalysis, PreviousPaper, Teacher, TaskJob, UniversityPatternProfile
from api.pagination import Page
from api.services import task_dispatch
from api.services.errors import BadRequest, NotFound
from api.services.exam_service import save_pdf_upload
from storage.local import default_storage
from tasks.pattern_tasks import analyze_papers_task

logger = logging.getLogger("eval_app.services.patterns")


def get_teacher(db: Session, current_user: dict) -> Teacher:
    teacher = db.query(Teacher).filter(Teacher.id == current_user.get("id")).first()
    if not teacher:
        raise NotFound("Teacher profile not found")
    return teacher


def upload_paper(db: Session, teacher: Teacher, filename: Optional[str], file_bytes: bytes,
                 subject: str, university: str, title: Optional[str], semester: Optional[str],
                 year: Optional[int], exam_type: Optional[str]) -> PreviousPaper:
    filename, stored_path = save_pdf_upload(filename, file_bytes, default_name="previous_paper.pdf")
    paper_title = title.strip() if (title and title.strip()) else f"{university} - {subject} ({year or 'Exam'})"
    paper = PreviousPaper(
        teacher_id=teacher.id,
        title=paper_title,
        subject=subject.strip(),
        university=university.strip(),
        semester=semester.strip() if semester else None,
        year=year,
        exam_type=exam_type.strip() if exam_type else "Final",
        filename=filename,
        file_path=stored_path,
        status="UPLOADED",
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)
    logger.info("Previous paper uploaded | id=%s | teacher=%s", paper.id, teacher.id)
    return paper


def list_papers(db: Session, teacher: Teacher, subject: Optional[str], university: Optional[str],
                page: Page) -> List[PreviousPaper]:
    query = db.query(PreviousPaper).filter(PreviousPaper.teacher_id == teacher.id)
    if subject:
        query = query.filter(PreviousPaper.subject.ilike(f"%{subject.strip()}%"))
    if university:
        query = query.filter(PreviousPaper.university.ilike(f"%{university.strip()}%"))
    return query.order_by(PreviousPaper.created_at.desc()).offset(page.skip).limit(page.limit).all()


def _owned_paper(db: Session, teacher: Teacher, paper_id: int, detail: str) -> PreviousPaper:
    paper = (
        db.query(PreviousPaper)
        .filter(PreviousPaper.id == paper_id, PreviousPaper.teacher_id == teacher.id)
        .first()
    )
    if not paper:
        raise NotFound(detail)
    return paper


def delete_paper(db: Session, teacher: Teacher, paper_id: int) -> None:
    paper = _owned_paper(db, teacher, paper_id, "Previous paper not found or access denied")
    try:
        default_storage.delete_file(paper.file_path)
    except Exception as e:
        logger.warning("Could not remove physical file %s: %s", paper.file_path, e)
    db.delete(paper)
    db.commit()


def start_analysis(db: Session, teacher: Teacher, subject: str, university: str,
                   paper_ids: Optional[List[int]]) -> TaskJob:
    query = db.query(PreviousPaper).filter(
        PreviousPaper.teacher_id == teacher.id,
        PreviousPaper.subject.ilike(subject.strip()),
        PreviousPaper.university.ilike(university.strip()),
    )
    if paper_ids:
        query = query.filter(PreviousPaper.id.in_(paper_ids))
    target_ids = [p.id for p in query.all()]
    if not target_ids:
        raise BadRequest(
            f"No papers found for subject '{subject}' and university '{university}'. Please upload papers first."
        )
    job = task_dispatch.create_job(
        db, "paper_pattern_analysis", f"Queued pattern analysis for {len(target_ids)} paper(s)...",
        {"subject": subject, "university": university, "paper_ids": target_ids, "paper_count": len(target_ids)},
    )
    return task_dispatch.dispatch(
        db, job, analyze_papers_task,
        paper_ids=target_ids, teacher_id=teacher.id, subject=subject, university=university,
    )


def list_profiles(db: Session, teacher: Teacher, subject: Optional[str], university: Optional[str],
                  page: Page) -> List[UniversityPatternProfile]:
    query = db.query(UniversityPatternProfile).filter(UniversityPatternProfile.teacher_id == teacher.id)
    if subject:
        query = query.filter(UniversityPatternProfile.subject.ilike(f"%{subject.strip()}%"))
    if university:
        query = query.filter(UniversityPatternProfile.university.ilike(f"%{university.strip()}%"))
    return query.order_by(UniversityPatternProfile.updated_at.desc()).offset(page.skip).limit(page.limit).all()


def get_profile(db: Session, teacher: Teacher, profile_id: int) -> UniversityPatternProfile:
    profile = (
        db.query(UniversityPatternProfile)
        .filter(UniversityPatternProfile.id == profile_id, UniversityPatternProfile.teacher_id == teacher.id)
        .first()
    )
    if not profile:
        raise NotFound("University pattern profile not found or access denied")
    return profile


def get_paper_analysis(db: Session, teacher: Teacher, paper_id: int) -> PaperAnalysis:
    paper = _owned_paper(db, teacher, paper_id, "Paper not found or access denied")
    analysis = db.query(PaperAnalysis).filter(PaperAnalysis.paper_id == paper.id).first()
    if not analysis:
        raise NotFound("Analysis not found for this paper yet")
    return analysis
