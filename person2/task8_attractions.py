
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests


API_URLS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]
CACHE_FILE = Path("cache/person2/seattle_attractions.json")
OUTPUT_FILE = Path("outputs/t8_attractions_raw.csv")

# Approximate Seattle bounding box
SOUTH, WEST = 47.49, -122.44
NORTH, EAST = 47.74, -122.24

QUERY = f"""
[out:json][timeout:30];
(
  nwr["tourism"="museum"]["name"]
     ({SOUTH},{WEST},{NORTH},{EAST});
  nwr["tourism"="gallery"]["name"]
     ({SOUTH},{WEST},{NORTH},{EAST});
  nwr["tourism"="viewpoint"]["name"]
     ({SOUTH},{WEST},{NORTH},{EAST});
);
out center;
"""


def fetch_attractions():
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)

    if CACHE_FILE.exists():
        print("Using cached attraction data...")
        return json.loads(CACHE_FILE.read_text())["response"]

    print("Fetching Seattle attractions...", flush=True)


    data = None

    for api_url in API_URLS:
        try:
            print(f"Trying: {api_url}", flush=True)

            response = requests.post(
                api_url,
                data={"data": QUERY},
                headers={
                    "User-Agent": "SafeStay-CS4371-StudentProject/1.0"
                },
                timeout=45,
            )

            response.raise_for_status()
            candidate = response.json()

            if not isinstance(candidate.get("elements"), list):
                raise ValueError("Unexpected API response")

            data = candidate
            print("API request successful!")
            break

        except (
            requests.RequestException,
            ValueError,
        ) as error:
            print(f"Server failed: {error}")

    if data is None:
        raise RuntimeError(
            "All Overpass servers failed. "
            "Try again later or use smaller queries."
        )

    if "elements" not in data:
        raise RuntimeError("Unexpected Overpass API response")

    CACHE_FILE.write_text(
        json.dumps({
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "response": data,
        }, indent=2)
    )

    time.sleep(1)
    return data


def process_attractions(data):
    attractions = []
    seen = set()

    for element in data["elements"]:
        tags = element.get("tags", {})
        name = tags.get("name")

        if not name:
            continue

        location = element.get("center", element)
        latitude = location.get("lat")
        longitude = location.get("lon")

        if latitude is None or longitude is None:
            continue

        key = (element.get("type"), element.get("id"))

        if key in seen:
            continue

        seen.add(key)

        attractions.append({
            "osm_type": element.get("type"),
            "osm_id": element.get("id"),
            "name": name,
            "latitude": latitude,
            "longitude": longitude,
            "category": tags.get(
                "tourism",
                tags.get("leisure", "other")
            ),
            "wikipedia": tags.get("wikipedia"),
            "wikidata": tags.get("wikidata"),
            "has_wikipedia": bool(
                tags.get("wikipedia")
                or tags.get("wikidata")
            ),
        })

    df = pd.DataFrame(attractions)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)

    print("\n===== ATTRACTION SUMMARY =====")
    print("Named attractions:", len(df))

    if not df.empty:
        print("\nCategories:")
        print(df["category"].value_counts())

        print("\nFirst 10 attractions:")
        print(
            df[["name", "category", "latitude",
                "longitude", "has_wikipedia"]]
            .head(10).to_string(index=False)
        )

    print("\nSaved to:", OUTPUT_FILE)

    return df


if __name__ == "__main__":
    data = fetch_attractions()
    process_attractions(data)
