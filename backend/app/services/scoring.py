"""Deterministic spatial-temporal confidence & practice-window scoring.

Solves the core "hard part" of Clear Air Window:
A nearby fresh sensor (e.g. 0.4 km, 12m old) gives high certainty, while a
distant stale sensor (e.g. 11.4 km, 4.8h old) can look artificially clean
before winter inversion spikes—so we widen its uncertainty band and penalize
its effective risk score instead of blindly picking the lowest raw AQI.
"""

from app.models import AirRiskTier, ConfidenceTier, HourlySlot, PracticeWindow


def classify_aqi_risk(aqi: float) -> AirRiskTier:
    """Map US AQI value to a clear cricket practice risk tier."""
    if aqi <= 50:
        return "good"
    if aqi <= 100:
        return "moderate"
    if aqi <= 150:
        return "sensitive_caution"
    if aqi <= 200:
        return "unhealthy"
    return "hazardous"


def format_staleness(minutes: int) -> str:
    """Format reading age into a clean human label."""
    if minutes < 60:
        return f"{minutes}m ago"
    hours = minutes // 60
    rem = minutes % 60
    return f"{hours}h {rem}m ago" if rem else f"{hours}h ago"


def compute_confidence(distance_km: float, staleness_minutes: int) -> tuple[int, ConfidenceTier]:
    """Compute 0-100 confidence score from station distance and reading age."""
    distance_factor = max(0.20, 1.0 - (distance_km / 14.0))
    freshness_factor = max(0.15, 1.0 - (staleness_minutes / 360.0))
    score = round((0.45 * distance_factor + 0.55 * freshness_factor) * 100)
    score = max(10, min(99, score))

    if score >= 75:
        tier: ConfidenceTier = "high"
    elif score >= 45:
        tier = "medium"
    else:
        tier = "low"
    return score, tier


def compute_uncertainty_band(reported_aqi: int, confidence_score: int) -> tuple[int, int]:
    """Compute uncertainty bounds around raw AQI based on confidence loss."""
    uncertainty_pct = (100 - confidence_score) / 100.0 * 0.55
    low = max(10, round(reported_aqi * (1.0 - uncertainty_pct)))
    high = round(reported_aqi * (1.0 + uncertainty_pct))
    return low, high


def compute_effective_risk_score(
    reported_aqi: int,
    confidence_score: int,
    estimated_aqi_high: int,
) -> float:
    """Blend reported AQI with upper uncertainty bound + unverified-data penalty.

    Prevents a stale/distant reading with an artificially low raw AQI from
    outranking a fresh nearby sensor whose smog reading is verified.
    """
    weight = confidence_score / 100.0
    uncertainty_penalty = (100 - confidence_score) * 0.55
    return round(
        weight * reported_aqi + (1.0 - weight) * estimated_aqi_high + uncertainty_penalty,
        1,
    )


def find_best_practice_window(slots: list[HourlySlot]) -> PracticeWindow | None:
    """Find the lowest-AQI 2-hour daylight practice window (06:00 to 19:00)."""
    daylight = [s for s in slots if "06:00" <= s.hour_label <= "19:00"]
    if len(daylight) < 2:
        return None

    best_pair: tuple[HourlySlot, HourlySlot] | None = None
    best_avg = float("inf")
    for first, second in zip(daylight, daylight[1:]):
        avg = (first.us_aqi + second.us_aqi) / 2.0
        if avg < best_avg:
            best_avg = avg
            best_pair = (first, second)

    if best_pair is None:
        return None

    s1, s2 = best_pair
    end_hour_num = int(s2.hour_label.split(":")[0]) + 1
    return PracticeWindow(
        start_hour=s1.hour_label,
        end_hour=f"{end_hour_num:02d}:00",
        avg_aqi=round(best_avg, 1),
        max_aqi=max(s1.us_aqi, s2.us_aqi),
        risk_tier=classify_aqi_risk(best_avg),
    )


def build_reliability_warning(
    station_name: str,
    distance_km: float,
    staleness_minutes: int,
    confidence_tier: ConfidenceTier,
) -> str | None:
    """Produce a plain-English warning when a station is distant or stale."""
    if confidence_tier == "high":
        return None
    reasons: list[str] = []
    if distance_km >= 3.0:
        reasons.append(f"{distance_km:.1f} km away")
    if staleness_minutes >= 60:
        reasons.append(f"last reported {format_staleness(staleness_minutes)}")
    detail = " and ".join(reasons) or "limited coverage"
    return (
        f"{confidence_tier.upper()} confidence: {station_name} is {detail}. "
        "Actual smog at the pitch may be significantly higher."
    )
