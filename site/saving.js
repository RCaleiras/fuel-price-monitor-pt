// Fleet calculator: what a fleet saves in a year by choosing where to refuel. No DOM. Tested by tests/js/saving.test.mjs.
// The saving per litre comes from BigQuery (rpt_fleet_saving_yearly, method in docs/savings.md); the page only
// multiplies it by the reader's fleet, so the starting figures are the central scenario of the README.
const INT = new Intl.NumberFormat("en-GB");

export const FLEET_FIELDS = {
  vehicles: { label: "Vehicles", min: 1, max: 5000, whole: true },
  km: { label: "Distance", min: 1, max: 300000, whole: true },
  consumption: { label: "Consumption", min: 1, max: 60, whole: false },
  share: { label: "Refuels at the cheapest station", min: 0, max: 100, whole: true },
};

function isValid({ min, max, whole }, raw) {
  const value = Number(raw);
  return String(raw).trim() !== "" && Number.isFinite(value) && value >= min && value <= max && (!whole || Number.isInteger(value));
}

/** Form texts -> { fleet, error }; `fleet` is null while any field is invalid. */
export function parseFleet(raw) {
  for (const [key, field] of Object.entries(FLEET_FIELDS)) {
    if (!isValid(field, raw[key])) {
      return { fleet: null, invalid: key,
        error: `${field.label} must be a ${field.whole ? "whole " : ""}number from ${INT.format(field.min)} to ${INT.format(field.max)}.` };
    }
  }
  return { fleet: Object.fromEntries(Object.keys(FLEET_FIELDS).map((k) => [k, Number(raw[k])])), invalid: null, error: "" };
}

/** EUR per litre, vehicle and fleet, and the `source` of the figure (its days and period). `area` is empty when the figure is the country's. */
export function savingFor(saving, district, fleet) {
  const own = saving.districts[district];
  const source = own ?? saving.country;
  const perLitre = source.per_litre;
  const perVehicle = (fleet.km / 100) * fleet.consumption * (fleet.share / 100) * perLitre;
  return { perLitre, perVehicle, perFleet: perVehicle * fleet.vehicles, source, area: own === undefined ? "" : district };
}

/** Whole euros, and tens of euros from 1,000 up: more digits would promise a precision the estimate does not have. */
export function formatMoney(value) {
  return `€${INT.format(value >= 1000 ? Math.round(value / 10) * 10 : Math.round(value))}`;
}

/** URL -> fleet, or null for the starting assumptions; an invalid value falls back to its starting one. */
export function fleetFromParams(saving, params) {
  if (!saving) return null;
  const changed = Object.entries(FLEET_FIELDS)
    .filter(([k, field]) => params.has(k) && isValid(field, params.get(k)) && Number(params.get(k)) !== saving.defaults[k])
    .map(([k]) => [k, Number(params.get(k))]);
  return changed.length ? { ...saving.defaults, ...Object.fromEntries(changed) } : null;
}

/** fleet -> URL values, only the ones the reader changed. */
export function fleetParams(saving, fleet) {
  if (!saving || !fleet) return {};
  return Object.fromEntries(Object.keys(FLEET_FIELDS).filter((k) => fleet[k] !== saving.defaults[k]).map((k) => [k, String(fleet[k])]));
}
