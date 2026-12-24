#!/usr/bin/env python3
"""Write FACTS.md and the figures block of README.md from data/*.csv.

    python3 tools/facts.py

Every figure in the README sits between the two "figures" markers and is written here, so the text
cannot drift from the tables. Standard library only.
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
START, END = "<!-- figures:start -->", "<!-- figures:end -->"


def rows(name):
    with open(os.path.join(ROOT, "data", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def n(v):
    return "{:,}".format(int(float(v))) if v not in ("", None) else "…"


def long_year(y):
    return y[:4] + "/" + y[5:]


def pct(v):
    return ("%.1f" % float(v)).rstrip("0").rstrip(".") + "%"


def day(iso):
    y, m, d = iso.split("-")
    months = "January February March April May June July August September October November December".split()
    return "%d %s %s" % (int(d), months[int(m) - 1], y)


def pct2(v):
    return ("%.2f" % float(v)).rstrip("0").rstrip(".") + "%"


def load():
    with open(os.path.join(ROOT, "data", "source.json"), encoding="utf-8") as f:
        meta = json.load(f)
    year = rows("fees_by_year.csv")
    last, first = year[-1], year[0]
    y = last["school_year"]
    cur = [r for r in rows("fees_by_curriculum.csv") if r["school_year"] == y]
    cur.sort(key=lambda r: -int(r["fee_median"]))
    path = {r["curriculum"]: r for r in rows("school_path_cost.csv")}
    rating = [r for r in rows("fees_by_rating.csv") if r["school_year"] == y]
    changes = rows("fee_changes.csv")
    grade = {int(r["level"]): r for r in rows("fees_by_grade.csv") if r["school_year"] == y}
    ratings = rows("ratings_by_year.csv")
    students = [r for r in rows("students_by_curriculum.csv") if r["school_year"] == y]
    return dict(meta=meta, rule=rows("fee_rule_by_year.csv"), year=year, last=last, first=first, y=y, cur=cur, path=path, rating=rating,
                changes=changes, grade=grade, ratings=ratings, students=students)


def readme_block(d):
    last, y = d["last"], d["y"]
    allp = d["path"]["All curricula"]
    o = [START, ""]
    o.append("**In the %s school year the median private school in Dubai charged AED %s a year, taking each school's "
             "average across its grades; half of the %s schools with published fees charged between AED %s and "
             "AED %s.** Counted by pupils instead of by schools, the median pupil was in a school that charged "
             "AED %s. Fourteen years from KG1 or FS2 to Grade 12 or Year 13 at that year's fees add up to AED %s "
             "at the median school that teaches all of them."
             % (long_year(y), n(last["fee_median"]), last["schools"], n(last["fee_p25"]), n(last["fee_p75"]),
                n(last["fee_median_student"]), n(allp["total_median"])))
    now = d["rule"][-1]
    if float(now["same_rating_max_pct"]) == 0:
        o += ["", "**For %s Dubai froze private school fees: no school may charge more than the year before** ([KHDA, %s](%s))."
              % (long_year(now["school_year"]), day(now["announced"]), now["source"])]
    o += ["", "### By curriculum, %s" % long_year(y), "",
          "AED a year. Each school counts once, with the average of its fees from KG1/FS2 to Grade 12/Year 13.", "",
          "| Curriculum | Schools | Pupils | Lower quarter | **Median** | Upper quarter | KG1 to Grade 12, median |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for r in d["cur"]:
        p = d["path"].get(r["curriculum"])
        o.append("| %s | %s | %s | %s | **%s** | %s | %s |" % (
            r["curriculum"], r["schools"], n(r["students"]) if r["students"] else "…", n(r["fee_p25"]),
            n(r["fee_median"]), n(r["fee_p75"]), n(p["total_median"]) if p else "…"))
    o.append("| **All schools** | %s | %s | %s | **%s** | %s | %s |" % (
        last["schools"], n(last["students_in_those_schools"]), n(last["fee_p25"]), n(last["fee_median"]),
        n(last["fee_p75"]), n(allp["total_median"])))
    o += ["", "… means fewer than five schools teach the whole path, so no figure is given.", "",
          "### By inspection rating, %s" % long_year(y), "",
          "| Latest KHDA inspection rating | Schools | Lower quarter | **Median** | Upper quarter |",
          "|---|---:|---:|---:|---:|"]
    for r in d["rating"]:
        o.append("| %s | %s | %s | **%s** | %s |" % (r["rating"], r["schools"], n(r["fee_p25"]), n(r["fee_median"]),
                                                    n(r["fee_p75"])))
    o += ["", "### How fees moved", "",
          "The same schools compared from one school year to the next.", "",
          "| To school year | Schools compared | Median change | Kept fees the same | Raised | Lowered |",
          "|---|---:|---:|---:|---:|---:|"]
    for r in d["changes"]:
        o.append("| %s | %s | %s | %s | %s | %s |" % (
            long_year(r["to_year"]), r["schools_compared"], pct(r["change_median_pct"]),
            pct(r["share_unchanged_pct"]), pct(r["share_raised_pct"]), pct(r["share_lowered_pct"])))
    done = {r["to_year"]: pct(r["change_median_pct"]) for r in d["changes"]}
    o += ["", "### What KHDA allowed", "",
          "| School year | The most a school could add | Announced | Median change at the same schools |", "|---|---|---|---:|"]
    for r in reversed(d["rule"]):
        o.append("| %s | %s | [%s](%s) | %s |" % (long_year(r["school_year"]), r["rule"], day(r["announced"]), r["source"],
                                                 done.get(r["school_year"], "not published yet")))
    o += ["", END]
    return "\n".join(o)


def facts(d):
    last, first, y = d["last"], d["first"], d["y"]
    cur = {r["curriculum"]: r for r in d["cur"]}
    rating = {r["rating"]: r for r in d["rating"]}
    path = d["path"]
    ch = {r["to_year"]: r for r in d["changes"]}
    frozen = [r for r in d["changes"] if float(r["share_unchanged_pct"]) >= 80]
    latest = {r["rating"]: r for r in d["ratings"] if r["inspection_year"] == "latest"}
    oldest_year = d["ratings"][0]["inspection_year"]
    oldest = {r["rating"]: r for r in d["ratings"] if r["inspection_year"] == oldest_year}
    good_now = sum(float(latest[k]["share_pct"]) for k in ("Outstanding", "Very good", "Good") if k in latest)
    good_then = sum(float(oldest[k]["share_pct"]) for k in ("Outstanding", "Very good", "Good") if k in oldest)
    st = {r["curriculum"]: r for r in d["students"]}
    g = d["grade"]
    L = long_year
    out = ["# Facts", "",
           "Each line is written by `tools/facts.py` from the tables in `data/`. Fees are tuition in AED a year as "
           "published by KHDA; they do not include transport, uniforms, books, meals or registration deposits. "
           "Source of the data: Knowledge and Human Development Authority (KHDA), Dubai's Private Schools Open Data.",
           ""]
    items = [
        "In %s the median private school in Dubai charged AED %s a year (average across its grades). A quarter of "
        "schools charged less than AED %s and a quarter more than AED %s. `fees_by_year.csv`"
        % (L(y), n(last["fee_median"]), n(last["fee_p25"]), n(last["fee_p75"])),
        "One school in ten charged under AED %s a year and one in ten over AED %s. `fees_by_year.csv`"
        % (n(last["fee_p10"]), n(last["fee_p90"])),
        "Counted by pupils, the median pupil in %s was in a school charging AED %s, below the median school "
        "(AED %s), because the cheaper schools are larger. `fees_by_year.csv`"
        % (L(y), n(last["fee_median_student"]), n(last["fee_median"])),
        "By curriculum in %s the median school charged: IB AED %s, UK AED %s, French AED %s, American AED %s, "
        "Indian AED %s, UAE Ministry of Education AED %s. `fees_by_curriculum.csv`"
        % (L(y), n(cur["IB"]["fee_median"]), n(cur["UK"]["fee_median"]), n(cur["French"]["fee_median"]),
           n(cur["American"]["fee_median"]), n(cur["Indian"]["fee_median"]),
           n(cur["UAE Ministry of Education"]["fee_median"])),
        "Fourteen years of school, KG1 or FS2 to Grade 12 or Year 13, at %s fees: AED %s at the median school that "
        "teaches all fourteen (%s schools); AED %s at the median Indian-curriculum school, AED %s UK, AED %s "
        "American, AED %s IB. Fees change every year, so this is a yardstick, not a forecast. `school_path_cost.csv`"
        % (L(y), n(path["All curricula"]["total_median"]), path["All curricula"]["schools"],
           n(path["Indian"]["total_median"]), n(path["UK"]["total_median"]), n(path["American"]["total_median"]),
           n(path["IB"]["total_median"])),
        "Schools with a higher inspection rating charge more: median AED %s at schools rated Outstanding, AED %s "
        "Very good, AED %s Good and AED %s Acceptable in %s. `fees_by_rating.csv`"
        % (n(rating["Outstanding"]["fee_median"]), n(rating["Very good"]["fee_median"]),
           n(rating["Good"]["fee_median"]), n(rating["Acceptable"]["fee_median"]), L(y)),
        "Fees rise with the grade: the median fee was AED %s in KG1/FS2, AED %s in Grade 5/Year 6 and AED %s in "
        "Grade 12/Year 13 in %s. `fees_by_grade.csv`"
        % (n(g[1]["fee_median"]), n(g[7]["fee_median"]), n(g[14]["fee_median"]), L(y)),
        "From %s to %s the median change at the same schools was %s; %s of %s schools raised fees. From %s to %s "
        "it was %s. `fee_changes.csv`"
        % (L(d["changes"][-1]["from_year"]), L(y), pct(ch[y]["change_median_pct"]), pct(ch[y]["share_raised_pct"]),
           ch[y]["schools_compared"], L(d["changes"][-2]["from_year"]), L(d["changes"][-2]["to_year"]),
           pct(d["changes"][-2]["change_median_pct"])),
        "In %s of the %s year-to-year comparisons since %s at least four schools in five charged the same as the "
        "year before: the school years %s. In %s all %s schools compared charged the same. `fee_changes.csv`"
        % (len(frozen), len(d["changes"]), L(first["school_year"]),
           ", ".join(L(r["to_year"]) for r in frozen), L("2018-19"), ch["2018-19"]["schools_compared"]),
        "The median school's fee was AED %s in %s and AED %s in %s. The set of schools changed over those years "
        "(%s schools with fees then, %s now), so this is not the rise at any one school. `fees_by_year.csv`"
        % (n(first["fee_median"]), L(first["school_year"]), n(last["fee_median"]), L(y), first["schools"],
           last["schools"]),
        "Of the schools open today that have been inspected, %s are rated Good or better at their latest "
        "inspection; of those among them that were inspected in %s, %s were. Schools that have closed are not in "
        "the file. `ratings_by_year.csv`" % (pct(good_now), L(oldest_year), pct(good_then)),
        "UK-curriculum schools teach %s of pupils in %s, Indian-curriculum schools %s and American-curriculum "
        "schools %s. `students_by_curriculum.csv`"
        % (pct(st["UK"]["share_of_students_pct"]), L(y), pct(st["Indian"]["share_of_students_pct"]),
           pct(st["American"]["share_of_students_pct"])),
        "What KHDA allowed: %s. `fee_rule_by_year.csv`" % "; ".join(
            "%s for %s%s" % ("no increase" if float(r["same_rating_max_pct"]) == 0
                             else "up to %s" % pct2(r["same_rating_max_pct"]), L(r["school_year"]),
                             " at a school that kept its inspection rating, more for a better one"
                             if float(r["improved_rating_max_pct"]) > float(r["same_rating_max_pct"]) else "")
            for r in d["rule"]),
    ]
    for i, s in enumerate(items, 1):
        out.append("%d. %s" % (i, s))
    out += ["", "Credit: Source: Taza (https://taza.ae), dubai-school-fees. Data: KHDA open data.", ""]
    return "\n".join(out)


def write_if_changed(path, text):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            if f.read() == text:
                return
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("written", os.path.relpath(path, ROOT))


def main():
    d = load()
    write_if_changed(os.path.join(ROOT, "FACTS.md"), facts(d))
    readme = os.path.join(ROOT, "README.md")
    if os.path.exists(readme):
        with open(readme, encoding="utf-8") as f:
            text = f.read()
        if START in text and END in text:
            a, b = text.index(START), text.index(END) + len(END)
            write_if_changed(readme, text[:a] + readme_block(d) + text[b:])


if __name__ == "__main__":
    main()
