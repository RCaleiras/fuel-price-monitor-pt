import subprocess
from datetime import datetime, timedelta, timezone

import pytest

from src import check_activity

NOW = datetime(2026, 12, 13, 9, 0, tzinfo=timezone.utc)


def test_days_since_counts_whole_days():
    assert check_activity.days_since(NOW - timedelta(days=49, hours=23), NOW) == 49


def test_last_commit_time_reads_the_checked_out_repository(tmp_path, monkeypatch):
    committed_at = "2026-10-13T18:57:51+00:00"
    for name in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{name}_NAME", "Test")
        monkeypatch.setenv(f"GIT_{name}_EMAIL", "test@example.com")
    monkeypatch.setenv("GIT_COMMITTER_DATE", committed_at)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(
        ["git", "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "x"], cwd=tmp_path, check=True
    )
    monkeypatch.setattr(check_activity, "REPO_DIR", tmp_path)

    assert check_activity.last_commit_time() == datetime.fromisoformat(committed_at)


@pytest.mark.parametrize("age_days", [0, check_activity.WARN_AFTER_DAYS - 1])
def test_main_passes_while_the_last_commit_is_recent(monkeypatch, age_days):
    monkeypatch.setattr(check_activity, "last_commit_time", lambda: datetime.now(timezone.utc) - timedelta(days=age_days))

    check_activity.main()


def test_main_fails_before_github_would_disable_the_schedules(monkeypatch):
    assert check_activity.WARN_AFTER_DAYS < check_activity.GITHUB_LIMIT_DAYS
    monkeypatch.setattr(
        check_activity, "last_commit_time", lambda: datetime.now(timezone.utc) - timedelta(days=check_activity.WARN_AFTER_DAYS)
    )

    with pytest.raises(SystemExit) as exc:
        check_activity.main()

    assert exc.value.code == 1
