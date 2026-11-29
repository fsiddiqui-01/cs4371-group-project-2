
"""
Task 8: Generate grounded monthly attraction summaries.

Uses Person 3's shared llm.py integration.
Creates July and December Markdown reports.

Ranking tables are generated directly from CSV data.
LLM explanations are checked for unsupported numbers.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from llm import LLMError, grounded_summary, STATS


OUTPUT_DIR = Path("outputs")
MONTHS = {7: "July", 12: "December"}
BUDGET = 150.0


SYSTEM_PROMPT = """
You are writing a factual summary for SafeStay, a
student-built Seattle travel recommendation system.

Follow these rules:
- Use only the supplied ranking data.
- Do not introduce new numerical claims.
- Do not invent attraction features, opening hours,
  admission prices, transit options, or hotel amenities.
- Do not claim a neighborhood is objectively safe.
- Historical incident counts are not personal safety rates.
- Hotel prices are cached snapshots, not live quotes
  for the month being discussed.
- Explain rankings as results of the scoring methodology.
- Keep the writing concise and natural.
- Use plain paragraphs, not a table.
- Do not claim that the scoring system measures visitor appeal.
- Do not infer that lower incident counts prove an area is safer.
- Do not attribute incident counts to tourism, foot traffic,
  or other causes without supporting evidence.
- When comparing scores, verify which value is higher.
- Describe hotel counts exactly rather than using
  approximate ranges that exclude supplied values.

"""


def load_rankings(month):
    attractions_path = (
        OUTPUT_DIR / f"t8_attractions_{month:02d}.csv"
    )

    neighborhoods_path = (
        OUTPUT_DIR / f"t8_neighbourhoods_{month:02d}.csv"
    )

    attractions = pd.read_csv(attractions_path).head(10)
    neighborhoods = pd.read_csv(neighborhoods_path).head(5)

    if len(attractions) < 10:
        raise ValueError(
            f"Month {month}: fewer than 10 ranked attractions."
        )

    if len(neighborhoods) < 5:
        raise ValueError(
            f"Month {month}: fewer than 5 ranked neighborhoods."
        )

    return attractions, neighborhoods


def format_number(value, decimals=2):
    if pd.isna(value):
        return "N/A"

    return f"{float(value):.{decimals}f}"


def make_attraction_table(df):
    lines = [
        "| Rank | Attraction | Neighborhood | Score | "
        "Hotels within 1 km | Cheapest nearby rate | "
        "Average monthly incidents |",
        "|---:|---|---|---:|---:|---:|---:|",
    ]

    for _, row in df.iterrows():
        rate = (
            f"${float(row['cheapest_nearby_rate']):.2f}"
            if pd.notna(row["cheapest_nearby_rate"])
            else "N/A"
        )

        lines.append(
            f"| {int(row['rank'])} "
            f"| {str(row['name']).replace('|', '/')} "
            f"| {row['neighborhood']} "
            f"| {format_number(row['attraction_score'])} "
            f"| {int(row['hotels_within_1km'])} "
            f"| {rate} "
            f"| {format_number(row['avg_monthly_incidents'])} |"
        )

    return "\n".join(lines)


def make_neighborhood_table(df):
    lines = [
        "| Rank | Neighborhood | Score | Attractions | "
        "Hotels within budget | Median hotel rate | "
        "Average monthly incidents |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]

    for _, row in df.iterrows():
        median = (
            f"${float(row['median_nightly_rate']):.2f}"
            if pd.notna(row["median_nightly_rate"])
            else "N/A"
        )

        lines.append(
            f"| {int(row['rank'])} "
            f"| {row['neighborhood']} "
            f"| {format_number(row['neighborhood_score'])} "
            f"| {int(row['attraction_count'])} "
            f"| {int(row['budget_hotels'])} "
            f"| {median} "
            f"| {format_number(row['avg_monthly_incidents'])} |"
        )

    return "\n".join(lines)


def records_for_prompt(df, columns):
    """
    Supply only the intended ranking fields.
    This is also the data used by the number validator.
    """
    selected = df[columns].copy()
    selected = selected.where(pd.notna(selected), None)

    return selected.to_dict(orient="records")


def get_ai_explanation(title, data, question):
    """
    Generate an LLM explanation and validate
    all numerical claims against the input data.
    """
    print(f"Generating AI explanation: {title}", flush=True)

    supplied_data = {
        "month": question["month"],
        "budget_usd_per_night": BUDGET,
        "rankings": data,
    }

    user_prompt = (
        f"Selected month: {question['month_name']}.\n"
        f"Hotel budget: ${BUDGET:.2f} per night.\n\n"
        f"Rankings:\n"
        f"{json.dumps(supplied_data, indent=2, default=str)}\n\n"
        f"{question['instruction']}\n\n"
        "Write 2 or 3 short paragraphs explaining why "
        "the highest-ranked choices performed well. "
        "Mention relevant tradeoffs. "
        "Use only names and figures from the data. "
        "Avoid inventing additional facts."
    )

    try:
        explanation, validation_log = grounded_summary(
            system=SYSTEM_PROMPT,
            user=user_prompt,
            data=supplied_data,
            provider="groq",
            retries=2,
        )

        passed = explanation is not None

        return explanation, {
            "section": title,
            "passed": passed,
            "attempts": validation_log,
        }

    except (LLMError, ValueError) as error:
        print(f"LLM unavailable for {title}: {error}")

        return None, {
            "section": title,
            "passed": False,
            "error": str(error),
            "attempts": [],
        }


def generate_month(month, month_name):
    attractions, neighborhoods = load_rankings(month)

    attraction_data = records_for_prompt(
        attractions,
        [
            "rank",
            "name",
            "category",
            "neighborhood",
            "attraction_score",
            "hotels_within_1km",
            "cheapest_nearby_rate",
            "avg_monthly_incidents",
            "has_wikipedia",
        ],
    )

    neighborhood_data = records_for_prompt(
        neighborhoods,
        [
            "rank",
            "neighborhood",
            "neighborhood_score",
            "attraction_count",
            "budget_hotels",
            "median_nightly_rate",
            "avg_monthly_incidents",
        ],
    )

    attraction_explanation, attraction_log = get_ai_explanation(
        f"{month_name} attractions",
        attraction_data,
        {
            "month": month,
            "month_name": month_name,
            "instruction": (
                "Explain the top attraction recommendations "
                "using their actual ranking scores, nearby "
                "hotel access, and neighborhood incident "
                "averages. Clearly distinguish ranking "
                "scores from objective safety measurements."
            ),
        },
    )

    neighborhood_explanation, neighborhood_log = get_ai_explanation(
        f"{month_name} neighborhoods",
        neighborhood_data,
        {
            "month": month,
            "month_name": month_name,
            "instruction": (
                "Explain the strongest neighborhoods and "
                "their tradeoffs using attraction counts, "
                "hotel affordability, median rates, and "
                "historical incident averages."
            ),
        },
    )

    if attraction_explanation is None:
        attraction_explanation = (
            "An AI explanation was not accepted by the "
            "numerical validation process. Refer to the "
            "verified attraction ranking table above."
        )

    if neighborhood_explanation is None:
        neighborhood_explanation = (
            "An AI explanation was not accepted by the "
            "numerical validation process. Refer to the "
            "verified neighborhood ranking table above."
        )

    report = f"""# SafeStay Seattle — {month_name} Recommendations

## Overview

This report ranks Seattle attractions and neighborhoods
using OpenStreetMap location data, Task 4 hotel-rate
snapshots, and historical Seattle neighborhood incident
statistics from 2022–2024.

The selected month is **{month_name}**.
The example hotel budget is **${BUDGET:.2f} per night**.

## Top 10 attractions

{make_attraction_table(attractions)}

### AI-generated attraction explanation

{attraction_explanation}

## Top 5 neighborhoods

{make_neighborhood_table(neighborhoods)}

### AI-generated neighborhood explanation

{neighborhood_explanation}

## Methodology

**Attraction scoring:** Wikipedia/Wikidata tag (20 points),
lower historical incident count (30 points),
hotel proximity (20 points),
affordable nearby hotel (15 points), and
non-park attraction bonus (15 points).

**Neighborhood scoring:** Attraction count (30 points),
lower historical incident count (25 points),
number of budget hotels (25 points), and
median hotel rate (20 points).

Both scores are relative to the dataset being ranked,
not absolute quality or safety ratings.

## Data limitations

- Incident values are historical neighborhood-level
  monthly averages from 2022, 2023, and 2024.
- Incident counts are not adjusted for neighborhood
  population, visitors, or geographic area.
- Hotel prices are cached Task 4 snapshots, not
  live prices or verified quotes for {month_name}.
- Hotel rates may exclude taxes and fees.
- The source hotel API does not verify rates for
  a specified number of guests.
- Attractions without a matching Seattle
  neighborhood were excluded from ranking.
- Duplicate OSM attractions were filtered using
  normalized names and geographic proximity.
- The LLM's numerical claims are checked against
  supplied ranking data, but descriptive claims
  still require human review.

## Data sources

- OpenStreetMap Seattle extract (BBBike)
- SafeStay Task 4 hotel dataset (Xotelo)
- SafeStay Task 1 neighborhood incident dataset
- SafeStay Task 8 deterministic scoring calculations
- Groq openai/gpt-oss-120b for generated explanations
"""

    # Trim incidental leading spaces in the Markdown
    output_path = OUTPUT_DIR / f"t8_summary_{month:02d}.md"
    output_path.write_text(report, encoding="utf-8")

    print("Saved:", output_path)

    return {
        "month": month,
        "month_name": month_name,
        "attractions": attraction_log,
        "neighborhoods": neighborhood_log,
        "report": str(output_path),
    }


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Generating Task 8 monthly summaries...")

    logs = []

    for month, month_name in MONTHS.items():
        print(f"\n===== {month_name.upper()} =====")
        logs.append(generate_month(month, month_name))

    validation_path = (
        OUTPUT_DIR / "t8_summary_validation.json"
    )

    validation_path.write_text(
        json.dumps(
            {
                "generated_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "provider": "groq",
                "results": logs,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print("\n===== RESULTS =====")
    print("Validation log:", validation_path)
    print("API calls:", STATS["api_calls"])
    print("Cache hits:", STATS["cache_hits"])

    for entry in logs:
        print(
            entry["month_name"],
            "attractions passed:",
            entry["attractions"]["passed"],
            "| neighborhoods passed:",
            entry["neighborhoods"]["passed"],
        )

    print("\nMonthly reports generated.")


if __name__ == "__main__":
    main()
