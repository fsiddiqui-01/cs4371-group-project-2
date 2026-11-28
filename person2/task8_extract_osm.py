
from pathlib import Path

import osmium
import pandas as pd


INPUT_FILE = Path("data/osm/Seattle.osm.pbf")
OUTPUT_FILE = Path("outputs/t8_attractions_raw.csv")

# Approximate Seattle study area
SOUTH, WEST = 47.49, -122.44
NORTH, EAST = 47.74, -122.24

TOURISM_TYPES = {
    "museum",
    "gallery",
    "viewpoint",
    "zoo",
    "aquarium",
    "theme_park",
    "attraction",
}


class AttractionExtractor(osmium.SimpleHandler):

    def __init__(self):
        super().__init__()
        self.records = []

    def save_attraction(self, osm_type, osm_id, tags, lat, lon):

        name = tags.get("name")

        if not name:
            return

        if not (SOUTH <= lat <= NORTH):
            return

        if not (WEST <= lon <= EAST):
            return

        tourism = tags.get("tourism")
        leisure = tags.get("leisure")

        if tourism in TOURISM_TYPES:
            category = tourism
        elif leisure == "park":
            category = "park"
        else:
            return

        wikipedia = tags.get("wikipedia")
        wikidata = tags.get("wikidata")

        self.records.append({
            "osm_type": osm_type,
            "osm_id": osm_id,
            "name": name,
            "latitude": lat,
            "longitude": lon,
            "category": category,
            "wikipedia": wikipedia,
            "wikidata": wikidata,
            "has_wikipedia": bool(wikipedia or wikidata),
        })

    def node(self, node):

        if not node.location.valid():
            return

        self.save_attraction(
            "node",
            node.id,
            node.tags,
            node.location.lat,
            node.location.lon,
        )

    def way(self, way):

        # Only process named attractions or parks.
        tags = way.tags

        if not tags.get("name"):
            return

        if (
            tags.get("tourism") not in TOURISM_TYPES
            and tags.get("leisure") != "park"
        ):
            return

        # Approximate representative location using
        # the average of available way coordinates.
        coordinates = []

        for node in way.nodes:
            if node.location.valid():
                coordinates.append((
                    node.location.lat,
                    node.location.lon,
                ))

        if not coordinates:
            return

        lat = sum(p[0] for p in coordinates) / len(coordinates)
        lon = sum(p[1] for p in coordinates) / len(coordinates)

        self.save_attraction(
            "way",
            way.id,
            tags,
            lat,
            lon,
        )


def main():

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Missing OpenStreetMap file: {INPUT_FILE}"
        )

    print("Reading Seattle OpenStreetMap extract...", flush=True)

    extractor = AttractionExtractor()

    extractor.apply_file(
        str(INPUT_FILE),
        locations=True,
    )

    df = pd.DataFrame(extractor.records)

    if df.empty:
        raise RuntimeError("No attractions found.")

    # Remove repeated OSM element references.
    df = df.drop_duplicates(
        subset=["osm_type", "osm_id"]
    )

    # Sort for easier inspection.
    df = df.sort_values(
        ["category", "name"]
    ).reset_index(drop=True)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False,
    )

    print("\n===== EXTRACTION RESULTS =====")
    print("Named attractions:", len(df))

    print("\nCategories:")
    print(df["category"].value_counts())

    print("\nAttractions with Wikipedia/Wikidata:")
    print(int(df["has_wikipedia"].sum()))

    print("\nFirst 15 attractions:")
    print(
        df[
            [
                "name",
                "category",
                "latitude",
                "longitude",
                "has_wikipedia",
            ]
        ].head(15).to_string(index=False)
    )

    print("\nSaved to:", OUTPUT_FILE)


if __name__ == "__main__":
    main()
