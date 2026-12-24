# Sources and terms

## The data

**Knowledge and Human Development Authority (KHDA), Government of Dubai: "Dubai's Private Schools Open Data".**

- Page: https://web.khda.gov.ae/en/Resources/KHDA-data-statistics
- File: https://web.khda.gov.ae/KHDA/media/KHDA/DubaiPrivateSchoolsOpenData.xlsx
- The page gives "Last update: November 2025"; the file read here carries the server date and checksum recorded in
  `data/source.json`.
- No sign-in. The site has a filter that refuses scripts which say who they are; `tools/fetch.py` does not work around
  it. Save the file from the page in a browser.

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

- The workbook is **not copied** into this repository. Everyone who needs it takes it from KHDA.
- **No school-level rows** are published: no names, addresses, contacts, positions, or one school's fees or rating.
  The fee tables are statistics over groups of at least five schools; the table of ratings is a count.
- KHDA is named as the source wherever the figures appear.
- What is here are averages and other statistics for the whole city, free for anyone to read and reuse with credit.
  Nothing is sold, and no payment or sign-up is asked for them. The publisher, Taza, is a company, and the pages link
  to its free map of Dubai homes.
- KHDA has not been asked about this use and has not approved it. If you plan to use figures derived from KHDA's open
  data for profit, read KHDA's page and ask KHDA first.

### The same data on Dubai's open data portal

KHDA also lists school tables on Dubai's central open data portal (https://data.dubai/, formerly Dubai Pulse) under
the Dubai Open Data Licence. That licence allows commercial and non-commercial use with credit, and excludes
"Private Entity Data": data that identifies a private body such as a school. Downloads there need a sign-in, and
the tables hold the current year only, so this repository builds from the workbook on KHDA's own site.

## What KHDA allowed, year by year

`data/fee_rule_by_year.csv` is written by hand from KHDA's own announcements:

- 2026/27, no increase, 22 May 2026: https://web.khda.gov.ae/en/About-Us/News/2026/Under-Hamdan-bin-Mohammed%E2%80%99s-directives,-Dubai-free
  (the state news agency WAM carries it too: https://www.wam.ae/en/article/c0ca92k-khda-confirms-fee-increase-for-dubai%E2%80%99s-private)
- 2025/26, 2.35%, 2 May 2025: https://web.khda.gov.ae/en/About-Us/News/2025/Education-Cost-Index
- 2024/25, 2.6%, 2 April 2024: https://web.khda.gov.ae/en/About-Us/News/2024/Education-Cost-Index-set-at-2-6-per-cent-for-2024
- 2023/24, 3%, 10 March 2023: https://web.khda.gov.ae/en/About-Us/News/2023/3-per-cent-fee-increase-for-new-academic-year-appr
- The multiples for a better rating (2, 1.75 and 1.5 times the index): KHDA, School Fees Framework,
  https://web.khda.gov.ae/getattachment/Resources/Forms/FeeFramework-English.pdf.aspx?lang=en-GB

Read 24 December 2026. The table starts with the oldest year whose announcement is on KHDA's site. For the years before
it, `fee_changes.csv` shows what schools did.

## Used as checks, not as data

- KHDA, "Dubai private school landscape 2024-25" (linked from the data page): total pupils and schools, compared
  with the workbook's enrolment columns in METHOD.md.
- KHDA school directory: https://web.khda.gov.ae/en/Education-Directory/schools

## Not used

School websites, comparison sites and press articles. No figure here comes from them.
