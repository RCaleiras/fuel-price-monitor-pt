// District borders under the station map. No DOM. Data: site/borders-data.js. Tested by tests/js/borders.test.mjs.
import { ARCS, DISTRICTS } from "./borders-data.js";

const SCALE = 10000; // the data is in 1/10,000 degree

/** The box around a district, or around the country when `district` is empty; null for an unknown name. */
export function borderBounds(district) {
  const position = DISTRICTS.indexOf(district);
  if (district && position === -1) return null;
  const box = { latMin: Infinity, latMax: -Infinity, lonMin: Infinity, lonMax: -Infinity };
  for (const [owners, xy] of ARCS) {
    if (district && !owners.includes(position)) continue;
    for (let i = 0; i < xy.length; i += 2) {
      const lon = xy[i] / SCALE, lat = xy[i + 1] / SCALE;
      if (lon < box.lonMin) box.lonMin = lon;
      if (lon > box.lonMax) box.lonMax = lon;
      if (lat < box.latMin) box.latMin = lat;
      if (lat > box.latMax) box.latMax = lat;
    }
  }
  return box;
}

/** SVG path texts: the chosen district (`own`), the coast and the border with Spain (`country`), and the rest (`inner`). */
export function borderPaths(district, px, py) {
  const position = DISTRICTS.indexOf(district);
  const out = { country: "", inner: "", own: "" };
  for (const [owners, xy] of ARCS) {
    let d = "";
    for (let i = 0; i < xy.length; i += 2) d += `${i ? "L" : "M"}${px(xy[i] / SCALE).toFixed(1)} ${py(xy[i + 1] / SCALE).toFixed(1)}`;
    out[owners.includes(position) ? "own" : owners.length === 1 ? "country" : "inner"] += d;
  }
  return out;
}
