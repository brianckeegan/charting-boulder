"""Build the spring-layout donor network for 2026-12-money as one self-contained HTML page
(Figure 5), easy to embed like a Datawrapper chart, for readers who want to see the shape of
the network that a heat map of shared donors hides.

Reads: data/processed/donor-campaign-edges.csv, campaigns.csv, and donors.csv, and, where it
exists, the private data/private/donor-attributes.csv (party, age, and homeowner menu), which
pipeline/donor_attributes.py writes.
Writes: embed/network-<year>.html, embed/network-<year>.zip, and
output/datawrapper/network-<year>-nodes.csv.

Nodes are the 2026 campaigns (candidate and issue committees) and the people who gave to them.
An edge is a donor's gifts to a campaign. The layout is computed here once, with a fixed seed,
and saved in the page, so the page runs no simulation and every reader sees the same picture.
Donors carry no name, ZIP code or ID on the page: only counts.

Two engines:
- "paperraven" (default): the damped spring layout adapted from Paperraven (BSD 3-Clause),
  baked at build time by pipeline/network_bake.js (Node) and drawn as SVG; the page runs the
  same simulation only while a reader drags a dot. Needs `node` on the path.
- "spring": networkx spring_layout, drawn on a canvas (the first build, kept for comparison).

Run from the folder: python pipeline/network_embed.py [year] [paperraven|spring]
Outputs: embed/network-<year>.html (open it, or upload it), embed/network-<year>.zip (the
same page as index.html, for the Newspack Iframe Block), output/datawrapper/network-<year>-nodes.csv.
"""
import json, sys, zipfile
from pathlib import Path
import numpy as np, pandas as pd, networkx as nx

YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
ENGINE = sys.argv[2] if len(sys.argv) > 2 else "paperraven"
import subprocess, tempfile
SEED = 20261203
PROC, EMB = Path("data/processed"), Path("embed"); EMB.mkdir(exist_ok=True)
E = pd.read_csv(PROC / "donor-campaign-edges.csv")
C = pd.read_csv(PROC / "campaigns.csv").set_index("campaign_id")
D = pd.read_csv(PROC / "donors.csv").set_index("donor_id")
e = E[E.year == YEAR]

G = nx.Graph()
for cid in e.campaign_id.unique():
    r = C.loc[cid]
    label = r.candidate_sov if r.kind == "candidate" and isinstance(r.candidate_sov, str) else r.committee
    G.add_node(cid, t="c", label=label, kind=r.kind, contest=(r.contest if isinstance(r.contest, str) else ""),
               # Won: a candidate was elected, or a ballot-measure committee's side won (retrieval.py's side_won).
               won=str(r.elected if r.kind == "candidate" else r.side_won) == "True",
               side=(r.endorsed_by if isinstance(r.endorsed_by, str) else ""))
# "side" is which of PLAN-Boulder (P), Boulder Progressives (BP) and Better Boulder (BB)
# endorsed a campaign; a donor's is the union over the campaigns they gave to.
side_of = C.endorsed_by.fillna("")
ORDER = ["P", "BP", "BB"]
# Voter and property attributes: read from data/private/ when it exists. A donor who gave
# to any campaign with fewer than 10 donors this year shows no attributes, so a small campaign's
# few donors cannot be told apart by them.
ATTR = pd.read_csv(Path("data/private/donor-attributes.csv")).set_index("donor_id").fillna("") if Path("data/private/donor-attributes.csv").exists() else None
camp_size = e.groupby("campaign_id").donor_id.nunique()
for d, sub in e.groupby("donor_id"):
    first = int(D.loc[d, "first_year"])
    groups = {g for s in side_of.reindex(sub.campaign_id).fillna("") for g in s.split("+") if g}
    side = "+".join(g for g in ORDER if g in groups)
    # "slate" is the column's strict count (polarization.py): AB when the donor gave to a
    # candidate endorsed by side A alone and one endorsed by side B alone; A or B when only one
    # of those; X when they gave only to candidates both sides endorsed; "" for none of these.
    ss = set(C.slate_side.reindex(sub.campaign_id).where(C.kind.reindex(sub.campaign_id) == "candidate").dropna())
    slate = "AB" if {"A", "B"} <= ss else "A" if "A" in ss else "B" if "B" in ss else "X" if "AB" in ss else ""
    att = {"party": "", "age": "", "home": ""}
    if ATTR is not None and d in ATTR.index and camp_size.reindex(sub.campaign_id).min() >= 10:
        a = ATTR.loc[d]; att = {"party": a.party, "age": a.age_bucket, "home": a.homeowner}
    G.add_node(d, t="d", n=int(len(sub)), returning=first < YEAR, first=first, side=side, slate=slate, **att)
for r in e.itertuples():
    G.add_edge(r.donor_id, r.campaign_id, w=float(r.dollars))

# Fruchterman-Reingold with a fixed seed; edge weight = 1 so every gift pulls the same.
pos = (nx.spring_layout(G, seed=SEED, iterations=300, k=1.2 / np.sqrt(G.number_of_nodes()), weight=None) if ENGINE == "spring"
       else {n: np.array([0.0, 0.0]) for n in G.nodes})  # the paperraven engine lays out in Node
# Scale positions to 0-1 on each axis (the paperraven engine's zeros stay put; Node replaces them).
xy = np.array(list(pos.values())); lo, hi = xy.min(0), xy.max(0)
span = np.where(hi - lo > 0, hi - lo, 1)
norm = {n: ((p - lo) / span).round(4).tolist() for n, p in pos.items()}

# The page's data: one entry per node (campaigns with totals, donors with counts) and links by index.
ids = {n: i for i, n in enumerate(G.nodes)}
nodes, campaigns = [], []
for n, a in G.nodes(data=True):
    x, y = norm[n]
    if a["t"] == "c":
        donors = G.degree(n)
        nodes.append({"x": x, "y": y, "t": "c", "label": a["label"], "kind": a["kind"], "contest": a["contest"],
                      "won": a["won"], "side": a["side"], "donors": donors,
                      "dollars": round(sum(d["w"] for _, _, d in G.edges(n, data=True)))})
    else:
        nodes.append({"x": x, "y": y, "t": "d", "n": a["n"], "ret": a["returning"], "first": a["first"], "side": a["side"], "slate": a["slate"],
                      "party": a["party"], "age": a["age"], "home": a["home"]})
# Each link carries the donor's total to that campaign this year (dollars, rounded), which the
# page uses for the line's width. The layout ignores it: the donor page sets no "wref".
links = [[ids[u], ids[v], round(d["w"])] for u, v, d in G.edges(data=True)]
data = {"year": YEAR, "nodes": nodes, "links": links}
summary = {"nodes": G.number_of_nodes(), "donors": sum(1 for n in nodes if n["t"] == "d"),
           "campaigns": sum(1 for n in nodes if n["t"] == "c"), "edges": len(links),
           "donors_2plus": sum(1 for n in nodes if n["t"] == "d" and n["n"] >= 2),
           "returning_share": round(np.mean([n["ret"] for n in nodes if n["t"] == "d"]), 3)}
print(summary)

here = Path(__file__).parent
if ENGINE == "spring":
    html = (here.joinpath("network_template.html").read_text()
            .replace("__DATA__", json.dumps(data, separators=(",", ":"))).replace("__YEAR__", str(YEAR)))
else:
    # Bake the layout in Node with the same code the page runs, then inline it in the SVG template.
    for n in data["nodes"]:
        n.pop("x", None); n.pop("y", None)
    data["layout"] = {"link": 18, "charge": -30, "centre": 0.12, "settle": 3000,
                      "noverlap": {"ratio": 1.0, "margin": 0.6, "speed": 3, "maxIter": 500}}  # so no dot hides under another
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "in.json", Path(td) / "out.json"
        a.write_text(json.dumps(data))
        print(subprocess.run(["node", str(here / "network_bake.js"), str(a), str(b)], check=True, capture_output=True, text=True).stdout.strip())
        data = json.loads(b.read_text())
    blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")  # cannot close the script element
    html = (here.joinpath("network_template_svg.html").read_text()
            .replace("__LAYOUT_JS__", here.joinpath("network_layout.js").read_text())
            .replace("__DATA__", blob).replace("__YEAR__", str(YEAR)))
# The public node table: one row per node, with the positions the page draws (baked by Node
# for the paperraven engine, 0-1 for the spring engine). Donors carry no name or ID, and the
# voter attributes (party, age, homeowner) stay out of it.
pd.DataFrame([{k: v for k, v in n.items() if k not in ("party", "age", "home")} for n in data["nodes"]]).to_csv(Path("output/datawrapper") / f"network-{YEAR}-nodes.csv", index=False)
out = EMB / f"network-{YEAR}.html"; out.write_text(html)
with zipfile.ZipFile(EMB / f"network-{YEAR}.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("index.html", html)
print(ENGINE, out, f"{len(html)/1024:.0f} KB")
