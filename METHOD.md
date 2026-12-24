# Method

## Source

One file: KHDA's workbook "Dubai's Private Schools Open Data", linked from
https://web.khda.gov.ae/en/Resources/KHDA-data-statistics. It is saved from that page into `source/`; `data/source.json` records
the address, the date the server gives for the file and its SHA-256 checksum, so anyone can tell whether they are
looking at the same file.

The workbook has:

- **Main information**: one row per school open in the newest year, with its curriculum, the inspection rating of
  each year since 2008/09, the latest rating, and enrolment for each year since 2010/11. It also holds contact
  details and the map position of each school, which this repository does not read.
- **Fees**: one sheet for each school year since 2011/12, one row per school, one column per grade.

## One scale for grades

The fee sheets name their columns in six different ways ("Fees KG1", "KG1/FS2", "FS2 KG1", "GRADE 1" and "YEAR 2"
in separate blocks, and so on). `khda.fee_level` puts every header on one scale by the usual age of entry:

| Level | Grades system | Years system |
|---:|---|---|
| 0 | Pre-primary | FS1 |
| 1 | KG1 | FS2 |
| 2 | KG2 | Year 1 |
| 3 to 14 | Grade 1 to Grade 12 | Year 2 to Year 13 |
| 15 | Grade 13 | |

The test `test_every_header_layout_maps_to_one_scale` lists every header the workbook has used.

## A school's fee for a year

The average of its fees at levels 1 to 14 (KG1/FS2 to Grade 12/Year 13), over the levels it teaches. Levels 0 and 15
are left out of this average because the older sheets have no column for them; they are reported in
`fees_by_grade.csv`. A school with two fee scales (two curricula under one roof) gets the average of the two at each
level. A cell outside AED 500 to 250,000 is treated as a typing error and skipped; the count of such cells is in
`data/source.json`.

This is an average over grades, not over pupils: a school with many pupils in cheap lower grades has a lower
average bill per pupil than this figure. KHDA publishes enrolment by school, not by grade, so the pupil-weighted
fee inside a school cannot be computed.

## Percentiles

Linear interpolation between order statistics, the default of numpy and pandas. "Median pupil" in
`fees_by_year.csv` weights each school's fee by its enrolment that year: half of the pupils are in schools charging
that fee or less.

## Linking a school across sheets

The sheets have no school number, and names change from year to year ("… Private School", "… School L.L.C",
"… - Dubai Branch"). `khda.key` strips legal forms and filler words; `build.link` then pairs rows:

1. identical keys;
2. one name's words all contained in the other's, where exactly one candidate fits on each side;
3. spelling at least 0.86 alike, where each is the other's clear best match.

A key that appears twice on either side is never paired. A fee row is tied to the current list of schools by name
or, where the name has changed since, through the same school's row in the following year.

Two things show the links are sound. In the comparison of 2017/18 with 2018/19, a year in which Dubai froze fees,
all linked schools show a change of exactly zero; a wrong pair would show some other number. And for 2024/25 the
median change equals KHDA's announced Education Cost Index of 2.6% to the decimal.

## Groups

- **Curriculum**: KHDA's label, grouped as UK, American, Indian, IB, UAE Ministry of Education, French; a school
  with two labels is "Two curricula"; the remaining national curricula together are "Other national curricula".
  Curriculum comes from the current list, so the tables by curriculum start with the first year in which at least
  85% of fee rows are linked to it (2017/18).
- **Rating**: the rating KHDA gave in that school year. For the two newest fee years the workbook's "latest rating"
  is used. Years with too few inspections for 60% of schools to hold a rating are left out. Before 2015/16 the scale
  had four steps, ending in "Unsatisfactory"; since then six, with "Very good" added and "Weak" and "Very weak" at
  the lower end.

## Change from year to year

For each pair of consecutive years, each school present in both: the average fee over the levels it has in both
years, after divided by before. "Unchanged" means a change smaller than 0.05%.

## The fourteen-year path

Schools that publish a fee for every level from 1 to 14 in the newest year: the sum of the fourteen fees. It is the
cost of the whole path at one year's prices, a yardstick for comparing curricula. It is not a forecast: fees are
reset every year.

## No school can be read out of the tables

Every row of the fee tables describes at least five schools (`MIN_SCHOOLS`), and the 10th and 90th percentiles are given only for
ten or more. `ratings_by_year.csv` holds counts, not fees, and may show fewer. Lowest and highest fees are not published, because each would be one school's fee. The tests enforce
both, check that the tables hold nothing but numbers, years and the fixed group names, and, where the workbook is
present, check that no school name from it appears in any file of the repository.

## Checks

- `python3 -m unittest discover -s tests -v`: 26 tests. One class runs the whole build on an invented workbook of
  twelve schools where every answer is known by hand.
- With the workbook in `source/`: every table rebuilds byte for byte.
- Against KHDA's own figures: the enrolment columns of the workbook add up to 387,381 pupils in 226 schools for
  2024/25; KHDA's "Dubai private school landscape 2024-25" reports 387,441 pupils in 227 schools.

## Limits

- Tuition only; see the README.
- A closed school has no curriculum or rating here, and the rating history is that of today's schools.
- A median over schools of very different size is not what a typical family pays; the pupil-weighted median is
  given for that reason, from 2017/18.
- Name linking leaves some schools unlinked each year (the `schools_compared` column says how many were compared).
