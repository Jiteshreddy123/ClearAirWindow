"""Live Open-Meteo Air Quality API client with resilient winter-smog fallback."""

import logging
from datetime import datetime
import httpx

from app.models import HourlySlot
from app.services.scoring import classify_aqi_risk

logger = logging.getLogger("clearair.air_quality")

OPEN_METEO_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def _fallback_winter_curve(base_aqi: int) -> tuple[int, float, float, list[HourlySlot]]:
    """Realistic North-Indian winter smog diurnal profile if offline.

    Peaks during morning (06-09) and evening (18-21) temperature inversions,
    with a cleaner afternoon window (13-16).
    """
    multipliers = {
        6: 1.25, 7: 1.32, 8: 1.28, 9: 1.15, 10: 1.00, 11: 0.90,
        12: 0.80, 13: 0.72, 14: 0.68, 15: 0.70, 16: 0.78,
        17: 0.95, 18: 1.18, 19: 1.34,
    }
    slots: list[HourlySlot] = []
    for hour in range(6, 20):
        aqi = max(25, round(base_aqi * multipliers[hour]))
        pm2_5 = round(aqi * 0.58, 1)
        slots.append(
            HourlySlot(
                hour_label=f"{hour:02d}:00",
                us_aqi=aqi,
                pm2_5=pm2_5,
                risk_tier=classify_aqi_risk(aqi),
            )
        )
    current_hour = datetime.now().hour
    matched = next((s for s in slots if s.hour_label == f"{current_hour:02d}:00"), slots[4])
    return matched.us_aqi, matched.pm2_5, round(matched.pm2_5 * 1.65, 1), slots


def fetch_ground_air_quality(
    latitude: float,
    longitude: float,
    stale_trap_mode: bool = False,
    distance_km: float = 1.0,
    staleness_minutes: int = 15,
) -> tuple[str, int, float, float, list[HourlySlot]]:
    """Fetch live hourly US AQI, PM2.5, and PM10 from Open-Meteo (zero API key).

    When `stale_trap_mode` is True and a station is stale (> 120m), intentionally
    models the classic "5-hour-old midday reading looked clean" trap so captains
    can demonstrate how confidence scoring prevents bad decisions.
    """
    try:
        resp = httpx.get(
            OPEN_METEO_URL,
            params={
                "latitude": latitude,
                "longitude": longitude,
                "hourly": "pm10,pm2_5,us_aqi",
                "timezone": "auto",
                "forecast_days": 1,
            },
            timeout=5.0,
        )
        resp.raise_for_status()
        hourly = resp.json().get("hourly", {})
        times = hourly.get("time", [])
        aqis = hourly.get("us_aqi", [])
        pm25s = hourly.get("pm2_5", [])
        pm10s = hourly.get("pm10", [])

        slots: list[HourlySlot] = []
        for ts, aqi, pm25 in zip(times, aqis, pm25s):
            if aqi is None or pm25 is None:
                continue
            hour_str = ts.split("T")[1][:5]
            if "06:00" <= hour_str <= "19:00":
                slots.append(
                    HourlySlot(
                        hour_label=hour_str,
                        us_aqi=int(round(aqi)),
                        pm2_5=round(float(pm25), 1),
                        risk_tier=classify_aqi_risk(float(aqi)),
                    )
                )

        if not slots:
            raise ValueError("Empty Open-Meteo hourly array")

        now_idx = min(max(datetime.now().hour, 0), len(aqis) - 1)
        reported_aqi = int(round(aqis[now_idx] or slots[0].us_aqi))
        pm2_5 = round(float(pm25s[now_idx] or slots[0].pm2_5), 1)
        pm10 = round(float(pm10s[now_idx] or (pm2_5 * 1.6)), 1)

        # In Stale-Trap demo mode, reflect an older midday snapshot for stale sensors
        if stale_trap_mode and staleness_minutes >= 120:
            reported_aqi = max(48, round(reported_aqi * 0.58))
            pm2_5 = round(pm2_5 * 0.58, 1)
            pm10 = round(pm10 * 0.58, 1)

        return "open_meteo_live", reported_aqi, pm2_5, pm10, slots

    except Exception as exc:
        logger.warning("Open-Meteo unavailable (%s); using winter-smog fallback.", exc)
        base = 165 if distance_km < 3.0 else 138
        if stale_trap_mode and staleness_minutes >= 120:
            base = 82
        aqi, pm25, pm10, slots = _fallback_winter_curve(base)
        return "winter_smog_fallback", aqi, pm25, pm10, slots
