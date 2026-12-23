#!/usr/bin/env python3
"""Build the city-level tables in data/ from the KHDA workbook.

    python3 tools/fetch.py        # downloads the workbook into source/ (not committed)
    python3 tools/build.py        # writes data/*.csv and data/source.json

Standard library only. No school is named in any output: every table is a count or a percentile over a
group of at least MIN_SCHOOLS schools, and a group with fewer schools is left out (see METHOD.md).
"""
import csv
import difflib
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import khda  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "source", "DubaiPrivateSchoolsOpenData.xlsx")
DATA = os.path.join(ROOT, "data")

MIN_SCHOOLS = 5          # smallest group that gets a row
MIN_FOR_TAILS = 10       # smallest group that gets 10th and 90th percentiles
FEE_FLOOR, FEE_CEILING = 500, 250000   # AED a year; anything outside is treated as a typing error
CORE_LEVELS = range(1, 15)             # KG1/FS2 to Grade 12/Year 13: the levels every fee sheet has

CURRICULA = {
    "UK": "UK",
    "UK (12 Y - Grades)": "UK",
    "American": "American",
    "Indian": "Indian",
    "International Baccalaureate": "IB",
    "International Baccalaureate (13Y)": "IB",
    "Ministry of Education": "UAE Ministry of Education",
    "French": "French",
}
RATINGS = {
    "outstanding": "Outstanding", "very good": "Very good", "good": "Good", "acceptable": "Acceptable",
    "weak": "Weak", "very weak": "Very weak", "unsatisfactory": "Unsatisfactory",
    "unsatisfactory - ft": "Unsatisfactory",
}
RATING_ORDER = ["Outstanding", "Very good", "Good", "Acceptable", "Weak", "Very weak", "Unsatisfactory"]
GROUP_ORDER = ["UK", "American", "Indian", "IB", "UAE Ministry of Education", "French",
               "Two curricula", "Other national curricula"]


def curriculum_group(label):
    label = re.sub(r"\s+", " ", str(label or "")).strip()
    if label in CURRICULA:
        return CURRICULA[label]
    if not label:
        return None
    if re.search(r"/|-|\(", label):
        return "Two curricula"
    return "Other national curricula"


def rating(value):
    return RATINGS.get(re.sub(r"\s+", " ", str(value or "")).strip().lower())


def quantile(values, q):
    """Linear interpolation between order statistics (the default of numpy and pandas)."""
    v = sorted(values)
    if not v:
        return None
    pos = (len(v) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def weighted_median(pairs):
    """Value at which half of the total weight is reached; pairs of (value, weight)."""
    pairs = sorted((v, w) for v, w in pairs if w and w > 0)
    total = sum(w for _, w in pairs)
    if not total:
        return None
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= total / 2.0:
            return v
    return pairs[-1][0]


def rnd(x, nd=0):
    if x is None:
        return ""
    return int(round(x)) if nd == 0 else round(x, nd)


def spread(values, prefix="", tails=True):
    """Percentile columns for a group; empty when the group is too small."""
    n = len(values)
    out = {}
    ok = n >= MIN_SCHOOLS
    out[prefix + "p25"] = rnd(quantile(values, 0.25)) if ok else ""
    out[prefix + "median"] = rnd(quantile(values, 0.5)) if ok else ""
    out[prefix + "p75"] = rnd(quantile(values, 0.75)) if ok else ""
    if tails:
        ok10 = n >= MIN_FOR_TAILS
        out[prefix + "p10"] = rnd(quantile(values, 0.10)) if ok10 else ""
        out[prefix + "p90"] = rnd(quantile(values, 0.90)) if ok10 else ""
    return out


# ---------------------------------------------------------------- reading

def header_map(row):
    return {re.sub(r"\s+", " ", str(h)).strip(): i for i, h in enumerate(row) if h}


def read_register(rows):
    """Schools of the general-information sheet: curriculum, ratings by year, enrolment by year."""
    hi = next(i for i, r in enumerate(rows[:6]) if any(str(x or "").strip() == "School Name" for x in r))
    cols = header_map(rows[hi])
    rating_cols, latest_col, enrol_cols = {}, None, {}
    for h, i in cols.items():
        m = re.match(r"(\d{4})/(\d{2}) DSIB Rating", h)
        if m:
            rating_cols["%s-%s" % (m.group(1), m.group(2))] = i
        elif h.startswith("Latest DSIB Rating"):
            latest_col = i
        else:
            m = re.match(r"(\d{4})/(\d{2}) (Autumn )?Enrol", h)
            if m:
                enrol_cols["%s-%s" % (m.group(1), m.group(2))] = i
    schools = []
    for r in rows[hi + 1:]:
        name = r[cols["School Name"]] if len(r) > cols["School Name"] else None
        if not name or not str(name).strip():
            continue

        def cell(i):
            return r[i] if i is not None and i < len(r) else None
        schools.append({
            "key": khda.key(name),
            "curriculum": curriculum_group(cell(cols.get("Curriculum"))),
            "ratings": {y: rating(cell(i)) for y, i in rating_cols.items()},
            "latest_rating": rating(cell(latest_col)),
            "enrolment": {y: khda.number(cell(i)) for y, i in enrol_cols.items()},
        })
    return schools


def read_fees(rows):
    """Fee rows of one sheet: [{"key", "levels": {level: AED}, "mean", "scales"}]."""
    hi = next(i for i, r in enumerate(rows[:8]) if sum(1 for x in r if khda.fee_level(x) is not None) >= 3)
    level_cols = [(i, khda.fee_level(h)) for i, h in enumerate(rows[hi]) if khda.fee_level(h) is not None]
    if any(lv < 0 for _, lv in level_cols):
        raise ValueError("a fee header maps to two levels: %r" % rows[hi])
    out, dropped = [], 0
    for r in rows[hi + 1:]:
        if len(r) < 2 or not r[1] or not str(r[1]).strip():
            continue
        by_level = defaultdict(list)
        for i, lv in level_cols:
            x = khda.number(r[i]) if i < len(r) else None
            if x is None or x == 0:
                continue
            if not FEE_FLOOR <= x <= FEE_CEILING:
                dropped += 1
                continue
            by_level[lv].append(x)
        if not by_level:
            continue
        levels = {lv: sum(v) / len(v) for lv, v in by_level.items()}
        core = [x for lv, x in levels.items() if lv in CORE_LEVELS]
        if not core:
            continue
        out.append({
            "key": khda.key(r[1]),
            "levels": levels,
            "mean": sum(core) / len(core),
            "scales": max(len(v) for v in by_level.values()),
        })
    return out, dropped


def link(rows, targets):
    """Attach to each row the index of the same school in `targets` (a list of keys), or None.

    Exact key first. What is left is paired in two passes, and only when the pairing is unambiguous on
    both sides: (1) one name's words are all contained in the other's and no other name left fits;
    (2) the spellings are at least 0.86 alike and each is the other's clear best match.
    A name used twice on either side is never paired.
    """
    index = defaultdict(list)
    for j, k in enumerate(targets):
        index[k].append(j)
    seen = defaultdict(int)
    for r in rows:
        seen[r["key"]] += 1
    result = [None] * len(rows)
    used = set()
    for i, r in enumerate(rows):
        js = index.get(r["key"], [])
        if len(js) == 1 and seen[r["key"]] == 1:
            result[i] = js[0]
            used.add(js[0])

    def left():
        return ([i for i, r in enumerate(rows) if result[i] is None and seen[r["key"]] == 1 and r["key"]],
                [j for j, k in enumerate(targets) if j not in used and len(index[k]) == 1 and k])

    def contains(a, b):
        a, b = set(a.split()), set(b.split())
        small, big = (a, b) if len(a) <= len(b) else (b, a)
        return small <= big and any(len(w) >= 4 for w in small)

    def sim(a, b):
        return difflib.SequenceMatcher(None, a, b).ratio()

    def pair(fits):
        li, lj = left()
        row_fit = {i: [j for j in lj if fits(rows[i]["key"], targets[j])] for i in li}
        target_fit = {j: [i for i in li if fits(rows[i]["key"], targets[j])] for j in lj}
        for i, js in row_fit.items():
            if len(js) == 1 and target_fit[js[0]] == [i]:
                result[i] = js[0]
                used.add(js[0])

    pair(contains)
    li, lj = left()
    best = {}
    for i in li:
        scored = sorted(((sim(rows[i]["key"], targets[j]), j) for j in lj), reverse=True)
        if scored and scored[0][0] >= 0.86 and (len(scored) == 1 or scored[0][0] - scored[1][0] >= 0.03):
            best[i] = scored[0][1]
    for i, j in best.items():
        back = max(li, key=lambda x: sim(rows[x]["key"], targets[j]))
        if back == i and j not in used:
            result[i] = j
            used.add(j)
    return result


# ---------------------------------------------------------------- tables

def write(name, fields, rows, out_dir=None):
    out_dir = out_dir or DATA
    path = os.path.join(out_dir, name)
    os.makedirs(out_dir, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    return len(rows)


def build(source=SOURCE, verbose=True, out_dir=None):
    out_dir = out_dir or DATA
    book = khda.read_workbook(source)
    main_name = next(n for n in book if n.lower().startswith("main information"))
    register = read_register(book[main_name])
    reg_keys = [s["key"] for s in register]

    years = {}
    dropped_cells = 0
    for name, rows in book.items():
        if name.lower().startswith("fees"):
            fee_rows, dropped = read_fees(rows)
            dropped_cells += dropped
            years[khda.school_year(name)] = fee_rows
    order = sorted(years)
    latest = order[-1]

    # Which school of the register each fee row is: by name, and where the name has changed since,
    # through the same school's row in the following year.
    for y in order:
        for r, j in zip(years[y], link(years[y], reg_keys)):
            r["reg"] = j
    following = {}
    for a, b in zip(order, order[1:]):
        following[a] = link(years[a], [r["key"] for r in years[b]])
    for a, b in reversed(list(zip(order, order[1:]))):
        taken = {r["reg"] for r in years[a] if r["reg"] is not None}
        for r, j in zip(years[a], following[a]):
            if r["reg"] is None and j is not None:
                cand = years[b][j]["reg"]
                if cand is not None and cand not in taken:
                    r["reg"] = cand
                    taken.add(cand)

    def reg(r):
        return register[r["reg"]] if r.get("reg") is not None else None

    def rating_for(r, y):
        """Rating held in school year y; the sheet's 'latest' rating for the two newest fee years."""
        s = reg(r)
        if not s:
            return None, None
        if y in order[-2:]:
            return s["latest_rating"], "latest"
        return s["ratings"].get(y), y

    # 1. the city by year
    t1 = []
    for y in order:
        rows = years[y]
        means = [r["mean"] for r in rows]
        row = {"school_year": y, "schools": len(rows)}
        row.update(spread(means, "fee_"))
        pairs = [(r["mean"], reg(r)["enrolment"].get(y)) for r in rows if reg(r)]
        pairs = [(v, w) for v, w in pairs if w]
        linked = sum(1 for r in rows if reg(r))
        row["schools_in_current_register"] = linked
        if len(pairs) >= MIN_FOR_TAILS and len(pairs) >= 0.8 * len(rows):
            row["schools_with_enrolment"] = len(pairs)
            row["students_in_those_schools"] = rnd(sum(w for _, w in pairs))
            row["fee_median_student"] = rnd(weighted_median(pairs))
        t1.append(row)
    f1 = ["school_year", "schools", "fee_p10", "fee_p25", "fee_median", "fee_p75", "fee_p90",
          "schools_in_current_register", "schools_with_enrolment", "students_in_those_schools", "fee_median_student"]

    # 2. by grade
    t2 = []
    for y in order:
        for lv in range(16):
            vals = [r["levels"][lv] for r in years[y] if lv in r["levels"]]
            if len(vals) < MIN_SCHOOLS:
                continue
            row = {"school_year": y, "level": lv, "level_name": khda.LEVEL_NAMES[lv], "schools": len(vals)}
            row.update(spread(vals, "fee_"))
            t2.append(row)
    f2 = ["school_year", "level", "level_name", "schools", "fee_p10", "fee_p25", "fee_median", "fee_p75", "fee_p90"]

    # 3. by curriculum (years in which at least 85% of fee rows are found in the current register)
    t3, curriculum_years = [], []
    for y in order:
        rows = years[y]
        linked = [r for r in rows if reg(r) and reg(r)["curriculum"]]
        if len(linked) < 0.85 * len(rows):
            continue
        curriculum_years.append(y)
        for g in GROUP_ORDER:
            grp = [r for r in linked if reg(r)["curriculum"] == g]
            if len(grp) < MIN_SCHOOLS:
                continue
            row = {"school_year": y, "curriculum": g, "schools": len(grp)}
            row.update(spread([r["mean"] for r in grp], "fee_"))
            ws = [reg(r)["enrolment"].get(y) for r in grp]
            if all(ws):
                row["students"] = rnd(sum(ws))
            t3.append(row)
    f3 = ["school_year", "curriculum", "schools", "fee_p10", "fee_p25", "fee_median", "fee_p75", "fee_p90", "students"]

    # 4. by inspection rating
    t4 = []
    for y in order:
        rows = years[y]
        rated = [(r, rating_for(r, y)) for r in rows]
        rated = [(r, x) for r, x in rated if x[0]]
        if len(rated) < 0.6 * len(rows):
            continue
        for g in RATING_ORDER:
            grp = [r for r, x in rated if x[0] == g]
            if len(grp) < MIN_SCHOOLS:
                continue
            row = {"school_year": y, "rating": g, "rating_from": rated[0][1][1], "schools": len(grp)}
            row.update(spread([r["mean"] for r in grp], "fee_"))
            t4.append(row)
    f4 = ["school_year", "rating", "rating_from", "schools", "fee_p10", "fee_p25", "fee_median", "fee_p75", "fee_p90"]

    # 5. curriculum x rating, newest year
    t5 = []
    for g in GROUP_ORDER:
        for rt in RATING_ORDER:
            grp = [r for r in years[latest]
                   if reg(r) and reg(r)["curriculum"] == g and reg(r)["latest_rating"] == rt]
            if len(grp) < MIN_SCHOOLS:
                continue
            row = {"school_year": latest, "curriculum": g, "rating": rt, "schools": len(grp)}
            row.update(spread([r["mean"] for r in grp], "fee_", tails=False))
            t5.append(row)
    f5 = ["school_year", "curriculum", "rating", "schools", "fee_p25", "fee_median", "fee_p75"]

    # 6. change from one year to the next, the same schools
    t6 = []
    for a, b in zip(order, order[1:]):
        nxt = years[b]
        pairs = []
        for r, j in zip(years[a], following[a]):
            if j is None:
                continue
            common = sorted(set(r["levels"]) & set(nxt[j]["levels"]))
            if not common:
                continue
            before = sum(r["levels"][lv] for lv in common) / len(common)
            after = sum(nxt[j]["levels"][lv] for lv in common) / len(common)
            pairs.append(100.0 * (after / before - 1))
        if len(pairs) < MIN_FOR_TAILS:
            continue
        n = len(pairs)
        t6.append({
            "from_year": a, "to_year": b, "schools_compared": n,
            "change_p25_pct": rnd(quantile(pairs, 0.25), 2),
            "change_median_pct": rnd(quantile(pairs, 0.5), 2),
            "change_p75_pct": rnd(quantile(pairs, 0.75), 2),
            "change_mean_pct": rnd(sum(pairs) / n, 2),
            "share_unchanged_pct": rnd(100.0 * sum(1 for p in pairs if abs(p) < 0.05) / n, 1),
            "share_raised_pct": rnd(100.0 * sum(1 for p in pairs if p >= 0.05) / n, 1),
            "share_lowered_pct": rnd(100.0 * sum(1 for p in pairs if p <= -0.05) / n, 1),
        })
    f6 = ["from_year", "to_year", "schools_compared", "change_p25_pct", "change_median_pct", "change_p75_pct",
          "change_mean_pct", "share_unchanged_pct", "share_raised_pct", "share_lowered_pct"]

    # 7. the whole path, KG1/FS2 to Grade 12/Year 13, at the newest year's fees
    path_levels = list(CORE_LEVELS)
    t7 = []
    full = [r for r in years[latest] if all(lv in r["levels"] for lv in path_levels)]
    groups = [("All curricula", full)] + [
        (g, [r for r in full if reg(r) and reg(r)["curriculum"] == g]) for g in GROUP_ORDER]
    for g, grp in groups:
        if len(grp) < MIN_SCHOOLS:
            continue
        totals = [sum(r["levels"][lv] for lv in path_levels) for r in grp]
        row = {"school_year": latest, "curriculum": g, "schools": len(grp), "years_of_school": len(path_levels)}
        row.update(spread(totals, "total_", tails=False))
        t7.append(row)
    f7 = ["school_year", "curriculum", "schools", "years_of_school", "total_p25", "total_median", "total_p75"]

    # 8. inspection ratings by year, schools of the current register
    t8 = []
    rating_years = sorted({y for s in register for y in s["ratings"]})
    for y in rating_years + ["latest"]:
        got = [(s["latest_rating"] if y == "latest" else s["ratings"].get(y), s) for s in register]
        got = [(x, s) for x, s in got if x]
        if len(got) < MIN_FOR_TAILS:
            continue
        for g in RATING_ORDER:
            grp = [s for x, s in got if x == g]
            if not grp:
                continue
            t8.append({"inspection_year": y, "rating": g, "schools": len(grp), "schools_rated": len(got),
                       "share_pct": rnd(100.0 * len(grp) / len(got), 1)})
    f8 = ["inspection_year", "rating", "schools", "schools_rated", "share_pct"]

    # 9. schools and students by curriculum
    t9 = []
    enrol_years = sorted({y for s in register for y in s["enrolment"]})
    for y in enrol_years:
        open_now = [s for s in register if s["enrolment"].get(y)]
        total = sum(s["enrolment"][y] for s in open_now)
        for g in GROUP_ORDER:
            grp = [s for s in open_now if s["curriculum"] == g]
            if len(grp) < MIN_SCHOOLS:
                continue
            st = sum(s["enrolment"][y] for s in grp)
            t9.append({"school_year": y, "curriculum": g, "schools": len(grp), "students": rnd(st),
                       "share_of_students_pct": rnd(100.0 * st / total, 1)})
    f9 = ["school_year", "curriculum", "schools", "students", "share_of_students_pct"]

    counts = {
        "fees_by_year.csv": write("fees_by_year.csv", f1, t1, out_dir),
        "fees_by_grade.csv": write("fees_by_grade.csv", f2, t2, out_dir),
        "fees_by_curriculum.csv": write("fees_by_curriculum.csv", f3, t3, out_dir),
        "fees_by_rating.csv": write("fees_by_rating.csv", f4, t4, out_dir),
        "fees_by_curriculum_and_rating.csv": write("fees_by_curriculum_and_rating.csv", f5, t5, out_dir),
        "fee_changes.csv": write("fee_changes.csv", f6, t6, out_dir),
        "school_path_cost.csv": write("school_path_cost.csv", f7, t7, out_dir),
        "ratings_by_year.csv": write("ratings_by_year.csv", f8, t8, out_dir),
        "students_by_curriculum.csv": write("students_by_curriculum.csv", f9, t9, out_dir),
    }
    with open(source, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    meta_path = os.path.join(out_dir, "source.json")
    meta = {}
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
    meta.update({
        "publisher": "Knowledge and Human Development Authority (KHDA), Government of Dubai",
        "title": "Dubai's Private Schools Open Data",
        "page": "https://web.khda.gov.ae/en/Resources/KHDA-data-statistics",
        "file": "https://web.khda.gov.ae/KHDA/media/KHDA/DubaiPrivateSchoolsOpenData.xlsx",
        "sha256": digest,
        "bytes": os.path.getsize(source),
        "register_sheet": main_name,
        "schools_in_register": len(register),
        "fee_years": order,
        "curriculum_years": curriculum_years,
        "fee_cells_left_out_as_errors": dropped_cells,
        "min_schools_per_row": MIN_SCHOOLS,
        "rows": counts,
    })
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
        f.write("\n")
    if verbose:
        for k, v in counts.items():
            print("%-36s %d rows" % (k, v))
        print("fee cells left out as errors:", dropped_cells)
    return meta


if __name__ == "__main__":
    if not os.path.exists(SOURCE):
        sys.exit("No workbook in source/. Run: python3 tools/fetch.py")
    build()
