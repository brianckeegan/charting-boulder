"""What the two interactive network pages show, from their public node tables, and how stable
the campaign map's baked layouts are across its threshold menu.

Reads: output/datawrapper/network-2026-nodes.csv and campaign-network-nodes.csv (written by
network_embed.py and projection_embed.py) and output/campaign-network-layout-stability.csv.
Writes: the exploratory chart output/fig-layout-stability.png and its Datawrapper table. The
other sections only print counts.

The pages themselves are built by network_embed.py and projection_embed.py, which bake layouts
in Node and are not run here. The pages are Figures 5 and 6 of the column (iframes, not
Datawrapper charts); their snapshots, output/fig5-donor-network-2026.png and
output/fig6-campaign-network.png, come from pipeline/embed_snapshot.js.

Run from the folder: python pipeline/network_pages.py
The `# %% [name]` lines mark the sections that money.ipynb shows (pipeline/nb_build.py).
"""
# %% [network-pages-setup]
from pathlib import Path
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys; sys.path.insert(0, "pipeline")  # the folder's helpers, as a script and in the notebook
from chartkit import SIDE, LINES, INK, MUTED, datawrapper  # shared colors and tables
from chartkit import frame, FILINGS  # the chart's words, on the draft and in Datawrapper

OUT, DW = Path("output"), Path("output/datawrapper")
# The public node tables the pages were built from: positions, kind, outcome, endorsing groups.
# Donor rows carry no name and no voter attribute: party, age, and homeowner status appear only
# on the donor page itself, for donors to campaigns with 10 or more donors, never in a table.
donor_map = pd.read_csv(DW / "network-2026-nodes.csv")
camp_map = pd.read_csv(DW / "campaign-network-nodes.csv")
# Endorsing-group codes: P = PLAN-Boulder County, BP = Boulder Progressives,
# BB = Better Boulder; "+" joins overlaps; blank = none of the three.
NAMES = {"P": "PLAN-Boulder", "BP": "Boulder Progressives", "BB": "Better Boulder",
         "P+BP": "PLAN-Boulder and Boulder Progressives", "P+BB": "PLAN-Boulder and Better Boulder",
         "BP+BB": "Boulder Progressives and Better Boulder", "": "None of the three"}

# %% [page-composition]
# The 2026 donor map: donors by the groups whose candidates they gave to, and campaigns by who
# endorsed them. These are the counts the page's legend shows.
d = donor_map[donor_map.t == "d"].fillna({"side": ""})
c = donor_map[donor_map.t == "c"].fillna({"side": ""})
print("2026 donors:", len(d), "| gave to more than one campaign:", int((d.n >= 2).sum()),
      "| gave in an earlier city election:", int(d.ret.astype(bool).sum()))
print(d.side.map(NAMES).value_counts().rename("donors").to_string())
# The page's default view: donors by slate, as the column counts them (polarization.py's strict rule).
SLATES = {"AB": "Gave to both slates", "A": "PLAN-Boulder's slate only", "B": "Boulder Progressives' and Better Boulder's slate only",
          "X": "Only candidates both slates endorsed", "": "No slate candidate"}
print(d.slate.fillna("").map(SLATES).value_counts().rename("donors").to_string())
print(c[c.kind == "candidate"][["label", "contest", "won", "side"]].assign(side=lambda x: x.side.map(NAMES)).to_string(index=False))
# The 2015-2026 campaign map: candidate campaigns by endorsing groups and year.
cc = camp_map[camp_map.kind == "candidate"].fillna({"side": ""})
print(pd.crosstab(cc.year, cc.side.map(NAMES)).to_string())

# %% [layout-stability]
# The campaign map's threshold menu (1, 5, 10, 20 shared donors) shows four networks. Baked
# independently, each layout lands somewhere new (a root-mean-square displacement, or RMS, near
# 1 after Procrustes alignment, in units of the layout's spread). Anchored to the threshold-1
# union layout, they move less, so a campaign stays near where a reader last saw it. Fidelity is
# the Spearman correlation of
# screen distance with network distance. Anchoring does not cost fidelity here: it rises slightly
# at every threshold above 1.
S = pd.read_csv(OUT / "campaign-network-layout-stability.csv")
print(S.to_string(index=False))
# Exploratory chart: a check on the page, not a column figure (STYLE-GUIDE.md, section 7).
STAB = dict(title="Anchoring keeps campaigns in place across the threshold menu",
            subtitle="Displacement of each threshold's layout from the union layout (root mean square, left) "
                     "and fidelity (Spearman correlation, right), campaign network page, 2015–2026",
            source=FILINGS + "; layouts from pipeline/projection_embed.py",
            notes="Displacement after Procrustes alignment, in units of the layout's spread. Fidelity: the "
                  "correlation of screen distance with network distance.")
sw = S.rename(columns={"threshold": "Shared donors (threshold)", "independent_rms_vs_union": "Independent layouts (RMS)",
                       "anchored_rms_vs_union": "Anchored layouts (RMS)"})[["Shared donors (threshold)", "Independent layouts (RMS)", "Anchored layouts (RMS)"]]
datawrapper(sw, "fig-layout-stability", **STAB)

# Draft chart: two panels, displacement and fidelity, independent against anchored.
fig, ax = plt.subplots(1, 2, figsize=(9, 4.4))
for col, lab, color in [("independent", "Independent", MUTED), ("anchored", "Anchored", LINES[1])]:  # not side colors
    ax[0].plot(S.threshold, S[f"{col}_rms_vs_union"], marker="o", color=color, lw=2)
    ax[0].text(S.threshold.iloc[-1] + 0.5, S[f"{col}_rms_vs_union"].iloc[-1], lab, fontsize=8, va="center")
    ax[1].plot(S.threshold, S[f"{col}_fidelity"], marker="o", color=color, lw=2)
    ax[1].text(S.threshold.iloc[-1] + 0.5, S[f"{col}_fidelity"].iloc[-1], lab, fontsize=8, va="center")
ax[0].set_title("Displacement (RMS)", loc="left", fontsize=10); ax[0].set_ylim(0, 1.05)
ax[1].set_title("Fidelity (Spearman)", loc="left", fontsize=10); ax[1].set_ylim(0.5, 0.9)
for a in ax:
    a.set_xticks(S.threshold); a.set_xlabel("Shared donors needed for a link"); a.spines[["top", "right"]].set_visible(False)
frame(fig, **STAB)
fig.savefig(OUT / "fig-layout-stability.png", dpi=200); plt.close(fig)
