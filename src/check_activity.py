"""Activity check: warn before GitHub disables the scheduled workflows of a quiet repository.

Called by .github/workflows/freshness.yml as `python -m src.check_activity`.
GitHub disables schedules in a public repository after 60 days without activity. On 2026-12-12 that stopped the
collector, and a day later the freshness check itself, so nobody was told. This check fails from day 50, which leaves
about 10 daily emails to push a real change. It does not try to get around the GitHub rule.
"""

import logging
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

log = logging.getLogger(__name__)

REPO_DIR = Path(__file__).resolve().parent.parent
GITHUB_LIMIT_DAYS = 60
WARN_AFTER_DAYS = 50


def last_commit_time() -> datetime:
    """Commit time of the checked-out commit; on a schedule that is the latest commit of the default branch."""
    result = subprocess.run(
        ["git", "log", "-1", "--format=%cI"], cwd=REPO_DIR, capture_output=True, text=True, check=True
    )
    return datetime.fromisoformat(result.stdout.strip())


def days_since(moment: datetime, now: datetime) -> int:
    return (now - moment).days


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    age = days_since(last_commit_time(), datetime.now(timezone.utc))

    if age < WARN_AFTER_DAYS:
        log.info("OK: last commit %d days ago.", age)
        return

    log.error(
        "INACTIVE: last commit %d days ago. GitHub disables the daily collection at %d days: push a change to main.",
        age,
        GITHUB_LIMIT_DAYS,
    )
    sys.exit(1)


if __name__ == "__main__":
    main()
