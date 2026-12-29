"""SQL files with the project and dataset filled in.

The files in sql/ write `${dataset}.table`; GCP_PROJECT and BQ_DATASET say what `${dataset}` is. So the same files run on
any BigQuery project, and the names live in one place (the .env file, or the GitHub variables).

A placeholder instead of BigQuery's own default dataset, because a view must store the full name of the tables it reads.

To run a file by hand, print it filled in and paste it into the BigQuery console:
`python -m src.sql_template sql/analysis/readme_insights.sql`
"""

import argparse
import os
import re
import sys
from pathlib import Path
from string import Template

from dotenv import load_dotenv

# The names go inside backticks in the SQL, so anything that could close them or add a level is refused.
# Project ids: 6 to 30 lowercase letters, digits or hyphens, starting with a letter and not ending with a hyphen; old
# ones can carry a domain in front ("example.com:my-project").
VALID_NAMES = {
    "GCP_PROJECT": r"([a-z0-9.-]+:)?[a-z][a-z0-9-]{4,28}[a-z0-9]",
    "BQ_DATASET": r"[A-Za-z0-9_]+",
}


def configured_name(variable: str) -> str:
    """The value of the variable; fail if it is missing or is not a valid BigQuery name."""
    value = os.environ[variable]
    if not re.fullmatch(VALID_NAMES[variable], value):
        raise ValueError(f"{variable}={value!r} is not a valid BigQuery name")
    return value


def read_sql(path: Path) -> str:
    """The text of the file with `${dataset}` filled in; an unknown placeholder is an error."""
    dataset = f"{configured_name('GCP_PROJECT')}.{configured_name('BQ_DATASET')}"
    return Template(path.read_text(encoding="utf-8")).substitute(dataset=dataset)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Print a SQL file with the project and dataset filled in.")
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    load_dotenv()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # the Windows console default cannot print every character
    print(read_sql(args.file))


if __name__ == "__main__":
    main()
