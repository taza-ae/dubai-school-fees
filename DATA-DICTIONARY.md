# Data dictionary

All fees are tuition in UAE dirhams (AED) for one school year, as approved and published by KHDA. School years are
written `2024-25`. An empty cell means the group was too small for that figure (see METHOD.md).

## fees_by_year.csv

| Column | Meaning |
|---|---|
| `school_year` | School year |
| `schools` | Schools with at least one fee from KG1/FS2 to Grade 12/Year 13 |
| `fee_p10`, `fee_p25`, `fee_median`, `fee_p75`, `fee_p90` | Percentiles across schools of the school's average fee |
| `schools_in_current_register` | Of those, schools found in KHDA's current list |
| `schools_with_enrolment` | Of those, schools with an enrolment figure for the year (given when at least 80%) |
| `students_in_those_schools` | Their pupils |
| `fee_median_student` | Fee of the school attended by the median pupil |

## fees_by_curriculum.csv

`school_year`, `curriculum` (UK, American, Indian, IB, UAE Ministry of Education, French, Two curricula, Other
national curricula), `schools`, the five percentiles as above, `students` (pupils in those schools, when known for
every school of the group).

## fees_by_rating.csv

`school_year`, `rating` (Outstanding, Very good, Good, Acceptable, Weak, Very weak; Unsatisfactory before 2015/16),
`rating_from` (the inspection year the rating is taken from, or `latest`), `schools`, the five percentiles.

## fees_by_curriculum_and_rating.csv

Newest year only: `school_year`, `curriculum`, `rating`, `schools`, `fee_p25`, `fee_median`, `fee_p75`.

## fees_by_grade.csv

| Column | Meaning |
|---|---|
| `school_year` | School year |
| `level` | 0 to 15: 0 pre-primary/FS1, 1 KG1/FS2, 2 KG2/Year 1, 3 Grade 1/Year 2 … 14 Grade 12/Year 13, 15 Grade 13 |
| `level_name` | The same in words |
| `schools` | Schools with a fee at that level |
| percentiles | Across those schools, of the fee at that level |

## fee_changes.csv

| Column | Meaning |
|---|---|
| `from_year`, `to_year` | Two consecutive school years |
| `schools_compared` | Schools linked in both years |
| `change_p25_pct`, `change_median_pct`, `change_p75_pct`, `change_mean_pct` | Change of the school's fee, % |
| `share_unchanged_pct`, `share_raised_pct`, `share_lowered_pct` | Share of those schools, % (unchanged: under 0.05%) |

## fee_rule_by_year.csv

| Column | Meaning |
|---|---|
| `school_year` | School year the rule is for |
| `index_pct` | Education Cost Index KHDA announced, %; empty when none was announced |
| `same_rating_max_pct` | The most a school that kept its inspection rating could add, % |
| `improved_rating_max_pct` | The most a school could add after the largest improvement the rule rewards, % |
| `lower_rating_max_pct` | The most a school whose rating fell could add, %; empty when the announcement does not say |
| `announced` | Day of KHDA's announcement |
| `rule` | The rule in words |
| `source` | KHDA's announcement |

## school_path_cost.csv

`school_year`, `curriculum` (or All curricula), `schools` (schools with a fee at each of the fourteen levels),
`years_of_school` (14), `total_p25`, `total_median`, `total_p75`: the sum of the fourteen fees.

## ratings_by_year.csv

`inspection_year` (or `latest`), `rating`, `schools`, `schools_rated` (schools of the current list with a rating
that year), `share_pct`.

## students_by_curriculum.csv

`school_year`, `curriculum`, `schools`, `students`, `share_of_students_pct` (of all pupils in KHDA's current list
that year). Schools that have closed are not counted, so earlier years are lower than the city's real totals.

## source.json

Address, server date, size and SHA-256 of the KHDA workbook the tables were built from; the fee years found; the
years with curriculum tables; row counts.
