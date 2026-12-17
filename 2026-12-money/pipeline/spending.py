"""Reported campaign spending, 2015-2026: totals by kind of committee, what candidates spent
on, each 2026 candidate against what they had to spend, and spending outside the candidates'
own committees.

Reads: data/processed/expenditures-by-category.csv and expenditures-coverage.csv (from
pipeline/expenditures.py), and ledger-daily.csv and campaigns.csv (from retrieval.py). No
network connection.
Writes: output/spending-pinned.json, and Figures 9 (fig9-candidate-spending-by-category) and
10 (fig10-2026-candidate-spending) with their Datawrapper tables.

Run from the folder: python pipeline/spending.py
The `# %% [name]` lines mark the sections that money.ipynb shows (pipeline/nb_build.py).
"""
# %% [spending-setup]
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")  # draw to files; the notebook shows the saved PNGs
import matplotlib.pyplot as plt
import sys; sys.path.insert(0, "pipeline")  # the folder's helpers, as a script and in the notebook
from chartkit import datawrapper, frame, FILINGS, SUGARY_DRINK_TAX_2016

PROC, OUT = Path("data/processed"), Path("output")
AS_OF = "Filings as of BoulderPublicData's Dec. 14–15, 2026, fetch (commit 1652d56)"
COUNCIL_YEARS = [2015, 2017, 2019, 2021, 2023, 2025, 2026]
KIND = {"Official Candidate Committee": "candidate", "Unofficial Candidate Committee": "slate",
        "Issue Committee": "issue", "Ballot Measure Committee": "issue",
        "Independent Expenditure Only": "independent"}
X = pd.read_csv(PROC / "expenditures-by-category.csv")
X["kind"] = X.committee_type.map(KIND)
assert X.kind.notna().all(), set(X.committee_type[X.kind.isna()])
# Loan repayments, refunds, transfers, and donations leave a committee without buying anything
# for the campaign; they are reported apart and left out of every spending figure below, so
# spending measures what a campaign bought.
NOT = X[X.category == "Not campaign spending"]
X = X[X.category != "Not campaign spending"].copy()
COVER = pd.read_csv(PROC / "expenditures-coverage.csv").set_index("year")
camp = pd.read_csv(PROC / "campaigns.csv").set_index("campaign_id")
L = pd.read_csv(PROC / "ledger-daily.csv"); L["kind"] = L.committee_type.map(KIND)
raised = L[(L.flow == "contribution") & L.subtype.isin(["Monetary", "In-Kind"])]

# The twelve spending categories of expenditures.py fold into seven for the charts.
# Advertising keeps newspaper and digital ads apart; ads placed through agencies (medium not
# reported), TV, radio, and outdoor ads, and unspecified ads become "Other ads", since
# candidates spent almost nothing on the first two. Field and voter contact, events, fees, and
# entries the rules cannot place become "Other". Every category stays separate in the pinned
# numbers and in the table of outside spending. The order is the stacking order; the colors are
# Tableau 10 without the endorsement colors (STYLE-GUIDE.md, section 8), ordered so
# neighbors pass the color-vision check (adjacent pairs: Delta E 12.1 for red-green
# colorblindness, 17.8 normal).
OTHER_ADS = ["Ad agencies (medium not reported)", "TV, radio, and outdoor ads", "Other or unspecified ads"]
SHOWN = ["Newspaper ads", "Print and signs", "Mail", "Digital ads and websites",
         "Consultants, staff, and polling", "Other ads", "Other"]
COLOR = dict(zip(SHOWN, ["#b07aa1", "#edc948", "#ff9da7", "#9c755f", "#76b7b2", "#e15759", "#bab0ac"]))
X["shown"] = np.where(X.category.isin(SHOWN), X.category,
                      np.where(X.category.isin(OTHER_ADS), "Other ads", "Other"))
pin = {"not_campaign_spending_by_year_kind": {f"{y}|{k}": round(float(v)) for (y, k), v in
                                             NOT.groupby(["year", "kind"]).dollars.sum().items()}}
print("Not campaign spending, by year and kind:", pin["not_campaign_spending_by_year_kind"])

# %% [spending-totals]
# Spending by kind of committee and year, against what candidates raised. Candidate
# committees can spend more than they raise in a year (loans, money carried over, matching
# funds) or less (money left over at the end).
# The two 2016 committees on the sugary-drink tax (2H) are left out of the yearly totals and
# pinned on their own, as in Figure 1.
pin["spent_2016_sugary_drink_tax"] = int(round(X[X.campaign_id.isin(SUGARY_DRINK_TAX_2016)].dollars.sum()))
S = X[~X.campaign_id.isin(SUGARY_DRINK_TAX_2016)].pivot_table(index="year", columns="kind", values="dollars", aggfunc="sum").fillna(0)
S["candidate_raised"] = raised[raised.kind == "candidate"].groupby("year").dollars.sum()
S = S.round(0)
print(S.to_string())
pin["spent_by_year_kind"] = {f"{y}|{k}": int(v) for y, r in S.drop(columns="candidate_raised").iterrows() for k, v in r.items() if v}
share = (X[X.kind == "candidate"].groupby("category").dollars.sum() / X[X.kind == "candidate"].dollars.sum() * 100).round(1)
pin["candidate_spending_share_by_category_all_years"] = share.sort_values(ascending=False).to_dict()
print(share.sort_values(ascending=False).to_string())

# %% [spending-by-category]
# Figure 9: what candidates spent on, by council year.
c = X[(X.kind == "candidate") & X.year.isin(COUNCIL_YEARS)]
CY = c.pivot_table(index="year", columns="shown", values="dollars", aggfunc="sum").reindex(columns=SHOWN).fillna(0)
CY_share = (100 * CY.div(CY.sum(axis=1), axis=0)).round(1)
pin["candidate_spending_by_category"] = {int(y): CY.loc[y].round(0).to_dict() for y in CY.index}
pin["candidate_spending_share_by_category"] = {int(y): CY_share.loc[y].to_dict() for y in CY_share.index}
print(CY_share.to_string())
# The title's finding is checked: newspaper ads were over a third of candidate spending in
# 2015 and under a sixth in 2026, when digital ads were the larger share.
assert CY_share.loc[2015, "Newspaper ads"] > 33 and CY_share.loc[2026, "Newspaper ads"] < 100 / 6
assert CY_share.loc[2026, "Digital ads and websites"] > CY_share.loc[2026, "Newspaper ads"]
pin["candidate_spending_share_by_detailed_category"] = {
    int(y): (100 * r / r.sum()).round(1).to_dict() for y, r in
    c.pivot_table(index="year", columns="category", values="dollars", aggfunc="sum").fillna(0).iterrows()}
FIG9 = dict(title="Candidates moved their advertising from newspapers to digital ads",
            subtitle="Spending reported by City of Boulder council and mayoral candidate committees, by what it "
                     "paid for, council elections, 2015–2026, dollars",
            source=FILINGS,
            notes="Categories come from keywords in each expenditure's stated purpose (pipeline/expenditures.py); "
                  "an entry with several purposes counts under the first that matches. An ad whose purpose does "
                  "not say where it ran is placed by the business it paid, such as a newspaper or a platform. "
                  "Newspaper ads include ads on a paper's website when the purpose does not say \"digital\" or "
                  "\"online.\" \"Other ads\": ads placed through an agency, TV, radio, and outdoor ads, and ads "
                  "that cannot be placed. \"Other\": field work and voter contact (including texts and email "
                  "to voters), events, fees, and entries the rules cannot place. Loan repayments, refunds, transfers, and donations are not counted as spending. "
                  "Not adjusted for inflation. "
                  + AS_OF + ".")
datawrapper(CY.round(0).astype("int64").rename_axis("Year").rename(columns=lambda k: f"{k} ($)"),
            "fig9-candidate-spending-by-category", **FIG9)
fig, ax = plt.subplots(figsize=(8, 5))
bottom = np.zeros(len(CY))
for k in SHOWN:
    ax.bar(CY.index.astype(str), CY[k], bottom=bottom, color=COLOR[k], edgecolor="white", linewidth=0.5, label=k)
    bottom += CY[k].values
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: "$0" if v == 0 else f"${v / 1e3:.0f}K"))
ax.set_ylabel("Dollars spent"); ax.spines[["top", "right"]].set_visible(False)
ax.legend(fontsize=7, frameon=False, reverse=True, loc="upper left", bbox_to_anchor=(1.0, 1.0))
frame(fig, **FIG9); fig.savefig(OUT / "fig9-candidate-spending-by-category.png", dpi=200)
plt.close(fig)

# %% [spending-2026]
# Figure 10: what each 2026 candidate on the ballot had reported spending on, against what it
# had to spend (gifts, matching funds, and loans, less reimbursements). Two committees whose candidate matches no one
# on the ballot are left out. The 2026 reports may not be final: the notes say how many
# candidates had filed the report due 30 days after the election (expenditures-coverage.csv).
c26 = X[(X.kind == "candidate") & (X.year == 2026)].copy()
c26["candidate"] = c26.campaign_id.map(camp.candidate_sov)
c26["elected"] = c26.campaign_id.map(camp.elected)
c26 = c26[c26.candidate.notna()]
P26 = c26.pivot_table(index=["campaign_id", "candidate", "elected"], columns="shown", values="dollars", aggfunc="sum").reindex(columns=SHOWN).fillna(0)
P26["total"] = P26.sum(axis=1)
l26 = L[(L.year == 2026) & (L.flow == "contribution")]
# Reimbursements are negative contribution rows: money a committee paid back on a gift. They
# lower what the committee had, so they are netted here (Richmond's three come to -$1,902).
avail = (l26[l26.subtype.isin(["Monetary", "In-Kind", "Loan", "Reimbursement"])].groupby("campaign_id").dollars.sum()
         .add(l26.groupby("campaign_id").match_dollars.sum(), fill_value=0))
# What each candidate had to spend: gifts, loans, and matching funds received in 2026, less reimbursements.
P26["available"] = [avail.get(c, 0.0) for c in P26.index.get_level_values("campaign_id")]
P26 = P26.sort_values("available")
labels = [f"{c} ({'won' if str(e) == 'True' else 'lost'})" for _, c, e in P26.index]  # bar labels
cov = COVER.loc[2026]
pin["coverage_2026"] = {"latest_filing": cov.latest_filing, "candidates": int(cov.candidates),
                        "candidates_with_final_report": int(cov.candidates_with_final_report)}
pin["candidate_spending_2026"] = {c: {"spent": round(float(r.total)), "available": round(float(r.available)),
                                      **{k: round(float(r[k])) for k in SHOWN}} for (_, c, _), r in P26.iterrows()}
# Candidates who took matching funds (any MatchAmount in 2026). The title speaks of them only:
# a candidate without matching funds is not under the city's spending limit.
took_match = l26.groupby("campaign_id").match_dollars.sum()
P26["took_matching_funds"] = [took_match.get(c, 0.0) > 0 for c in P26.index.get_level_values("campaign_id")]
matched = P26[P26.took_matching_funds]
pin["matched_candidates"] = int(len(matched))
pin["matched_candidates_available_range"] = [round(float(matched.available.min())), round(float(matched.available.max()))]
print(P26[["available", "total", "took_matching_funds"]].round(0).to_string())
# The title's finding is checked: candidates who took matching funds had at most about $25,000,
# several were near it, and the title's count of those who spent within $1,000 of what they had
# is computed here (the build stops if the cap claim fails). Until the final reports came in,
# most had reported spending less; with 17 of 19 filed (as of the Dec. 14–15, 2026, fetch), most spent
# nearly all of it.
assert matched.available.max() < 26000, matched.available.max()
assert ((matched.available > 24000) & (matched.available < 26000)).sum() >= 5
near_all = int(((matched.available - matched.total) <= 1000).sum())
pin["matched_candidates_spent_within_1000"] = near_all
FIG10 = dict(title=(f"Candidates who took matching funds had up to about $25,000 to spend; "
                    f"{near_all} of {len(matched)} spent "
                    f"within $1,000 of it"),
             subtitle="Spending reported by each 2026 City of Boulder council and mayoral candidate committee, by "
                      "what it paid for, against the money it had to spend (gifts, matching funds, and loans, less reimbursements), dollars",
             source=FILINGS,
             notes=f"Filings through {pd.Timestamp(cov.latest_filing):%b. %-d, %Y}; {int(cov.candidates_with_final_report)} "
                   f"of {int(cov.candidates)} candidates had filed the final report, due 30 days after the election, "
                   "so spending is not final. Loan repayments, refunds, transfers, and donations are not counted as "
                   f"spending. {len(matched)} of {len(P26)} candidates took the city's matching funds. "
                   + FIG9["notes"].split("Loan repayments")[0].strip())
datawrapper(P26.drop(columns=["total", "took_matching_funds"]).iloc[::-1].set_axis(labels[::-1]).round(0).astype("int64")
            .rename(columns={"available": "Had to spend ($)"}).rename_axis("Candidate")
            .rename(columns=lambda k: k if k.endswith("($)") else f"{k} ($)"), "fig10-2026-candidate-spending", **FIG10)
fig, ax = plt.subplots(figsize=(8, 0.4 * len(P26) + 1.8))
left = np.zeros(len(P26))
for k in SHOWN:
    ax.barh(labels, P26[k], left=left, color=COLOR[k], edgecolor="white", linewidth=0.5, label=k)
    left += P26[k].values
# What the candidate had to spend: a dark tick at the end of each row's possible bar.
ax.scatter(P26.available, labels, marker="|", s=180, color="#191919", linewidths=2, zorder=3, label="Had to spend")
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: "$0" if v == 0 else f"${v / 1e3:.0f}K"))
ax.tick_params(axis="y", labelsize=8); ax.set_xlabel("Dollars"); ax.spines[["top", "right"]].set_visible(False)
ax.legend(fontsize=7, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
frame(fig, **FIG10); fig.savefig(OUT / "fig10-2026-candidate-spending.png", dpi=200)
plt.close(fig)

# %% [spending-outside]
# Spending outside the candidates' own committees in 2026: independent-expenditure committees,
# ballot-measure committees, and slate committees, by category.
o26 = X[(X.year == 2026) & (X.kind != "candidate")]
O = o26.pivot_table(index="kind", columns="category", values="dollars", aggfunc="sum").fillna(0).round(0)
O["total"] = O.sum(axis=1)
print(O.to_string())
pin["outside_spending_2026"] = {k: {kk: int(vv) for kk, vv in r.items()} for k, r in O.iterrows()}
json.dump(pin, open(OUT / "spending-pinned.json", "w"), indent=1)
