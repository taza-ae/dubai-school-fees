#!/usr/bin/env python3
"""Write docs/data.js, the data of the page https://taza-ae.github.io/dubai-school-fees/, from data/*.csv.

    python3 tools/page.py

The page shows only what the published city tables hold. Standard library only.
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = os.path.join(ROOT, "docs", "data.js")
FEES = ("fee_p10", "fee_p25", "fee_median", "fee_p75", "fee_p90")


def rows(name):
    with open(os.path.join(ROOT, "data", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def short(r):
    """Schools and the five percentiles; None where the group is too small for a figure."""
    return [int(r["schools"])] + [int(r[k]) if r.get(k) else None for k in FEES]


def data():
    year = rows("fees_by_year.csv")
    y = year[-1]["school_year"]
    cur = {"All": {r["school_year"]: short(r) for r in year}}
    for r in rows("fees_by_curriculum.csv"):
        cur.setdefault(r["curriculum"], {})[r["school_year"]] = short(r)
    rated = {"All": {r["rating"]: short(r) for r in rows("fees_by_rating.csv") if r["school_year"] == y}}
    for r in rows("fees_by_curriculum_and_rating.csv"):
        rated.setdefault(r["curriculum"], {})[r["rating"]] = short(r)
    path = {r["curriculum"].replace("All curricula", "All"): [int(r["schools"]), int(r["total_p25"]),
                                                              int(r["total_median"]), int(r["total_p75"])]
            for r in rows("school_path_cost.csv")}
    grade = [[r["level_name"]] + short(r) for r in rows("fees_by_grade.csv") if r["school_year"] == y]
    moved = {r["to_year"]: float(r["change_median_pct"]) for r in rows("fee_changes.csv")}
    rule = [dict(year=r["school_year"], most=float(r["same_rating_max_pct"]), rule=r["rule"], day=r["announced"],
                 source=r["source"], moved=moved.get(r["school_year"])) for r in rows("fee_rule_by_year.csv")]
    return dict(year=y, curriculum=cur, rating=rated, path=path, grade=grade, rule=rule)


def text():
    return "window.FEES=" + json.dumps(data(), ensure_ascii=False, separators=(",", ":")) + ";\n"


if __name__ == "__main__":
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    with open(TARGET, "w", encoding="utf-8") as f:
        f.write(text())
