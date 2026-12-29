from unittest.mock import MagicMock

import pytest

from src import build_models


def test_model_files_returns_sql_files_sorted_by_name(tmp_path):
    (tmp_path / "b.sql").write_text("SELECT 2")
    (tmp_path / "a.sql").write_text("SELECT 1")
    (tmp_path / "notes.txt").write_text("ignored")

    assert [p.name for p in build_models.model_files(tmp_path)] == ["a.sql", "b.sql"]


def test_model_files_fails_when_there_are_no_sql_files(tmp_path):
    with pytest.raises(RuntimeError, match="no .sql files"):
        build_models.model_files(tmp_path)


def test_run_model_sends_the_whole_script_and_waits(tmp_path):
    path = tmp_path / "dim.sql"
    path.write_text("SELECT 'Gasóleo';\nSELECT 2;", encoding="utf-8")
    client = MagicMock()

    build_models.run_model(client, path)

    client.query.assert_called_once_with("SELECT 'Gasóleo';\nSELECT 2;")
    client.query.return_value.result.assert_called_once()


def test_run_model_propagates_query_failures(tmp_path):
    path = tmp_path / "dim.sql"
    path.write_text("SELECT 1")
    client = MagicMock()
    client.query.return_value.result.side_effect = RuntimeError("bad sql")

    with pytest.raises(RuntimeError, match="bad sql"):
        build_models.run_model(client, path)


def test_main_runs_every_model_in_order(monkeypatch, tmp_path):
    (tmp_path / "b.sql").write_text("SELECT 2")
    (tmp_path / "a.sql").write_text("SELECT 1")
    client = MagicMock()
    monkeypatch.setattr(build_models, "load_dotenv", lambda: None)
    monkeypatch.setattr(build_models, "build_client", lambda: client)
    monkeypatch.setattr(build_models, "sql_files", lambda: sorted(tmp_path.glob("*.sql")))

    build_models.main()

    assert [c.args[0] for c in client.query.call_args_list] == ["SELECT 1", "SELECT 2"]


def test_main_loads_the_env_file_before_connecting(monkeypatch):
    calls = []
    monkeypatch.setattr(build_models, "load_dotenv", lambda: calls.append("env"))
    monkeypatch.setattr(build_models, "build_client", lambda: calls.append("client"))
    monkeypatch.setattr(build_models, "sql_files", lambda: [])

    build_models.main()

    assert calls == ["env", "client"]


def test_sql_files_run_staging_before_models(monkeypatch, tmp_path):
    staging = tmp_path / "staging"
    models = tmp_path / "models"
    staging.mkdir()
    models.mkdir()
    (staging / "stg_x.sql").write_text("SELECT 'staging'")
    (models / "dim_x.sql").write_text("SELECT 'model'")
    monkeypatch.setattr(build_models, "STAGING_DIR", staging)
    monkeypatch.setattr(build_models, "MODELS_DIR", models)

    assert [p.name for p in build_models.sql_files()] == ["stg_x.sql", "dim_x.sql"]


def test_real_staging_runs_before_every_model():
    names = [p.name for p in build_models.sql_files()]

    assert max(i for i, n in enumerate(names) if n.startswith("stg_")) < min(
        i for i, n in enumerate(names) if not n.startswith("stg_")
    )


def test_real_models_run_dimensions_before_facts_and_reports():
    names = [p.name for p in build_models.model_files()]

    last_dimension = max(i for i, n in enumerate(names) if n.startswith("dim_"))
    first_dependent = min(i for i, n in enumerate(names) if n.startswith(("fct_", "rpt_")))

    assert last_dimension < first_dependent


def test_real_reports_run_after_the_fact_and_the_views_they_read():
    names = [p.name for p in build_models.model_files()]

    assert names.index("fct_station_price_daily.sql") < names.index("rpt_fleet_saving_daily.sql")
    assert names.index("rpt_fleet_saving_daily.sql") < names.index("rpt_fleet_saving_yearly.sql")
