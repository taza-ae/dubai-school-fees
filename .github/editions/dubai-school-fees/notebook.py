# %% [markdown]
# # Dubai school fees: starter notebook
#
# City-level figures for tuition at private schools in Dubai by curriculum, inspection rating and grade, computed
# from the open data of the education regulator KHDA. Made by [Taza](https://taza.ae/).
#
# GitHub: [taza-ae/dubai-school-fees](https://github.com/taza-ae/dubai-school-fees)
#
# *Tuition only, private schools only. No school is named: every fee covers at least five schools.*

# %%
import glob

import matplotlib.pyplot as plt
import pandas as pd

RAW = "https://raw.githubusercontent.com/taza-ae/dubai-school-fees/v1.1.0/data/"


def find(name):
    hits = glob.glob(f"/kaggle/input/**/{name}", recursive=True)
    return hits[0] if hits else RAW + name


by_year = pd.read_csv(find("fees_by_year.csv"))
by_year[["school_year", "schools", "fee_p25", "fee_median", "fee_p75", "fee_median_student"]]

# %% [markdown]
# ## A year of school by curriculum, newest year

# %%
cur = pd.read_csv(find("fees_by_curriculum.csv"))
latest = cur[cur.school_year == cur.school_year.max()].sort_values("fee_median")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.barh(latest.curriculum, latest.fee_p75 - latest.fee_p25, left=latest.fee_p25, color="#84b9f3")
ax.plot(latest.fee_median, latest.curriculum, "|", color="#1757ac", markersize=22, markeredgewidth=3)
ax.set_xlabel("Tuition a year, AED: lower quarter to upper quarter, median marked")
ax.set_title("Source: Taza (https://taza.ae), dubai-school-fees. Data: KHDA")
plt.tight_layout()
plt.show()

# %% [markdown]
# ## How fees moved at the same schools

# %%
ch = pd.read_csv(find("fee_changes.csv"))
fig, ax = plt.subplots(figsize=(8, 4))
ax.bar(ch.to_year, ch.change_median_pct, color="#1757ac")
ax.set_ylabel("Median change, %")
ax.tick_params(axis="x", rotation=60)
ax.set_title("Median change of tuition at the same schools")
plt.tight_layout()
plt.show()
ch[["to_year", "schools_compared", "change_median_pct", "share_unchanged_pct"]]

# %% [markdown]
# ## What the regulator allowed
#
# For 2026/27 no private school in Dubai may raise its fees.

# %%
pd.read_csv(find("fee_rule_by_year.csv"))[["school_year", "same_rating_max_pct", "announced", "rule"]]

# %% [markdown]
# ## Rating and price

# %%
rating = pd.read_csv(find("fees_by_rating.csv"))
rating[rating.school_year == rating.school_year.max()][["rating", "schools", "fee_p25", "fee_median", "fee_p75"]]

# %% [markdown]
# ## Fourteen years of school at one year's fees

# %%
pd.read_csv(find("school_path_cost.csv"))

# %% [markdown]
# Credit: Source: Taza (https://taza.ae), dubai-school-fees. Data: KHDA open data. Homes in Dubai on the map:
# [taza.ae](https://taza.ae/).
