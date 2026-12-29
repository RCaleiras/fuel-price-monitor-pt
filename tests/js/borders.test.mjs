// Tests for site/borders.js (district borders under the station map). Run: node --test tests/js/
import assert from "node:assert/strict";
import { test } from "node:test";

import { borderBounds, borderPaths } from "../../site/borders.js";
import { ARCS, DISTRICTS } from "../../site/borders-data.js";

const inside = (inner, outer) => inner.latMin >= outer.latMin && inner.latMax <= outer.latMax && inner.lonMin >= outer.lonMin && inner.lonMax <= outer.lonMax;

test("the borders cover the 18 districts of mainland Portugal, named as in the DGEG data", () => {
  assert.equal(DISTRICTS.length, 18);
  for (const name of ["Bragança", "Évora", "Santarém", "Setúbal", "Viana do Castelo"]) assert.ok(DISTRICTS.includes(name), name);
  const b = borderBounds("");
  assert.ok(b.latMin > 36.9 && b.latMin < 37 && b.latMax > 42.1 && b.latMax < 42.2);
  assert.ok(b.lonMin > -9.6 && b.lonMin < -9.4 && b.lonMax > -6.3 && b.lonMax < -6.1);
});

test("a district has its own bounds, inside the country's; an unknown one has none", () => {
  for (const name of DISTRICTS) {
    assert.ok(inside(borderBounds(name), borderBounds("")), name);
    assert.ok(!inside(borderBounds(""), borderBounds(name)), `${name} is smaller than the country`);
  }
  const faro = borderBounds("Faro"); // the south coast: nothing above 37.6 degrees north
  assert.ok(faro.latMin < 37 && faro.latMax > 37.4 && faro.latMax < 37.6);
  assert.equal(borderBounds("Atlantis"), null);
});

test("every border is drawn exactly once: as country outline, inner border or the chosen district", () => {
  const count = (path) => (path.match(/M/g) ?? []).length;
  const px = (lon) => lon, py = (lat) => lat;
  const all = borderPaths("", px, py);
  assert.equal(all.own, "");
  assert.equal(count(all.country) + count(all.inner), ARCS.length);
  const faro = borderPaths("Faro", px, py);
  const position = DISTRICTS.indexOf("Faro");
  const others = ARCS.filter(([owners]) => !owners.includes(position));
  assert.equal(count(faro.own), ARCS.length - others.length);
  assert.equal(count(faro.country), others.filter(([owners]) => owners.length === 1).length);
  assert.equal(count(faro.inner), others.filter(([owners]) => owners.length === 2).length);
  assert.ok(count(faro.own) > 0 && count(faro.own) < ARCS.length);
});

test("points go through the projection of the map", () => {
  assert.match(borderPaths("", () => 1, () => 2).country, /^M1\.0 2\.0L1\.0 2\.0/);
});
