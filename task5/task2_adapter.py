
"""
Adapter connecting Person 1's real Task 2 results
to Person 4's SafeStay application.
"""

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PARQUET = ROOT / "neighbourhood_month.parquet"
CSV = ROOT / "neighbourhood_month.csv"


def ensure_incident_data():
    """Create the required Parquet file if missing."""
    if PARQUET.exists():
        return

    if not CSV.exists():
        raise FileNotFoundError(
            "Missing neighbourhood_month.csv"
        )

    df = pd.read_csv(CSV)
    df.to_parquet(PARQUET, index=False)


def outlook(month: int) -> pd.DataFrame:
    """Return the real 15-row Task 2 outlook."""

    ensure_incident_data()

    from task2.task2 import outlook as task2_outlook

    result = task2_outlook(
        month,
        summarize=False,
        write_files=False,
    )

    table = result["table"]

    if not isinstance(table, pd.DataFrame):
        raise TypeError(
            "Task 2 did not return a DataFrame."
        )

    if len(table) != 15:
        raise ValueError(
            f"Expected 15 rows, got {len(table)}."
        )

    return table.copy()
