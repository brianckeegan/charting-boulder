"""The campaign-to-campaign network, 2015-2026: the one-mode projection of the donor network
(Figure 6), as one self-contained HTML page.

Reads: data/processed/donor-campaign-edges.csv and campaigns.csv.
Writes: embed/campaign-network-2015-2026.html and its zip, output/campaign-projection-edges.csv,
output/campaign-network-layout-stability.csv, and output/datawrapper/campaign-network-nodes.csv.
Needs `node` on the path, to bake the layouts with pipeline/network_bake.js.

Nodes are campaigns: each candidate in each year (a candidate who ran twice is two nodes) and
each ballot-issue committee. Two campaigns are linked when the same donors gave to both, in
the same year or across years (the donor key carries across cycles). Edge weight = shared
donors. The page offers thresholds of 1, 5, 10, and 20 shared donors. Each layout is anchored to one
layout of the union graph, so campaigns stay where a reader last saw them across thresholds;
MIN_SHARED is the default. All edges are in output/campaign-projection-edges.csv. Node
attributes: year, contest, won or lost, endorsing groups, donors.

Run from the folder: python pipeline/projection_embed.py [min_shared] [anchor]
(defaults 5 and 0.02: the threshold shown first, and the strength of the spring toward the
union layout).
"""
import collections, itertools, json, subprocess, sys, tempfile, zipfile
from pathlib import Path
import numpy as np, pandas as pd

MIN_SHARED = int(sys.argv[1]) if len(sys.argv) > 1 else 5
PROC, EMB, OUT = Path("data/processed"), Path("embed"), Path("output")
here = Path(__file__).parent
E = pd.read_csv(PROC / "donor-campaign-edges.csv")
C = pd.read_csv(PROC / "campaigns.csv").set_index("campaign_id")
E = E[E.campaign_id.isin(C.index)]

# Count shared donors for every pair of campaigns, across all years.
pairs = collections.Counter()
for _, g in E.groupby("donor_id"):
    for a, b in itertools.combinations(sorted(set(g.campaign_id)), 2):
        pairs[(a, b)] += 1
P = pd.DataFrame([(a, b, w) for (a, b), w in pairs.items()], columns=["a", "b", "shared_donors"])
P["same_year"] = P.a.str[:4] == P.b.str[:4]
P.sort_values("shared_donors", ascending=False).to_csv(OUT / "campaign-projection-edges.csv", index=False)

donors = E.groupby("campaign_id").donor_id.nunique()
ids, nodes = {}, []
for cid in sorted(donors.index):
    r = C.loc[cid]
    cand = r.kind == "candidate"
    name = r.candidate_sov if cand and isinstance(r.candidate_sov, str) else r.committee
    # Won: a candidate was elected, or a ballot-measure committee's side won (retrieval.py's side_won).
    won = str(r.elected if cand else r.side_won) == "True"
    ids[cid] = len(nodes)
    nodes.append({"t": "c", "label": name, "year": int(r.year), "kind": r.kind,
                  "contest": r.contest if isinstance(r.contest, str) else "",
                  "won": won, "side": (r.endorsed_by if cand and isinstance(r.endorsed_by, str) else ""),  # endorsing groups
                  "donors": int(donors[cid])})
THRESHOLDS = [1, 5, 10, 20]
ANCHOR = float(sys.argv[2]) if len(sys.argv) > 2 else 0.02
LAY = {"link": 60, "charge": -400, "centre": 0.04, "settle": 3000,
       "noverlap": {"ratio": 1.0, "margin": 2, "speed": 3, "maxIter": 500}}  # no-overlap pass: every threshold, the union included

def links_at(t):
    """Links with at least t shared donors, as [i, j, weight], and their median weight."""
    keep = P[P.shared_donors >= t]
    return [[ids[a], ids[b], int(w)] for a, b, w in keep[["a", "b", "shared_donors"]].itertuples(index=False)], float(keep.shared_donors.median())

def bake(links, lay, anchors=None):
    """Lay out the nodes in Node (network_bake.js) and return their positions as an n x 2 array.

    `anchors`, if given, are reference positions each node is pulled toward.
    """
    ns = [dict(n) for n in nodes]
    if anchors is not None:
        for n, (x, y) in zip(ns, anchors): n["ax"], n["ay"] = x, y
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "in.json", Path(td) / "out.json"
        a.write_text(json.dumps({"nodes": ns, "links": links, "layout": lay}))
        msg = subprocess.run(["node", str(here / "network_bake.js"), str(a), str(b)], check=True, capture_output=True, text=True).stdout.strip()
        print("   ", msg)
        return np.array([[n["x"], n["y"]] for n in json.loads(b.read_text())["nodes"]])

def procrustes_rms(ref, X):
    """RMS distance from ref after the best translation, rotation and uniform scale of X,
    as a share of the reference layout's spread."""
    A, B = ref - ref.mean(0), X - X.mean(0)
    U, S, Vt = np.linalg.svd(B.T @ A); R = U @ Vt; sc = S.sum() / (B ** 2).sum()
    return float(np.sqrt(((A - sc * B @ R) ** 2).sum(1).mean()) / np.sqrt((A ** 2).sum(1).mean()))

def fidelity(X, links):
    """Spearman correlation of on-screen distance with shortest-path distance (hops) between
    connected pairs: how well a layout shows its own graph."""
    import networkx as nx
    G = nx.Graph(); G.add_edges_from((a, b) for a, b, _ in links)
    d, e = [], []
    for u, dist in nx.all_pairs_shortest_path_length(G):
        for v, h in dist.items():
            if u < v: d.append(h); e.append(float(np.hypot(*(X[u] - X[v]))))
    return round(float(pd.Series(d).corr(pd.Series(e), method="spearman")), 3)

# 1. The union graph (threshold 1 holds every edge of the higher thresholds), laid out once.
L1, w1 = links_at(1)
union = bake(L1, {**LAY, "wref": w1})
# 2. Each threshold: independent (for comparison) and anchored to the union layout.
report, views = [], {}
for t in THRESHOLDS:
    Lt, wt = links_at(t)
    indep = bake(Lt, {**LAY, "wref": wt})
    anch = bake(Lt, {**LAY, "wref": wt, "anchor": ANCHOR}, anchors=union) if t > 1 else union
    report.append({"threshold": t, "links": len(Lt), "independent_rms_vs_union": round(procrustes_rms(union, indep), 3),
                   "anchored_rms_vs_union": round(procrustes_rms(union, anch), 3),
                   "independent_fidelity": fidelity(indep, Lt), "anchored_fidelity": fidelity(anch, Lt)})
    views[str(t)] = {"xy": np.round(anch, 1).tolist(), "links": Lt, "wref": wt}
R = pd.DataFrame(report); print(R.to_string(index=False))
R.to_csv(OUT / "campaign-network-layout-stability.csv", index=False)
data = {"nodes": nodes, "views": views, "default": MIN_SHARED, "anchor_xy": np.round(union, 1).tolist(),
        "layout": {**LAY, "anchor": ANCHOR}}
print({"nodes": len(nodes), "candidates": sum(n["kind"] == "candidate" for n in nodes),
       "issue_committees": sum(n["kind"] != "candidate" for n in nodes), "edges_all": len(P), "anchor": ANCHOR})
blob = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
html = (here.joinpath("projection_template.html").read_text()
        .replace("__LAYOUT_JS__", here.joinpath("network_layout.js").read_text())
        .replace("__DATA__", blob))
out = EMB / "campaign-network-2015-2026.html"; out.write_text(html)
with zipfile.ZipFile(EMB / "campaign-network-2015-2026.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("index.html", html)
pd.DataFrame(nodes).drop(columns=["t"], errors="ignore").to_csv(
    OUT / "datawrapper" / "campaign-network-nodes.csv", index=False)
print(out, f"{len(html)/1024:.0f} KB")
