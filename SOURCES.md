# Sources and terms

## The data

**Knowledge and Human Development Authority (KHDA), Government of Dubai: "Dubai's Private Schools Open Data".**

- Page: https://web.khda.gov.ae/en/Resources/KHDA-data-statistics
- File: https://web.khda.gov.ae/KHDA/media/KHDA/DubaiPrivateSchoolsOpenData.xlsx
- The page gives "Last update: November 2025"; the file read here carries the server date and checksum recorded in
  `data/source.json`.
- No sign-in. The page is behind a bot filter that some scripts do not pass; the file itself downloads directly.

### KHDA's terms, as written on that page (read 23 December 2026)

> All Open Data, available on the KHDA Website, are not intended to be used for profit.

Data-usage conditions:

> 1. Users of Open Data are fully responsible for the reuse of data items published on KHDA's website.
> 2. Users must not alter the original Open Data or their source.
> 3. Users are not permitted to use the data for political purposes, for supporting illegal activities, or any other
>    activity that has a negative impact on culture or the traditions of Dubai or the UAE.
> 4. Users must attribute KHDA as the source of the data.

The page also says KHDA "grants the right for others to make use of the items free of charge" and refers users to
the Dubai Data Law.

### What we did with those terms

- The workbook is **not copied** into this repository. `tools/fetch.py` takes it from KHDA each time.
- **No school-level rows** are published: no names, addresses, contacts, positions, or one school's fees or rating.
  The tables are statistics over groups of at least five schools.
- KHDA is named as the source wherever the figures appear.
- This repository is free and carries no advertising. If you plan a commercial use of figures derived from KHDA's
  open data, read KHDA's page and ask KHDA.

### The same data on Dubai's open data portal

KHDA also lists school tables on Dubai's central open data portal (https://data.dubai/, formerly Dubai Pulse) under
the Dubai Open Data Licence. That licence allows commercial and non-commercial use with credit, and excludes
"Private Entity Data": data that identifies a private body such as a school. Downloads there need a sign-in, and
the tables hold the current year only, so this repository builds from the workbook on KHDA's own site.

## Used as checks, not as data

- KHDA news, 2 April 2024, "Education Cost Index set at 2.6 per cent for 2024-25 academic year":
  https://web.khda.gov.ae/en/About-Us/News/2024/Education-Cost-Index-set-at-2-6-per-cent-for-2024
  The rule for fee changes and the 2.6% figure quoted in the README.
- KHDA news, 2025, "Education Cost Index set at 2.35% for Dubai's for-profit private schools":
  https://web.khda.gov.ae/en/About-Us/News/2025/Education-Cost-Index
- KHDA, "Dubai private school landscape 2024-25" (linked from the data page): total pupils and schools, compared
  with the workbook's enrolment columns in METHOD.md.
- KHDA school directory: https://web.khda.gov.ae/en/Education-Directory/schools

## Not used

School websites, comparison sites and press articles. Nothing here is collected from them.
