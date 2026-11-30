"""
Task 2 (Person 1): the app uses Person 1's own outlook_table(month) from task2/task2.py.

task2.py reads neighbourhood_month.parquet from the working folder; the repo stores that table
zipped, so we point it at the copy task6_adapter unzips into cache/. outlook_table() returns the
15-row table without calling the LLM or writing files: the assistant writes its own answer from it
(Person 1's outlook() with its own summary is what the command line uses).
"""
import task2.task2 as _t2
from task5.task6_adapter import parquet_path


def outlook(month):
    _t2.PARQUET = str(parquet_path())
    return _t2.outlook_table(month)
