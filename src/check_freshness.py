"""Freshness check: fail loudly if the last collection of station prices is too old or a recent day is missing.

Called by .github/workflows/freshness.yml as `python -m src.check_freshness`.
Catches both a failed collector run and a schedule that GitHub never started.
"""

import logging
import os
import sys
from collections.abc import Iterable
from datetime import date, datetime, timedelta, timezone

from src.collect import STATIONS_TABLE, build_client

log = logging.getLogger(__name__)

# The age of the last collection, not "is there data for today": GitHub starts both workflows hours late (up to ~14h
# in December 2026), so the check often runs the next morning, before that day's collection. Against the 70 checks of
# October to December 2026, 30h flags the one lost run (36h old) and none of the others (20h old at most).
MAX_AGE = timedelta(hours=30)

# Age alone misses a lost day when the next collection works (2026-12-01), so the last full UTC days are checked too.
# A lost day cannot be recovered: two days is enough to be told once or twice, without an alert that never clears.
GAP_WINDOW_DAYS = 2


def is_fresh(latest: datetime | None, now: datetime) -> bool:
    return latest is not None and now - latest <= MAX_AGE


def missing_days(collected: Iterable[date], now: datetime) -> list[date]:
    """The full UTC days in the window with no collection; today is left out because it may still be collected."""
    have = set(collected)
    window = [now.date() - timedelta(days=n) for n in range(GAP_WINDOW_DAYS, 0, -1)]
    return [day for day in window if day not in have]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    client = build_client()
    table = f"`{client.project}.{os.environ['BQ_DATASET']}.{STATIONS_TABLE}`"
    query = f"SELECT MAX(collected_at) AS latest, ARRAY_AGG(DISTINCT DATE(collected_at)) AS days FROM {table}"
    row = next(iter(client.query(query).result()))
    now = datetime.now(timezone.utc)
    fresh = is_fresh(row.latest, now)
    missing = missing_days(row.days or [], now)

    if not fresh:
        log.error("STALE: last collection at %s, more than %s ago.", row.latest, MAX_AGE)
    if missing:
        log.error("MISSING: no collection on %s (UTC).", ", ".join(day.isoformat() for day in missing))
    if not fresh or missing:
        sys.exit(1)

    log.info("OK: last collection at %s, no day missing in the last %d.", row.latest, GAP_WINDOW_DAYS)


if __name__ == "__main__":
    main()
