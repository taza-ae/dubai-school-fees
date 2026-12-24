# Changelog

## 1.1.0

- **2026/27: fees are frozen.** The README, the facts, the sources and `llms.txt` now say that no private school in Dubai
  may raise its fees for 2026/27 (KHDA, 22 May 2026). Version 1.0.0 stopped at the rule for 2025/26.
- New table `fee_rule_by_year.csv`: what KHDA allowed for each school year from 2023/24, with its announcement.
- New page https://taza-ae.github.io/dubai-school-fees/: choose a curriculum and a rating, see the usual fee, fourteen
  years of school in one sum, the fee by grade and what schools were allowed to add.
- `tools/fetch.py` says who it is instead of naming a browser. KHDA's site refuses such scripts, so the workbook is saved
  by hand; `--local` compares it with the one used here. The monthly job writes its day to `data/last_check.json` and
  asks a person to look once a quarter.
- Corrected: the rule "at least five schools" is about the fee tables. `ratings_by_year.csv` counts schools and shows
  smaller numbers.
- `SOURCES.md` says plainly how these free city figures relate to KHDA's condition that its open data is "not intended to
  be used for profit".

The fee figures are the same as in 1.0.0.

## 1.0.0

First release. Fee years 2011/12 to 2024/25 from the KHDA workbook last updated in November 2025: nine city-level
tables, two charts, the build script and tests.
