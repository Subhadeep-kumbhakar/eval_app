# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

An AI-powered exam platform. Teachers upload course PDFs, Gemini generates question papers, and student submissions are graded automatically. Grading uses exact match for MCQs, fuzzy match for fill-in-the-blanks, and embeddings plus an LLM rubric for subjective answers, with easy/medium/hard strictness levels.

The app is **FastAPI (`api/`) + Celery (`tasks/`) + React/Vite (`frontend/`)**. The original Streamlit app has been removed; `config/settings.py` only holds chunking, Chroma, embedding and strictness settings. `eval_app.db` is a leftover legacy database.

## Commands

Windows dev environment (Python 3.10+; Docker uses 3.11).

```powershell
pip install -r requirements.txt
cd frontend; npm install

# All services in separate windows (Redis, Celery, FastAPI :8000, Vite :5173)
.\start_app.bat                 # add --backend-only to skip Vite

# Individually
redis_bin\redis-server.exe redis_bin\redis.windows.conf   # or: wsl -u root service redis-server start
python -m celery -A tasks.celery_app worker --loglevel=info --pool=solo   # --pool=solo is REQUIRED on Windows
python -m uvicorn api.main:app --reload --port 8000                       # Swagger at /docs
cd frontend; npm run dev        # npm run build for production bundle

# Tests (no Redis/Celery worker needed: conftest forces eager Celery + a temp SQLite DB)
pytest tests/ -v
pytest tests/test_question_validator.py -v
pytest tests/test_tasks_api.py::test_name -v

# Production stack (Postgres, Redis, FastAPI, Celery, frontend, nginx)
docker compose -f docker-compose.prod.yml up -d --build
```

Frontend checks (run from `frontend/`): `npm run typecheck` (tsc, `allowJs`), `npm run lint` (ESLint), `npm run check` (typecheck + lint + build). There is no Python linter or formatter configured.

## Architecture

### Request → background task → polling
Slow work (PDF extraction, embeddings, AI exam generation, previous-paper pattern analysis) never runs inside the HTTP request. The flow is:
1. The router saves the upload through `storage/local.py` (`default_storage`, rooted at `STORAGE_DIR`) and creates a `TaskJob` row with status QUEUED.
2. It calls `<task>.delay(task_job_id, ...)` and returns `202 {task_id}` straight away.
3. The Celery task reports progress with `tasks/helpers.update_job_status(...)`, which opens its own session through `api.database.get_task_db_session()`. Tasks must never reuse a FastAPI request session.
4. The frontend polls `GET /tasks/{task_id}` and reads `result_metadata`.

A new task module must be added to `include=[...]` in `tasks/celery_app.py` or the worker will not register it.

Submission grading runs **synchronously** inside the request (`api/services/submission_service.py`). Both it and `tasks/evaluation_tasks.py` call `evaluation/grading.grade_submission`, the single entry point that routes each question to the MCQ, fill or subjective grader. Students must call `POST /submissions/start/{exam_id}` before submitting; that creates an `ExamAttempt`, which enforces `duration_minutes` and `max_attempts`.

### Routers and services
Routers in `api/routers/` are thin. They parse the request and call a function in `api/services/*`. Services hold the business logic and raise `ServiceError` subclasses from `api/services/errors.py` (`NotFound`, `Forbidden`, `Conflict`, and others). A handler in `api/main.py` maps those to HTTP responses, so services never import FastAPI's `HTTPException`. Background jobs are created and dispatched through `api/services/task_dispatch.py`. List endpoints take the shared `skip`/`limit` dependency from `api/pagination.py`. Each request gets an `X-Request-ID`, and `api/logging_config.py` adds it to log lines.

### AI exam generation pipeline (`tasks/exam_tasks.generate_ai_exam_task`)
`POST /exams/generate-ai` runs these steps in order:
1. `pdf_processing/multimodal_extractor` (PyMuPDF): text plus tables, diagrams, equations and code.
2. Optionally, a `UniversityPatternProfile` built from past papers.
3. `generation/gemini_generator.generate_exam_from_text`.
4. `generation/question_validator.validate_and_refine_exam_questions`: dedup, rule checks, and Gemini validation/regeneration.
5. The task writes the `Exam` and `Question` rows.

Teachers can describe requirements in free text. `generation/requirement_parser` turns that text into a `blueprint` JSON (`POST /exams/requirements/parse`), and `generate-ai` uses the blueprint.

Pattern analysis (`/patterns/*` → `tasks/pattern_tasks`) parses uploaded previous-year papers into `PaperAnalysis` rows and combines them into a `UniversityPatternProfile`.

### LLM usage and fallbacks
Every LLM call uses the `google.genai` client, which reads `GEMINI_API_KEY` (or `GOOGLE_API_KEY`). Each Gemini module also has a deterministic or rule-based fallback for when the key is missing or the call fails. Examples: `generate_deterministic_fallback_questions`, `rule_based_paper_parser`, `rule_based_fallback_parser`, and the semantic-only fallback in `subjective_evaluator`. Tests depend on these fallbacks, so keep them working when you change the Gemini paths. Client setup and model choice are centralized in `generation/llm_client.py`: `get_client()` and `candidate_models()`. `GEMINI_MODEL` sets the primary model and `GEMINI_CANDIDATE_MODELS` sets the comma-separated fallback list. Use it rather than building a `genai.Client` in a new module. Output from the template fallback is marked with `FALLBACK_SOURCE` and `is_fallback_question` (see `generation/gemini_generator.py`).

RAG (`rag/`): sentence-transformers `all-MiniLM-L6-v2` embeddings stored in ChromaDB under `chroma_db/`, one collection per exam.

### Database
- `api/database.py`: `DATABASE_URL` defaults to `sqlite:///eval_app_v2.db` at the repo root. Production uses Postgres, and `postgres://` URLs are normalized automatically.
- There is **no Alembic**. On startup, the FastAPI lifespan calls `api/migrations.init_database()`. That runs `create_all` and then the `ALTER TABLE ... ADD COLUMN` entries in `COLUMN_MIGRATIONS`. When you add a column to an existing table in `api/models.py`, add a matching entry there.
- `eval_app_v2.db` is the live dev database and is tracked in git, so avoid committing incidental changes to it.

### Auth
JWT (HS256, `JWT_SECRET`, valid for 1 day) is issued from `/auth/*`. The token payload holds `sub` (the user id), `role` (`teacher` or `student`) and `email`. `api/security.get_current_user` decodes it. Routers enforce role and ownership checks: teachers own exams and classes, and students see exams only through `Enrollment` → `ExamAssignment` (covered by `tests/test_class_exam_access_control.py`).

### Frontend
React 18 + Vite + Tailwind + react-router-dom 6. Logged-in pages live under `/app/*` so they never collide with the proxied API prefixes: `/app/<view>`, `/app/exams/:id`, and `/app/exams/:id/take` (full-screen). Path helpers and the nav for each role are in `components/shell/nav.js`. `AppShell.jsx` reads the view from the URL and gates it by the role in localStorage (`eval_token`, `eval_role`). Large pages are split into subfolders (`create-exam/`, `class-management/`, `university-pattern/`, `shell/`). All HTTP calls go through `frontend/src/api.ts` (axios plus a bearer-token interceptor). Prefer its typed methods (`listExams`, `startAttempt`, `submitAnswers`, `getTask`, ...), whose types are in `src/types.ts`, over the generic `get`/`post`. New files can be `.ts`/`.tsx`. Its base URL logic: on port 5173 it targets `http://localhost:8000` directly; behind nginx on port 80/443 it uses same-origin relative paths. `vite.config.js` also proxies the API prefixes. **A new backend router prefix must be added to the Vite proxy list and to the `location ~ ^/(auth|exams|...)` regex in `nginx/nginx.conf`.** Math rendering uses KaTeX through `MathText.jsx`.

### Tests
`tests/conftest.py` does three things:
- Patches `api.database.engine` and `SessionLocal` to point at `uploads/test_eval.db` before the app loads.
- Sets `task_always_eager=True` so Celery tasks run inline.
- Provides the `client` (TestClient with `get_db` overridden), `db_session` and `teacher_auth_headers` fixtures.

`conftest.py` sets `DATABASE_URL` before any `api` import and refuses to run against the dev database. Regression tests for the handbook bug fixes are in `tests/test_bug_fixes.py`.
