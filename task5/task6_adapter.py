"""
Task 6 (Person 3): best_months() is used exactly as Person 3 wrote it.

Their function reads the Task 1 table neighbourhood_month.parquet. The repo stores that table
zipped (neighbourhood_month.zip), so the app unzips it once into cache/ (which git ignores) and
passes that path in. Without it, Person 3's code would rank months on temperature only.
"""
import zipfile
from pathlib import Path

from task6.t6_best_months import best_months as _best_months

ROOT = Path(__file__).resolve().parent.parent
PARQUET = ROOT / "cache" / "task6_app" / "neighbourhood_month.parquet"


def parquet_path():
    """The Task 1 table: Person 1's local copy if present, else unzipped once into cache/."""
    root_copy = ROOT / "neighbourhood_month.parquet"
    if root_copy.exists():
        return root_copy
    if not PARQUET.exists():
        with zipfile.ZipFile(ROOT / "neighbourhood_month.zip") as z:
            z.extractall(PARQUET.parent)
    return PARQUET


def best_months():
    return _best_months(parquet_path=parquet_path())
