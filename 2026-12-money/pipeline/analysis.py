"""Donor and endorsement networks for 2026-12-money (Part 1 of the 2026 election series).

Builds one donor network per year (donors linked when they gave to the same campaign), scores
how well the endorsement slates explain it (modularity against Leiden's best split and a
shuffled-label null), and measures crossing, retention, side loyalty, concentration, and
candidate overlap. Then does the same for the names on candidates' endorsement pages, and
compares the two.

Reads: data/processed/donor-campaign-edges.csv, donors.csv, campaigns.csv, group-slates.csv,
endorser-campaign-edges.csv, and endorser-nodes.csv.
Writes: output/donor-network-annual.csv, donor-network-cumulative.csv, donor-retention.csv,
donor-side-transitions.csv, donor-side-loyalty.csv, donor-consistency.json,
donor-concentration.csv, candidate-donor-overlap-<year>.csv,
candidate-endorser-overlap-<year>.csv, endorsement-network-annual.csv,
endorser-consistency.json, endorser-side-loyalty.csv, donor-vs-endorser-comparison.csv, the
exploratory charts (fig-modularity, fig-retention, fig-side-transitions,
fig-candidate-overlap-<year>, fig-donor-vs-endorser), and their tables in output/datawrapper/.

No network connection. Runs in about two minutes. Run from the folder:
  python pipeline/analysis.py
The `# %% [name]` lines mark the sections that money.ipynb shows (pipeline/nb_build.py).
Copied from 2026-10-donations at b3a3908 and extended to 2026; the measures are unchanged.
Every chart here is exploratory: the column's charts are Figures 1 to 6 (README.md, "Charts").
"""
# %% [network-setup]
import itertools, json, warnings
from collections import defaultdict, Counter
from pathlib import Path
import numpy as np, pandas as pd, networkx as nx
import igraph as ig, leidenalg as la
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import sys; sys.path.insert(0, "pipeline")  # the folder's helpers, as a script and in the notebook
from chartkit import SIDE, KIND as KIND_COLOR, LINES, INK, MUTED, GRID, HIGHLIGHT, datawrapper  # shared colors and tables
from chartkit import frame, FILINGS_AND_SLATES  # the chart's words, on the draft and in Datawrapper

warnings.filterwarnings("ignore")
PROC = Path("data/processed"); OUT = Path("output"); OUT.mkdir(exist_ok=True)
# One seed for Leiden and the nulls, so every run gives the same numbers.
SEED = 7
COUNCIL_YEARS = [2015, 2017, 2019, 2021, 2023, 2025, 2026]
# Chart colors (pipeline/chartkit.py): sides take the network pages' Tableau colors (A = PLAN-Boulder
# side green, B = Better Boulder and Boulder Progressives side blue, AB = both dark gray,
# neither light gray); series that are not sides take LINES, never a side color.
C = {**SIDE, "ink": LINES[0], "accent": LINES[1], "third": LINES[2], "grid": GRID}
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": C["grid"], "figure.dpi": 130})

# Pseudonymous edges: one row per donor, campaign and year, with dollars. No names.
E = pd.read_csv(PROC / "donor-campaign-edges.csv")
D = pd.read_csv(PROC / "donors.csv")
CAMP = pd.read_csv(PROC / "campaigns.csv", dtype={"votes": str, "elected": str}).fillna({"slate_side": "", "slate_groups": ""})
SL = pd.read_csv(PROC / "group-slates.csv")
EE = pd.read_csv(PROC / "endorser-campaign-edges.csv")
EN = pd.read_csv(PROC / "endorser-nodes.csv")
# Lookups from campaign id to its two-sided slate label, kind and display name.
camp_side = dict(zip(CAMP.campaign_id, CAMP.slate_side.fillna("")))
camp_kind = dict(zip(CAMP.campaign_id, CAMP.kind))
camp_name = dict(zip(CAMP.campaign_id, np.where(CAMP.kind == "candidate", CAMP.candidate_sov, CAMP.committee)))
SOURCE = FILINGS_AND_SLATES
SOURCE_PAGES = FILINGS_AND_SLATES + "; candidates' endorsement pages"
SIDES_NOTE = ("Sides: PLAN-Boulder County's (A) against Better Boulder and Boulder Progressives' (B), with "
              "allied groups aligned year by year.")
DW = OUT / "datawrapper"; DW.mkdir(exist_ok=True)

# %% [network-helpers]
# Helpers: the one-mode projection, Leiden communities, the modularity of a given split, a
# donor's side, the E-I index, and two nulls for the slate modularity.
def project(edges, left="donor_id", right="campaign_id", w="dollars"):
    """One-mode projection of `left` nodes through shared `right` nodes: shared count and min-dollar weight."""
    acc = defaultdict(lambda: [0, 0.0])
    for _, g in edges.groupby(right):
        items = sorted(zip(g[left], g[w]))
        for (a, da), (b, db) in itertools.combinations(items, 2):
            x = acc[(a, b)]; x[0] += 1; x[1] += min(da, db)
    if not acc: return pd.DataFrame(columns=["u", "v", "shared", "min_dollars"])
    return pd.DataFrame([(a, b, s, m) for (a, b), (s, m) in acc.items()], columns=["u", "v", "shared", "min_dollars"])

def graph(proj, nodes=None, weight="shared"):
    """A networkx graph from a projection; `weight` names the column used as edge weight.

    `nodes`, if given, adds every donor, so a donor who shares no campaign is an isolate.
    """
    G = nx.Graph()
    if nodes is not None: G.add_nodes_from(nodes)
    for r in proj.itertuples(): G.add_edge(r.u, r.v, weight=getattr(r, weight), shared=r.shared, min_dollars=r.min_dollars)
    return G

def leiden(G, weight="weight", seed=SEED):
    """Leiden communities that maximize modularity: ({node: community}, modularity).

    Converts the graph to igraph for leidenalg. The seed fixes the result; it can still move
    slightly with node order.
    """
    if G.number_of_edges() == 0: return {}, float("nan")
    nodes = list(G.nodes()); idx = {n: i for i, n in enumerate(nodes)}
    g = ig.Graph(n=len(nodes), edges=[(idx[u], idx[v]) for u, v in G.edges()]); g.es["weight"] = [G[u][v][weight] for u, v in G.edges()]
    part = la.find_partition(g, la.ModularityVertexPartition, weights="weight", seed=seed)
    return {nodes[i]: c for i, c in enumerate(part.membership)}, part.modularity

def modularity_of(G, labels, weight="weight"):
    """Modularity of a given split, scored on the subgraph of labelled nodes ("" is unlabelled).

    Returns NaN when fewer than two groups are present.
    """
    comms = defaultdict(set)
    for n, c in labels.items():
        if n in G and c != "": comms[c].add(n)
    if len(comms) < 2: return float("nan")
    H = G.subgraph(set().union(*comms.values()))
    return nx.community.modularity(H, list(comms.values()), weight=weight)

def side_of_donor(edges_y):
    """A donor's side in a year: A if most of their candidate dollars went to slate-A candidates, B if to slate B,
    AB if split within 60/40, '' if they gave to no sided candidate (issue committees or unsided candidates only)."""
    e = edges_y[edges_y.campaign_id.map(camp_kind) == "candidate"].copy()
    e["side"] = e.campaign_id.map(camp_side)
    e = e[e.side.isin(["A", "B", "AB"])]
    tot = e.assign(a=np.where(e.side == "A", e.dollars, np.where(e.side == "AB", e.dollars / 2, 0.0)),
                   b=np.where(e.side == "B", e.dollars, np.where(e.side == "AB", e.dollars / 2, 0.0))).groupby("donor_id")[["a", "b"]].sum()
    share = tot.a / (tot.a + tot.b)  # a candidate both slates endorsed counts half to each
    return pd.Series(np.where(share >= 0.6, "A", np.where(share <= 0.4, "B", "AB")), index=tot.index)

def ei_index(G, labels):
    """Krackhardt E-I index on the labelled subgraph: (external - internal) / total edge weight; -1 = all ties within sides."""
    ext = intr = 0.0
    for u, v, d in G.edges(data=True):
        if u in labels and v in labels and labels[u] in ("A", "B") and labels[v] in ("A", "B"):
            if labels[u] == labels[v]: intr += d["weight"]
            else: ext += d["weight"]
    return (ext - intr) / (ext + intr) if ext + intr else float("nan")

def label_null(G, labels, n=50, seed=SEED):
    """Slate modularity when the A/B labels are shuffled among the same donors (keeps group sizes and the graph)."""
    rng = np.random.default_rng(seed); nodes = list(labels); vals = np.array([labels[k] for k in nodes]); qs = []
    for _ in range(n):
        rng.shuffle(vals); qs.append(modularity_of(G, dict(zip(nodes, vals))))
    return float(np.nanmean(qs)), float(np.nanstd(qs))

# %% [annual-networks]
# One network per year: donors linked when they gave to the same campaign. For each year, the
# best split Leiden finds, the modularity of the slate split, a shuffled-label null (one null
# that tests whether the split is chance; a degree-preserving rewired null was dropped as
# redundant and slow), and the share of donors whose money went to both sides (the loose
# cross-slate share; see polarization.py).
rows = []; annual = {}; donor_side = {}
for y in sorted(E.year.unique()):
    ey = E[E.year == y]
    P = project(ey); G = graph(P, nodes=ey.donor_id.unique())
    lab, q = leiden(G)
    sides = side_of_donor(ey); donor_side[y] = sides
    slab = {d: s for d, s in sides.items() if s in ("A", "B")}
    q_slate = modularity_of(G, slab)
    # The slate split is scored on the subgraph of sided donors (modularity_of), so the best
    # split it is compared with is found on that same subgraph, so like is compared with like.
    _, q_sided = leiden(G.subgraph(slab)) if len(slab) else ({}, float("nan"))
    ql, qlsd = label_null(G, slab) if y in COUNCIL_YEARS else (np.nan, np.nan)
    cross = (sides == "AB").mean() if len(sides) else np.nan  # the loose crossing share
    n_c = ey.campaign_id.nunique(); n_d = ey.donor_id.nunique()
    deg = pd.Series(dict(G.degree())).reindex(ey.donor_id.unique()).fillna(0)
    multi = (ey.groupby("donor_id").campaign_id.nunique() > 1).mean()  # gave to two or more campaigns
    rows.append(dict(year=y, donors=n_d, campaigns=n_c, candidate_campaigns=int((ey.campaign_id.map(camp_kind) == "candidate").sum() and ey[ey.campaign_id.map(camp_kind) == "candidate"].campaign_id.nunique()),
                     bipartite_edges=len(ey), dollars=round(ey.dollars.sum()), projection_edges=G.number_of_edges(), density=nx.density(G), mean_degree=deg.mean(),
                     share_multi_campaign_donors=multi, leiden_Q=q, leiden_communities=len(set(lab.values())), leiden_Q_sided=q_sided,
                     slate_share_of_best_sided=(q_slate / q_sided if q_sided else np.nan), slate_Q=q_slate, slate_Q_label_null_mean=ql, slate_Q_label_null_sd=qlsd,
                     ei_index=ei_index(G, slab), share_sided_donors=(sides.isin(["A", "B"])).sum() / n_d, share_cross_slate=cross,
                     share_neither_side=(~sides.reindex(ey.donor_id.unique()).isin(["A", "B", "AB"])).mean(),
                     side_A_donors=int((sides == "A").sum()), side_B_donors=int((sides == "B").sum())))
    annual[y] = dict(G=G, lab=lab, sides=sides, P=P)
    print(y, f"donors {n_d} campaigns {n_c} edges {G.number_of_edges()} Q_leiden {q:.3f} Q_slate {q_slate:.3f} label null {ql:.3f}±{qlsd:.3f} cross {cross:.2f}")
A = pd.DataFrame(rows); A.to_csv(OUT / "donor-network-annual.csv", index=False)

# Exploratory chart: modularity and the loose crossing share, council years. The column uses
# the strict crossing share instead (Figure 3, polarization.py).
MODW = dict(title="Slates explain most of the donor network's structure",
            subtitle="Modularity of the best split (Leiden) and of the slate split, with a shuffled-label "
                     "null (left); loose share of donors who gave to both sides or to neither (right); City of "
                     "Boulder council elections, 2015–2026",
            source=SOURCE,
            notes="Both splits are scored on the donors who gave to one side's candidates, so like is compared "
                  "with like. The loose share counts a donor whose candidate dollars split within 60/40 between "
                  "the sides; Figure 3 uses the strict count. Neither means a donor who gave to no slate candidate. Shuffled-label null: mean slate modularity over 50 shuffles "
                  "of the side labels among the same donors. " + SIDES_NOTE)
fig, ax = plt.subplots(1, 2, figsize=(10, 4.6))
a = A[A.year.isin(COUNCIL_YEARS)]
ax[0].plot(a.year, a.leiden_Q_sided, "o-", color=C["ink"], label="Best split of the same donors (Leiden)")
ax[0].plot(a.year, a.slate_Q, "s-", color=C["accent"], label="Slate split (PLAN vs Better Boulder/Progressives)")
ax[0].plot(a.year, a.slate_Q_label_null_mean, "--", color=C[""], label="Slate split, shuffled labels")
ax[0].set_title("Modularity", loc="left", fontsize=10); ax[0].set_ylim(bottom=min(0, a.slate_Q_label_null_mean.min() - 0.05)); ax[0].legend(fontsize=7, frameon=False)
ax[1].plot(a.year, 100 * a.share_cross_slate, "o-", color=C["AB"], label="Gave to both sides (loose)")
ax[1].plot(a.year, 100 * a.share_neither_side, "s-", color=C[""], label="Gave to neither side's candidates")
ax[1].set_title("Donors (%)", loc="left", fontsize=10); ax[1].set_ylim(0, 50); ax[1].legend(fontsize=7, frameon=False)
for x in ax: x.set_xticks(COUNCIL_YEARS)
frame(fig, **MODW); fig.savefig(OUT / "fig-modularity.png", dpi=200); plt.close(fig)
# Datawrapper table for the modularity chart (wide: one row per council year).
fw = a[["year", "leiden_Q_sided", "slate_Q", "slate_Q_label_null_mean"]].assign(
    both=(100 * a.share_cross_slate).round(1), neither=(100 * a.share_neither_side).round(1)).round(4)
fw.columns = ["Year", "Best split of the same donors (Leiden modularity)", "Slate split (modularity)", "Shuffled-label null (mean modularity)",
              "Gave to both sides, loose (%)", "Gave to neither side (%)"]
datawrapper(fw, "fig-modularity", **MODW)

# %% [cumulative-networks]
# The same measures on every edge from 2015 through each council year: does the divide hold
# when a donor's whole giving history counts?
crow = []
for y in COUNCIL_YEARS:
    ec = E[E.year <= y]
    P = project(ec); G = graph(P, nodes=ec.donor_id.unique())
    lab, q = leiden(G)
    # cumulative side: majority of candidate dollars over all years to date
    s = side_of_donor(ec); slab = {d: v for d, v in s.items() if v in ("A", "B")}
    q_sided = leiden(G.subgraph(slab))[1]; q_slate = modularity_of(G, slab)  # both on the sided donors, like with like
    crow.append(dict(through_year=y, donors=ec.donor_id.nunique(), campaigns=ec.campaign_id.nunique(), projection_edges=G.number_of_edges(),
                     leiden_Q=q, leiden_communities=len(set(lab.values())), leiden_Q_sided=q_sided,
                     slate_share_of_best_sided=q_slate / q_sided, slate_Q=q_slate, ei_index=ei_index(G, slab),
                     share_cross_slate=(s == "AB").mean(), giant_component_share=max(len(c) for c in nx.connected_components(G)) / G.number_of_nodes()))
    print("cumulative", y, crow[-1])
CU = pd.DataFrame(crow); CU.to_csv(OUT / "donor-network-cumulative.csv", index=False)

# %% [donor-consistency]
# Who comes back: retention between council elections, and whether repeat donors keep their side.
cy = E[E.year.isin(COUNCIL_YEARS)]
years_by_donor = cy.groupby("donor_id").year.apply(lambda s: sorted(set(s)))
n_cycles = years_by_donor.apply(len)
cons = dict(donors_in_council_years=int(len(n_cycles)), one_cycle=float((n_cycles == 1).mean()), two_cycles=float((n_cycles == 2).mean()),
            three_plus=float((n_cycles >= 3).mean()), five_plus=float((n_cycles >= 5).mean()), max_cycles=int(n_cycles.max()))
ret = []
for i in range(1, len(COUNCIL_YEARS)):
    y0, y1 = COUNCIL_YEARS[i - 1], COUNCIL_YEARS[i]
    d0 = set(cy[cy.year == y0].donor_id); d1 = set(cy[cy.year == y1].donor_id)
    prior = set(cy[cy.year < y1].donor_id)  # donors in any earlier council year
    dol1 = cy[cy.year == y1].groupby("donor_id").dollars.sum()
    ret.append(dict(year=y1, donors=len(d1), returning_from_previous_cycle=len(d0 & d1) / len(d1), returning_from_any_prior_cycle=len(prior & d1) / len(d1),
                    dollars_share_from_returning=dol1[dol1.index.isin(prior)].sum() / dol1.sum(), retained_of_previous=len(d0 & d1) / len(d0)))
R = pd.DataFrame(ret); R.to_csv(OUT / "donor-retention.csv", index=False)
# side loyalty: transition matrix of sides between consecutive council elections
trans = Counter(); loyal = []
for i in range(1, len(COUNCIL_YEARS)):
    y0, y1 = COUNCIL_YEARS[i - 1], COUNCIL_YEARS[i]
    s0, s1 = donor_side.get(y0, pd.Series(dtype=object)), donor_side.get(y1, pd.Series(dtype=object))
    both = s0.index.intersection(s1.index)
    for d in both: trans[(s0[d], s1[d])] += 1
    ab = [(s0[d], s1[d]) for d in both if s0[d] in ("A", "B") and s1[d] in ("A", "B")]
    loyal.append(dict(from_year=y0, to_year=y1, repeat_sided_donors=len(ab), same_side_share=(sum(a == b for a, b in ab) / len(ab)) if ab else np.nan))
T = pd.DataFrame([(a, b, n) for (a, b), n in trans.items()], columns=["side_from", "side_to", "donors"]).pivot(index="side_from", columns="side_to", values="donors").fillna(0).astype(int)
T.to_csv(OUT / "donor-side-transitions.csv"); L = pd.DataFrame(loyal); L.to_csv(OUT / "donor-side-loyalty.csv", index=False)
json.dump(cons, open(OUT / "donor-consistency.json", "w"), indent=1)
print("consistency", cons); print(L)

# Exploratory charts: retention, then the side-to-side transitions of repeat donors.
RETW = dict(title="Returning donors gave about half the money in 2025 and 2026",
            subtitle="Share of each council year's donors who gave in the previous or any earlier council "
                     "election, and returning donors' share of the dollars, City of Boulder, 2017–2026, %",
            source=FILINGS_AND_SLATES.split(";")[0],
            notes="Donors are matched across years by cleaned name alone in every year (the filings have no "
                  "addresses). Two people with one name merge, and one person who files under two spellings "
                  "splits, so the error can go either way.")
fig, ax = plt.subplots(figsize=(7, 4.4))
ax.plot(R.year, 100 * R.returning_from_previous_cycle, "o-", color=C["ink"], label="Gave in the previous council election")
ax.plot(R.year, 100 * R.returning_from_any_prior_cycle, "s-", color=C["accent"], label="Gave in any earlier council election (from 2015)")
ax.plot(R.year, 100 * R.dollars_share_from_returning, "^-", color=C["third"], label="Share of dollars from returning donors")
ax.set_ylim(0, 100); ax.set_ylabel("%"); ax.set_xticks(R.year); ax.legend(fontsize=7, frameon=False)
frame(fig, **RETW); fig.savefig(OUT / "fig-retention.png", dpi=200); plt.close(fig)
rw = (100 * R.set_index("year")[["returning_from_previous_cycle", "returning_from_any_prior_cycle", "dollars_share_from_returning"]]).round(1)
rw.columns = ["Gave in the previous council election (%)", "Gave in any earlier council election (%)", "Dollars from returning donors (%)"]
datawrapper(rw.rename_axis("Year"), "fig-retention", **RETW)
TRW = dict(title="Repeat donors mostly keep their side",
           subtitle="Side of donors who gave in two consecutive council elections, share of each row, "
                    "City of Boulder, 2015–2026, %",
           source=SOURCE,
           notes="A donor's side is where at least 60% of their candidate dollars went; both means a more even "
                 "split. " + SIDES_NOTE)
fig, ax = plt.subplots(figsize=(5.6, 5.2))
Tn = T.reindex(index=["A", "AB", "B"], columns=["A", "AB", "B"]).fillna(0)
Tp = Tn.div(Tn.sum(axis=1), axis=0)
im = ax.imshow(Tp.values, cmap="turbo", vmin=0, vmax=1)  # heat maps use turbo (STYLE-GUIDE.md)
labels = ["PLAN side", "both", "Better Boulder/\nProgressives side"]
ax.set_xticks(range(3)); ax.set_yticks(range(3)); ax.set_xticklabels(labels, fontsize=7, rotation=30, ha="right"); ax.set_yticklabels(labels, fontsize=7)
for i in range(3):
    for j in range(3): ax.text(j, i, f"{Tp.values[i, j]:.0%}\n(n={int(Tn.values[i, j])})", ha="center", va="center", fontsize=6.5, color="white" if (Tp.values[i, j] < .15 or Tp.values[i, j] > .85) else C["ink"])  # white on turbo's dark ends
ax.set_xlabel("Side in the next council election"); ax.set_ylabel("Side in a council election"); ax.grid(False); fig.colorbar(im, ax=ax, shrink=.7, label="Share of row")
frame(fig, **TRW); fig.savefig(OUT / "fig-side-transitions.png", dpi=200); plt.close(fig)
tw = (Tp.round(4) * 100).rename(index={"A": "PLAN side", "AB": "Both", "B": "Better Boulder/Progressives side"},
                                 columns={"A": "Next: PLAN side (%)", "AB": "Next: both (%)", "B": "Next: Better Boulder/Progressives side (%)"})
tw.index.name = "Side in a council election"; datawrapper(tw, "fig-side-transitions", **TRW)

# %% [concentration-overlap]
# How concentrated the money is, and how much candidates' donor lists overlap (Jaccard).
# Concentration per year: the median donor total, the top tenth's share of dollars, the Gini
# index of donor totals, and the share of donors who gave at least the $100 cap to a campaign.
conc = []
for y in sorted(E.year.unique()):
    ey = E[E.year == y]; dd = ey.groupby("donor_id").dollars.sum().sort_values(ascending=False)
    x = np.sort(dd.values); n = len(x); gini = (2 * np.sum(np.arange(1, n + 1) * x) / (n * x.sum()) - (n + 1) / n) if n and x.sum() else np.nan
    conc.append(dict(year=y, donors=n, median_gift_total=float(dd.median()), top10pct_dollar_share=float(x[-max(1, n // 10):].sum() / x.sum()), gini=float(gini),
                     share_at_100_cap=float((ey.groupby("donor_id").dollars.max() >= 100).mean())))
pd.DataFrame(conc).to_csv(OUT / "donor-concentration.csv", index=False)

def candidate_overlap(edges_y, left="donor_id"):
    """Jaccard overlap of supporter sets between candidate campaigns in a year."""
    e = edges_y[edges_y.campaign_id.map(camp_kind) == "candidate"]
    sets = e.groupby("campaign_id")[left].apply(set)
    ids = list(sets.index); M = pd.DataFrame(np.eye(len(ids)), index=ids, columns=ids)
    for a, b in itertools.combinations(ids, 2):
        j = len(sets[a] & sets[b]) / len(sets[a] | sets[b]) if sets[a] | sets[b] else 0
        M.loc[a, b] = M.loc[b, a] = j
    return M

overlaps = {}
for y in COUNCIL_YEARS:
    M = candidate_overlap(E[E.year == y]); M.index = M.columns = [camp_name[c] for c in M.index]; overlaps[y] = M
    M.round(3).to_csv(OUT / f"candidate-donor-overlap-{y}.csv")

# Draft heat maps of shared donors (Jaccard), candidates ordered by side.
# Candidate names back to campaign ids, to look up each candidate's side.
name_to_id = {(r.year, r.candidate_sov): r.campaign_id for r in CAMP[CAMP.kind == "candidate"].itertuples()}
for y in [2023, 2025, 2026]:
    if y not in overlaps: continue
    M = overlaps[y]; order = sorted(M.index, key=lambda n: (camp_side.get(name_to_id.get((y, n), ""), "z"), n))
    M = M.loc[order, order]
    # The title's claim (within-side pairs share more donors) holds in 2023, 2025 and 2026; the
    # averages behind it are in donor-vs-endorser-comparison.csv (Section 3.6).
    OVW = dict(title=f"In {y}, candidates on the same side shared more donors",
               subtitle=f"Share of donors in common (Jaccard index) between each pair of council candidates, "
                        f"City of Boulder, {y}",
               source=SOURCE,
               notes="Candidates ordered by side; label colors mark sides (green: PLAN-Boulder County's side, "
                     "blue: Better Boulder and Boulder Progressives', gray: both or neither). " + SIDES_NOTE)
    fig, ax = plt.subplots(figsize=(6.4, 6.4)); im = ax.imshow(M.values, cmap="turbo", vmin=0, vmax=max(0.3, np.nanmax(M.values[np.triu_indices(len(M), 1)])))
    ax.set_xticks(range(len(M))); ax.set_yticks(range(len(M))); ax.set_xticklabels(M.columns, rotation=60, ha="right", fontsize=7); ax.set_yticklabels(M.index, fontsize=7)
    for t, n in zip(ax.get_yticklabels(), M.index): t.set_color(C.get(camp_side.get(name_to_id.get((y, n), ""), ""), C["ink"]))
    ax.grid(False); fig.colorbar(im, ax=ax, shrink=.7, label="Jaccard index")
    frame(fig, **OVW); fig.savefig(OUT / f"fig-candidate-overlap-{y}.png", dpi=200); plt.close(fig)
    datawrapper(M.round(3).rename_axis("Candidate"), f"fig-candidate-overlap-{y}", **OVW)

# %% [endorsement-networks]
# The same network construction from the names on candidates' endorsement pages.
EE["campaign_id"] = [f"{y}|cand|{c}" for y, c in zip(EE.year, EE.candidate_sov)]
name_to_id = {}
for r in CAMP[CAMP.kind == "candidate"].itertuples(): name_to_id[(r.year, r.candidate_sov)] = r.campaign_id
EE["campaign_id"] = [name_to_id.get((y, c), f"{y}|cand|{c}") for y, c in zip(EE.year, EE.candidate_sov)]
EE["dollars"] = 1.0  # every endorsement weighs the same in project()
erows = []; eannual = {}
for y in sorted(EE.year.unique()):
    ey = EE[EE.year == y].drop_duplicates(["node_id", "campaign_id"])
    if ey.campaign_id.nunique() < 2: continue
    P = project(ey, left="node_id"); G = graph(P, nodes=ey.node_id.unique())
    lab, q = leiden(G)
    ey2 = ey.assign(side=ey.campaign_id.map(camp_side).fillna(""))
    # An endorser's side: A or B if more than half of their sided candidates were on it, else AB.
    sides = ey2[ey2.side.isin(["A", "B"])].groupby("node_id").side.agg(lambda s: "A" if (s == "A").mean() > 0.5 else "B" if (s == "B").mean() > 0.5 else "AB")
    slab = {n: s for n, s in sides.items() if s in ("A", "B")}
    people = ey[ey.endorser_type == "person"]
    erows.append(dict(year=y, endorsers=ey.node_id.nunique(), people=people.node_id.nunique(), organizations=ey[ey.endorser_type == "organization"].node_id.nunique(),
                      candidates_with_pages=ey.campaign_id.nunique(), edges=len(ey), projection_edges=G.number_of_edges(), density=nx.density(G),
                      leiden_Q=q, leiden_communities=len(set(lab.values())), slate_Q=modularity_of(G, slab), ei_index=ei_index(G, slab),
                      share_cross_slate=(sides == "AB").mean() if len(sides) else np.nan, share_multi_candidate=(ey.groupby("node_id").campaign_id.nunique() > 1).mean(),
                      share_people_held_elected_office=people.drop_duplicates("node_id").held_any_elected_office.mean(),
                      share_people_held_boulder_council=people.drop_duplicates("node_id").held_boulder_council.mean(),
                      share_people_board_commission=people.drop_duplicates("node_id").served_board_commission.mean()))
    eannual[y] = dict(G=G, lab=lab, sides=sides, edges=ey)
    print("endorse", y, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in erows[-1].items()})
EA = pd.DataFrame(erows); EA.to_csv(OUT / "endorsement-network-annual.csv", index=False)
# Endorser consistency across years: how many years each person endorsed, and whether repeat
# endorsers kept their side.
ep = EE[EE.endorser_type == "person"].groupby("node_id").year.apply(lambda s: sorted(set(s)))
en_cycles = ep.apply(len)
econs = dict(people=int(len(en_cycles)), one_year=float((en_cycles == 1).mean()), two_plus=float((en_cycles >= 2).mean()), three_plus=float((en_cycles >= 3).mean()))
eside = {}
for y, d in eannual.items(): eside[y] = d["sides"]
eloyal = []
ys = sorted(eannual)
for y0, y1 in zip(ys, ys[1:]):
    s0, s1 = eside[y0], eside[y1]; both = s0.index.intersection(s1.index)
    ab = [(s0[d], s1[d]) for d in both if s0[d] in ("A", "B") and s1[d] in ("A", "B")]
    eloyal.append(dict(from_year=y0, to_year=y1, repeat_endorsers=len(both), repeat_sided=len(ab), same_side_share=(sum(a == b for a, b in ab) / len(ab)) if ab else np.nan))
json.dump(econs, open(OUT / "endorser-consistency.json", "w"), indent=1); pd.DataFrame(eloyal).to_csv(OUT / "endorser-side-loyalty.csv", index=False)
print("endorser consistency", econs); print(pd.DataFrame(eloyal))

# %% [donors-vs-endorsers]
# Do candidates who share donors also share endorsers? Mantel test on the two overlap matrices.
def mantel(M1, M2, n=2000, seed=SEED):
    """Mantel test of two candidate-by-candidate matrices: (r, two-sided p, candidates compared).

    r is the Pearson correlation of the upper triangles; p is the share of n random relabelings
    of M2's candidates with |r| at least as large. Needs four or more candidates in both.
    """
    ids = [i for i in M1.index if i in M2.index]
    if len(ids) < 4: return np.nan, np.nan, len(ids)
    a = M1.loc[ids, ids].values; b = M2.loc[ids, ids].values; iu = np.triu_indices(len(ids), 1)
    x, yv = a[iu], b[iu]; r = np.corrcoef(x, yv)[0, 1]; rng = np.random.default_rng(seed); cnt = 0
    for _ in range(n):
        p = rng.permutation(len(ids)); bp = b[np.ix_(p, p)][iu]
        if abs(np.corrcoef(x, bp)[0, 1]) >= abs(r): cnt += 1
    return float(r), cnt / n, len(ids)

cmp_rows = []
for y in ys:
    Mo = candidate_overlap(EE[EE.year == y].drop_duplicates(["node_id", "campaign_id"]), left="node_id"); Mo.index = Mo.columns = [camp_name.get(c, c) for c in Mo.index]
    Mo.round(3).to_csv(OUT / f"candidate-endorser-overlap-{y}.csv")
    Md = overlaps.get(y)
    if Md is None: continue
    r, p, k = mantel(Md, Mo)
    # slate modularity in candidate-level projections
    def cand_graph(M):
        """A candidate graph whose edge weights are the overlap matrix's nonzero entries."""
        G = nx.Graph()
        for a, b in itertools.combinations(M.index, 2):
            if M.loc[a, b] > 0: G.add_edge(a, b, weight=M.loc[a, b])
        return G
    sd = {n: camp_side.get(name_to_id.get((y, n), ""), "") for n in Md.index}
    Gd, Ge = cand_graph(Md), cand_graph(Mo)
    cmp_rows.append(dict(year=y, candidates_compared=k, mantel_r=r, mantel_p=p, donor_overlap_slate_Q=modularity_of(Gd, {n: s for n, s in sd.items() if s in ("A", "B")}),
                         endorser_overlap_slate_Q=modularity_of(Ge, {n: s for n, s in sd.items() if s in ("A", "B")}),
                         donor_mean_within_side=float(np.mean([Md.loc[a, b] for a, b in itertools.combinations(Md.index, 2) if sd[a] == sd[b] and sd[a] in ("A", "B")] or [np.nan])),
                         donor_mean_across_side=float(np.mean([Md.loc[a, b] for a, b in itertools.combinations(Md.index, 2) if {sd[a], sd[b]} == {"A", "B"}] or [np.nan])),
                         endorser_mean_within_side=float(np.mean([Mo.loc[a, b] for a, b in itertools.combinations(Mo.index, 2) if a in sd and b in sd and sd[a] == sd[b] and sd[a] in ("A", "B")] or [np.nan])),
                         endorser_mean_across_side=float(np.mean([Mo.loc[a, b] for a, b in itertools.combinations(Mo.index, 2) if a in sd and b in sd and {sd[a], sd[b]} == {"A", "B"}] or [np.nan]))))
    print("compare", cmp_rows[-1])
CMP = pd.DataFrame(cmp_rows); CMP.to_csv(OUT / "donor-vs-endorser-comparison.csv", index=False)

if len(CMP):
    # Exploratory chart. The title holds in every year with both values (2019 to 2026); 2015 and
    # 2017 have Mantel values but too few shared endorsers to score the slate split.
    DEW = dict(title="Slates explain shared donors better than shared endorsers",
               subtitle="Modularity of the slate split in the candidate-level donor-overlap and endorser-overlap "
                        "networks, City of Boulder council elections, 2015–2026",
               source=SOURCE_PAGES,
               notes="In 2015 and 2017 the captured endorsement pages share too few endorsers between candidates to "
                     "score the slate split, so the endorser series starts in 2019. "
                     + SIDES_NOTE)
    fig, ax = plt.subplots(figsize=(7, 4.4))
    ax.plot(CMP.year, CMP.donor_overlap_slate_Q, "o-", color=C["ink"], label="Donor-overlap network")
    ax.plot(CMP.year, CMP.endorser_overlap_slate_Q, "s-", color=C["accent"], label="Endorser-overlap network")
    ax.set_ylabel("Slate modularity"); ax.set_xticks(CMP.year); ax.legend(fontsize=7, frameon=False)
    frame(fig, **DEW); fig.savefig(OUT / "fig-donor-vs-endorser.png", dpi=200); plt.close(fig)
    cw = CMP.set_index("year")[["donor_overlap_slate_Q", "endorser_overlap_slate_Q"]].round(4)
    cw.columns = ["Donor-overlap network (slate modularity)", "Endorser-overlap network (slate modularity)"]
    datawrapper(cw.rename_axis("Year"), "fig-donor-vs-endorser", **DEW)
print("done")
