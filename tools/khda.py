"""Reader for the KHDA workbook "Dubai's Private Schools Open Data".

Standard library only. The workbook has one sheet of general information (name, curriculum, inspection
ratings by year, enrolment by year) and one sheet of tuition fees for each school year. The layout of the
fee sheets changed several times; `fee_level` maps every header the workbook has used to one scale.

Level scale (by the usual age of entry):
  0  Pre-primary / FS1          (age 3)
  1  KG1 / FS2                  (age 4)
  2  KG2 / Year 1               (age 5)
  3  Grade 1 / Year 2           (age 6)
  ...
  14 Grade 12 / Year 13         (age 17)
  15 Grade 13                   (age 18; a few 13-grade systems)
"""
import re
import zipfile
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"

LEVEL_NAMES = ["Pre-primary / FS1", "KG1 / FS2", "KG2 / Year 1"] + [
    "Grade %d / Year %d" % (g, g + 1) for g in range(1, 13)] + ["Grade 13"]


def read_workbook(path):
    """Return {sheet name: [row, ...]}; a row is a list of strings or None, by column."""
    z = zipfile.ZipFile(path)
    t_tag = "{%s}t" % NS["m"]
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter(t_tag)))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for sheet in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", NS):
        target = rels[sheet.get(REL)].lstrip("/")
        if not target.startswith("xl/"):
            target = "xl/" + target
        rows = []
        for row in ET.fromstring(z.read(target)).iter("{%s}row" % NS["m"]):
            cells = []
            for c in row.findall("m:c", NS):
                col = 0
                for ch in re.match(r"[A-Z]+", c.get("r")).group(0):
                    col = col * 26 + ord(ch) - 64
                v = c.find("m:v", NS)
                if c.get("t") == "inlineStr":
                    val = "".join(x.text or "" for x in c.iter(t_tag))
                elif v is None:
                    val = None
                elif c.get("t") == "s":
                    val = shared[int(v.text)]
                else:
                    val = v.text
                while len(cells) < col:
                    cells.append(None)
                cells[col - 1] = val
            rows.append(cells)
        out[sheet.get("name")] = rows
    return out


def fee_level(header):
    """Level 0..15 for a fee column header, or None if the column is not a grade."""
    if not header:
        return None
    h = re.sub(r"[^\x00-\x7f]", " ", str(header)).upper()      # Arabic half of two-language headers
    h = re.sub(r"\bFEES?\b", " ", h)
    h = re.sub(r"\s+", " ", h).strip()
    if not h or "AVERAGE" in h or "COMMENT" in h or "SCHOOL" in h:
        return None
    found = set()
    if re.search(r"PRE[- ]*PRIMARY", h):
        found.add(0)
    for m in re.finditer(r"\bFS ?([12])\b", h):
        found.add(int(m.group(1)) - 1)
    for m in re.finditer(r"\bKG ?([12])\b", h):
        found.add(int(m.group(1)))
    for m in re.finditer(r"\b(?:GRADE|G) ?(\d{1,2})\b", h):
        found.add(int(m.group(1)) + 2)
    for m in re.finditer(r"\b(?:YEAR|Y) ?(\d{1,2})\b", h):
        found.add(int(m.group(1)) + 1)
    if len(found) != 1:
        return None if not found else min(found) if max(found) - min(found) == 0 else -1
    return found.pop()


def number(v):
    try:
        x = float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    return x if x == x else None


def school_year(sheet_name):
    m = re.search(r"(\d{4})\s*-\s*(\d{4})", sheet_name)
    return "%s-%s" % (m.group(1), m.group(2)[2:]) if m else None


_DROP = {"private", "pvt", "school", "schools", "the", "co", "of", "for", "and",
         "sole", "proprietorship", "owned", "by", "one", "person", "company", "est"}


def key(name):
    """A comparison key for a school name: the same school is spelled several ways across the sheets."""
    s = re.sub(r"[^a-z0-9]+", " ", str(name or "").lower())
    s = re.sub(r"\b(a )?br(anch)?\.? of [a-z ]*$", " ", s)          # "(A Branch of <owner> LLC)"
    s = re.sub(r"\bdubai br(anch)?\b", " ", s)
    s = re.sub(r"\b(l ?l ?c|fz ?llc|fz ?co|fze?)\b", " ", s)
    s = re.sub(r"\bbr\b", "branch", s)
    s = re.sub(r"\bal\b", " ", s)
    s = re.sub(r"\bjumeirah\b", "jumeira", s)
    words = [w for w in s.split() if w not in _DROP]
    while len(words) > 1 and words[-1] == "dubai":
        words.pop()
    joined = []
    for w in words:                                                   # "m s b" and "msb" are one name
        if len(w) == 1 and joined and joined[-1][1]:
            joined[-1] = (joined[-1][0] + w, True)
        else:
            joined.append((w, len(w) == 1))
    return " ".join(w for w, _ in joined)
