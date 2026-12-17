"""Evaluates all registered grounds by combining live AQI with spatial/temporal confidence."""

from app.config import Settings
from app.models import GroundEvaluation
from app.services.air_quality_service import fetch_ground_air_quality
from app.services.scoring import (
    build_reliability_warning,
    classify_aqi_risk,
    compute_confidence,
    compute_effective_risk_score,
    compute_uncertainty_band,
    find_best_practice_window,
    format_staleness,
)
from app.services.storage import get_ground_store


def evaluate_all_grounds(
    settings: Settings, stale_trap_mode: bool = False
) -> list[GroundEvaluation]:
    """Fetch air quality for every ground and score confidence + practice windows."""
    grounds = get_ground_store(settings).list_grounds()
    evaluations: list[GroundEvaluation] = []

    for g in grounds:
        source, reported_aqi, pm2_5, pm10, slots = fetch_ground_air_quality(
            latitude=g.latitude,
            longitude=g.longitude,
            stale_trap_mode=stale_trap_mode,
            distance_km=g.station_distance_km,
            staleness_minutes=g.staleness_minutes,
        )
        conf_score, conf_tier = compute_confidence(
            g.station_distance_km, g.staleness_minutes
        )
        aqi_low, aqi_high = compute_uncertainty_band(reported_aqi, conf_score)
        effective_risk = compute_effective_risk_score(
            reported_aqi, conf_score, aqi_high
        )
        best_window = find_best_practice_window(slots)
        warning = build_reliability_warning(
            g.station_name, g.station_distance_km, g.staleness_minutes, conf_tier
        )

        evaluations.append(
            GroundEvaluation(
                ground_id=g.ground_id,
                name=g.name,
                city=g.city,
                station_name=g.station_name,
                station_distance_km=g.station_distance_km,
                staleness_minutes=g.staleness_minutes,
                last_reported_label=format_staleness(g.staleness_minutes),
                data_source=source,  # type: ignore[arg-type]
                reported_aqi=reported_aqi,
                pm2_5=pm2_5,
                pm10=pm10,
                confidence_score=conf_score,
                confidence_tier=conf_tier,
                estimated_aqi_low=aqi_low,
                estimated_aqi_high=aqi_high,
                effective_risk_score=effective_risk,
                risk_tier=classify_aqi_risk(effective_risk),
                reliability_warning=warning,
                best_window=best_window,
                hourly_slots=slots,
            )
        )

    return sorted(evaluations, key=lambda item: item.effective_risk_score)
