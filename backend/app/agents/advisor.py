"""Strands multi-agent Practice Advisor for Clear Air Window.

Coordinates:
1. CaptainAdvisorAgent (Orchestrator)
2. StationConfidenceAgent (evaluates sensor distance, staleness, and uncertainty bands)
3. PracticeWindowAgent (selects safest ground + 2-hour window and safety guidance)
"""

import logging
import time
from typing import Any

from strands import Agent, tool

from app.agents.model_provider import build_strands_model
from app.agents.schemas import (
    AgentTraceStep,
    PracticeAdviceResponse,
    PracticeDecision,
    StationConfidenceSummary,
)
from app.config import Settings
from app.models import GroundEvaluation
from app.services.evaluator import evaluate_all_grounds
from app.services.storage import get_ground_store

logger = logging.getLogger("clearair.agents")


CONFIDENCE_SYSTEM_PROMPT = """You are the StationConfidenceAgent for a campus cricket team.
Your job is to evaluate how trustworthy each ground's air-quality reading is.

Rules:
1. ALWAYS call `inspect_station_reliability` first.
2. NEVER trust a low raw AQI without checking `station_distance_km` and `staleness_minutes`.
3. Explicitly call out distant or hours-old readings and their widened `estimated_aqi_low..estimated_aqi_high` bands."""

WINDOW_SYSTEM_PROMPT = """You are the PracticeWindowAgent helping a campus cricket captain choose where and when to practice during winter smog.

Rules:
1. ALWAYS call `evaluate_practice_windows` first.
2. Recommend the ground and 2-hour window with the best combination of clean air AND high confidence (`effective_risk_score`).
3. Keep `verified_reasoning` strictly grounded in tool numbers, and put stale/distant sensor warnings in `uncertainty_caveats`.
4. Give practical cricket safety actions (e.g. shorten high-intensity bowling spells or move indoors if AQI > 150)."""

ORCHESTRATOR_SYSTEM_PROMPT = """You are the CaptainAdvisorAgent orchestrating a cricket practice decision.
Sequence:
1. Call `run_station_confidence_agent` to audit sensor freshness and distance across grounds.
2. Call `run_practice_window_agent` using those confidence findings to pick the best ground and 2-hour window.
3. Return a crisp final summary."""


def _deterministic_fallback(
    question: str,
    evaluations: list[GroundEvaluation],
    fallback_reason: str,
    prior_trace: list[AgentTraceStep] | None = None,
) -> PracticeAdviceResponse:
    """Deterministic advisory pipeline using the exact same scored metrics."""
    trace = list(prior_trace or [])
    best = evaluations[0]
    window_str = (
        f"{best.best_window.start_hour}–{best.best_window.end_hour} "
        f"(avg AQI {best.best_window.avg_aqi})"
        if best.best_window
        else "Afternoon window (13:00–15:00)"
    )

    t0 = time.perf_counter()
    low_conf = [e for e in evaluations if e.confidence_tier != "high"]
    trace.append(
        AgentTraceStep(
            agent_name="StationConfidenceAgent",
            role="Deterministic spatial & freshness audit",
            status="fallback",
            duration_ms=int((time.perf_counter() - t0) * 1000),
            detail=f"Scored {len(evaluations)} ground(s); flagged {len(low_conf)} with medium/low sensor confidence.",
        )
    )

    t1 = time.perf_counter()
    verified_reasoning = [
        f"{e.name}: reported AQI {e.reported_aqi} (PM2.5 {e.pm2_5}), station {e.station_distance_km} km away, reported {e.last_reported_label} -> {e.confidence_tier.upper()} confidence ({e.confidence_score}%), effective risk {e.effective_risk_score}."
        for e in evaluations
    ]
    uncertainty_caveats = [
        f"{e.name}: {e.reliability_warning} Estimated range {e.estimated_aqi_low}–{e.estimated_aqi_high}."
        for e in evaluations
        if e.reliability_warning
    ] or ["All ground stations reported recently within close range."]

    safety_actions = [
        f"Schedule primary session at {best.name} during {window_str}.",
        "Check visual haze and re-poll readings 30 minutes before warm-up.",
    ]
    if best.effective_risk_score > 150:
        safety_actions.append(
            "Effective risk is >150 AQI: switch intense conditioning drills indoors or limit outdoor nets to 45 minutes."
        )
    else:
        safety_actions.append(
            "Keep players hydrated and monitor anyone with asthma or respiratory sensitivity."
        )

    trace.append(
        AgentTraceStep(
            agent_name="PracticeWindowAgent",
            role="Deterministic practice-window selector",
            status="fallback",
            duration_ms=int((time.perf_counter() - t1) * 1000),
            detail=f"Recommended {best.name} ({window_str}).",
        )
    )

    return PracticeAdviceResponse(
        question=question,
        provider_used="mock_fallback",
        model_id="deterministic-fallback",
        fallback_reason=fallback_reason,
        recommended_ground_name=best.name,
        recommended_time_window=window_str,
        headline=f"Best confidence-adjusted choice: {best.name} during {window_str}.",
        verified_reasoning=verified_reasoning,
        uncertainty_caveats=uncertainty_caveats,
        safety_actions=safety_actions,
        execution_trace=trace,
    )


def generate_practice_advice(
    question: str, stale_trap_mode: bool, settings: Settings
) -> PracticeAdviceResponse:
    """Run the 3-agent Strands advisor over live/scored ground evaluations."""
    evaluations = evaluate_all_grounds(settings, stale_trap_mode=stale_trap_mode)
    if not evaluations:
        raise RuntimeError("No cricket grounds configured in SQLite.")

    notes = get_ground_store(settings).list_notes()
    selection = build_strands_model(settings)
    if selection.model is None:
        return _deterministic_fallback(
            question=question,
            evaluations=evaluations,
            fallback_reason=selection.fallback_reason or "Mock mode active.",
        )

    model = selection.model
    trace: list[AgentTraceStep] = []
    state: dict[str, Any] = {"confidence": None, "decision": None}

    @tool
    def inspect_station_reliability() -> list[dict]:
        """Return distance, staleness, confidence score, and uncertainty band for each ground."""
        return [
            {
                "ground_id": e.ground_id,
                "name": e.name,
                "station_name": e.station_name,
                "distance_km": e.station_distance_km,
                "staleness_minutes": e.staleness_minutes,
                "last_reported": e.last_reported_label,
                "reported_aqi": e.reported_aqi,
                "confidence_score": e.confidence_score,
                "confidence_tier": e.confidence_tier,
                "estimated_aqi_range": f"{e.estimated_aqi_low}-{e.estimated_aqi_high}",
                "effective_risk_score": e.effective_risk_score,
                "reliability_warning": e.reliability_warning,
            }
            for e in evaluations
        ]

    @tool
    def evaluate_practice_windows() -> dict:
        """Return best 2-hour practice windows, hourly AQI highlights, and captain field notes."""
        return {
            "grounds": [
                {
                    "ground_id": e.ground_id,
                    "name": e.name,
                    "effective_risk_score": e.effective_risk_score,
                    "confidence_tier": e.confidence_tier,
                    "best_window": e.best_window.model_dump() if e.best_window else None,
                    "sample_hours": [
                        s.model_dump()
                        for s in e.hourly_slots
                        if s.hour_label in {"07:00", "10:00", "13:00", "15:00", "18:00"}
                    ],
                }
                for e in evaluations
            ],
            "captain_notes": [n.model_dump() for n in notes[:5]],
        }

    confidence_agent = Agent(
        name="StationConfidenceAgent",
        model=model,
        tools=[inspect_station_reliability],
        system_prompt=CONFIDENCE_SYSTEM_PROMPT,
        callback_handler=None,
    )

    window_agent = Agent(
        name="PracticeWindowAgent",
        model=model,
        tools=[evaluate_practice_windows],
        system_prompt=WINDOW_SYSTEM_PROMPT,
        callback_handler=None,
    )

    @tool
    def run_station_confidence_agent(focus: str) -> str:
        """Invoke StationConfidenceAgent to evaluate sensor reliability and staleness across grounds."""
        t0 = time.perf_counter()
        result = confidence_agent(
            f"Assess sensor reliability for this captain request: {focus}",
            structured_output_model=StationConfidenceSummary,
        )
        out = result.structured_output
        if not isinstance(out, StationConfidenceSummary):
            raise RuntimeError("StationConfidenceAgent failed structured output.")
        state["confidence"] = out
        ms = int((time.perf_counter() - t0) * 1000)
        trace.append(
            AgentTraceStep(
                agent_name="StationConfidenceAgent",
                role="Spatial & staleness confidence audit",
                status="completed",
                duration_ms=ms,
                detail=f"Reliable: {len(out.reliable_ground_ids)}, Low-confidence: {len(out.low_confidence_ground_ids)}.",
            )
        )
        return out.model_dump_json()

    @tool
    def run_practice_window_agent(captain_question: str) -> str:
        """Invoke PracticeWindowAgent using confidence findings to pick the best ground & 2-hour window."""
        t0 = time.perf_counter()
        conf_out: StationConfidenceSummary | None = state.get("confidence")
        conf_context = conf_out.model_dump_json(indent=2) if conf_out else "None"
        result = window_agent(
            f"Captain Question: {captain_question}\n\nStation Confidence Audit:\n{conf_context}",
            structured_output_model=PracticeDecision,
        )
        out = result.structured_output
        if not isinstance(out, PracticeDecision):
            raise RuntimeError("PracticeWindowAgent failed structured output.")
        state["decision"] = out
        ms = int((time.perf_counter() - t0) * 1000)
        trace.append(
            AgentTraceStep(
                agent_name="PracticeWindowAgent",
                role="Practice window & safety recommendation",
                status="completed",
                duration_ms=ms,
                detail=f"Picked {out.recommended_ground_name} ({out.recommended_time_window}).",
            )
        )
        return out.model_dump_json()

    orchestrator = Agent(
        name="CaptainAdvisorAgent",
        model=model,
        tools=[run_station_confidence_agent, run_practice_window_agent],
        system_prompt=ORCHESTRATOR_SYSTEM_PROMPT,
        callback_handler=None,
    )

    try:
        t_orch = time.perf_counter()
        orchestrator(question)
        orch_ms = int((time.perf_counter() - t_orch) * 1000)
        decision: PracticeDecision | None = state.get("decision")
        if decision is None:
            raise RuntimeError("CaptainAdvisorAgent did not invoke PracticeWindowAgent.")

        trace.insert(
            0,
            AgentTraceStep(
                agent_name="CaptainAdvisorAgent",
                role="Strands multi-agent orchestrator",
                status="completed",
                duration_ms=orch_ms,
                detail=f"Coordinated 2 specialist agents via {selection.provider_name}.",
            ),
        )

        return PracticeAdviceResponse(
            question=question,
            provider_used=selection.provider_name,  # type: ignore[arg-type]
            model_id=selection.model_id,
            fallback_reason=None,
            recommended_ground_name=decision.recommended_ground_name,
            recommended_time_window=decision.recommended_time_window,
            headline=decision.headline,
            verified_reasoning=decision.verified_reasoning,
            uncertainty_caveats=decision.uncertainty_caveats,
            safety_actions=decision.safety_actions,
            execution_trace=trace,
        )
    except Exception as exc:
        logger.warning("Strands advisor fallback triggered: %s", exc)
        return _deterministic_fallback(
            question=question,
            evaluations=evaluations,
            fallback_reason=f"LLM execution failed ({exc}); using deterministic fallback.",
            prior_trace=trace,
        )
