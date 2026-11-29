
from pathlib import Path

import pandas as pd

from utils.geography import (
    find_neighborhood,
    haversine,
    load_neighborhoods,
)

from person2.task8_incidents import get_monthly_incidents


# ==========================================
# FILE PATHS
# ==========================================

HOTELS_FILE = Path("outputs/t4_hotels.csv")
ATTRACTIONS_FILE = Path("outputs/t8_attractions_raw.csv")
OUTPUT_DIR = Path("outputs")


# ==========================================
# 1. GEOGRAPHIC ATTRACTION ANALYSIS
# ==========================================

def analyze_attractions(attractions, hotels):
    """
    For each attraction:
    - Determine its Seattle neighborhood.
    - Find hotels within 1 km.
    - Count nearby hotels.
    - Identify the cheapest nearby hotel.
    """

    geojson = load_neighborhoods()
    results = []

    for _, attraction in attractions.iterrows():

        lat = float(attraction["latitude"])
        lon = float(attraction["longitude"])

        # Find attraction neighborhood
        neighborhood = find_neighborhood(
            lat,
            lon,
            geojson,
        )

        nearby = []

        # Check distance to each hotel
        for _, hotel in hotels.iterrows():

            hotel_lat = hotel["latitude"]
            hotel_lon = hotel["longitude"]

            if pd.isna(hotel_lat) or pd.isna(hotel_lon):
                continue

            distance = haversine(
                lat,
                lon,
                float(hotel_lat),
                float(hotel_lon),
            )

            # Hotels within 1 kilometer
            if distance <= 1.0:

                nearby.append({
                    "hotel_name": hotel["name"],
                    "hotel_key": hotel["hotel_key"],
                    "distance_km": distance,
                    "nightly_rate": pd.to_numeric(
                        hotel["cheapest_nightly_rate"],
                        errors="coerce",
                    ),
                })

        # Count all hotels within 1 km
        hotel_count = len(nearby)

        # Only consider hotels with valid prices
        priced_hotels = [
            hotel
            for hotel in nearby
            if pd.notna(hotel["nightly_rate"])
        ]

        # Cheapest valid nearby hotel
        cheapest = (
            min(
                priced_hotels,
                key=lambda hotel: hotel["nightly_rate"],
            )
            if priced_hotels
            else None
        )

        result = attraction.to_dict()

        result.update({
            "neighborhood": neighborhood,
            "hotels_within_1km": hotel_count,
            "cheapest_nearby_hotel": (
                cheapest["hotel_name"]
                if cheapest
                else None
            ),
            "cheapest_nearby_hotel_key": (
                cheapest["hotel_key"]
                if cheapest
                else None
            ),
            "cheapest_nearby_rate": (
                cheapest["nightly_rate"]
                if cheapest
                else None
            ),
        })

        results.append(result)

    return pd.DataFrame(results)


# ==========================================
# 2. MONTHLY INCIDENT INTEGRATION
# ==========================================

def add_incident_statistics(attractions, month):
    """
    Add average neighborhood incident counts
    for a selected month using data from
    2022, 2023, and 2024.
    """

    incidents = get_monthly_incidents(month)

    result = attractions.copy()

    # Normalize neighborhood names
    result["neighborhood"] = (
        result["neighborhood"]
        .astype("string")
        .str.strip()
        .str.upper()
    )

    # Join attractions with incident data
    result = result.merge(
        incidents[
            [
                "neighborhood",
                "avg_monthly_incidents",
                "years_available",
                "complete_history",
            ]
        ],
        on="neighborhood",
        how="left",
        validate="many_to_one",
    )

    return result


# ==========================================
# 3. RUN ANALYSIS FOR A SELECTED MONTH
# ==========================================

def run_monthly_analysis(attractions, hotels, month):
    """
    Combine hotel proximity, neighborhood
    mapping, and monthly incident statistics.
    """

    print(f"\n===== ANALYZING MONTH {month} =====")

    geographic_results = analyze_attractions(
        attractions,
        hotels,
    )

    final_results = add_incident_statistics(
        geographic_results,
        month,
    )

    return final_results


# ==========================================
# 4. MAIN PROGRAM
# ==========================================

def main():

    print("Loading Seattle hotels...")

    hotels = pd.read_csv(HOTELS_FILE)

    print("Hotels loaded:", len(hotels))

    # --------------------------------------
    # REAL ATTRACTION DATA AVAILABLE
    # --------------------------------------

    if ATTRACTIONS_FILE.exists():

        print("\nLoading real Seattle attractions...")

        attractions = pd.read_csv(
            ATTRACTIONS_FILE
        )

        print("Attractions loaded:", len(attractions))

        OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True,
        )

        # Generate results for July and December
        for month in [7, 12]:

            results = run_monthly_analysis(
                attractions,
                hotels,
                month,
            )

            output_file = OUTPUT_DIR / (
                f"t8_attractions_{month:02d}_analysis.csv"
            )

            results.to_csv(
                output_file,
                index=False,
            )

            print("\nAttractions analyzed:", len(results))

            print(
                "Neighborhood matches:",
                results["neighborhood"].notna().sum(),
            )

            print(
                "Incident matches:",
                results[
                    "avg_monthly_incidents"
                ].notna().sum(),
            )

            print("\nFirst five results:")

            print(
                results[
                    [
                        "name",
                        "neighborhood",
                        "hotels_within_1km",
                        "cheapest_nearby_rate",
                        "avg_monthly_incidents",
                    ]
                ].head().to_string(index=False)
            )

            print("\nSaved:", output_file)

    # --------------------------------------
    # NO REAL ATTRACTION DATA YET
    # --------------------------------------

    else:

        print("\nNo real attraction CSV found.")
        print("Running temporary geographic test.")

        # Use an existing hotel's coordinates
        # to test the geographic calculations.
        # This is NOT a real attraction.

        sample = hotels.iloc[0]

        test_data = pd.DataFrame([
            {
                "name": "TEST LOCATION - NOT AN ATTRACTION",
                "latitude": sample["latitude"],
                "longitude": sample["longitude"],
            }
        ])

        # Test July
        july_results = run_monthly_analysis(
            test_data,
            hotels,
            month=7,
        )

        print("\n===== JULY TEST RESULTS =====")

        print(
            july_results[
                [
                    "name",
                    "neighborhood",
                    "hotels_within_1km",
                    "cheapest_nearby_hotel",
                    "cheapest_nearby_rate",
                    "avg_monthly_incidents",
                    "years_available",
                    "complete_history",
                ]
            ].to_string(index=False)
        )

        # Verify geographic calculation
        assert july_results[
            "neighborhood"
        ].notna().all()

        assert (
            july_results.iloc[0][
                "hotels_within_1km"
            ] >= 1
        )

        # Verify incident integration
        assert july_results[
            "avg_monthly_incidents"
        ].notna().all()

        assert july_results[
            "complete_history"
        ].all()

        print("\nPASS: July geographic and incident analysis.")

        # Test December
        december_results = run_monthly_analysis(
            test_data,
            hotels,
            month=12,
        )

        print("\n===== DECEMBER TEST RESULTS =====")

        print(
            december_results[
                [
                    "name",
                    "neighborhood",
                    "hotels_within_1km",
                    "cheapest_nearby_rate",
                    "avg_monthly_incidents",
                    "years_available",
                    "complete_history",
                ]
            ].to_string(index=False)
        )

        assert december_results[
            "avg_monthly_incidents"
        ].notna().all()

        assert december_results[
            "complete_history"
        ].all()

        print("\nPASS: December geographic and incident analysis.")

        print(
            "\nAll Task 8 analysis tests passed."
        )

        print(
            "No submission CSVs were generated "
            "using temporary test data."
        )


# ==========================================
# ENTRY POINT
# ==========================================

if __name__ == "__main__":
    main()
