"""Task 2: monthly neighbourhood outlook (Seattle SPD incidents, 2022-2024).

Use as a module (this is what the assistant and the web app should call):
    from task2 import outlook, neighbourhood_stats
    r = outlook("july")            # also "jul" or 7
    r["table"]        # DataFrame, 15 rows: list, neighborhood, avg_incidents, avg_persons,
                      #   avg_property, share_of_city_pct, seasonal_ratio
    r["summary"]      # number-checked LLM text, or None
    r["passed"]       # True if the summary passed the number check
    r["llm_retrieved"]# unix time of the LLM call (show this on screen)
    r["error"]        # text if the LLM was unavailable (table is still returned)
    r["source"]       # source line to show under the answer
    neighbourhood_stats("july")    # all 58 neighbourhoods, indexed by name (for Task 8)
Command line:
    python3 task2.py july [min_avg]

Needs neighbourhood_month.parquet in the working folder and GROQ_API_KEY in the environment
(only for the summary; outlook(m, summarize=False) works without a key).
"""
import os, re, sys, json, time, calendar, functools
from pathlib import Path
import pandas as pd
import requests

PARQUET = "neighbourhood_month.parquet"
CACHE = Path("cache/llm")
MODEL = "openai/gpt-oss-120b"
SOURCE = ("Source: Seattle Police Department incident reports (data.seattle.gov), 2022-2024, "
          "processed with Spark. Summary written by gpt-oss-120b and number-checked in code.")

MONTHS = {n.lower(): i for i, n in enumerate(calendar.month_name) if n}
MONTHS.update({n.lower(): i for i, n in enumerate(calendar.month_abbr) if n})

SYSTEM = ("You write short travel summaries from a data table. Use ONLY numbers that appear in the table, "
          "exactly as written. Do not calculate new numbers, do not state counts or rankings as digits, "
          "and do not round. Say 'reported incidents', never 'dangerous' or 'safe'. Do not judge people "
          "or neighbourhoods. Write 120 words or fewer in plain, friendly language. "
          "avg_incidents is the average monthly count for this month across 2022-2024. "
          "seasonal_ratio above 1 means incidents rise in this month compared with the yearly average. "
          "avg_persons and avg_property are average monthly counts of reported incidents classed as crimes "
          "against persons and crimes against property, not numbers of people. Never write 'persons' alone: "
          "say 'person-crime reports' and 'property reports'. For a zero, say 'no reports of that type'. "
          "Never write a digit that is not copied exactly from the table: no thresholds like 'above 1' or "
          "'300-plus', no counts of neighbourhoods, no ranges. Describe ratios in words (rises, falls) and "
          "give numbers only as exact table values. Do not make claims about 'all' or 'every' neighbourhood. "
          "Mention only the neighbourhoods in the table. "
          "Do not make statements about the city as a whole, such as 'citywide'.")


def month_number(x):
    s = str(x).strip().lower()
    if s.isdigit() and 1 <= int(s) <= 12:
        return int(s)
    if s in MONTHS:
        return MONTHS[s]
    raise ValueError(f"unknown month: {x}")


@functools.lru_cache(maxsize=1)
def _full_table():
    d = pd.read_parquet(PARQUET)
    hoods = sorted(d["neighborhood"].unique())
    full = pd.MultiIndex.from_product([hoods, [2022, 2023, 2024], range(1, 13)],
                                      names=["neighborhood", "year", "month"])
    d = d.set_index(["neighborhood", "year", "month"]).reindex(full).reset_index()
    for c in ["total", "persons", "property"]:
        d[c] = d[c].fillna(0)          # a month with no incidents counts as 0
    return d


def neighbourhood_stats(month):
    """All neighbourhoods for a month, indexed by neighbourhood name.
    Columns: avg_incidents, avg_persons, avg_property, share_of_city_pct, seasonal_ratio."""
    m = month_number(month)
    d = _full_table()
    sel = d[d.month == m].groupby("neighborhood")[["total", "persons", "property"]].mean()
    sel.columns = ["avg_incidents", "avg_persons", "avg_property"]
    sel["share_of_city_pct"] = sel.avg_incidents / sel.avg_incidents.sum() * 100
    sel["seasonal_ratio"] = sel.avg_incidents / d.groupby("neighborhood")["total"].mean()
    return sel


def outlook_table(month, min_avg=0):
    """The 15-row table. min_avg (default 0 = the spec as written) excludes tiny
    neighbourhoods from the seasonal-increase list only."""
    sel = neighbourhood_stats(month)
    pool = sel[sel.avg_incidents >= min_avg]
    parts = [sel.nlargest(5, "avg_incidents").assign(list="most_incidents"),
             pool.nlargest(5, "seasonal_ratio").assign(list="largest_seasonal_increase"),
             sel.nsmallest(5, "avg_incidents").assign(list="fewest_incidents")]
    rows = pd.concat(parts).reset_index()
    for c, k in [("avg_incidents", 1), ("avg_persons", 1), ("avg_property", 1),
                 ("share_of_city_pct", 1), ("seasonal_ratio", 2)]:
        rows[c] = rows[c].round(k)
    return rows[["list", "neighborhood", "avg_incidents", "avg_persons", "avg_property",
                 "share_of_city_pct", "seasonal_ratio"]]


def nums(s):
    s = re.sub(r"(?<![\d.])\d{1,3}(?:,\d{3})+(?!\d)", lambda mo: mo.group(0).replace(",", ""), s)
    return {round(float(x), 2) for x in re.findall(r"\d+(?:\.\d+)?", s)}


def _ask(messages, tag, mname):
    """One Groq call, cached on disk with its retrieval time. Returns (text, retrieved)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"t2_{mname}_{tag}.json"
    if f.exists():
        j = json.loads(f.read_text())
        return j["text"], j["retrieved"]
    key = os.environ["GROQ_API_KEY"]
    for _ in range(6):
        r = requests.post("https://api.groq.com/openai/v1/chat/completions",
                          headers={"Authorization": f"Bearer {key}"}, timeout=120,
                          json={"model": MODEL, "temperature": 0, "max_completion_tokens": 4000,
                                "messages": messages})
        if r.status_code != 429:
            break
        time.sleep(float(r.headers.get("retry-after", 20)) + 2)
    r.raise_for_status()
    text = r.json()["choices"][0]["message"]["content"].strip()
    retrieved = time.time()
    f.write_text(json.dumps({"retrieved": retrieved, "text": text}))
    time.sleep(1)
    return text, retrieved


def outlook(month, summarize=True, min_avg=0, write_files=True, verbose=False):
    m = month_number(month)
    month_name = calendar.month_name[m]
    mname = month_name.lower()
    rows = outlook_table(m, min_avg)
    csv_text = rows.to_csv(index=False)
    res = {"month": m, "month_name": month_name, "table": rows, "summary": None,
           "passed": False, "llm_retrieved": None, "error": None, "source": SOURCE}
    if write_files:
        rows.to_csv(f"t2_outlook_{mname}.csv", index=False)

    if summarize:
        allowed = {round(float(v), 2) for c in rows.columns if c not in ("list", "neighborhood")
                   for v in rows[c]} | {2022.0, 2023.0, 2024.0}
        user = (f"Month: {month_name}. Table (CSV):\n{csv_text}\n"
                "Write the traveler-friendly summary.")
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
        try:
            for attempt in range(4):
                text, retrieved = _ask(msgs, f"a{attempt}", mname)
                bad = sorted(nums(text) - allowed) or \
                    ([] if len(text.split()) >= 30 else ["too short or empty"])
                if verbose:
                    print(f"attempt {attempt}: numbers not in data = {bad}")
                if not bad:
                    res.update(summary=text, passed=True, llm_retrieved=retrieved)
                    break
                msgs = msgs + [{"role": "assistant", "content": text},
                               {"role": "user", "content": f"These numbers are not in the table: {bad}. "
                                "Rewrite using only numbers copied from the table."}]
        except Exception as e:          # no key, network down, rate limit: show the table alone
            res["error"] = f"{type(e).__name__}: {e}"

    if write_files:
        with open(f"t2_summary_{mname}.md", "w") as f:
            f.write(f"# Neighbourhood outlook: {month_name}\n\n")
            f.write((res["summary"] + "\n\n") if res["passed"]
                    else "_Summary failed the number check, table shown only._\n\n")
            try:
                f.write(rows.to_markdown(index=False))
            except ImportError:
                f.write(csv_text)
            f.write("\n\n" + SOURCE + "\n")
    return res


if __name__ == "__main__":
    r = outlook(sys.argv[1], min_avg=float(sys.argv[2]) if len(sys.argv) > 2 else 0, verbose=True)
    print(r["table"].to_string(index=False))
    print("summary passed number check:", r["passed"])
    if r["error"]:
        print("error:", r["error"])
