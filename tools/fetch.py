#!/usr/bin/env python3
"""Download the KHDA workbook "Dubai's Private Schools Open Data" into source/.

    python3 tools/fetch.py            # exit 0: file is in source/ (new or unchanged)
    python3 tools/fetch.py --check    # prints "changed" or "unchanged" against data/source.json

The workbook itself is not committed to this repository: it lists schools by name, and KHDA asks users
not to alter its open data or its source. Everyone who needs it takes it from KHDA.
Standard library only.
"""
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
AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def fetch():
    req = urllib.request.Request(URL, headers={"User-Agent": AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=120) as r:
        body = r.read()
        modified = r.headers.get("Last-Modified")
    if body[:2] != b"PK":
        raise ValueError("the server did not return a workbook (%d bytes); open %s in a browser" % (len(body), PAGE))
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    with open(TARGET, "wb") as f:
        f.write(body)
    with zipfile.ZipFile(TARGET) as z:
        if "xl/workbook.xml" not in z.namelist():
            raise ValueError("the file is not an Excel workbook")
    return hashlib.sha256(body).hexdigest(), modified


def main():
    check = "--check" in sys.argv
    try:
        digest, modified = fetch()
    except (urllib.error.URLError, ValueError, OSError) as e:
        print("::warning::KHDA workbook not fetched: %s" % e)
        print("unreachable")
        return 0 if check else 1
    known = {}
    if os.path.exists(META):
        with open(META, encoding="utf-8") as f:
            known = json.load(f)
    changed = digest != known.get("sha256")
    if modified:
        known["last_modified"] = modified
        if not check or changed:
            os.makedirs(os.path.dirname(META), exist_ok=True)
            with open(META, "w", encoding="utf-8") as f:
                json.dump(known, f, indent=1, ensure_ascii=False)
                f.write("\n")
    print("changed" if changed else "unchanged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
