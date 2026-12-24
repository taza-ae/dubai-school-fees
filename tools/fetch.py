#!/usr/bin/env python3
"""Download the KHDA workbook "Dubai's Private Schools Open Data" into source/.

    python3 tools/fetch.py            # exit 0: file is in source/ (new or unchanged)
    python3 tools/fetch.py --check    # prints "changed", "unchanged" or "refused", writes data/last_check.json

The script says who it is. KHDA's site has a filter that may refuse scripts; it is not worked around: open the page in a
browser, save the workbook into source/ and run the script with --local to compare it with data/source.json.

The workbook itself is not committed to this repository: it lists schools by name, and KHDA asks users
not to alter its open data or its source. Everyone who needs it takes it from KHDA.
Standard library only.
"""
import datetime
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "https://web.khda.gov.ae/KHDA/media/KHDA/DubaiPrivateSchoolsOpenData.xlsx"
PAGE = "https://web.khda.gov.ae/en/Resources/KHDA-data-statistics"
TARGET = os.path.join(ROOT, "source", "DubaiPrivateSchoolsOpenData.xlsx")
META = os.path.join(ROOT, "data", "source.json")
LAST = os.path.join(ROOT, "data", "last_check.json")
LOOK_EVERY = 90  # days between two looks by a person while the site refuses scripts
AGENT = "dubai-school-fees (+https://github.com/taza-ae/dubai-school-fees)"


def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
        modified = r.headers.get("Last-Modified")
    if body[:2] != b"PK":
        raise ValueError("KHDA's site refused the script. Open %s in a browser, save the workbook as "
                         "source/DubaiPrivateSchoolsOpenData.xlsx and run tools/fetch.py --local" % PAGE)
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    with open(TARGET, "wb") as f:
        f.write(body)
    with zipfile.ZipFile(TARGET) as z:
        if "xl/workbook.xml" not in z.namelist():
            raise ValueError("the file is not an Excel workbook")
    return hashlib.sha256(body).hexdigest(), modified


def record(result, today):
    """Write the day and the outcome; True when it is time for a person to look at KHDA's page."""
    known = {}
    if os.path.exists(LAST):
        with open(LAST, encoding="utf-8") as f:
            known = json.load(f)
    if result != "refused":
        known["file_last_seen"] = today.isoformat()
    known.update(date=today.isoformat(), result=result, page=PAGE)
    with open(LAST, "w", encoding="utf-8") as f:
        f.write(json.dumps(known, indent=1, sort_keys=True) + "\n")
    seen = datetime.date.fromisoformat(known.get("file_last_seen", "2000-01-01"))
    return (today - seen).days > LOOK_EVERY


def main():
    check, local = "--check" in sys.argv, "--local" in sys.argv
    modified = None
    try:
        if local:
            with open(TARGET, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
        else:
            digest, modified = fetch()
    except (urllib.error.URLError, ValueError, OSError) as e:
        print("::warning::%s" % e if check else e)
        if check:
            print("due" if record("refused", datetime.date.today()) else "refused")
        return 0 if check else 1
    known = {}
    if os.path.exists(META):
        with open(META, encoding="utf-8") as f:
            known = json.load(f)
    changed = digest != known.get("sha256")
    if check or local:
        record("changed" if changed else "unchanged", datetime.date.today())
    if modified and (not check or changed):
        known["last_modified"] = modified
        with open(META, "w", encoding="utf-8") as f:
            json.dump(known, f, indent=1, ensure_ascii=False)
            f.write("\n")
    print("changed" if changed else "unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
