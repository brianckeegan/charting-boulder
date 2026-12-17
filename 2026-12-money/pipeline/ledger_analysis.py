"""Money over time for 2026-12-money: totals, candidates on the ballot, cumulative curves,
donation sizes, matching funds, dollars per vote, and donors per cycle, 2015 to 2026.

Reads: data/processed/ledger-daily.csv, campaigns.csv, candidates-on-ballot.csv,
donor-campaign-edges.csv, and expenditures-by-category.csv. No network connection.
Writes: output/totals-by-year-kind.csv, donation-sizes-by-candidate.csv, dollars-per-vote.csv,
ledger-pinned.json (every number the column may cite), and the charts with their Datawrapper
tables: Figures 1 (fig1-raised-by-year), 1b (fig1b-candidates-by-year), 2
(fig2-cumulative-share-raised), 7 (fig7-maxed-out-vs-small-dollar), and 8
(fig8-donors-by-total), plus the donation-size-shares table.

Run from the folder: python pipeline/ledger_analysis.py
The `# %% [name]` lines mark the sections that money.ipynb shows (pipeline/nb_build.py).
"""
# %% [ledger-setup]
import json
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")  # draw to files; the notebook shows the saved PNGs
import matplotlib.pyplot as plt
import sys; sys.path.insert(0, "pipeline")  # the folder's helpers, as a script and in the notebook
from chartkit import SIDE, KIND as KIND_COLOR, LINES, INK, MUTED, GRID, HIGHLIGHT, datawrapper  # shared colors and tables
from chartkit import frame, FILINGS  # the chart's words, on the draft and in Datawrapper
from chartkit import SUGARY_DRINK_TAX_2016  # left out of the yearly chart, so the other years can be read

PROC, OUT, DW = Path("data/processed"), Path("output"), Path("output/datawrapper")
DW.mkdir(parents=True, exist_ok=True)
AS_OF = "Filings as of BoulderPublicData's Dec. 14–15, 2026, fetch (commit c06529c)"  # the city's totals move with amendments

# The daily ledger: one row per committee, day, flow, subtype, source and gift-size band, with
# the dollars summed. retrieval.py builds it from the city's files; donors are not in it.
L = pd.read_csv(PROC / "ledger-daily.csv")
camp = pd.read_csv(PROC / "campaigns.csv")
# Council elections: odd years through 2025, then the first even-year election in 2026.
COUNCIL_YEARS = [2015, 2017, 2019, 2021, 2023, 2025, 2026]
# The city's committee types, folded into four kinds. The assert stops the run if the city adds
# a type, so a new kind of committee cannot drop out of the totals unnoticed.
KIND = {"Official Candidate Committee": "candidate", "Unofficial Candidate Committee": "slate",
        "Issue Committee": "issue", "Ballot Measure Committee": "issue",
        "Independent Expenditure Only": "independent"}
assert L.committee_type.isin(KIND).all(), set(L.committee_type) - set(KIND)
L["kind"] = L.committee_type.map(KIND)
# "Raised" = monetary and in-kind gifts. Loans and reimbursements are not raised money: a loan
# is usually the candidate's own, and a reimbursement returns money already counted.
raised = L[(L.flow == "contribution") & L.subtype.isin(["Monetary", "In-Kind"])]
spent = L[L.flow == "expenditure"]
pin = {}  # every number the column may cite, written to output/ledger-pinned.json at the end
print(L.groupby(["flow", "subtype"]).size().rename("ledger rows").to_string())

# %% [totals]
# 1. Totals by year and committee kind. Issue committees dominate some years: in 2016, with no
# council race, the two committees on Ballot Issue 2H (the sugary-drink tax) raised about
# $2.2 million between them. The column compares candidate money across council years.
T = pd.concat([raised.groupby(["year", "kind"]).dollars.sum().rename("raised"),
               spent.groupby(["year", "kind"]).dollars.sum().rename("spent")], axis=1).fillna(0).reset_index()
T.to_csv(OUT / "totals-by-year-kind.csv", index=False)  # every committee, the 2016 tax fight included
pin["raised_by_year_kind"] = {f"{r.year}|{r.kind}": round(r.raised) for r in T.itertuples()}
# Figure 1 leaves out the two 2016 committees on Ballot Issue 2H: their $2.2 million hid
# every other year's bars. The note gives their total, so nothing is hidden.
h2 = raised[raised.campaign_id.isin(SUGARY_DRINK_TAX_2016)]
assert set(h2.campaign_id) == SUGARY_DRINK_TAX_2016, "a 2H committee is missing from the filings"
pin["raised_2016_sugary_drink_tax"] = round(h2.dollars.sum())
pin["spent_2016_sugary_drink_tax"] = round(spent[spent.campaign_id.isin(SUGARY_DRINK_TAX_2016)].dollars.sum())
shown_raised = raised[~raised.campaign_id.isin(SUGARY_DRINK_TAX_2016)]
wide = shown_raised.groupby(["year", "kind"]).dollars.sum().unstack().reindex(sorted(raised.year.unique())) \
    .fillna(0).round(0).reset_index()
pin["raised_by_year_kind_without_2H"] = {f"{y}|{k}": round(v) for (y, k), v in shown_raised.groupby(["year", "kind"]).dollars.sum().items()}

# Inflation check. The charts are in nominal dollars. Restated in 2026 dollars with the national
# CPI-U for September of each year (data/lookups/cpi-u-september.csv), 2019's candidates raised
# about as much as 2026's, so "the most" holds only in nominal dollars. Figure 1's note says so.
CPI = pd.read_csv("data/lookups/cpi-u-september.csv").set_index("year").cpi_u_september
cand = T[(T.kind == "candidate") & T.year.isin(COUNCIL_YEARS)].set_index("year").raised
real = cand * CPI[2026] / CPI.reindex(cand.index)
pin["candidate_raised_in_2026_dollars"] = {int(y): round(v) for y, v in real.items()}
print("Candidate money raised, nominal and in 2026 dollars:")
print(pd.DataFrame({"nominal": cand.round(0), "2026 dollars": real.round(0)}).to_string())
assert abs(real[2019] / real[2026] - 1) < 0.05 and (real.drop([2019, 2026]) < real[2026]).all()

# What "raised" includes. Candidates' gifts to their own campaigns count; their loans do not.
own = raised[(raised.kind == "candidate") & (raised.source == "candidate")].groupby("year").dollars.sum()
loans = L[(L.flow == "contribution") & (L.kind == "candidate") & (L.subtype == "Loan")].groupby("year").dollars.sum()
pin["candidate_own_gifts_by_year"] = {int(y): round(v) for y, v in own.items()}
pin["candidate_committee_loans_by_year"] = {int(y): round(v) for y, v in loans.items()}
print("Candidates' own gifts (in raised) and loans to candidate committees (not in raised):")
print(pd.DataFrame({"own gifts": own, "loans": loans}).reindex(COUNCIL_YEARS).round(0).to_string())

# Figure 1. The chart's words, shared by the draft and the Datawrapper table (STYLE-GUIDE.md,
# section 8). The title states the finding about candidates, the series the column compares.
FIG1 = dict(title="Candidates raised more in 2026 than in any council year since 2015",
            subtitle="Money raised by City of Boulder campaign committees, by kind of committee, 2015–2026, dollars",
            source=FILINGS,
            notes="Raised means monetary and in-kind gifts; loans and reimbursements are left out. "
                  "Independent-expenditure committees report spending, not gifts. Not adjusted for inflation: in "
                  f"2026 dollars, 2019's candidates raised about as much as 2026's (${real[2019] / 1e3:,.0f},000). "
                  f"Left out: the two 2016 committees on Ballot Issue 2H, the sugary-drink tax, which raised "
                  f"${pin['raised_2016_sugary_drink_tax'] / 1e6:.1f} million between them, about eight times the most "
                  "issue money in any other year; 2016 had no council race. " + AS_OF + ".")
kinds = [k for k in KIND_COLOR if k in wide.columns]
labels = {"candidate": "Candidate committees ($)", "slate": "Slate committees ($)",
          "issue": "Issue committees ($)", "independent": "Independent-expenditure committees ($)"}
datawrapper(wide[["year"] + kinds].astype("int64").rename(columns={"year": "Year", **labels}), "fig1-raised-by-year", **FIG1)

# Draft chart: money raised by kind of committee, stacked by year. Kinds stack in a fixed
# order with fixed colors, so a kind keeps its color in every chart.
fig, ax = plt.subplots(figsize=(8, 5))
wide.set_index("year")[kinds].plot.bar(stacked=True, ax=ax, color=[KIND_COLOR[k] for k in kinds], edgecolor="white", linewidth=0.5)
ax.set_ylabel("Dollars raised"); ax.set_xlabel("")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: "$0" if v == 0 else f"${v / 1e6:.1f}M" if v >= 1e6 else f"${v / 1e3:.0f}K"))
ax.legend([labels[k].replace(" ($)", "") for k in kinds], fontsize=7, frameon=False)
frame(fig, **FIG1); fig.savefig(OUT / "fig1-raised-by-year.png", dpi=200)
plt.close(fig)

# %% [candidates-per-cycle]
# Figure 1b: candidates on the ballot in each city election since 2015, by race. The count
# is every name in the Statement of Votes (retrieval.py, candidates-on-ballot.csv), not the
# committees that filed. Boulder has elected its mayor directly since 2023; before that the
# council chose the mayor, so earlier years have no mayoral race.
CB = pd.read_csv(PROC / "candidates-on-ballot.csv").pivot(index="year", columns="race", values="candidates")
CB = CB.reindex(columns=["council", "mayor"]).fillna(0).astype(int)
CB["total"] = CB.sum(axis=1)
pin["candidates_on_ballot"] = {int(y): {k: int(v) for k, v in r.items()} for y, r in CB.iterrows()}
top = int(CB.total.idxmax())
assert top == 2026 and (CB.total.drop(2026) < CB.total[2026]).all(), CB.total.to_dict()  # the title's claim
FIG1B = dict(title=f"More candidates ran for city office in 2026 than in any election since 2015",
             subtitle="Candidates on the ballot for City of Boulder council and mayor, by election, 2015–2026",
             source="Boulder County Statements of Votes, via BoulderPublicData",
             notes=(f"Every candidate on the ballot, whether or not they filed a campaign committee. Boulder has "
                    f"elected its mayor directly since 2023. Council alone, the most candidates was {CB.council.max()} "
                    f"in {int(CB.council.idxmax())}. Seats per election are not shown."))
datawrapper(CB.drop(columns="total").rename(columns={"council": "Council candidates", "mayor": "Mayoral candidates"})
            .rename_axis("Year"), "fig1b-candidates-by-year", **FIG1B)
# Draft chart: stacked columns, council then mayor, with the total labeled on each column.
fig, ax = plt.subplots(figsize=(8, 4.5))
x = CB.index.astype(str)
ax.bar(x, CB.council, color=LINES[0], edgecolor="white", linewidth=2, label="Council")
ax.bar(x, CB.mayor, bottom=CB.council, color=LINES[1], edgecolor="white", linewidth=2, label="Mayor")
for xi, tot in zip(x, CB.total):
    ax.text(xi, tot + 0.3, str(tot), ha="center", fontsize=9, color=INK)
ax.set_ylabel("Candidates"); ax.set_ylim(0, CB.total.max() + 3)
ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))  # whole candidates only
ax.spines[["top", "right"]].set_visible(False)
ax.legend(fontsize=8, frameon=False, loc="upper center", ncol=2)
frame(fig, **FIG1B); fig.savefig(OUT / "fig1b-candidates-by-year.png", dpi=200)
plt.close(fig)

# %% [timing]
# 2. When the money came in. For each council year, the share of candidate committees' money
# raised at least d days before the election, for d = 0 to 180. The base is the gifts received
# through election day, counting each gift as it came in; refunds, which committees record as
# negative gifts, are left out of the curve and reported below. Measured on net money
# against the whole year's net total, the share passed 100% in 2015 to 2021: refunds of $2,353
# to $10,994 a year, most of them after election day in 2015 to 2019, shrank the total below
# what had come in before the vote. Counting each gift as it came in, out of the gifts
# received by election day, makes every year end at exactly 100%.
c = raised[(raised.kind == "candidate") & raised.year.isin(COUNCIL_YEARS)].copy()
grid = np.arange(0, 181)
cur = {}
for y, sub in c[c.dollars > 0].groupby("year"):
    by = sub.groupby("days_before").dollars.sum()
    tot = by[by.index >= 0].sum()                           # gifts received through election day
    cur[y] = [by[by.index >= d].sum() / tot for d in grid]  # share received by d days out
# Refunds by year, split by whether they came before or after election day.
refunds = c[c.dollars < 0].assign(after=lambda d: d.days_before < 0).groupby(["year", "after"]).dollars.sum().unstack(fill_value=0)
pin["candidate_refunds_by_year"] = {int(y): {"before_or_on_election_day": round(float(r.get(False, 0))), "after_election_day": round(float(r.get(True, 0)))}
                                    for y, r in refunds.iterrows()}
print("Candidate refunds (negative gifts), by year:", pin["candidate_refunds_by_year"])
C = pd.DataFrame(cur, index=grid); C.index.name = "days_before_election"
# Figure 2's words. The title has two parts, both checked here. Early: at 100 days out 2026 had
# the largest share of any council year. Late: at 60 days out 2026 had less than every council
# year from 2017 to 2025 (only 2015 had less), so more of its money came in the final two months.
assert C.loc[100].idxmax() == 2026, C.loc[100]
assert (C.loc[60, 2026] < C.loc[60, [y for y in C.columns if 2017 <= y <= 2025]]).all()
FIG2 = dict(title="2026 candidates started raising early, but took in more of their money in the final two months "
                  "than in any council year after 2015",
            subtitle="Share of each council year's candidate money raised by each day before the election, "
                     "City of Boulder, 2015–2026, %",
            source=FILINGS,
            notes="Monetary and in-kind gifts to candidate committees, by the date reported, as a share of the "
                  "gifts received through election day. Refunds and matching funds are not included. " + AS_OF + ".")
datawrapper((100 * C).round(1).rename_axis("Days before the election").rename(columns=lambda y: f"{y} (%)"),
            "fig2-cumulative-share-raised",
            setup="Reverse the x-axis, so the days count down to election day from left to right.", **FIG2)
pin["share_raised_by_100_days_out"] = {int(y): round(float(C.loc[100, y]), 3) for y in C.columns}
pin["share_raised_by_60_days_out"] = {int(y): round(float(C.loc[60, y]), 3) for y in C.columns}
pin["share_raised_by_30_days_out"] = {int(y): round(float(C.loc[30, y]), 3) for y in C.columns}
print(pd.DataFrame({"by 60 days out": pin["share_raised_by_60_days_out"], "by 30 days out": pin["share_raised_by_30_days_out"]}).to_string())

# Draft chart: one gray line per earlier year, 2026 in color. The x-axis is reversed so time
# runs left to right: early (many days out) on the left, election day on the right.
fig, ax = plt.subplots(figsize=(8, 5))
for y in C.columns:
    ax.plot(C.index, 100 * C[y], color=HIGHLIGHT if y == 2026 else MUTED, lw=2.5 if y == 2026 else 1.2)
# Direct labels at 60 days out, where the column's number is read: 2026, 2015, and the band
# of 2017 to 2025 (the lines converge near 100% at the right edge, so labels there collide).
ax.axvline(60, color=GRID, lw=1, zorder=0)
ax.text(58, 100 * C.loc[60, 2026] - 4, "2026", color=HIGHLIGHT, fontsize=8, fontweight="bold", ha="right", va="top")
ax.text(58, 100 * C.loc[60, 2015] - 3, "2015", color="#555555", fontsize=8, ha="right", va="top")
ax.text(62, 100 * C.loc[60, [2017, 2019, 2021, 2023, 2025]].mean() + 6, "2017–2025", color="#555555", fontsize=8, ha="left")
ax.invert_xaxis(); ax.set_xlabel("Days before the election"); ax.set_ylabel("Share of the year's money raised (%)")
frame(fig, **FIG2); fig.savefig(OUT / "fig2-cumulative-share-raised.png", dpi=200)
plt.close(fig)

# %% [donation-sizes]
# 3. Donation sizes. The city caps what one person may give one candidate at $100 an election,
# so a "donation" here is a donor's total to one candidate committee in one election
# (data/processed/donor-campaign-edges.csv: gifts from named people, summed by donor and
# committee). That total is the amount the cap limits; a single gift is not. Bands: $0-24,
# $25-49, $50-100, and "over $100" for the few totals above the cap (two committees for one
# candidate, a gift refunded later, or two namesakes merged under one donor key).
ED = pd.read_csv(PROC / "donor-campaign-edges.csv").merge(
    camp[["campaign_id", "kind", "candidate_sov", "contest", "elected", "slate_side"]], on="campaign_id")
ED = ED[(ED.kind == "candidate") & ED.year.isin(COUNCIL_YEARS) & (ED.dollars > 0)].copy()
BANDS = ["$0–24", "$25–49", "$50–100", "Over $100"]
ED["band"] = pd.cut(ED.dollars, [0, 25, 50, 100.005, float("inf")], right=False, labels=BANDS)
ED["maxed"] = (ED.dollars - 100).abs() < 0.005   # gave exactly the $100 cap
ED["small"] = ED.dollars < 50                     # "small dollar": under $50

# Shares by year: of donations (donor-candidate pairs) and of their dollars.
n_by = ED.pivot_table(index="year", columns="band", values="dollars", aggfunc="size", observed=False).fillna(0)
d_by = ED.pivot_table(index="year", columns="band", values="dollars", aggfunc="sum", observed=False).fillna(0)
share_n = (100 * n_by.div(n_by.sum(axis=1), axis=0)).round(1)
share_d = (100 * d_by.div(d_by.sum(axis=1), axis=0)).round(1)
print("Donations to candidates by band (count):"); print(n_by.astype(int).to_string())
pin["donation_band_share_of_donations"] = {int(y): share_n.loc[y].to_dict() for y in share_n.index}
pin["donation_band_share_of_dollars"] = {int(y): share_d.loc[y].to_dict() for y in share_d.index}
pin["maxed_out_share_of_donations"] = {int(y): round(100 * float(g.maxed.mean()), 1) for y, g in ED.groupby("year")}
pin["small_dollar_share_of_donations"] = {int(y): round(100 * float(g.small.mean()), 1) for y, g in ED.groupby("year")}
# A table, not a column chart, so it takes no figure number (STYLE-GUIDE.md, section 7).
datawrapper(share_n.rename_axis("Year").rename(columns=lambda b: f"{b} (% of donations)"), "donation-size-shares",
            title="Most donations to Boulder candidates fall between $50 and the $100 cap",
            subtitle="Share of donations to City of Boulder council and mayoral candidates by size, "
                     "council elections, 2015–2026, %",
            source=FILINGS,
            notes="A donation is one person's total to one candidate in one election; the city caps it "
                  "at $100. Over $100: totals above the cap (two committees, refunds, or merged "
                  "namesakes). " + AS_OF + ".")

# By candidate: how much of each campaign rested on maxed-out donors ($100) and how much on
# small-dollar donors (under $50). Shares of donors and of dollars, every council year.
# One row per candidate and year: donors, dollars, and the maxed-out and small-dollar shares.
BC = ED.groupby(["year", "campaign_id"]).apply(lambda d: pd.Series({
    "candidate": d.candidate_sov.iloc[0], "contest": d.contest.iloc[0], "elected": d.elected.iloc[0],
    "side": d.slate_side.iloc[0], "donors": len(d), "dollars": d.dollars.sum(),
    "maxed_out_donors_pct": 100 * d.maxed.mean(), "small_dollar_donors_pct": 100 * d.small.mean(),
    "maxed_out_dollars_pct": 100 * d.loc[d.maxed, "dollars"].sum() / d.dollars.sum(),
    "small_dollar_dollars_pct": 100 * d.loc[d.small, "dollars"].sum() / d.dollars.sum()}),
    include_groups=False).reset_index()
BC = BC.sort_values(["year", "maxed_out_donors_pct"], ascending=[True, False])
BC.round(1).to_csv(OUT / "donation-sizes-by-candidate.csv", index=False)
print(BC[BC.year == 2026].drop(columns=["campaign_id"]).round(1).to_string(index=False))
pin["donation_sizes_by_candidate_2026"] = {r.candidate: {"donors": int(r.donors), "maxed_out_pct": round(r.maxed_out_donors_pct, 1),
    "small_dollar_pct": round(r.small_dollar_donors_pct, 1)} for r in BC[BC.year == 2026].itertuples()}

# Figure 7: 2026 candidates on the ballot with 10 or more donors, by their share of maxed-out
# donors. Two 2026 committees whose candidate matches no one on the ballot have no contest
# and are left out.
b26 = BC[(BC.year == 2026) & (BC.donors >= 10) & BC.contest.notna()].sort_values("maxed_out_donors_pct")
# Label each bar with the candidate and the outcome.
lab = [f"{c} ({'won' if str(e) == 'True' else 'lost'})" for c, e in zip(b26.candidate, b26.elected)]
FIG7 = dict(title="Some 2026 candidates leaned on maxed-out donors, others on small ones",
            subtitle="Share of each candidate's donors who gave the $100 maximum and who gave under $50, "
                     "City of Boulder council and mayoral candidates, 2026, %",
            source=FILINGS,
            notes="Candidates on the 2026 ballot with 10 or more donors. A donor's total to one candidate in one election. "
                  "The two shares need not add to 100: donors who gave $50–99 are in neither. " + AS_OF + ".")
fig, ax = plt.subplots(figsize=(8, 0.42 * len(b26) + 1.4))
y = np.arange(len(b26)); h = 0.38
ax.barh(y + h / 2, b26.maxed_out_donors_pct, height=h, color=LINES[0], label="Gave the $100 maximum")
ax.barh(y - h / 2, b26.small_dollar_donors_pct, height=h, color=LINES[1], label="Gave under $50")
ax.set_yticks(y); ax.set_yticklabels(lab, fontsize=8); ax.set_xlim(0, 100); ax.set_xlabel("Share of the candidate's donors (%)")
ax.legend(frameon=False, fontsize=8, loc="lower right"); ax.spines[["top", "right"]].set_visible(False)
frame(fig, **FIG7); fig.savefig(OUT / "fig7-maxed-out-vs-small-dollar.png", dpi=200)
plt.close(fig)
datawrapper(b26.sort_values("maxed_out_donors_pct", ascending=False).assign(Candidate=lab[::-1])[
    ["Candidate", "maxed_out_donors_pct", "small_dollar_donors_pct", "donors"]].round(1).rename(columns={
    "maxed_out_donors_pct": "Gave the $100 maximum (%)", "small_dollar_donors_pct": "Gave under $50 (%)",
    "donors": "Donors"}), "fig7-maxed-out-vs-small-dollar", **FIG7)

# %% [matching-funds]
# 4. Matching funds the city paid to candidate committees (MatchAmount in the filings).
M = L[(L.flow == "contribution") & (L.kind == "candidate")].groupby("year").match_dollars.sum()
pin["match_dollars_by_year"] = {int(k): round(v) for k, v in M.items()}
print(M.round(0).to_string())
# With matching funds, in 2026 dollars: the money candidates had from gifts and the city.
with_match = (cand + M.reindex(cand.index).fillna(0)) * CPI[2026] / CPI.reindex(cand.index)
pin["candidate_raised_plus_matching_in_2026_dollars"] = {int(y): round(v) for y, v in with_match.items()}
print("Gifts plus matching funds, in 2026 dollars:"); print(with_match.round(0).to_string())

# %% [dollars-per-vote]
# 5. Dollars per vote: each candidate committee's campaign spending over its votes in
# campaigns.csv (from the Statement of Votes). Only candidates with a vote count are kept.
# Spending comes from expenditures.py's categories, without "Not campaign spending" (loan
# repayments, refunds, transfers, donations), the same base as Section 2, so a repaid loan
# or a refund does not count as money spent to win votes.
cc = camp[(camp.kind == "candidate") & camp.votes.notna()].copy()
XC = pd.read_csv(PROC / "expenditures-by-category.csv")
sp = XC[(XC.committee_type == "Official Candidate Committee") & (XC.category != "Not campaign spending")] \
    .groupby("campaign_id").dollars.sum()
cc["spent"] = cc.campaign_id.map(sp).fillna(0)
cc["dollars_per_vote"] = cc.spent / cc.votes.astype(float)
cc[["year", "candidate_sov", "contest", "votes", "elected", "slate_side", "spent", "dollars_per_vote"]].to_csv(OUT / "dollars-per-vote.csv", index=False)
# Median dollars per vote by year, with the totals behind it.
DPV = cc.groupby("year").apply(lambda d: pd.Series({"median_dollars_per_vote": d.dollars_per_vote.median(),
        "total_spent": d.spent.sum(), "total_votes_cast_for_candidates": d.votes.astype(float).sum()}), include_groups=False)
print(DPV.round(2).to_string())
pin["median_dollars_per_vote"] = {int(k): round(v, 2) for k, v in DPV.median_dollars_per_vote.items()}

# %% [donors-per-cycle]
# 6. Donors per cycle, counted on the pseudonymous donor ids of the edge list, and banded by
# what each donor gave to all city campaigns (candidates and ballot measures) that year. A
# donor who gave three candidates the $100 maximum gave $300, so donor totals take two bands
# above the per-candidate cap.
E = pd.read_csv(PROC / "donor-campaign-edges.csv")
pin["donors_by_year"] = {int(k): int(v) for k, v in E.groupby("year").donor_id.nunique().items()}
print(pin["donors_by_year"])
DONOR_BANDS = ["$0–24", "$25–49", "$50–100", "$101–250", "Over $250"]
# Each donor's total for the year across all city campaigns, then banded.
DT = E[E.dollars > 0].groupby(["year", "donor_id"]).dollars.sum().reset_index()
DT["band"] = pd.cut(DT.dollars, [0, 25, 50, 100.005, 250.005, float("inf")], right=False, labels=DONOR_BANDS)
DB = DT.pivot_table(index="year", columns="band", values="donor_id", aggfunc="count", observed=False).fillna(0).astype(int)
pin["donors_by_year_and_total"] = {int(y): DB.loc[y].to_dict() for y in DB.index}
FIG8 = dict(title="More people gave in 2026 than in any city election since 2015",
            subtitle="People who gave to City of Boulder candidates or ballot-measure committees, by what each "
                     "gave in all that year, 2015–2026",
            source=FILINGS,
            notes="Gifts from named people to candidate and ballot-measure committees, summed by donor and year. "
                  "The city caps what one person may give one candidate at $100 per election, so totals above $100 "
                  "are gifts to several candidates or to ballot measures, which have no cap. " + AS_OF + ".")
datawrapper(DB.rename_axis("Year").rename(columns=lambda b: f"{b} (donors)"), "fig8-donors-by-total", **FIG8)
# Draft chart: stacked columns by year; the bands are ordered, so one hue runs light to dark
# (STYLE-GUIDE.md, section 8).
fig, ax = plt.subplots(figsize=(8, 5))
shades = plt.get_cmap("Purples")(np.linspace(0.3, 0.95, len(DONOR_BANDS)))
bottom = np.zeros(len(DB))
for band, col in zip(DONOR_BANDS, shades):
    ax.bar(DB.index.astype(str), DB[band], bottom=bottom, color=col, edgecolor="white", linewidth=0.5, label=band)
    bottom += DB[band].values
ax.set_ylabel("Donors")
ax.legend(title="Gave in all\nthat year", fontsize=7, title_fontsize=7, frameon=False, reverse=True,
          loc="upper left", bbox_to_anchor=(1.0, 1.0))  # outside the plot, clear of the bars
ax.spines[["top", "right"]].set_visible(False)
frame(fig, **FIG8); fig.savefig(OUT / "fig8-donors-by-total.png", dpi=200)
plt.close(fig)
# Write every pinned number once, so the column cites one file.
json.dump(pin, open(OUT / "ledger-pinned.json", "w"), indent=1)
