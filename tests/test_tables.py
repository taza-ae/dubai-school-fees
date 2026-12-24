"""Checks that run without the KHDA workbook: the reader, the method on an invented workbook, and the
published tables. Standard library only:  python3 -m unittest discover -s tests -v
"""
import csv
import json
import os
import re
import sys
import tempfile
import unittest
import zipfile
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build  # noqa: E402
import khda  # noqa: E402

DATA = os.path.join(ROOT, "data")
CURRICULA = set(build.GROUP_ORDER) | {"All curricula"}
RATINGS = set(build.RATING_ORDER)
YEAR = re.compile(r"^\d{4}-\d{2}$")
ALLOWED_COLUMNS = {
    "fees_by_year.csv": ["school_year", "schools", "fee_p10", "fee_p25", "fee_median", "fee_p75", "fee_p90",
                         "schools_in_current_register", "schools_with_enrolment", "students_in_those_schools",
                         "fee_median_student"],
    "fees_by_grade.csv": ["school_year", "level", "level_name", "schools", "fee_p10", "fee_p25", "fee_median",
                          "fee_p75", "fee_p90"],
    "fees_by_curriculum.csv": ["school_year", "curriculum", "schools", "fee_p10", "fee_p25", "fee_median",
                               "fee_p75", "fee_p90", "students"],
    "fees_by_rating.csv": ["school_year", "rating", "rating_from", "schools", "fee_p10", "fee_p25", "fee_median",
                           "fee_p75", "fee_p90"],
    "fees_by_curriculum_and_rating.csv": ["school_year", "curriculum", "rating", "schools", "fee_p25",
                                          "fee_median", "fee_p75"],
    "fee_changes.csv": ["from_year", "to_year", "schools_compared", "change_p25_pct", "change_median_pct",
                        "change_p75_pct", "change_mean_pct", "share_unchanged_pct", "share_raised_pct",
                        "share_lowered_pct"],
    "school_path_cost.csv": ["school_year", "curriculum", "schools", "years_of_school", "total_p25",
                             "total_median", "total_p75"],
    "ratings_by_year.csv": ["inspection_year", "rating", "schools", "schools_rated", "share_pct"],
    "students_by_curriculum.csv": ["school_year", "curriculum", "schools", "students", "share_of_students_pct"],
}


def table(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def col_letter(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def make_workbook(path, sheets):
    """A minimal .xlsx with inline strings: {sheet name: [[cell, ...], ...]}."""
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(path, "w") as z:
        names = list(sheets)
        z.writestr("xl/workbook.xml", '<workbook xmlns="%s" xmlns:r="%s"><sheets>%s</sheets></workbook>' % (
            ns, rel, "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (escape(n), i + 1, i + 1)
                             for i, n in enumerate(names))))
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">%s'
                   '</Relationships>' % "".join(
                       '<Relationship Id="rId%d" Type="%s/worksheet" Target="worksheets/sheet%d.xml"/>'
                       % (i + 1, rel, i + 1) for i in range(len(names))))
        for i, n in enumerate(names):
            body = []
            for ri, row in enumerate(sheets[n]):
                cells = []
                for ci, v in enumerate(row):
                    if v is None:
                        continue
                    ref = "%s%d" % (col_letter(ci), ri + 1)
                    if isinstance(v, (int, float)):
                        cells.append('<c r="%s"><v>%s</v></c>' % (ref, v))
                    else:
                        cells.append('<c r="%s" t="inlineStr"><is><t>%s</t></is></c>' % (ref, escape(str(v))))
                body.append('<row r="%d">%s</row>' % (ri + 1, "".join(cells)))
            z.writestr("xl/worksheets/sheet%d.xml" % (i + 1),
                       '<worksheet xmlns="%s"><sheetData>%s</sheetData></worksheet>' % (ns, "".join(body)))


class Reader(unittest.TestCase):
    def test_every_header_layout_maps_to_one_scale(self):
        cases = {
            "Pre primary": 0, "FS 1": 0, "FS1 ": 0, "Pre- Primary": 0, "FS1 / \nPre-primary": 0,
            "Pre primary/ FS1": 0, "KG 1": 1, "FS 2": 1, "KG1/FS2": 1, " Fees KG1/ \nFS2": 1, "FS2\n KG1": 1,
            " Fees KG1\nرسوم الروضة 1": 1, "KG 2": 2, "YEAR 1": 2, "KG2/Y1": 2, " Fees KG2/ Year 1": 2,
            "Year 1\nKG 2": 2, "GRADE 1": 3, "YEAR 2": 3, "G1/Y2": 3, " Fees Grade 1/ Year 2": 3,
            "Year 2\nGrade 1": 3, " Fees Grade 1 \nرسوم الصف  1": 3, "G12/Y13": 14, "YEAR 13": 14,
            "GRADE 12": 14, "Year 13\nGrade 12": 14, "GRADE 13": 15, "G13": 15,
            " Fees Grade 13\n13 رسوم الصف  ": 15,
        }
        for header, level in cases.items():
            self.assertEqual(khda.fee_level(header), level, header)
        for header in ("School Name", "Average Fee", "Comments", "average fee", None, "", "اسم المدرسة"):
            self.assertIsNone(khda.fee_level(header), header)

    def test_name_key_survives_respelling(self):
        same = [
            ("Example Private School L.L.C", "Example School"),
            ("The Example School - Dubai Branch", "Example School"),
            ("Example Academy (A Branch of Some Owner LLC)", "Example Academy"),
            ("E X A International School", "EXA International School"),
            ("Al Example School Jumeirah", "Example School Jumeira"),
        ]
        for a, b in same:
            self.assertEqual(khda.key(a), khda.key(b), (a, b))
        self.assertNotEqual(khda.key("Example School"), khda.key("Example School (Br)"))
        self.assertNotEqual(khda.key("Example School for Boys"), khda.key("Example School for Girls"))

    def test_school_year(self):
        self.assertEqual(khda.school_year("Fees 2024-2025"), "2024-25")
        self.assertEqual(khda.school_year("Main information 2024-2025"), "2024-25")


class Method(unittest.TestCase):
    """The whole build on an invented workbook with twelve schools, where every answer is known."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        book = os.path.join(cls.tmp.name, "book.xlsx")
        head = [None, "School Name", "Name ar", "Location", "Curriculum", "2022/23\nDSIB Rating",
                "Latest DSIB Rating", "2023/24 Enrollments", "2024/25 Enrollments"]
        main = [[None], head]
        fee_head_new = [None, "School Name", "Name ar", "KG 1", "KG 2", "GRADE 1", "FS 2", "YEAR 1", "YEAR 2"]
        fee_head_old = [None, "School Name", "Name ar", "Average Fee", "KG1/FS2", "KG2/Y1", "G1/Y2"]
        new, old = [[None], fee_head_new], [[None], fee_head_old]
        for i in range(12):
            uk = i >= 6
            base = 10000 * (i + 1)
            name = "Invented School %s" % "ABCDEFGHIJKL"[i]
            main.append([i + 1, name + (" L.L.C" if i % 2 else ""), "x", "SOMEWHERE", "UK" if uk else "Indian",
                         "Good", "Good" if i < 7 else "Outstanding", 100, 100 * (i + 1)])
            fees = [base, base, base + 3000]
            old.append([i + 1, name, "x", sum(fees) / 3.0] + fees)
            raised = [round(x * 1.05) for x in fees] if i < 9 else fees      # nine of twelve raise by 5%
            new.append([i + 1, name + " - Dubai Branch", "x"] + ([None] * 3 + raised if uk else raised))
        # a school with one absurd cell and a row with no fees at all
        new.append([13, "Invented School M", "x", 12, None, None])
        make_workbook(book, {"Main information 2024-2025": main, "Fees 2024-2025": new, "Fees 2023-2024": old})
        cls.out = os.path.join(cls.tmp.name, "data")
        cls.meta = build.build(source=book, verbose=False, out_dir=cls.out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def read(self, name):
        with open(os.path.join(self.out, name), newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_city_row(self):
        rows = {r["school_year"]: r for r in self.read("fees_by_year.csv")}
        self.assertEqual(rows["2023-24"]["schools"], "12")
        # school means are 11,000 21,000 ... 121,000; the median of twelve is half way between 61k and 71k
        self.assertEqual(rows["2023-24"]["fee_median"], "66000")
        self.assertEqual(rows["2023-24"]["fee_p25"], "38500")
        self.assertEqual(rows["2024-25"]["schools"], "12")
        self.assertEqual(self.meta["fee_cells_left_out_as_errors"], 1)

    def test_student_weighted_median(self):
        rows = {r["school_year"]: r for r in self.read("fees_by_year.csv")}
        # 2024-25 enrolment grows with the fee, so the median student sits in a dearer school than the median school
        self.assertGreater(int(rows["2024-25"]["fee_median_student"]), int(rows["2024-25"]["fee_median"]))
        self.assertEqual(rows["2024-25"]["students_in_those_schools"], "7800")

    def test_names_are_linked_across_spellings(self):
        rows = {r["school_year"]: r for r in self.read("fees_by_year.csv")}
        self.assertEqual(rows["2024-25"]["schools_in_current_register"], "12")
        self.assertEqual(rows["2023-24"]["schools_in_current_register"], "12")

    def test_change(self):
        (row,) = self.read("fee_changes.csv")
        self.assertEqual(row["schools_compared"], "12")
        self.assertEqual(row["share_raised_pct"], "75.0")
        self.assertEqual(row["share_unchanged_pct"], "25.0")
        self.assertAlmostEqual(float(row["change_median_pct"]), 5.0, places=1)

    def test_groups(self):
        cur = {(r["school_year"], r["curriculum"]): r for r in self.read("fees_by_curriculum.csv")}
        self.assertEqual(cur[("2023-24", "Indian")]["schools"], "6")
        self.assertEqual(cur[("2023-24", "Indian")]["fee_median"], "36000")
        self.assertEqual(cur[("2023-24", "Indian")]["fee_p10"], "")           # fewer than ten schools: no tails
        rated = {(r["school_year"], r["rating"]): r for r in self.read("fees_by_rating.csv")}
        self.assertEqual(rated[("2024-25", "Outstanding")]["schools"], "5")
        both = self.read("fees_by_curriculum_and_rating.csv")
        self.assertEqual({(r["curriculum"], r["rating"]) for r in both}, {("Indian", "Good"), ("UK", "Outstanding")})

    def test_small_groups_are_left_out(self):
        for name in os.listdir(self.out):
            if name.endswith(".csv"):
                for r in self.read(name):
                    n = r.get("schools") or r.get("schools_compared")
                    if name != "ratings_by_year.csv":
                        self.assertGreaterEqual(int(n), build.MIN_SCHOOLS, (name, r))


class Statistics(unittest.TestCase):
    def test_quantile(self):
        self.assertEqual(build.quantile([1, 2, 3, 4], 0.5), 2.5)
        self.assertEqual(build.quantile([1, 2, 3, 4, 5], 0.25), 2)
        self.assertAlmostEqual(build.quantile([10, 20, 30, 40], 0.1), 13.0)

    def test_weighted_median(self):
        self.assertEqual(build.weighted_median([(10, 1), (20, 1), (30, 5)]), 30)
        self.assertEqual(build.weighted_median([(10, 5), (20, 1), (30, 1)]), 10)

    def test_curriculum_groups(self):
        self.assertEqual(build.curriculum_group("UK"), "UK")
        self.assertEqual(build.curriculum_group("International Baccalaureate"), "IB")
        self.assertEqual(build.curriculum_group("UK/IB"), "Two curricula")
        self.assertEqual(build.curriculum_group("Indian - UK"), "Two curricula")
        self.assertEqual(build.curriculum_group("German"), "Other national curricula")
        self.assertIsNone(build.curriculum_group(" "))

    def test_ratings(self):
        self.assertEqual(build.rating("Very Good"), "Very good")
        self.assertEqual(build.rating("Unsatisfactory - FT"), "Unsatisfactory")
        for v in ("NULL", " ", None, "Not yet inspected", "First Inspection 2021-2022"):
            self.assertIsNone(build.rating(v))


class Published(unittest.TestCase):
    def test_columns_are_exactly_the_documented_ones(self):
        files = sorted(f for f in os.listdir(DATA) if f.endswith(".csv") and f != "fee_rule_by_year.csv")
        self.assertEqual(files, sorted(ALLOWED_COLUMNS))
        for name, cols in ALLOWED_COLUMNS.items():
            with open(os.path.join(DATA, name), newline="", encoding="utf-8") as f:
                self.assertEqual(next(csv.reader(f)), cols, name)

    def test_no_row_describes_fewer_than_five_schools(self):
        for name in ALLOWED_COLUMNS:
            for r in table(name):
                if name == "ratings_by_year.csv":
                    self.assertGreaterEqual(int(r["schools_rated"]), build.MIN_FOR_TAILS)
                    continue
                n = int(r.get("schools") or r["schools_compared"])
                self.assertGreaterEqual(n, build.MIN_SCHOOLS, (name, r))
                if "fee_p10" in r and n < build.MIN_FOR_TAILS:
                    self.assertEqual((r["fee_p10"], r["fee_p90"]), ("", ""), (name, r))

    def test_only_known_words_in_text_columns(self):
        levels = set(khda.LEVEL_NAMES)
        for name in ALLOWED_COLUMNS:
            for r in table(name):
                for k, v in r.items():
                    if k == "curriculum":
                        self.assertIn(v, CURRICULA)
                    elif k == "rating":
                        self.assertIn(v, RATINGS)
                    elif k == "level_name":
                        self.assertIn(v, levels)
                    elif k in ("school_year", "from_year", "to_year"):
                        self.assertRegex(v, YEAR)
                    elif k in ("inspection_year", "rating_from"):
                        self.assertTrue(v == "latest" or YEAR.match(v), v)
                    elif v != "":
                        float(v)        # every other cell is a number

    def test_fee_rule(self):
        """What KHDA allowed: one row a year, each with KHDA's own announcement, and the freeze of 2026/27."""
        rule = table("fee_rule_by_year.csv")
        years = [r["school_year"] for r in rule]
        self.assertEqual(years, ["2023-24", "2024-25", "2025-26", "2026-27"])
        for r in rule:
            self.assertTrue(r["source"].startswith("https://web.khda.gov.ae/en/About-Us/News/" + r["announced"][:4]), r)
            self.assertTrue(r["rule"])
        self.assertEqual([float(r["same_rating_max_pct"]) for r in rule], [3.0, 2.6, 2.35, 0.0])
        self.assertEqual(rule[-1]["announced"], "2026-05-22")
        done = {r["to_year"]: float(r["change_median_pct"]) for r in table("fee_changes.csv")}
        for r in rule:                       # the median school moved by exactly the index
            if r["school_year"] in done:
                self.assertEqual(done[r["school_year"]], float(r["index_pct"]))
        for name in ("README.md", "FACTS.md", "llms.txt", "SOURCES.md", ".github/editions/dubai-school-fees/card.md"):
            with open(os.path.join(ROOT, name), encoding="utf-8") as f:
                self.assertIn("2026/27", f.read(), name)

    def test_page_data_is_current(self):
        import page
        with open(page.TARGET, encoding="utf-8") as f:
            self.assertEqual(f.read(), page.text())

    def test_script_says_who_it_is(self):
        import fetch
        self.assertIn("dubai-school-fees", fetch.AGENT)
        self.assertNotIn("Mozilla", fetch.AGENT)

    def test_percentiles_are_in_order(self):
        for name in ("fees_by_year.csv", "fees_by_grade.csv", "fees_by_curriculum.csv", "fees_by_rating.csv"):
            for r in table(name):
                seq = [int(r[k]) for k in ("fee_p10", "fee_p25", "fee_median", "fee_p75", "fee_p90") if r[k]]
                self.assertEqual(seq, sorted(seq), (name, r))
                self.assertTrue(all(build.FEE_FLOOR <= x <= build.FEE_CEILING for x in seq))

    def test_years_run_without_gaps(self):
        years = [r["school_year"] for r in table("fees_by_year.csv")]
        starts = [int(y[:4]) for y in years]
        self.assertEqual(starts, list(range(starts[0], starts[0] + len(starts))))
        ch = table("fee_changes.csv")
        self.assertEqual([r["to_year"] for r in ch], years[1:])

    def test_change_shares_add_up(self):
        for r in table("fee_changes.csv"):
            total = sum(float(r[k]) for k in ("share_unchanged_pct", "share_raised_pct", "share_lowered_pct"))
            self.assertAlmostEqual(total, 100.0, delta=0.15)

    def test_rating_shares_add_up(self):
        sums = {}
        for r in table("ratings_by_year.csv"):
            sums[r["inspection_year"]] = sums.get(r["inspection_year"], 0) + int(r["schools"])
            rated = int(r["schools_rated"])
            self.assertAlmostEqual(float(r["share_pct"]), 100.0 * int(r["schools"]) / rated, delta=0.06)
        for r in table("ratings_by_year.csv"):
            self.assertEqual(sums[r["inspection_year"]], int(r["schools_rated"]))

    def test_groups_do_not_exceed_the_city(self):
        city = {r["school_year"]: int(r["schools"]) for r in table("fees_by_year.csv")}
        for name in ("fees_by_curriculum.csv", "fees_by_rating.csv"):
            per_year = {}
            for r in table(name):
                per_year[r["school_year"]] = per_year.get(r["school_year"], 0) + int(r["schools"])
            for y, n in per_year.items():
                self.assertLessEqual(n, city[y], (name, y))

    def test_path_is_fourteen_years(self):
        for r in table("school_path_cost.csv"):
            self.assertEqual(r["years_of_school"], "14")
            self.assertLessEqual(int(r["total_p25"]), int(r["total_median"]))

    def test_source_record(self):
        with open(os.path.join(DATA, "source.json"), encoding="utf-8") as f:
            meta = json.load(f)
        self.assertRegex(meta["sha256"], r"^[0-9a-f]{64}$")
        self.assertTrue(meta["file"].startswith("https://web.khda.gov.ae/"))
        for name, n in meta["rows"].items():
            self.assertEqual(len(table(name)), n, name)
        self.assertEqual(meta["fee_years"], [r["school_year"] for r in table("fees_by_year.csv")])

    def test_readme_figures_match_the_tables(self):
        path = os.path.join(ROOT, "README.md")
        if not os.path.exists(path):
            self.skipTest("no README yet")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        last = table("fees_by_year.csv")[-1]
        for k in ("fee_median", "fee_p25", "fee_p75", "fee_median_student"):
            self.assertIn("{:,}".format(int(last[k])), text, k)
        path_row = table("school_path_cost.csv")[0]
        self.assertIn("{:,}".format(int(path_row["total_median"])), text)


@unittest.skipUnless(os.path.exists(build.SOURCE), "the KHDA workbook is not in source/ (run tools/fetch.py)")
class AgainstTheWorkbook(unittest.TestCase):
    """Runs only where the workbook has been fetched."""

    def test_tables_rebuild_byte_for_byte(self):
        with tempfile.TemporaryDirectory() as tmp:
            build.build(verbose=False, out_dir=tmp)
            for name in ALLOWED_COLUMNS:
                with open(os.path.join(tmp, name), "rb") as a, open(os.path.join(DATA, name), "rb") as b:
                    self.assertEqual(a.read(), b.read(), name)

    def test_no_school_is_named_anywhere_in_the_repository(self):
        book = khda.read_workbook(build.SOURCE)
        names = set()
        for rows in book.values():
            for r in rows[2:]:
                if len(r) > 2:
                    for v in r[1:3]:
                        if v and len(str(v).strip()) >= 12 and not khda.number(v):
                            names.add(re.sub(r"\s+", " ", str(v)).strip().lower())
        self.assertGreater(len(names), 300)
        skip = {".git", "source", "__pycache__"}
        for folder, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in skip]
            for fn in files:
                if fn.endswith((".png", ".jpg", ".webp")):
                    continue
                with open(os.path.join(folder, fn), encoding="utf-8", errors="ignore") as f:
                    text = re.sub(r"\s+", " ", f.read()).lower()
                hits = [n for n in names if n in text]
                self.assertEqual(hits, [], fn)


if __name__ == "__main__":
    unittest.main()
