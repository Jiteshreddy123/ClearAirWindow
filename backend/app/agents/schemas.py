"""Pydantic schemas for Strands Practice Advisor agents and API responses."""

from typing import Literal
from pydantic import BaseModel, Field


class StationConfidenceSummary(BaseModel):
    """Structured specialist output from StationConfidenceAgent."""

    reliable_ground_ids: list[str]
    low_confidence_ground_ids: list[str]
    key_caveats: list[str]
    confidence_summary: str


class PracticeDecision(BaseModel):
    """Structured specialist output from PracticeWindowAgent."""

    recommended_ground_id: str
    recommended_ground_name: str
    recommended_time_window: str
    headline: str
    verified_reasoning: list[str]
    uncertainty_caveats: list[str]
    safety_actions: list[str]


class AgentTraceStep(BaseModel):
    """Execution audit entry for each Strands agent invoked."""

    agent_name: str
    role: str
    status: Literal["completed", "fallback"]
    duration_ms: int
    detail: str


class PracticeAdviceRequest(BaseModel):
    """Request payload from the cricket captain."""

    question: str = Field(
        default="Which ground and 2-hour window is safest for team practice today, considering sensor distance and freshness?",
        min_length=3,
        max_length=500,
    )
    stale_trap_mode: bool = False


class PracticeAdviceResponse(BaseModel):
    """Final structured recommendation returned to the Next.js dashboard."""

    question: str
    provider_used: Literal["gemini", "mock_fallback"]
    model_id: str
    fallback_reason: str | None = None
    recommended_ground_name: str
    recommended_time_window: str
    headline: str
    verified_reasoning: list[str]
    uncertainty_caveats: list[str]
    safety_actions: list[str]
    execution_trace: list[AgentTraceStep]
