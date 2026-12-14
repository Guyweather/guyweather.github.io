// Offline only. Exercise the pinned raw forecast script, not the farmer module.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { runInNewContext } from "node:vm";
import { test } from "node:test";

const html = readFileSync(process.argv[2], "utf8");
const digest = createHash("sha256").update(html).digest("hex");
assert.ok(
  [
    "11a7f28c2a77b0475d23f2973724cc80757bae3036b61e74cfbd9dc35e7888ca",
    "fcbda09bb8cd48a0e77323a06937b88c4c98fec4de9382c974eb675b8bd4689f",
  ].includes(digest),
  "Expected PR 3 preview at 60e45fff",
);
const source = html.match(/<script>([\s\S]*?)<\/script>/)[1];
const sites = JSON.parse(
  readFileSync(new URL("locations.json", import.meta.url)),
);
const hour = 3600000;
const units = {
  temperature_2m: "°C",
  precipitation: "mm",
  wind_speed_10m: "km/h",
  relative_humidity_2m: "%",
};
function fixture(day = "2026-12-31") {
  const start = Date.parse(day + "T00:00Z") - 24 * hour;
  const seq = (f) => Array.from({ length: 264 }, (_, i) => f(i));
  return {
    timezone: "America/Guyana",
    utc_offset_seconds: -14400,
    hourly_units: { ...units },
    hourly: {
      time: seq((i) => new Date(start + i * hour).toISOString().slice(0, 16)),
      temperature_2m: seq((i) => 20 + (i % 12)),
      precipitation: seq((i) => (i * i + 3 * i + 5) % 17),
      wind_speed_10m: seq((i) => i % 30),
      relative_humidity_2m: seq((i) => 50 + (i % 51)),
    },
  };
}
class Element {
  children = [];
  innerHTML = "";
  textContent = "";
  classList = { toggle() {} };
  constructor(label, value) {
    this.label = label;
    this.value = value;
  }
  append(item) {
    this.children.push(item);
  }
  setAttribute() {}
  replaceChildren(...items) {
    this.children = items;
    this.value = items[0]?.value;
    this.innerHTML = this.textContent = "";
  }
}
const response = (data) => ({ ok: true, json: async () => data });
async function page() {
  const ui = {};
  let now = "2027-01-01T03:59:59Z";
  let serve = () => response(fixture());
  const calls = [];
  class Clock extends Date {
    constructor(...args) {
      super(...(args.length ? args : [now]));
    }
  }
  const ready = runInNewContext(
    source,
    {
      document: {
        getElementById: (id) => (ui[id] ??= new Element()),
        createElement: () => new Element(),
      },
      Option: Element,
      URLSearchParams,
      AbortSignal,
      Date: Clock,
      fetch: async (url, options) => {
        calls.push({ url: new URL(url), options });
        return serve();
      },
    },
    { timeout: 1500 },
  );
  await ready;
  const refresh = async (data) => {
    serve = () => response(data);
    await ui.refresh.onclick();
  };
  return {
    ui,
    calls,
    refresh,
    time: (t) => (now = t),
    route: (f) => (serve = f),
  };
}
function rows(ui) {
  return [...ui.rows.innerHTML.matchAll(/<tr>(.*?)<\/tr>/g)].map((m) =>
    [...m[1].matchAll(/<td>(.*?)<\/td>/g)].map((v) => v[1]),
  );
}
function unavailable(ui) {
  assert.equal(ui.result.hidden, true);
  assert.match(ui.status.textContent, /Forecast unavailable.*retry/i);
  assert.equal(ui.day.children.length, 0);
  assert.equal(ui.rows.innerHTML, "");
  assert.equal(ui.chart.innerHTML, "");
}
test("40 distinct sites and exact GFS query parameters", async () => {
  const { ui, calls } = await page();
  const opts = ui.place.children.flatMap((group) => group.children);
  assert.equal(new Set(opts.map((o) => o.label)).size, 40);
  assert.equal(sites.length, 40);
  for (const [i, site] of sites.entries()) {
    const option = opts.find((o) => o.label === site.name);
    assert.ok(option);
    ui.place.value = option.value;
    await ui.place.onchange();
    const { url, options } = calls.at(-1);
    assert.equal(
      url.origin + url.pathname,
      "https://api.open-meteo.com/v1/forecast",
    );
    assert.deepEqual(Object.fromEntries(url.searchParams), {
      latitude: String(site.lat),
      longitude: String(site.lon),
      hourly: Object.keys(units).join(","),
      models: "gfs_seamless",
      timezone: "America/Guyana",
      forecast_days: "10",
      past_days: "1",
      wind_speed_unit: "kmh",
    });
    assert.equal(options.cache, "no-store");
    assert.equal(ui.result.hidden, false);
  }
});
test("ten local days, 80 rows, point weather and trailing three-hour rain", async () => {
  const { ui } = await page();
  const h = fixture().hourly;
  assert.equal(ui.day.children.length, 10);
  for (let d = 0; d < 10; d++) {
    const k = 24 + d * 24;
    ui.day.value = ui.day.children[d].value;
    ui.day.onchange();
    assert.equal(ui.day.value, h.time[k].slice(0, 10));
    const actual = rows(ui);
    assert.equal(actual.length, 8);
    for (let j = 0; j < 8; j++) {
      const i = k + 3 * j;
      const rain = h.precipitation;
      assert.deepEqual(actual[j], [
        h.time[i].slice(11),
        ...[
          h.temperature_2m[i],
          rain[i - 2] + rain[i - 1] + rain[i],
          h.wind_speed_10m[i],
          h.relative_humidity_2m[i],
        ].map((x) => x.toFixed(1)),
      ]);
    }
  }
});
test("Guyana year boundary and stale window at midnight on refresh", async () => {
  const { ui, time, refresh } = await page();
  assert.equal(ui.day.value, "2026-12-31");
  time("2027-01-01T04:00:00Z");
  await refresh(fixture());
  unavailable(ui);
  await refresh(fixture("2027-01-01"));
  assert.equal(ui.day.value, "2027-01-01");
  assert.equal(ui.result.hidden, false);
});
for (const [name, mutate] of Object.entries({
  "262 hours even though last displayed hour is present": (x) =>
    Object.values(x.hourly).forEach((a) => a.splice(-2)),
  "265 hours": (x) =>
    Object.entries(x.hourly).forEach(([k, a]) =>
      a.push(k === "time" ? "2027-01-10T00:00" : 0),
    ),
  "duplicated hour": (x) => (x.hourly.time[33] = x.hourly.time[32]),
  "unequal lengths": (x) => x.hourly.temperature_2m.pop(),
  "wrong UTC offset": (x) => (x.utc_offset_seconds = 0),
  "wrong wind units": (x) => (x.hourly_units.wind_speed_10m = "m/s"),
  "no usable samples": (x) =>
    Object.keys(units).forEach((k) => x.hourly[k].fill(null)),
})) {
  test("reject " + name, async () => {
    const { ui, refresh } = await page();
    const x = fixture();
    mutate(x);
    await refresh(x);
    unavailable(ui);
  });
}
test("missing rain is distinct from zero; no adjacent interval contamination", async () => {
  const { ui, refresh } = await page();
  const x = fixture();
  x.hourly.precipitation[23] = null;
  x.hourly.precipitation.fill(0, 25, 28);
  await refresh(x);
  assert.equal(ui.result.hidden, false);
  assert.match(ui.status.textContent, /Partial forecast/);
  assert.equal(rows(ui)[0][2], "—");
  assert.equal(rows(ui)[1][2], "0.0");
});
for (const [name, fail] of Object.entries({
  "HTTP 503": () => ({ ok: false, status: 503 }),
  "network failure": () => {
    throw Error("offline");
  },
  "malformed JSON": () => ({ ok: true, json: async () => JSON.parse("{") }),
})) {
  test(name + " clears old results and permits recovery", async () => {
    const { ui, route, refresh } = await page();
    route(fail);
    await ui.refresh.onclick();
    unavailable(ui);
    await refresh(fixture());
    assert.equal(ui.result.hidden, false);
    assert.equal(rows(ui).length, 8);
  });
}
for (const lateError of [false, true]) {
  test(
    "ignore superseded " +
      (lateError ? "failure" : "success") +
      " after location change",
    async () => {
      const { ui, route, refresh } = await page();
      let finish;
      route(() => new Promise((resolve) => (finish = resolve)));
      const first = ui.refresh.onclick();
      assert.equal(ui.result.hidden, true);
      ui.place.value = sites.findIndex((s) => s.name === "Lethem");
      const current = fixture();
      current.hourly.temperature_2m[24] = 36;
      await refresh(current);
      finish(lateError ? { ok: false, status: 503 } : response(fixture()));
      await first;
      assert.match(ui.status.textContent, /Lethem/);
      assert.equal(rows(ui)[0][1], "36.0");
      assert.equal(ui.result.hidden, false);
    },
  );
}
