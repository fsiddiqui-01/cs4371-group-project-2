"""
The ONE place where the app gets teammates' functions.

Anything not delivered yet comes from task5/stubs.py (placeholder data). When a teammate pushes
their real function, change only the matching line below and remove its name from STUBBED.
"""
# Person 1 (Task 2). Real one, once wrapped as a function:  from task2.task2 import outlook
from task5.stubs import outlook

# Person 2 (Task 4): REAL, through a small adapter that renames their columns.
from task5.person2_adapter import search_hotels, nearby, all_hotels, map_hotels

# Person 2 (Task 8): REAL, through the same adapter (it keeps outputs/t8_*.csv untouched).
from task5.person2_adapter import places, all_attractions

# Person 3 (Task 6): REAL. The adapter only unzips the Task 1 table their code reads.
from task5.task6_adapter import best_months

# LLM calls for Task 5. Person 3's shared llm.py takes (system, user) arguments; the assistant
# sends whole message lists (it needs the retry conversation), so it keeps task5/llm_temp.py,
# which follows the same rules: temperature 0, keys from .env, disk cache, 1 s between calls.
from task5.llm_temp import chat, parse_json, numbers_ok, COUNTER

# Which parts are still placeholders (shown as a warning in the app).
STUBBED = ["outlook (Task 2)"]
