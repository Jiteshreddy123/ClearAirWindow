"""FastAPI entrypoint for Clear Air Window."""

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.agents.advisor import generate_practice_advice
from app.agents.schemas import PracticeAdviceRequest, PracticeAdviceResponse
from app.config import get_settings
from app.models import (
    CaptainNote,
    CaptainNoteCreate,
    GroundCreate,
    GroundEvaluation,
    GroundRecord,
)
from app.services.evaluator import evaluate_all_grounds
from app.services.storage import get_ground_store

startup_settings = get_settings()

app = FastAPI(
    title=startup_settings.app_name,
    version="1.0.0",
    description="Clear Air Window: Winter smog cricket practice planner using confidence-weighted AQI & Strands Agents.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=startup_settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict[str, str]:
    settings = get_settings()
    return {
        "status": "ok",
        "service": "clear-air-window-api",
        "llm_provider": settings.llm_provider,
        "storage": "sqlite",
    }


@app.get("/api/grounds", response_model=list[GroundEvaluation])
def list_evaluated_grounds(
    stale_trap: bool = Query(default=False),
) -> list[GroundEvaluation]:
    """Return all campus grounds with live/fallback AQI, confidence score, and best 2-hr window."""
    return evaluate_all_grounds(get_settings(), stale_trap_mode=stale_trap)


@app.post("/api/grounds", response_model=GroundRecord, status_code=201)
def add_ground(payload: GroundCreate) -> GroundRecord:
    """Register a custom campus cricket ground in SQLite."""
    return get_ground_store(get_settings()).create_ground(payload)


@app.get("/api/notes", response_model=list[CaptainNote])
def list_captain_notes() -> list[CaptainNote]:
    """List recent captain smog/visibility observations."""
    return get_ground_store(get_settings()).list_notes()


@app.post("/api/notes", response_model=CaptainNote, status_code=201)
def add_captain_note(payload: CaptainNoteCreate) -> CaptainNote:
    """Save a quick captain observation on ground conditions."""
    return get_ground_store(get_settings()).create_note(payload)


@app.post("/api/advisor/recommend", response_model=PracticeAdviceResponse)
def recommend_practice(
    payload: PracticeAdviceRequest | None = None,
) -> PracticeAdviceResponse:
    """Invoke the Strands multi-agent Practice Advisor."""
    request = payload or PracticeAdviceRequest()
    return generate_practice_advice(
        question=request.question,
        stale_trap_mode=request.stale_trap_mode,
        settings=get_settings(),
    )
