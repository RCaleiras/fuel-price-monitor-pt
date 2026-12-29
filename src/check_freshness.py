"""Freshness check: fail loudly if the last collection of station prices is too old.

Called by .github/workflows/freshness.yml as `python -m src.check_freshness`.
Catches both a failed collector run and a schedule that GitHub never started.
"""

import logging
import os
import sys
from datetime import datetime, timedelta, timezone

from src.collect import STATIONS_TABLE, build_client

log = logging.getLogger(__name__)

# The age of the last collection, not "is there data for today": GitHub starts both workflows hours late (up to ~14h
# in December 2026), so the check often runs the next morning, before that day's collection. Against the 70 checks of
# October to December 2026, 30h flags the one lost run (36h old) and none of the others (20h old at most).
MAX_AGE = timedelta(hours=30)


def is_fresh(latest: datetime | None, now: datetime) -> bool:
    return latest is not None and now - latest <= MAX_AGE


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    client = build_client()
    table = f"`{client.project}.{os.environ['BQ_DATASET']}.{STATIONS_TABLE}`"
    query = f"SELECT MAX(collected_at) AS latest FROM {table}"
    latest = next(iter(client.query(query).result())).latest

    if is_fresh(latest, datetime.now(timezone.utc)):
        log.info("OK: last collection at %s.", latest)
        return

    log.error("STALE: last collection at %s, more than %s ago.", latest, MAX_AGE)
    sys.exit(1)


if __name__ == "__main__":
    main()
