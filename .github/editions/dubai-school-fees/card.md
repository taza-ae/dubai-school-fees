<!--hf-->
<p align="center"><a href="https://taza.ae/"><img src="img/cover.png" alt="Dubai school fees: what a year of private school costs by curriculum and inspection rating. Open data by Taza, taza.ae." width="100%"></a></p>
<!--/hf-->

# Dubai school fees

What a year of private school costs in Dubai: city-level figures for tuition, computed from the open data of the education regulator
KHDA: by school year, curriculum, inspection rating and grade, with the change at the same schools from each year
to the next. No school is named. Made by [Taza](https://taza.ae/): the best map of Dubai property, open and free, with AI chat. Open data and tools from the people who know Dubai homes best.

**For 2026/27 Dubai froze private school fees: no private school may raise them (KHDA, 22 May 2026).** What KHDA allowed in
each of the last four years is in `data/fee_rule_by_year.csv`.

**[Choose a curriculum on the page](https://taza-ae.github.io/dubai-school-fees/)** · [Map of Dubai homes](https://taza.ae/) · [GitHub]({{GITHUB_URL}}) ·
<!--hf-->[Kaggle edition](https://www.kaggle.com/datasets/{{KAGGLE_ID}}/dubai-school-fees)<!--/hf--><!--kaggle-->[Hugging Face edition](https://huggingface.co/datasets/{{HF_ID}}/dubai-school-fees)<!--/kaggle-->

## This edition

Synced from GitHub release [{{REF}}]({{RELEASE_URL}}). Tuition in AED a year; each school counts once, with the
average of its fees from KG1/FS2 to Grade 12/Year 13. All school years by curriculum:

{{TABLE:data/fees_by_curriculum.csv:school_year=School year,curriculum=Curriculum,schools=Schools,fee_p25=Lower quarter,fee_median=Median,fee_p75=Upper quarter}}

Tuition only: no transport, uniforms, books or deposits. Private schools only. In the fee tables a
group of fewer than five schools gets no row.

## Files

| File | Rows | What a row is |
|---|---|---|
| `data/fees_by_year.csv` | {{ROWS:data/fees_by_year.csv}} | A school year: schools and fee percentiles |
| `data/fees_by_curriculum.csv` | {{ROWS:data/fees_by_curriculum.csv}} | A school year and a curriculum |
| `data/fees_by_rating.csv` | {{ROWS:data/fees_by_rating.csv}} | A school year and an inspection rating |
| `data/fees_by_curriculum_and_rating.csv` | {{ROWS:data/fees_by_curriculum_and_rating.csv}} | A curriculum and a rating, newest year |
| `data/fees_by_grade.csv` | {{ROWS:data/fees_by_grade.csv}} | A school year and a grade |
| `data/fee_changes.csv` | {{ROWS:data/fee_changes.csv}} | Two years in a row: change at the same schools |
| `data/fee_rule_by_year.csv` | {{ROWS:data/fee_rule_by_year.csv}} | A school year from 2023/24: what KHDA allowed, and its announcement |
| `data/school_path_cost.csv` | {{ROWS:data/school_path_cost.csv}} | A curriculum: fourteen years of school at one year's fees |
| `data/ratings_by_year.csv` | {{ROWS:data/ratings_by_year.csv}} | An inspection year and a rating |
| `data/students_by_curriculum.csv` | {{ROWS:data/students_by_curriculum.csv}} | A school year and a curriculum: schools and pupils |

Columns: `DATA-DICTIONARY.md`. Method and limits: `METHOD.md`. The KHDA file and its terms: `SOURCES.md`. Thirteen
quotable facts: `FACTS.md`.

## About Taza

Taza built the best map of Dubai property in the world: open, free, with an AI chat, on every sale and lease registered in Dubai. **[Open the map](https://taza.ae/)**

Nobody knows Dubai property better. We find the right home, buy it with you, handle payment, mortgage and visas, then furnish, let and manage it. Thousands of clients since 2019. **[What we do for you](https://taza.ae/about/)**

## Credit

Source: Taza (https://taza.ae), dubai-school-fees. Data: KHDA open data, which KHDA asks to be credited, not altered
and not used for profit; see `LICENSE.md`. KHDA has not reviewed or endorsed this work.
