from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src import build_models, export_dashboard, run_sql_tests, sql_template

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
ALL_SQL = sorted(SQL_DIR.rglob("*.sql"))


def sql_file(tmp_path, text):
    path = tmp_path / "query.sql"
    path.write_text(text, encoding="utf-8")
    return path


def test_read_sql_fills_in_the_configured_project_and_dataset(tmp_path):
    path = sql_file(tmp_path, "SELECT 'Gasóleo' FROM `${dataset}.dim_date`")

    assert sql_template.read_sql(path) == "SELECT 'Gasóleo' FROM `test-project.test_dataset.dim_date`"


def test_read_sql_fails_on_an_unknown_placeholder(tmp_path):
    with pytest.raises(KeyError, match="datset"):
        sql_template.read_sql(sql_file(tmp_path, "SELECT * FROM `${datset}.dim_date`"))


@pytest.mark.parametrize("variable", ["GCP_PROJECT", "BQ_DATASET"])
def test_read_sql_fails_when_a_name_is_not_configured(monkeypatch, tmp_path, variable):
    monkeypatch.delenv(variable)

    with pytest.raises(KeyError, match=variable):
        sql_template.read_sql(sql_file(tmp_path, "SELECT 1"))


@pytest.mark.parametrize("project", ["fuel-monitor-pt", "abc123", "example.com:my-project"])
def test_read_sql_accepts_every_valid_form_of_project_id(monkeypatch, tmp_path, project):
    monkeypatch.setenv("GCP_PROJECT", project)

    assert sql_template.read_sql(sql_file(tmp_path, "${dataset}")) == f"{project}.test_dataset"


@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("GCP_PROJECT", "my-project`; DROP"),
        ("GCP_PROJECT", "My-Project"),
        ("GCP_PROJECT", "1-project"),
        ("GCP_PROJECT", "my-project-"),
        ("GCP_PROJECT", "short"),
        ("GCP_PROJECT", "a" * 31),
        ("BQ_DATASET", "a.b"),
        ("BQ_DATASET", ""),
    ],
)
def test_read_sql_refuses_an_invalid_name_before_it_reaches_bigquery(monkeypatch, tmp_path, variable, value):
    monkeypatch.setenv(variable, value)

    with pytest.raises(ValueError, match=variable):
        sql_template.read_sql(sql_file(tmp_path, "SELECT 1"))


@pytest.mark.parametrize("path", ALL_SQL, ids=lambda p: p.name)
def test_no_sql_file_names_a_project_and_every_one_can_be_filled_in(path):
    assert "fuel-monitor-pt" not in path.read_text(encoding="utf-8")
    assert "`test-project.test_dataset." in sql_template.read_sql(path)


def test_every_runner_sends_the_filled_in_sql(tmp_path):
    path = sql_file(tmp_path, "SELECT 1 FROM `${dataset}.t`")
    expected = "SELECT 1 FROM `test-project.test_dataset.t`"
    client = MagicMock()

    build_models.run_model(client, path)
    export_dashboard.run_query(client, path, window_days=30)
    run_sql_tests.run_one(client, path)

    assert {call.args[0] for call in client.query.call_args_list} == {expected}


def test_main_prints_the_filled_in_sql_to_run_by_hand(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sql_template, "load_dotenv", lambda: None)

    sql_template.main([str(sql_file(tmp_path, "SELECT 1 FROM `${dataset}.t`"))])

    assert capsys.readouterr().out.strip() == "SELECT 1 FROM `test-project.test_dataset.t`"
