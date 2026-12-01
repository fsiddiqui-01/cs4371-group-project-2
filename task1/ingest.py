import os, json, time, requests
from pathlib import Path

URL = "https://data.seattle.gov/resource/tazs-3rd5.json"
DATE_COL, ID_COL = "offense_date", "offense_id"

cache = Path("cache/incidents")
cache.mkdir(parents=True, exist_ok=True)

token = os.environ.get("SOCRATA_APP_TOKEN", "")
headers = {"X-App-Token": token} if token else {}

where = f"{DATE_COL} >= '2022-01-01T00:00:00' AND {DATE_COL} < '2025-01-01T00:00:00'"
limit, offset = 50000, 0

while True:
    f = cache / f"page_{offset:08d}.json"
    if not f.exists():
        r = requests.get(URL, headers=headers, timeout=120,
                         params={"$where": where, "$limit": limit,
                                 "$offset": offset, "$order": ID_COL})
        r.raise_for_status()
        f.write_text(json.dumps({"retrieved": time.time(), "rows": r.json()}))
        print("downloaded", f.name)
        time.sleep(1)
    rows = json.loads(f.read_text())["rows"]
    print(f.name, len(rows), "rows")
    if len(rows) < limit:
        break
    offset += limit
