import logging
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import api.models  # noqa: F401  (registers all SQLAlchemy models)
from api.routers import auth, exams, submission, tasks, classes, patterns

from api.logging_config import configure_logging, request_id_var

configure_logging()
logger = logging.getLogger("eval_app.api")

from api.migrations import init_database
from api.services.errors import ServiceError

@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Schema setup runs at startup, not at import, so importing the app
    # (for tests, scripts or Celery) never touches a database.
    init_database()
    yield


app = FastAPI(
    title="Student-Teacher Evaluation API",
    version="2.0.0",
    swagger_ui_parameters={"persistAuthorization": True},
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(ServiceError)
async def service_error_handler(_request: Request, exc: ServiceError):
    """Turn domain errors from api.services into the usual {"detail": ...} responses."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=exc.headers)


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """Tag every log line of a request with an ID and echo it back as X-Request-ID."""
    rid = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    token = request_id_var.set(rid)
    try:
        response = await call_next(request)
    finally:
        request_id_var.reset(token)
    response.headers["X-Request-ID"] = rid
    return response


app.include_router(auth.router)
app.include_router(classes.router)
app.include_router(exams.router)
app.include_router(exams.student_exams_router)
app.include_router(submission.router)
app.include_router(tasks.router)
app.include_router(patterns.router)


@app.get("/")
def root():
    return {"status": "running", "message": "eval_app API is active and loaded"}


@app.get("/health")
def health():
    return {"status": "healthy", "service": "fastapi"}