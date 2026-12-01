import json, glob
import pandas as pd

rows = []
for f in sorted(glob.glob("cache/incidents/page_*.json")):
    rows += json.load(open(f))["rows"]
df = pd.DataFrame(rows).astype(str)
df.to_parquet("raw.parquet", index=False)
print("rows:", len(df))
print(df.columns.tolist())
