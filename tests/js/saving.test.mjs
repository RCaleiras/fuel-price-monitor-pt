// Tests for site/saving.js (the fleet calculator). Run: node --test tests/js/
import assert from "node:assert/strict";
import { test } from "node:test";

import { fleetFromParams, fleetParams, formatMoney, parseFleet, savingFor } from "../../site/saving.js";

const saving = {
  country: { per_litre: 0.1232, n_days: 68, first_date: "2026-10-02", last_date: "2026-12-12" },
  districts: { Porto: { per_litre: 0.1477, n_days: 60, first_date: "2026-10-05", last_date: "2026-12-12" } },
  defaults: { vehicles: 20, km: 25000, consumption: 8, share: 75 },
};

test("the starting figures are the central scenario of docs/savings.md", () => {
  const r = savingFor(saving, "", saving.defaults);
  assert.equal(Math.round(r.perVehicle), 185);
  assert.equal(formatMoney(r.perFleet), "€3,700");
  assert.equal(r.area, "");
});

test("a district uses its own saving and its own days; one without data falls back to the country and says so", () => {
  assert.equal(savingFor(saving, "Porto", saving.defaults).perLitre, 0.1477);
  assert.equal(savingFor(saving, "Porto", saving.defaults).area, "Porto");
  assert.equal(savingFor(saving, "Porto", saving.defaults).source.n_days, 60);
  const other = savingFor(saving, "Faro", saving.defaults);
  assert.equal(other.perLitre, 0.1232);
  assert.equal(other.area, "");
  assert.equal(other.source.n_days, 68);
});

test("parseFleet reads the fields and names the first invalid one", () => {
  assert.deepEqual(parseFleet({ vehicles: "5", km: "15000", consumption: "7.5", share: "50" }).fleet,
    { vehicles: 5, km: 15000, consumption: 7.5, share: 50 });
  for (const bad of ["", "abc", "0", "-3", "2.5", "1e9"]) {
    const r = parseFleet({ vehicles: bad, km: "15000", consumption: "8", share: "50" });
    assert.equal(r.fleet, null, bad);
    assert.equal(r.error, "Vehicles must be a whole number from 1 to 5,000.");
  }
  assert.match(parseFleet({ vehicles: "5", km: "15000", consumption: "8", share: "101" }).error, /^Refuels .* 0 to 100/);
});

test("the link keeps only what the reader changed, and ignores invalid values", () => {
  assert.deepEqual(fleetParams(saving, null), {});
  const fleet = { ...saving.defaults, vehicles: 5 };
  assert.deepEqual(fleetParams(saving, fleet), { vehicles: "5" });
  assert.deepEqual(fleetFromParams(saving, new URLSearchParams("vehicles=5")), fleet);
  assert.equal(fleetFromParams(saving, new URLSearchParams("")), null);
  assert.equal(fleetFromParams(saving, new URLSearchParams("vehicles=-1")), null);
  assert.equal(fleetFromParams(null, new URLSearchParams("vehicles=5")), null);
});

test("money is rounded to what the estimate can support", () => {
  assert.equal(formatMoney(184.8), "€185");
  assert.equal(formatMoney(7884.8), "€7,880");
  assert.equal(formatMoney(0), "€0");
});
