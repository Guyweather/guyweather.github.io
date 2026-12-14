// Pure reference checker for offline contract tests. No fetch, clock or DOM access.
// Returns only validated, normalized values. Never infers the originating model run.
const units = Object.freeze({
  temperature_2m: "°C",
  precipitation: "mm",
  wind_speed_10m: "km/h",
  relative_humidity_2m: "%",
});
const HOUR = 3600000;

export function localDate(nowMs) {
  if (!Number.isFinite(nowMs))
    throw new TypeError("An explicit instant is required");
  return new Date(nowMs - 4 * HOUR).toISOString().slice(0, 10);
}

function unavailable(reason) {
  return { state: "unavailable", reason, rows: [], issuanceAge: null };
}

export function inspect(payload, nowMs) {
  const day = localDate(nowMs);
  if (
    payload?.timezone !== "America/Guyana" ||
    payload.utc_offset_seconds !== -14400
  )
    return unavailable("zone");
  const h = payload.hourly;
  const keys = Object.keys(units);
  if (
    payload.hourly_units?.time !== "iso8601" ||
    keys.some((k) => payload.hourly_units[k] !== units[k])
  )
    return unavailable("units");
  if (
    ["time", ...keys].some((k) => !Array.isArray(h?.[k]) || h[k].length !== 264)
  )
    return unavailable("shape");
  const midnight = Date.parse(day + "T00:00Z");
  // Timestamp strings are local labels. Use UTC arithmetic on labels to avoid host DST.
  for (let i = 0; i < 264; i++) {
    const expected = new Date(midnight + (i - 24) * HOUR)
      .toISOString()
      .slice(0, 16);
    if (h.time[i] !== expected) return unavailable("window");
  }
  const number = (v) => (Number.isFinite(v) ? v : null);
  const nonnegative = (v) => (Number.isFinite(v) && v >= 0 ? v : null);
  const rows = [];
  let missing = 0;
  for (let i = 24; i < 264; i += 3) {
    const rain = [i - 2, i - 1, i].map((j) => nonnegative(h.precipitation[j]));
    const rh = nonnegative(h.relative_humidity_2m[i]);
    const values = [
      number(h.temperature_2m[i]),
      rain.includes(null) ? null : number(rain[0] + rain[1] + rain[2]),
      nonnegative(h.wind_speed_10m[i]),
      rh !== null && rh <= 100 ? rh : null,
    ];
    missing += values.filter((v) => v === null).length;
    rows.push({ time: h.time[i], values });
  }
  if (missing === rows.length * 4) return unavailable("empty");
  return {
    state: missing ? "partial" : "complete",
    rows,
    missing,
    day,
    issuanceAge: null,
    expiresAt: midnight + 28 * HOUR,
  };
}

// Re-evaluate at display time (including resume), not only on receipt.
export function current(report, nowMs) {
  return report.state === "unavailable" || report.day === localDate(nowMs)
    ? report
    : unavailable("window");
}
