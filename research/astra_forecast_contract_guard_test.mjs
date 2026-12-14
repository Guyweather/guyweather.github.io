import { test } from "node:test";
import assert from "node:assert/strict";
import {
  inspect,
  current,
  localDate,
} from "./astra_forecast_contract_guard.mjs";
import { readFileSync } from "node:fs";
const now = Date.parse("2028-03-01T03:59:59.999Z");
function fixture() {
  const seq = (fn) => Array.from({ length: 264 }, (_, i) => fn(i));
  return {
    timezone: "America/Guyana",
    utc_offset_seconds: -14400,
    hourly_units: {
      time: "iso8601",
      temperature_2m: "°C",
      precipitation: "mm",
      wind_speed_10m: "km/h",
      relative_humidity_2m: "%",
    },
    hourly: {
      time: seq((i) =>
        new Date(Date.UTC(2028, 1, 28, i)).toISOString().slice(0, 16),
      ),
      temperature_2m: seq(() => 28),
      precipitation: seq((i) => i % 4),
      wind_speed_10m: seq(() => 10),
      relative_humidity_2m: seq(() => 75),
    },
  };
}
test("leap day expiry, including a tab resumed from sleep", () => {
  const r = inspect(fixture(), now);
  assert.equal(r.day, "2028-02-29");
  assert.equal(r.expiresAt, now + 1);
  assert.equal(current(r, now).state, "complete");
  assert.equal(current(r, now + 1).rows.length, 0);
  assert.equal(current(r, now + 86400000).reason, "window");
  assert.equal(localDate(now + 1), "2028-03-01");
});
test("correctly dated responses still have unknown issuance age", () => {
  const r = inspect({ ...fixture(), generationtime_ms: 1 }, now);
  assert.equal(r.state, "complete");
  assert.equal(r.issuanceAge, null);
  assert.equal(r.rows.length, 80);
  assert.equal(r.rows[0].values[1], 5);
  assert.equal(r.rows.at(-1).time, "2028-03-09T21:00");
});
for (const [key, value, index] of [
  ["relative_humidity_2m", 101, 3],
  ["relative_humidity_2m", -1, 3],
  ["wind_speed_10m", -1, 2],
  ["temperature_2m", "28", 0],
  ["precipitation", null, 1],
  ["temperature_2m", Infinity, 0],
  ["precipitation", -1, 1],
  ["wind_speed_10m", false, 2],
]) {
  test("isolate invalid " + key + " " + value, () => {
    const x = fixture();
    x.hourly[key][24] = value;
    const r = inspect(x, now);
    assert.equal(r.state, "partial");
    assert.equal(r.missing, 1);
    assert.equal(r.rows[0].values[index], null);
    assert.notEqual(r.rows[1].values[index], null);
  });
}
test("physical boundaries and calm, dry weather remain valid", () => {
  const x = fixture();
  x.hourly.precipitation.fill(0);
  x.hourly.wind_speed_10m.fill(0);
  x.hourly.relative_humidity_2m[24] = 0;
  x.hourly.relative_humidity_2m[27] = 100;
  const r = inspect(x, now);
  assert.equal(r.state, "complete");
  assert.deepEqual(r.rows[0].values, [28, 0, 0, 0]);
  assert.equal(r.rows[1].values[3], 100);
});
test("no partial rainfall is summed when any constituent is absent", () => {
  for (let i = 22; i <= 24; i++) {
    const x = fixture();
    x.hourly.precipitation[i] = null;
    const r = inspect(x, now);
    assert.equal(r.missing, 1);
    assert.equal(r.rows[0].values[1], null);
  }
});
test("distinguish invalid payloads and an empty forecast", () => {
  for (const bad of [null, {}, false, { ...fixture(), hourly: null }])
    assert.equal(inspect(bad, now).rows.length, 0);
  const x = fixture();
  for (const k of Object.keys(x.hourly))
    if (k !== "time") x.hourly[k].fill(null);
  assert.equal(inspect(x, now).reason, "empty");
});
test("reject conflicting metadata, date gaps and incomplete tail", () => {
  for (const [key, value, reason] of [
    ["timezone", "America/Barbados", "zone"],
    ["utc_offset_seconds", 0, "zone"],
    ["hourly_units", {}, "units"],
  ])
    assert.equal(inspect({ ...fixture(), [key]: value }, now).reason, reason);
  const x = fixture();
  x.hourly.time[263] = x.hourly.time[262];
  assert.equal(inspect(x, now).reason, "window");
  x.hourly.time.pop();
  assert.equal(inspect(x, now).reason, "shape");
});
test("each hourly rain gap affects only the correct three-hour bin", () => {
  for (let i = 0; i < 264; i++) {
    const x = fixture();
    x.hourly.precipitation[i] = null;
    const r = inspect(x, now);
    const affected = r.rows.flatMap((row, j) =>
      row.values[1] === null ? [j] : [],
    );
    assert.deepEqual(
      affected,
      i < 22 || i > 261 ? [] : [Math.floor((i - 22) / 3)],
      "hour " + i,
    );
  }
});
test("all ten days use all 240 expected rainfall intervals exactly once", () => {
  const x = fixture();
  const r = inspect(x, now);
  const expected = x.hourly.precipitation
    .slice(22, 262)
    .reduce((sum, x) => sum + x, 0);
  assert.equal(
    r.rows.reduce((sum, row) => sum + row.values[1], 0),
    expected,
  );
});
test("old window invalid even before re-fetch and after clock rollback", () => {
  const r = inspect(fixture(), now);
  assert.equal(current(r, now - 86400000).state, "unavailable");
  assert.equal(current(r, now + 1).state, "unavailable");
  assert.equal(current(r, now + 1).rows.length, 0);
});
if (process.argv[2]) {
  test("optional external 40-site capture at supplied historical instant", () => {
    const input = JSON.parse(readFileSync(process.argv[2], "utf8"));
    assert.equal(input.length, 40);
    for (const item of input) {
      const r = inspect(item, Date.parse(process.argv[3]));
      assert.equal(r.state, "complete");
      assert.equal(r.rows.length, 80);
      assert.equal(r.issuanceAge, null);
      const h = item.hourly;
      for (const [j, row] of r.rows.entries()) {
        const k = 24 + 3 * j;
        assert.equal(row.time, h.time[k]);
        assert.deepEqual(row.values, [
          h.temperature_2m[k],
          h.precipitation.slice(k - 2, k + 1).reduce((sum, v) => sum + v, 0),
          h.wind_speed_10m[k],
          h.relative_humidity_2m[k],
        ]);
      }
    }
  });
}
