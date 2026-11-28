
from pathlib import Path

import numpy as np
import pandas as pd

from person2.task8_incidents import get_monthly_incidents


OUTPUT_DIR = Path("outputs")
HOTELS_FILE = OUTPUT_DIR / "t4_hotels.csv"

MONTHS = [7, 12]
BUDGET = 150.0


def normalize(series, higher_is_better=True):
    """Normalize numeric values to a 0-1 scale."""
    values = pd.to_numeric(series, errors="coerce")
    minimum = values.min()
    maximum = values.max()

    if pd.isna(minimum) or pd.isna(maximum):
        return pd.Series(0.0, index=series.index)

    if maximum == minimum:
        return pd.Series(1.0, index=series.index)

    scaled = (values - minimum) / (maximum - minimum)

    if not higher_is_better:
        scaled = 1 - scaled

    return scaled.fillna(0.0)


def rank_attractions(month):
    path = OUTPUT_DIR / f"t8_attractions_{month:02d}_analysis.csv"
    df = pd.read_csv(path)

    # Only rank attractions mapped to actual study neighborhoods
    df = df.dropna(
        subset=["neighborhood", "avg_monthly_incidents"]
    ).copy()


    # Remove duplicate OSM records representing
    # the same named attraction within 100 meters.
    # Preserve places with the same name that are
    # genuinely located farther apart.

    df["_normalized_name"] = (
        df["name"]
        .astype(str)
        .str.strip()
        .str.casefold()
        .str.replace(r"\s+", " ", regex=True)
    )

    before = len(df)
    keep_indices = []

    for name, group in df.groupby(
        "_normalized_name", sort=False
    ):
        kept_locations = []

        for idx, record in group.iterrows():
            lat = float(record["latitude"])
            lon = float(record["longitude"])

            is_duplicate = False

            for previous_lat, previous_lon in kept_locations:
                from utils.geography import haversine

                distance_km = haversine(
                    lat, lon,
                    previous_lat, previous_lon
                )

                if distance_km <= 0.1:
                    is_duplicate = True
                    break

            if not is_duplicate:
                keep_indices.append(idx)
                kept_locations.append((lat, lon))

    df = df.loc[keep_indices].copy()
    df = df.drop(columns=["_normalized_name"])

    print(
        f"Removed {before - len(df)} "
        "duplicate attraction records."
    )

    if df.empty:
        raise ValueError("No matched attractions to rank.")

    df["has_wikipedia"] = (
        df["has_wikipedia"]
        .astype(str)
        .str.lower()
        .eq("true")
    )

    df["hotels_within_1km"] = pd.to_numeric(
        df["hotels_within_1km"],
        errors="coerce"
    ).fillna(0)

    df["cheapest_nearby_rate"] = pd.to_numeric(
        df["cheapest_nearby_rate"],
        errors="coerce"
    )

    # Count at most 10 nearby hotels toward proximity score
    hotel_score = (
        df["hotels_within_1km"].clip(0, 10) / 10
    )

    incident_score = normalize(
        df["avg_monthly_incidents"],
        higher_is_better=False
    )

    affordable = (
        df["cheapest_nearby_rate"].notna()
        & (df["cheapest_nearby_rate"] <= BUDGET)
    )

    # Modest preference for non-park attractions
    # to prevent the very large park category dominating
    diversity_score = (
        df["category"].astype(str).ne("park")
    ).astype(float)

    df["attraction_score"] = (
        df["has_wikipedia"].astype(float) * 20
        + incident_score * 30
        + hotel_score * 20
        + affordable.astype(float) * 15
        + diversity_score * 15
    ).round(2)

    df = df.sort_values(
        ["attraction_score", "name"],
        ascending=[False, True]
    ).reset_index(drop=True)

    df.insert(0, "rank", range(1, len(df) + 1))

    output = OUTPUT_DIR / f"t8_attractions_{month:02d}.csv"
    df.to_csv(output, index=False)

    print(f"\n===== TOP 10 ATTRACTIONS: MONTH {month} =====")
    print(df[
        [
            "rank", "name", "category", "neighborhood",
            "attraction_score", "hotels_within_1km",
            "cheapest_nearby_rate", "avg_monthly_incidents"
        ]
    ].head(10).to_string(index=False))

    print("Saved:", output)
    return df


def rank_neighborhoods(month, attractions):
    hotels = pd.read_csv(HOTELS_FILE)
    incidents = get_monthly_incidents(month)

    hotels["cheapest_nightly_rate"] = pd.to_numeric(
        hotels["cheapest_nightly_rate"],
        errors="coerce"
    )

    hotels["neighborhood"] = (
        hotels["neighborhood"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # Count mapped attractions per neighborhood
    attraction_counts = (
        attractions.groupby("neighborhood")
        .agg(
            attraction_count=("osm_id", "count"),
            nonpark_attractions=(
                "category",
                lambda s: int((s != "park").sum())
            )
        )
        .reset_index()
    )

    # One row per hotel; deduplicate by hotel identifier
    hotels = hotels.drop_duplicates(subset=["hotel_key"])

    hotel_stats = (
        hotels.groupby("neighborhood")
        .agg(
            total_hotels=("hotel_key", "count"),
            budget_hotels=(
                "cheapest_nightly_rate",
                lambda s: int((s <= BUDGET).sum())
            ),
            median_nightly_rate=(
                "cheapest_nightly_rate", "median"
            )
        )
        .reset_index()
    )

    result = incidents.merge(
        attraction_counts,
        on="neighborhood",
        how="left"
    ).merge(
        hotel_stats,
        on="neighborhood",
        how="left"
    )

    for col in [
        "attraction_count",
        "nonpark_attractions",
        "total_hotels",
        "budget_hotels"
    ]:
        result[col] = result[col].fillna(0).astype(int)

    # Exclude neighborhoods with no mapped attractions
    result = result[result["attraction_count"] > 0].copy()

    # Use logarithmic scaling so large park counts
    # do not overwhelm every other factor.
    attraction_score = normalize(
        np.log1p(result["attraction_count"])
    )

    incident_score = normalize(
        result["avg_monthly_incidents"],
        higher_is_better=False
    )

    budget_score = normalize(
        result["budget_hotels"]
    )

    # A neighborhood without priced hotels receives 0
    median_score = normalize(
        result["median_nightly_rate"],
        higher_is_better=False
    )
    median_score = median_score.where(
        result["median_nightly_rate"].notna(), 0
    )

    result["neighborhood_score"] = (
        attraction_score * 30
        + incident_score * 25
        + budget_score * 25
        + median_score * 20
    ).round(2)

    result = result.sort_values(
        ["neighborhood_score", "neighborhood"],
        ascending=[False, True]
    ).reset_index(drop=True)

    result.insert(0, "rank", range(1, len(result) + 1))

    output = OUTPUT_DIR / f"t8_neighbourhoods_{month:02d}.csv"
    result.to_csv(output, index=False)

    print(f"\n===== TOP 5 NEIGHBORHOODS: MONTH {month} =====")
    print(result[
        [
            "rank", "neighborhood", "neighborhood_score",
            "attraction_count", "avg_monthly_incidents",
            "budget_hotels", "median_nightly_rate"
        ]
    ].head(5).to_string(index=False))

    print("Saved:", output)
    return result


def main():
    print("Task 8 attraction and neighborhood rankings")
    print(f"Hotel budget: ${BUDGET:.2f}/night")

    for month in MONTHS:
        attractions = rank_attractions(month)
        rank_neighborhoods(month, attractions)

    print("\nPASS: July and December rankings generated.")


if __name__ == "__main__":
    main()
