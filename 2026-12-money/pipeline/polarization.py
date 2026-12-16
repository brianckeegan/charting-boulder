"""Polarization of the donor network by year: slate modularity in each council year, against
a shuffled-label null, and the strict share of donors who gave to both slates.

Reads: output/donor-network-annual.csv (from analysis.py), the saved counts in
output/polarization-name-key-sensitivity.csv, data/processed/donor-campaign-edges.csv and
campaigns.csv, and, where it exists, the private data/private/donor-name-shared.csv. No network
connection.
Writes: output/polarization-modularity.csv (the full table), output/name-sharing-bound.csv
(only where the private flag file exists), and two column charts with their Datawrapper
tables: Figure 3 (fig3-donors-both-slates) and Figure 4 (fig4-slate-modularity). They were
one two-panel draft until the style guide asked for one measure per chart.

Sensitivity: the public filings carry no ZIP code, so donors are keyed by name alone in every
year (link_method in donor-campaign-edges.csv). Two people with one name would merge and could
look like a cross-slate donor. A check, run while a private copy of the 2015 to 2023 filings
with ZIP codes was available, re-keyed those donors by name alone and measured how much the
cross-slate share rises. It cannot be rerun on the public filings, so its saved counts in
output/polarization-name-key-sensitivity.csv stand and the section below skips it.

Run from the folder: python pipeline/polarization.py
The `# %% [name]` lines mark the sections that money.ipynb shows (pipeline/nb_build.py). The
notebook skips the name-key check and reads its saved result instead.
"""
# %% [polarization-table]
import json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys; sys.path.insert(0, "pipeline")  # the folder's helpers, as a script and in the notebook
from chartkit import SIDE, LINES, INK, MUTED, datawrapper  # shared colors and tables
from chartkit import frame, FILINGS_AND_SLATES  # the chart's words, on the draft and in Datawrapper

OUT, DW = Path("output"), Path("output/datawrapper")
# The annual network measures from analysis.py; keep the years with candidate races.
A = pd.read_csv(OUT / "donor-network-annual.csv")
A = A[A.candidate_campaigns > 0].copy()
W = A[["year", "slate_Q", "slate_Q_label_null_mean", "leiden_Q", "share_cross_slate", "donors", "candidate_campaigns"]].round(4)
W.columns = ["year", "slate_modularity", "null_shuffled_labels", "best_split_modularity", "share_donors_both_slates", "donors", "candidate_campaigns"]
# Strict crossing: a donor who gave to at least one A-only and at least one B-only candidate
# that year. The share above (analysis.py) also counts a donor whose money went to a candidate
# both slates endorsed (split 50/50), so it rises with the number of such candidates even when
# no donor gave to both camps. The strict share is the one the column uses.
E = pd.read_csv("data/processed/donor-campaign-edges.csv"); Cp = pd.read_csv("data/processed/campaigns.csv").set_index("campaign_id")
E["side"] = E.campaign_id.map(Cp.slate_side).fillna("")
strict = []
for y, g in E[E.year.isin(W.year)].groupby("year"):
    s = g[g.side.isin(["A", "B"])].groupby("donor_id").side.agg(set)
    sided = g[g.side.isin(["A", "B", "AB"])].donor_id.nunique()
    # The denominator is the donors who gave to at least one candidate endorsed by one side
    # alone: a donor who gave only to candidates both sides endorsed, or to no slate
    # candidate, is not in it. It is written beside the share so the base is on the record.
    strict.append({"year": y, "share_donors_A_only_and_B_only": round(float(np.mean([len(v) > 1 for v in s])) if len(s) else np.nan, 4),
                   "donors_to_one_side_candidates": int(len(s)),
                   "candidates_on_both_slates": int(((Cp.year == y) & (Cp.slate_side == "AB")).sum()),
                   "donors_to_both_slate_candidates_only": int(g[g.side == "AB"].donor_id.nunique() - g[g.side.isin(["A", "B"]) & g.donor_id.isin(g[g.side == "AB"].donor_id)].donor_id.nunique())})
W = W.merge(pd.DataFrame(strict), on="year", how="left")
# The full table, with the nulls and counts, for the record. The two charts' wide tables are
# written with the charts, below.
W.to_csv(OUT / "polarization-modularity.csv", index=False)
print(W.to_string(index=False))

# %% [name-key-sensitivity]
# Sensitivity: name-only keys in 2015 to 2023. It read the city's older files, which had ZIP
# codes, through a private archive, so only the script ever ran it; the notebook reads the
# saved counts. The loop below is kept as the record of how those counts were made.
sys.path.insert(0, str(Path(__file__).parent))
from retrieval_keys import clean_name
city_csv = None  # BoulderPublicData's files have no ZIP codes, so this check cannot be rerun; its saved counts stand
C = pd.read_csv("data/processed/campaigns.csv").set_index("campaign_id")
rows = []
for y in ([2015, 2017, 2019, 2021, 2023] if city_csv else []):
    recs = []
    for r in city_csv.read("contributions", y):
        if r["Type"] != "Official Candidate Committee" or not r["Candidate"]: continue
        if r["ContributionType"] not in ("Monetary", "In-Kind") or r["Anonymous"].lower() == "true" or r["FromCandidate"].lower() == "true": continue
        f, l, org = clean_name(r["FirstName"], r["LastName"])
        if org or city_csv.money(r["Contribution"]) <= 0: continue
        z = (r.get("Zip") or "")[:5]
        recs.append((f"{f} {l}".strip(), z, f"{y}|cand|{r['Candidate']}"))
    d = pd.DataFrame(recs, columns=["name", "zip", "cid"])
    d["side"] = d.cid.map(C.slate_side).fillna("")
    d = d[d.side.isin(["A", "B"])]
    def cross(key):
        """Share of donors, keyed by `key`, whose gifts went to both an A and a B candidate."""
        s = d.groupby(key).side.agg(lambda v: set(v))
        # Share of donors (under this key) whose gifts went to both an A and a B candidate.
        return float(np.mean([len(v) > 1 for v in s]))
    rows.append({"year": y, "cross_share_name_zip": round(cross(["name", "zip"]), 4), "cross_share_name_only": round(cross("name"), 4)})
if rows:
    S = pd.DataFrame(rows); S["inflation_pts"] = 100 * (S.cross_share_name_only - S.cross_share_name_zip)
    S.to_csv(OUT / "polarization-name-key-sensitivity.csv", index=False); print(S.to_string(index=False))
else:
    print("name-key sensitivity skipped: BoulderPublicData's files have no ZIP codes; its saved counts stand.")

# %% [name-sharing-bound]
# A second bound on name-only keys: recompute the strict both-slates share and
# donor retention leaving out every donor key whose name two or more 2026 voters share
# (retrieval.py writes the flag to the ignored data/private/). Those keys are the likeliest to
# merge two people into one donor. If the results barely move, merged namesakes do not drive them.
SH = Path("data/private/donor-name-shared.csv")
if SH.exists():
    shared_ids = set(pd.read_csv(SH).query("name_shared_by_voters").donor_id)
    COUNCIL = [2015, 2017, 2019, 2021, 2023, 2025, 2026]
    def strict_share(g):
        """Strict both-slates share: donors to an A-only and a B-only candidate, of donors to either."""
        s = g[g.side.isin(["A", "B"])].groupby("donor_id").side.agg(set)
        return float(np.mean([len(v) > 1 for v in s])) if len(s) else np.nan
    def retention(Ex, y0, y1):
        """Share of year y1's donors who also gave in year y0."""
        d0, d1 = set(Ex[Ex.year == y0].donor_id), set(Ex[Ex.year == y1].donor_id)
        return len(d0 & d1) / len(d1)
    keep = E[~E.donor_id.isin(shared_ids)]
    rows = []
    for i, y in enumerate(COUNCIL):
        r = {"year": y, "donors": E[E.year == y].donor_id.nunique(),
             "donors_with_shared_names": E[(E.year == y) & E.donor_id.isin(shared_ids)].donor_id.nunique(),
             "both_slates_share_all": round(strict_share(E[E.year == y]), 4),
             "both_slates_share_without_shared_names": round(strict_share(keep[keep.year == y]), 4)}
        if i:
            r["retention_all"] = round(retention(E, COUNCIL[i - 1], y), 4)
            r["retention_without_shared_names"] = round(retention(keep, COUNCIL[i - 1], y), 4)
        rows.append(r)
    NB = pd.DataFrame(rows); NB.to_csv(OUT / "name-sharing-bound.csv", index=False); print(NB.to_string(index=False))
else:
    print("name-sharing bound skipped: needs data/private/donor-name-shared.csv from retrieval.py; its saved counts stand.")

# %% [polarization-chart]
# Two column charts, one measure each (STYLE-GUIDE.md, sections 8 and 9: one y-axis, and one
# Datawrapper table per chart). They replace an earlier two-panel draft.
# The name-key check bounds how much name-only keys could add to the crossing share; its
# saved counts give the note's number, so the note traces to an output file.
NK = pd.read_csv(OUT / "polarization-name-key-sensitivity.csv")
SLATE_DEF = ("A donor crosses when they gave to at least one candidate endorsed by PLAN-Boulder County's "
             "side alone and at least one endorsed by the Better Boulder and Boulder Progressives side alone.")

# Figure 3. The share of donors who gave to both slates (the strict measure above).
FIG3 = dict(title="More donors gave to both slates in 2025 and 2026",
            subtitle="Share of donors to candidates endorsed by one slate alone who also gave to a candidate of the "
                     "other slate, City of Boulder council elections, 2015–2026, %",
            source=FILINGS_AND_SLATES,
            notes=SLATE_DEF + f" Donors are keyed by name alone in every year (the filings have no addresses); "
                  f"a check with 2015 to 2023 ZIP codes found that this raises the share by at most "
                  f"{NK.inflation_pts.max():.1f} percentage points. The base (donors to one-sided candidates) is in "
                  f"the table.")
pct = (100 * W.set_index("year").share_donors_A_only_and_B_only).round(1)
base = W.set_index("year").donors_to_one_side_candidates
datawrapper(pd.DataFrame({"Gave to candidates of both slates (%)": pct,
                          "Donors to one-sided slate candidates": base}).rename_axis("Year"),
            "fig3-donors-both-slates", **FIG3)
fig, ax = plt.subplots(figsize=(8, 4.5))
# The crossing share takes the "both" side color, since it counts donors on both sides.
ax.plot(pct.index, pct.values, marker="o", color=SIDE["AB"], lw=2)
for y in (2015, 2025, 2026):  # direct labels on the points the text cites
    ax.text(y, pct[y] + 0.35, f"{pct[y]:.1f}%", ha="center", fontsize=8, color=SIDE["AB"])
ax.set_ylim(0, 8); ax.set_ylabel("Donors (%)"); ax.set_xticks(pct.index); ax.spines[["top", "right"]].set_visible(False)
frame(fig, **FIG3); fig.savefig(OUT / "fig3-donors-both-slates.png", dpi=200)
plt.close(fig)

# Figure 4. Slate modularity against the shuffled-label null: the split held.
FIG4 = dict(title="The donor network stayed split along slate lines",
            subtitle="Modularity of the slate split in the donor network, against the same donors with "
                     "slate labels shuffled, City of Boulder council elections, 2015–2026",
            source=FILINGS_AND_SLATES,
            notes="Modularity is 0 when links between donors fall within slates no more often than chance. "
                  "Shuffled labels: the mean of 50 shuffles.")
mod = W.set_index("year")[["slate_modularity", "null_shuffled_labels"]].round(3)
datawrapper(mod.rename(columns={"slate_modularity": "Slate split (modularity)",
                                "null_shuffled_labels": "Shuffled labels (modularity)"}).rename_axis("Year"),
            "fig4-slate-modularity", **FIG4)
fig, ax = plt.subplots(figsize=(8, 4.5))
# Colors: the measure in ink, its null in muted gray, each labeled at its end.
ax.plot(mod.index, mod.slate_modularity, marker="o", color=INK, lw=2)
ax.plot(mod.index, mod.null_shuffled_labels, ls="--", color=MUTED, lw=1.5)
ax.text(mod.index[-1] + 0.2, mod.slate_modularity.iloc[-1], "Slate split", color=INK, fontsize=8, va="center")
ax.text(mod.index[-1] + 0.2, mod.null_shuffled_labels.iloc[-1], "Shuffled labels", color="#555555", fontsize=8, va="center")
ax.set_ylim(-0.02, 0.6); ax.set_ylabel("Modularity"); ax.set_xticks(mod.index)
ax.set_xlim(mod.index[0] - 0.5, mod.index[-1] + 2.2); ax.spines[["top", "right"]].set_visible(False)
frame(fig, **FIG4); fig.savefig(OUT / "fig4-slate-modularity.png", dpi=200)
plt.close(fig)
