#!/usr/bin/env python3
"""Draw the README charts (img/) and the plain charts for reuse (figures/) from data/*.csv.

    python3 tools/charts.py

Standard library only. Charts are drawn from the published city tables, nothing else.
"""
import csv
import os
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = "'DejaVu Sans', 'Liberation Sans', Arial, Helvetica, sans-serif"
SOURCE = "Data: Taza (taza.ae) from KHDA open data on Dubai private schools"

THEMES = {
    "light": dict(bg="#ffffff", ink="#14233a", ink2="#5a6677", grid="#e2e7ee", soft="#cfe2fb", mid="#84b9f3",
                  main="#1757ac", accent="#f47230"),
    "dark": dict(bg="#0d1117", ink="#eef2f7", ink2="#a3afbf", grid="#2a3647", soft="#22395a", mid="#2f5f99",
                 main="#4a9af0", accent="#e0661f"),
    "plain": dict(bg="#ffffff", ink="#202122", ink2="#54595d", grid="#dcdcdc", soft="#d6e6fa", mid="#84b9f3",
                  main="#1757ac", accent="#f47230"),
}


def rows(name):
    with open(os.path.join(ROOT, "data", name), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_if_changed(path, text):
    data = text.encode("utf-8")
    if os.path.exists(path) and open(path, "rb").read() == data:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print("written", os.path.relpath(path, ROOT))


def t(s):
    return escape(str(s))


def money(v):
    return f"{int(v):,}"


def long_year(y):
    return y[:5] + y[:2] + y[5:]          # 2024-25 -> 2024-2025


def by_curriculum(theme, title=True):
    c = THEMES[theme]
    year = rows("fees_by_year.csv")[-1]
    y = year["school_year"]
    groups = [r for r in rows("fees_by_curriculum.csv") if r["school_year"] == y]
    groups.sort(key=lambda r: -int(r["fee_median"]))
    items = [("All schools", year, True)] + [(g["curriculum"], g, False) for g in groups]
    W = 1200
    L, R = 300, 70
    top = 150 if title else 40
    band = 62
    H = top + band * len(items) + 110
    MAX = 110000
    X = lambda v: L + min(float(v), MAX) / MAX * (W - L - R)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>']
    if title:
        o.append(f'<text x="40" y="58" font-size="30" font-weight="700" fill="{c["ink"]}">What a year of private school costs in Dubai</text>')
        o.append(f'<text x="40" y="92" font-size="19" fill="{c["ink2"]}">Tuition a year, {t(long_year(y))}: each school\'s average across its grades, by curriculum. AED.</text>')
    for g in range(0, MAX + 1, 10000):
        o.append(f'<line x1="{X(g):.1f}" x2="{X(g):.1f}" y1="{top - 8}" y2="{top + band * len(items)}" stroke="{c["grid"]}" stroke-width="1"/>')
        if g % 20000 == 0:
            o.append(f'<text x="{X(g):.1f}" y="{top + band * len(items) + 26}" font-size="16" text-anchor="middle" fill="{c["ink2"]}">{g // 1000}k</text>')
    for i, (name, r, total) in enumerate(items):
        cy = top + band * i + band / 2
        o.append(f'<text x="{L - 18}" y="{cy - 2:.1f}" font-size="19" font-weight="{700 if total else 400}" text-anchor="end" fill="{c["ink"]}">{t(name)}</text>')
        o.append(f'<text x="{L - 18}" y="{cy + 19:.1f}" font-size="14" text-anchor="end" fill="{c["ink2"]}">{t(r["schools"])} schools</text>')
        if r.get("fee_p10") and r.get("fee_p90"):
            o.append(f'<rect x="{X(r["fee_p10"]):.1f}" y="{cy - 5:.1f}" width="{X(r["fee_p90"]) - X(r["fee_p10"]):.1f}" height="10" rx="5" fill="{c["soft"]}"/>')
        o.append(f'<rect x="{X(r["fee_p25"]):.1f}" y="{cy - 14:.1f}" width="{X(r["fee_p75"]) - X(r["fee_p25"]):.1f}" height="28" rx="6" fill="{c["accent"] if total else c["mid"]}" opacity="{0.55 if total else 1}"/>')
        mx = X(r["fee_median"])
        o.append(f'<rect x="{mx - 3:.1f}" y="{cy - 20:.1f}" width="6" height="40" rx="3" fill="{c["accent"] if total else c["main"]}"/>')
        end = X(r["fee_p90"]) if r.get("fee_p90") else X(r["fee_p75"])
        o.append(f'<text x="{end + 12:.1f}" y="{cy + 6:.1f}" font-size="18" font-weight="700" fill="{c["ink"]}">{money(r["fee_median"])}</text>')
    ly = top + band * len(items) + 62
    o.append(f'<rect x="40" y="{ly - 13}" width="6" height="26" rx="3" fill="{c["main"]}"/>')
    o.append(f'<text x="56" y="{ly + 6}" font-size="16" fill="{c["ink2"]}">middle school (median)</text>')
    o.append(f'<rect x="270" y="{ly - 10}" width="46" height="20" rx="5" fill="{c["mid"]}"/>')
    o.append(f'<text x="326" y="{ly + 6}" font-size="16" fill="{c["ink2"]}">middle half of schools</text>')
    o.append(f'<rect x="530" y="{ly - 5}" width="46" height="10" rx="5" fill="{c["soft"]}"/>')
    o.append(f'<text x="586" y="{ly + 6}" font-size="16" fill="{c["ink2"]}">middle 80%</text>')
    o.append(f'<text x="{W - 40}" y="{ly + 6}" font-size="15" text-anchor="end" fill="{c["ink2"]}">{t(SOURCE)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def changes(theme, title=True):
    c = THEMES[theme]
    data = rows("fee_changes.csv")
    W, H = 1200, 560
    L, R = 70, 40
    top = 150 if title else 50
    base = H - 110
    MAX = 5.0
    Y = lambda v: base - max(float(v), 0) / MAX * (base - top)
    step = (W - L - R) / len(data)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">',
         f'<rect width="{W}" height="{H}" fill="{c["bg"]}"/>']
    if title:
        o.append(f'<text x="40" y="58" font-size="30" font-weight="700" fill="{c["ink"]}">How Dubai private school fees moved, year by year</text>')
        o.append(f'<text x="40" y="92" font-size="19" fill="{c["ink2"]}">Middle change of tuition at the same schools from one school year to the next, %. Below: share of schools with no change.</text>')
    for g in range(0, int(MAX) + 1):
        o.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(g):.1f}" y2="{Y(g):.1f}" stroke="{c["grid"]}" stroke-width="1"/>')
        o.append(f'<text x="{L - 10}" y="{Y(g) + 5:.1f}" font-size="15" text-anchor="end" fill="{c["ink2"]}">{g}%</text>')
    for i, r in enumerate(data):
        x = L + step * i + step * 0.18
        w = step * 0.64
        v = float(r["change_median_pct"])
        frozen = float(r["share_unchanged_pct"]) >= 50
        h = max(base - Y(v), 3)
        o.append(f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="4" fill="{c["accent"] if frozen else c["main"]}"/>')
        o.append(f'<text x="{x + w / 2:.1f}" y="{base - h - 10:.1f}" font-size="17" font-weight="700" text-anchor="middle" fill="{c["ink"]}">{v:.1f}%</text>')
        o.append(f'<text x="{x + w / 2:.1f}" y="{base + 24}" font-size="15" text-anchor="middle" fill="{c["ink"]}">{t(r["to_year"])}</text>')
        o.append(f'<text x="{x + w / 2:.1f}" y="{base + 46}" font-size="14" text-anchor="middle" fill="{c["ink2"]}">{float(r["share_unchanged_pct"]):.0f}% same</text>')
    o.append(f'<rect x="40" y="{H - 34}" width="20" height="14" rx="3" fill="{c["accent"]}"/>')
    o.append(f'<text x="68" y="{H - 22}" font-size="15" fill="{c["ink2"]}">most schools charged the same as the year before</text>')
    o.append(f'<text x="{W - 40}" y="{H - 22}" font-size="15" text-anchor="end" fill="{c["ink2"]}">{t(SOURCE)}</text>')
    o.append("</svg>")
    return "\n".join(o) + "\n"


def main():
    y = rows("fees_by_year.csv")[-1]["school_year"]
    for theme in ("light", "dark"):
        write_if_changed(os.path.join(ROOT, "img", "fees-%s.svg" % theme), by_curriculum(theme))
        write_if_changed(os.path.join(ROOT, "img", "changes-%s.svg" % theme), changes(theme))
    write_if_changed(os.path.join(ROOT, "figures", "Dubai_private_school_fees_by_curriculum_%s.svg" % y),
                     by_curriculum("plain", title=False))
    write_if_changed(os.path.join(ROOT, "figures", "Dubai_private_school_fee_changes_by_year.svg"),
                     changes("plain", title=False))


if __name__ == "__main__":
    main()
