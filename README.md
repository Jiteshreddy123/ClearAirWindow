# Clear Air Window — Campus Cricket Winter Smog Planner

Built for **Winter Hacks (Dec 17–20, 2026)** using **AWS Strands Agents** (zero AWS Cloud billing or IoT hardware required).

## The Problem & Hard Part

During winter smog spells, a campus cricket captain needs to decide **where** and **when** to hold practice. A naive AQI comparison fails when:
- **Ground A** has a monitoring station **0.4 km away** that reported **12 minutes ago** (`HIGH` confidence), while
- **Ground B** shows a lower raw AQI, **but** its nearest station is **11.4 km away** and last reported **4h 50m ago** (`LOW` confidence — before evening temperature inversion).

**Clear Air Window** solves this with:
1. **Live Air Quality Ingestion:** Fetches hourly `US AQI`, `PM2.5`, and `PM10` from the free, no-key **Open-Meteo Air Quality API** (with automatic winter-smog curve fallback if offline).
2. **Spatial-Temporal Confidence Scoring (Python):** Decays confidence by station distance (`km`) and staleness (`minutes`), widens the uncertainty range (`estimated_aqi_low`–`estimated_aqi_high`), and computes an **effective risk score** so stale distant readings don't mislead the captain.
3. **2-Hour Daylight Practice Window Finder:** Scans `06:00`–`19:00` hourly forecasts to pick the cleanest 2-hour block.
4. **AWS Strands Multi-Agent Practice Advisor (`strands-agents`):**
   - `CaptainAdvisorAgent` (Orchestrator)
   - `StationConfidenceAgent` (`inspect_station_reliability` tool)
   - `PracticeWindowAgent` (`evaluate_practice_windows` tool)

---

## Tech Stack (Zero Filler, Zero AWS Billing)

- **Frontend:** Next.js 16, TypeScript, Tailwind CSS
- **Backend:** FastAPI, Python 3.13, SQLite (`backend/data/clearair.db`)
- **Open-Source AWS Tool:** **AWS Strands Agents (`strands-agents`)** + Gemini (`gemini-3.5-flash-lite`) or deterministic fallback

---

## Run Locally (PowerShell)

1. Paste your Gemini API key into `.env` (`LLM_API_KEY=...`).
2. **Terminal 1 (Backend):**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
   ```
3. **Terminal 2 (Frontend):**
   ```powershell
   cd frontend
   npm run dev
   ```
Open **http://localhost:3000**.
