import pytest


@pytest.fixture(autouse=True)
def bigquery_names(monkeypatch):
    """Fixed project and dataset for every test, so none depends on the developer's own .env."""
    monkeypatch.setenv("GCP_PROJECT", "test-project")
    monkeypatch.setenv("BQ_DATASET", "test_dataset")
