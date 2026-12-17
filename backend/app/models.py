"""Pydantic models for campus cricket grounds, station confidence, and practice windows."""

from typing import Literal
from pydantic import BaseModel, Field


ConfidenceTier = Literal["high", "medium", "low"]
AirRiskTier = Literal["good", "moderate", "sensitive_caution", "unhealthy", "hazardous"]


class GroundCreate(BaseModel):
    """Input payload to register a campus cricket ground."""

    name: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=80)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    station_name: str = Field(min_length=2, max_length=100)
    station_distance_km: float = Field(ge=0.1, le=50.0)
    staleness_minutes: int = Field(ge=1, le=1440)


class GroundRecord(GroundCreate):
    """Persisted campus cricket ground with nearest monitoring station metadata."""

    ground_id: str
    created_at: str


class HourlySlot(BaseModel):
    """Hourly AQI and PM2.5 reading for the practice timeline."""

    hour_label: str  # e.g. "07:00"
    us_aqi: int
    pm2_5: float
    risk_tier: AirRiskTier


class PracticeWindow(BaseModel):
    """Best 2-hour daylight practice window for a ground."""

    start_hour: str
    end_hour: str
    avg_aqi: float
    max_aqi: int
    risk_tier: AirRiskTier


class GroundEvaluation(BaseModel):
    """Deterministic spatial + temporal evaluation for a single ground."""

    ground_id: str
    name: str
    city: str
    station_name: str
    station_distance_km: float
    staleness_minutes: int
    last_reported_label: str
    data_source: Literal["open_meteo_live", "winter_smog_fallback"]
    reported_aqi: int
    pm2_5: float
    pm10: float
    # Confidence-adjusted uncertainty band (the core Clear Air Window "hard part")
    confidence_score: int  # 0..100
    confidence_tier: ConfidenceTier
    estimated_aqi_low: int
    estimated_aqi_high: int
    effective_risk_score: float  # Penalizes low-confidence stale readings
    risk_tier: AirRiskTier
    reliability_warning: str | None
    best_window: PracticeWindow | None
    hourly_slots: list[HourlySlot]


class CaptainNoteCreate(BaseModel):
    """Short field observation logged by the cricket captain."""

    ground_id: str = Field(min_length=1)
    note: str = Field(min_length=2, max_length=400)


class CaptainNote(CaptainNoteCreate):
    """Persisted captain observation."""

    note_id: str
    created_at: str
