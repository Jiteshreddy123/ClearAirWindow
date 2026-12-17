"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import {
  AirRiskTier,
  CaptainNote,
  ConfidenceTier,
  GroundEvaluation,
  HealthStatus,
  PracticeAdviceResponse,
  createGround,
  createNote,
  fetchGrounds,
  fetchHealth,
  fetchNotes,
  requestPracticeAdvice,
} from "@/lib/api";

const CONFIDENCE_STYLE: Record<ConfidenceTier, string> = {
  high: "bg-emerald-50 text-emerald-800 border-emerald-200",
  medium: "bg-amber-50 text-amber-800 border-amber-200",
  low: "bg-rose-50 text-rose-800 border-rose-200",
};

const RISK_BAR_COLOR: Record<AirRiskTier, string> = {
  good: "bg-emerald-500",
  moderate: "bg-lime-500",
  sensitive_caution: "bg-amber-500",
  unhealthy: "bg-orange-600",
  hazardous: "bg-rose-700",
};

const DEFAULT_QUESTION =
  "Which ground and 2-hour window is safest for team practice today, considering sensor distance and freshness?";

export default function HomePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [grounds, setGrounds] = useState<GroundEvaluation[]>([]);
  const [notes, setNotes] = useState<CaptainNote[]>([]);
  const [selectedGroundId, setSelectedGroundId] = useState<string>("");
  const [staleTrap, setStaleTrap] = useState<boolean>(true);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Strands Advisor state
  const [question, setQuestion] = useState<string>(DEFAULT_QUESTION);
  const [advice, setAdvice] = useState<PracticeAdviceResponse | null>(null);
  const [adviceLoading, setAdviceLoading] = useState<boolean>(false);
  const [adviceError, setAdviceError] = useState<string | null>(null);

  // Captain observation note state
  const [noteText, setNoteText] = useState<string>("");
  const [savingNote, setSavingNote] = useState<boolean>(false);

  // Add ground form toggle
  const [showAddGround, setShowAddGround] = useState<boolean>(false);
  const [gName, setGName] = useState("");
  const [gCity, setGCity] = useState("");
  const [gLat, setGLat] = useState("28.6139");
  const [gLon, setGLon] = useState("77.2090");
  const [gStation, setGStation] = useState("");
  const [gDist, setGDist] = useState("1.5");
  const [gAge, setGAge] = useState("20");

  const loadData = useCallback(async () => {
    try {
      setError(null);
      const [h, gList, nList] = await Promise.all([
        fetchHealth(),
        fetchGrounds(staleTrap),
        fetchNotes(),
      ]);
      setHealth(h);
      setGrounds(gList);
      setNotes(nList);
      if (gList.length > 0 && !selectedGroundId) {
        setSelectedGroundId(gList[0].ground_id);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Cannot reach Clear Air Window FastAPI backend."
      );
    } finally {
      setLoading(false);
    }
  }, [staleTrap, selectedGroundId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const selectedGround =
    grounds.find((g) => g.ground_id === selectedGroundId) ?? grounds[0] ?? null;

  async function handleAskAdvisor() {
    try {
      setAdviceLoading(true);
      setAdviceError(null);
      const res = await requestPracticeAdvice(
        question.trim() || DEFAULT_QUESTION,
        staleTrap
      );
      setAdvice(res);
    } catch (err) {
      setAdviceError(
        err instanceof Error ? err.message : "Advisor request failed."
      );
    } finally {
      setAdviceLoading(false);
    }
  }

  async function handleAddNote(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!selectedGround || !noteText.trim()) return;
    try {
      setSavingNote(true);
      await createNote(selectedGround.ground_id, noteText.trim());
      setNoteText("");
      await loadData();
    } finally {
      setSavingNote(false);
    }
  }

  async function handleAddGround(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    await createGround({
      name: gName.trim(),
      city: gCity.trim(),
      latitude: Number(gLat),
      longitude: Number(gLon),
      station_name: gStation.trim(),
      station_distance_km: Number(gDist),
      staleness_minutes: Number(gAge),
    });
    setShowAddGround(false);
    setGName("");
    setGCity("");
    setGStation("");
    await loadData();
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-700 text-sm font-bold text-white">
                CA
              </span>
              <h1 className="text-xl font-semibold tracking-tight">
                Clear Air Window
              </h1>
              {health && (
                <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800">
                  API OK · {health.storage} · {health.llm_provider}
                </span>
              )}
            </div>
            <p className="mt-1 text-sm text-slate-500">
              Campus cricket winter smog planner — weighing AQI against station
              distance &amp; reading freshness.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700">
              <input
                type="checkbox"
                checked={staleTrap}
                onChange={(e) => setStaleTrap(e.target.checked)}
                className="accent-slate-900"
              />
              Stale-Sensor Trap Demo
            </label>
            <button
              type="button"
              onClick={() => setShowAddGround((v) => !v)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              {showAddGround ? "Close Form" : "+ Add Ground"}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-6 sm:px-6">
        {loading && (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
            Fetching live air-quality data and scoring station confidence...
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
            <p className="font-semibold">Backend Connection Error</p>
            <p className="mt-1">{error}</p>
          </div>
        )}

        {showAddGround && (
          <form
            onSubmit={handleAddGround}
            className="grid gap-3 rounded-xl border border-slate-200 bg-white p-5 sm:grid-cols-4"
          >
            <input
              required
              placeholder="Ground name (e.g. Hostel Oval)"
              value={gName}
              onChange={(e) => setGName(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              required
              placeholder="City (e.g. Chandigarh)"
              value={gCity}
              onChange={(e) => setGCity(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              required
              placeholder="Station name"
              value={gStation}
              onChange={(e) => setGStation(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                type="number"
                step="0.001"
                required
                placeholder="Lat"
                value={gLat}
                onChange={(e) => setGLat(e.target.value)}
                className="rounded-lg border border-slate-300 px-2 py-2 text-xs"
              />
              <input
                type="number"
                step="0.001"
                required
                placeholder="Lon"
                value={gLon}
                onChange={(e) => setGLon(e.target.value)}
                className="rounded-lg border border-slate-300 px-2 py-2 text-xs"
              />
            </div>
            <input
              type="number"
              step="0.1"
              min="0.1"
              required
              placeholder="Distance km"
              value={gDist}
              onChange={(e) => setGDist(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <input
              type="number"
              min="1"
              required
              placeholder="Reading age (mins)"
              value={gAge}
              onChange={(e) => setGAge(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2 text-xs"
            />
            <button
              type="submit"
              className="rounded-lg bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800 sm:col-span-2"
            >
              Save Ground to SQLite
            </button>
          </form>
        )}

        {!loading && !error && (
          <>
            {/* Ground Comparison Cards (sorted by effective confidence-adjusted risk) */}
            <section className="space-y-3">
              <div className="flex flex-col gap-1 sm:flex-row sm:items-end sm:justify-between">
                <div>
                  <h2 className="text-lg font-semibold">
                    Ground Comparison (Ranked by Effective Risk)
                  </h2>
                  <p className="text-xs text-slate-500">
                    Notice how distant or stale stations get widened uncertainty
                    bands instead of fooling the captain with outdated low AQI.
                  </p>
                </div>
                <span className="text-xs text-slate-500">
                  Source:{" "}
                  <code>{grounds[0]?.data_source ?? "open_meteo_live"}</code>
                </span>
              </div>

              <div className="grid gap-4 md:grid-cols-3">
                {grounds.map((g, index) => {
                  const isSelected = selectedGround?.ground_id === g.ground_id;
                  return (
                    <article
                      key={g.ground_id}
                      onClick={() => setSelectedGroundId(g.ground_id)}
                      className={`cursor-pointer rounded-xl border bg-white p-5 transition ${
                        isSelected
                          ? "border-slate-900 ring-1 ring-slate-900"
                          : "border-slate-200 hover:border-slate-300"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                            Rank #{index + 1} · {g.city}
                          </p>
                          <h3 className="mt-0.5 text-base font-semibold">
                            {g.name}
                          </h3>
                        </div>
                        <span
                          className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                            CONFIDENCE_STYLE[g.confidence_tier]
                          }`}
                        >
                          {g.confidence_tier} ({g.confidence_score}%)
                        </span>
                      </div>

                      <div className="mt-4 grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3">
                        <div>
                          <p className="text-[11px] text-slate-500">
                            Raw Reported AQI
                          </p>
                          <p className="text-2xl font-bold text-slate-900">
                            {g.reported_aqi}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            Est. band {g.estimated_aqi_low}–
                            {g.estimated_aqi_high}
                          </p>
                        </div>
                        <div>
                          <p className="text-[11px] text-slate-500">
                            Effective Risk Score
                          </p>
                          <p className="text-2xl font-bold text-slate-900">
                            {g.effective_risk_score}
                          </p>
                          <p className="text-[11px] text-slate-500">
                            PM2.5: {g.pm2_5} µg/m³
                          </p>
                        </div>
                      </div>

                      <div className="mt-3 space-y-1 text-xs text-slate-600">
                        <p>
                          <strong>Station:</strong> {g.station_name}
                        </p>
                        <p>
                          <strong>Distance:</strong> {g.station_distance_km} km ·{" "}
                          <strong>Reported:</strong> {g.last_reported_label}
                        </p>
                        {g.best_window && (
                          <p className="text-emerald-800">
                            <strong>Best 2h Window:</strong>{" "}
                            {g.best_window.start_hour}–{g.best_window.end_hour}{" "}
                            (avg AQI {g.best_window.avg_aqi})
                          </p>
                        )}
                      </div>

                      {g.reliability_warning && (
                        <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-[11px] text-amber-900">
                          {g.reliability_warning}
                        </div>
                      )}
                    </article>
                  );
                })}
              </div>
            </section>

            {/* Hourly Practice Window Chart for Selected Ground */}
            {selectedGround && (
              <section className="rounded-xl border border-slate-200 bg-white p-5">
                <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h3 className="font-semibold text-slate-900">
                      Daylight Practice Window Timeline — {selectedGround.name}
                    </h3>
                    <p className="text-xs text-slate-500">
                      Hourly US AQI from 06:00 to 19:00 showing winter smog
                      peaks and the cleanest 2-hour block.
                    </p>
                  </div>
                  {selectedGround.best_window && (
                    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-800">
                      Best Window: {selectedGround.best_window.start_hour}–
                      {selectedGround.best_window.end_hour} (avg{" "}
                      {selectedGround.best_window.avg_aqi})
                    </span>
                  )}
                </div>

                <div className="mt-5 flex h-40 items-end gap-2 overflow-x-auto pb-2">
                  {selectedGround.hourly_slots.map((slot) => {
                    const maxVal = Math.max(
                      ...selectedGround.hourly_slots.map((s) => s.us_aqi),
                      200
                    );
                    const heightPct = Math.max(
                      10,
                      Math.round((slot.us_aqi / maxVal) * 100)
                    );
                    const inBest =
                      selectedGround.best_window &&
                      slot.hour_label >= selectedGround.best_window.start_hour &&
                      slot.hour_label < selectedGround.best_window.end_hour;

                    return (
                      <div
                        key={slot.hour_label}
                        className="flex min-w-[42px] flex-1 flex-col items-center justify-end gap-1"
                      >
                        <span className="text-[10px] font-medium text-slate-600">
                          {slot.us_aqi}
                        </span>
                        <div className="flex h-24 w-full items-end">
                          <div
                            className={`w-full rounded-t-md transition ${
                              RISK_BAR_COLOR[slot.risk_tier]
                            } ${inBest ? "ring-2 ring-slate-900" : "opacity-85"}`}
                            style={{ height: `${heightPct}%` }}
                          />
                        </div>
                        <span
                          className={`text-[10px] ${
                            inBest
                              ? "font-bold text-slate-900"
                              : "text-slate-500"
                          }`}
                        >
                          {slot.hour_label.slice(0, 2)}h
                        </span>
                      </div>
                    );
                  })}
                </div>
              </section>
            )}

            {/* AWS Strands Multi-Agent Practice Advisor */}
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
                <div className="flex-1">
                  <h3 className="font-semibold text-slate-900">
                    Strands Multi-Agent Practice Advisor
                  </h3>
                  <p className="mt-0.5 text-xs text-slate-500">
                    <code>CaptainAdvisorAgent</code> coordinates{" "}
                    <code>StationConfidenceAgent</code> and{" "}
                    <code>PracticeWindowAgent</code> over deterministic sensor
                    scores.
                  </p>
                  <input
                    type="text"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    className="mt-3 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-slate-900 focus:outline-none"
                  />
                </div>
                <button
                  type="button"
                  onClick={handleAskAdvisor}
                  disabled={adviceLoading}
                  className="shrink-0 rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  {adviceLoading
                    ? "Running Strands Agents..."
                    : "Get Practice Recommendation"}
                </button>
              </div>

              {adviceError && (
                <div className="mt-4 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-800">
                  {adviceError}
                </div>
              )}

              {advice && !adviceLoading && (
                <div className="mt-5 space-y-4 border-t border-slate-200 pt-5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
                        Recommended Ground &amp; Window
                      </p>
                      <p className="text-base font-semibold text-slate-900">
                        {advice.recommended_ground_name} ·{" "}
                        {advice.recommended_time_window}
                      </p>
                    </div>
                    <span className="rounded-full border border-slate-300 bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                      {advice.provider_used} ({advice.model_id})
                    </span>
                  </div>

                  {advice.fallback_reason && (
                    <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                      <strong>Fallback Note:</strong> {advice.fallback_reason}
                    </div>
                  )}

                  <p className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-900">
                    {advice.headline}
                  </p>

                  <div className="grid gap-4 md:grid-cols-2">
                    <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-4">
                      <p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">
                        Verified Sensor Reasoning
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-800">
                        {advice.verified_reasoning.map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-4">
                      <p className="text-xs font-semibold uppercase tracking-wide text-amber-900">
                        Distance &amp; Staleness Caveats
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-slate-800">
                        {advice.uncertainty_caveats.map((c, i) => (
                          <li key={i}>{c}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  <div className="rounded-lg border border-slate-200 p-4">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
                      Captain Safety Checklist
                    </p>
                    <ul className="mt-2 list-decimal space-y-1 pl-4 text-xs text-slate-800">
                      {advice.safety_actions.map((a, i) => (
                        <li key={i}>{a}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="grid gap-2 sm:grid-cols-3">
                    {advice.execution_trace.map((step, i) => (
                      <div
                        key={i}
                        className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs"
                      >
                        <div className="flex justify-between font-semibold text-slate-900">
                          <span>{step.agent_name}</span>
                          <span className="font-mono text-slate-500">
                            {step.duration_ms}ms
                          </span>
                        </div>
                        <p className="text-[11px] text-slate-500">{step.role}</p>
                        <p className="mt-1 text-slate-700">{step.detail}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </section>

            {/* Captain Field Notes (SQLite persisted) */}
            <section className="rounded-xl border border-slate-200 bg-white p-5">
              <h3 className="font-semibold text-slate-900">
                Captain Visual Haze Observations (Saved in SQLite)
              </h3>
              <form onSubmit={handleAddNote} className="mt-3 flex gap-2">
                <input
                  type="text"
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                  placeholder={`Log visual note for ${selectedGround?.name ?? "ground"} (e.g. Heavy fog clearing near sight screen)...`}
                  className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs focus:border-slate-900 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={savingNote}
                  className="rounded-lg border border-slate-300 bg-slate-50 px-4 py-2 text-xs font-medium hover:bg-slate-100"
                >
                  {savingNote ? "Saving..." : "Log Observation"}
                </button>
              </form>
              {notes.length > 0 && (
                <ul className="mt-3 divide-y divide-slate-100 text-xs">
                  {notes.map((n) => (
                    <li key={n.note_id} className="py-2 text-slate-700">
                      <span className="font-mono text-slate-400">
                        [{n.ground_id}]
                      </span>{" "}
                      {n.note}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </>
        )}
      </main>
    </div>
  );
}
