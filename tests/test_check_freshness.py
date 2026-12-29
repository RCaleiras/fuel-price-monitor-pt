from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from src import check_freshness

NOW = datetime(2026, 12, 11, 10, 32, tzinfo=timezone.utc)


def test_is_fresh_when_the_check_runs_the_next_morning_before_the_daily_run():
    # The false alarm of 2026-12-11: collected at 21:41 the evening before, checked at 10:32.
    assert check_freshness.is_fresh(datetime(2026, 12, 10, 21, 41, tzinfo=timezone.utc), NOW)


def test_is_not_fresh_when_a_whole_daily_run_failed():
    # The real failure of 2026-10-30: last collection on the 29th at 12:00, checked at 23:57 on the 30th.
    latest = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)
    assert not check_freshness.is_fresh(latest, datetime(2026, 10, 30, 23, 57, tzinfo=timezone.utc))


def test_is_fresh_exactly_at_the_limit_and_not_after_it():
    latest = NOW - check_freshness.MAX_AGE
    assert check_freshness.is_fresh(latest, NOW)
    assert not check_freshness.is_fresh(latest - timedelta(seconds=1), NOW)


def test_is_not_fresh_when_table_is_empty():
    assert not check_freshness.is_fresh(None, NOW)


def _run_main_with(monkeypatch, latest):
    client = MagicMock()
    client.query.return_value.result.return_value = iter([MagicMock(latest=latest)])
    monkeypatch.setattr(check_freshness, "build_client", lambda: client)
    monkeypatch.setenv("BQ_DATASET", "fuel_monitor")
    check_freshness.main()


def test_main_passes_when_the_last_collection_is_recent(monkeypatch):
    _run_main_with(monkeypatch, datetime.now(timezone.utc) - timedelta(hours=1))


@pytest.mark.parametrize("latest", [None, datetime(2026, 10, 1, tzinfo=timezone.utc)])
def test_main_fails_when_the_last_collection_is_old_or_missing(monkeypatch, latest):
    with pytest.raises(SystemExit) as exc:
        _run_main_with(monkeypatch, latest)

    assert exc.value.code == 1
