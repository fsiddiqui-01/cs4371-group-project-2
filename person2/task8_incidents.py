
from pathlib import Path

import pandas as pd

INCIDENTS_FILE = Path("neighbourhood_month.csv")


def get_monthly_incidents(month):
    """
    Return average incident counts by neighborhood
    for a selected month across 2022-2024.

    Also track how many years contribute data.
    """
    if not isinstance(month, int) or not 1 <= month <= 12:
        raise ValueError("Month must be an integer from 1 to 12.")

    df = pd.read_csv(INCIDENTS_FILE)

    required = {"neighborhood", "year", "month", "total"}

    if not required.issubset(df.columns):
        raise ValueError("Incident CSV is missing required columns.")

    monthly = df[
        (df["month"] == month)
        & (df["year"].between(2022, 2024))
    ].copy()

    monthly["neighborhood"] = (
        monthly["neighborhood"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    results = (
        monthly.groupby("neighborhood")
        .agg(
            avg_monthly_incidents=("total", "mean"),
            years_available=("year", "nunique"),
        )
        .reset_index()
    )

    results["avg_monthly_incidents"] = (
        results["avg_monthly_incidents"].round(2)
    )

    results["complete_history"] = (
        results["years_available"] == 3
    )

    return results.sort_values(
        "avg_monthly_incidents",
        ascending=False,
    ).reset_index(drop=True)


if __name__ == "__main__":
    for month in [7, 12]:
        print(f"\n===== MONTH {month} =====")

        result = get_monthly_incidents(month)

        print("Neighborhoods:", len(result))

        print(
            result.head(10).to_string(index=False)
        )

        incomplete = result[
            ~result["complete_history"]
        ]

        print(
            "\nNeighborhoods missing one or more years:",
            len(incomplete),
        )

        if not incomplete.empty:
            print(incomplete.to_string(index=False))
