"""Tests of post-election money claims in Boulder Reporting Lab's coverage, against the filings.

Reads: data/processed/ledger-daily.csv, campaigns.csv, and output/ledger-pinned.json. No
network connection.
Writes: output/claims-money.csv, one row per measure checked (claim, measure, value, and where
it applies a rank or a comparison). The claims are paraphrased, with links, in money.ipynb.

Run from the folder, after ledger_analysis.py: python pipeline/claims.py
The `# %% [name]` lines mark the sections that money.ipynb shows (pipeline/nb_build.py).
"""
# %% [claims-setup]
import json
from pathlib import Path
import pandas as pd

PROC, OUT = Path("data/processed"), Path("output")
L = pd.read_csv(PROC / "ledger-daily.csv")
camp = pd.read_csv(PROC / "campaigns.csv")
pin = json.load(open(OUT / "ledger-pinned.json"))
Y = 2026
L26 = L[L.year == Y]
results = []  # one row per claim: what was checked and the number found


def money_by(cid, flow, subtypes=None):
    """Dollars for one committee in 2026, by flow (contribution or expenditure) and subtypes."""
    x = L26[(L26.campaign_id == cid) & (L26.flow == flow)]
    if subtypes is not None:
        x = x[x.subtype.isin(subtypes)]
    return round(float(x.dollars.sum()), 2)


# %% [claim-top-fundraiser]
# Claim: the mayoral challenger raised more than any other candidate. "Raised" in Boulder Reporting Lab's (BRL's) figure
# appears to include loans, so both readings are shown: gifts only, and gifts plus loans.
cand = L26[(L26.committee_type == "Official Candidate Committee") & (L26.flow == "contribution")]
by = cand.pivot_table(index="campaign_id", columns="subtype", values="dollars", aggfunc="sum").fillna(0)
by["gifts"] = by.get("Monetary", 0) + by.get("In-Kind", 0)
by["gifts_plus_loans"] = by.gifts + by.get("Loan", 0)
by["match_dollars"] = cand.groupby("campaign_id").match_dollars.sum()
by = by.sort_values("gifts_plus_loans", ascending=False)
print(by[["gifts", "Loan", "gifts_plus_loans", "match_dollars"]].round(0).head(6).to_string())
lg = "2026|cand|Aquiles La Grave"  # the mayoral challenger's campaign id
results.append({"claim": "top fundraiser", "measure": "gifts (monetary and in-kind)", "value": round(by.loc[lg, "gifts"]),
                "rank_among_candidates": int(by.gifts.rank(ascending=False)[lg])})
results.append({"claim": "top fundraiser", "measure": "gifts plus loans", "value": round(by.loc[lg, "gifts_plus_loans"]),
                "rank_among_candidates": int(by.gifts_plus_loans.rank(ascending=False)[lg])})
results.append({"claim": "top fundraiser", "measure": "matching funds", "value": round(by.loc[lg, "match_dollars"])})

# %% [claim-independent-spender]
# Claim: one resident spent about $16,000 on the city election. Independent-expenditure
# committees file only spending, so the test is their 2026 expenditures.
ie = L26[L26.committee_type == "Independent Expenditure Only"].groupby("campaign_id").dollars.sum().sort_values(ascending=False)
print(ie.round(0).to_string())
results.append({"claim": "independent spender", "measure": "independent expenditures, 2026|issue|Dan Caruso",
                "value": round(float(ie.get("2026|issue|Dan Caruso", 0)))})

# %% [claim-2k-spending]
# Claims: the committee against the 2K bond spent more than $20,000, and no committee spent
# to promote 2K. The filings name a committee but not the measure it backs, so the second
# claim is checked only against committee names: one names 2K, and it opposed it.
bm = L26[L26.committee_type == "Ballot Measure Committee"]
tab = bm.pivot_table(index="campaign_id", columns="flow", values="dollars", aggfunc="sum").fillna(0).round(0)
print(tab.to_string())
no2k = "2026|issue|No on 2K - Demand Fiscal Responsibility"
results.append({"claim": "2K spending", "measure": "expenditures, No on 2K committee", "value": round(float(tab.loc[no2k, "expenditure"]))})
results.append({"claim": "2K spending", "measure": "ballot-measure committees whose name mentions 2K",
                "value": int(sum("2K" in c for c in tab.index))})

# %% [claim-even-year-money]
# Claim: council races in even years draw different strategies and constituencies. The money
# side of that: donors, candidate dollars, and how early the money came, 2026 against the
# odd-year council elections (all from ledger-pinned.json).
yrs = ["2015", "2017", "2019", "2021", "2023", "2025", "2026"]
ev = pd.DataFrame({
    "donors": {y: pin["donors_by_year"].get(y) for y in yrs},
    "candidate_dollars_raised": {y: pin["raised_by_year_kind"].get(f"{y}|candidate") for y in yrs},
    "share_raised_before_last_60_days": {y: pin["share_raised_by_60_days_out"].get(y) for y in yrs},
    "median_dollars_per_vote": {y: pin["median_dollars_per_vote"].get(y) for y in yrs}})
print(ev.to_string())
odd = ev.loc[yrs[:-1]]
results.append({"claim": "even-year money", "measure": "2026 donors against the odd-year maximum",
                "value": int(ev.loc["2026", "donors"]), "comparison": int(odd.donors.max())})
results.append({"claim": "even-year money", "measure": "2026 share raised before the last 60 days against the odd-year range",
                "value": ev.loc["2026", "share_raised_before_last_60_days"],
                "comparison": f"{odd.share_raised_before_last_60_days.min()}-{odd.share_raised_before_last_60_days.max()}"})

# %% [claim-winners-by-group]
# Claim (two of BRL's readings differ): the election widened one side's council majority, or left
# the council's makeup about the same. The finance data can show only the 2026 winners by
# endorsing group; the seats not up in 2026 come from the city's records, not here.
w = camp[(camp.year == Y) & (camp.kind == "candidate") & (camp.elected.astype(str).str.upper() == "TRUE")]
print(w[["candidate_sov", "contest", "endorsed_by"]].fillna("").to_string(index=False))
for code, n in w.endorsed_by.fillna("none").value_counts().items():
    results.append({"claim": "council makeup", "measure": f"2026 winners endorsed by {code}", "value": int(n)})

pd.DataFrame(results).to_csv(OUT / "claims-money.csv", index=False)
