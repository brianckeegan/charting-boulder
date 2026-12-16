"""Compare Name Match runs with each other and with the name rules (decision-log.md, D24).

Reads, for each run directory given, the private attribute file retrieval.py wrote for it and
Name Match's held-out scores; writes aggregate counts only to output/namematch-comparison.csv.
Needs pyarrow, so run it with the Name Match Python:

  $NM_PYTHON pipeline/linkage_compare.py data/private/namematch data/private/namematch-era
"""
import sys
from pathlib import Path
import pandas as pd, yaml

E = pd.read_csv("data/processed/donor-campaign-edges.csv", dtype={"donor_id": str})
Y26 = set(E[E.year == 2026].donor_id)


def held_out(d):
    """Precision and recall on Name Match's held-out labeled pairs, by what the pair carries."""
    e = pd.read_parquet(d / "output/details/model/eval_phats.parquet")
    e = e[e.label.astype(str).isin(["0", "1"])].copy(); e["y"] = e.label.astype(int)
    m = pd.read_parquet(d / "output/details/all_names.parquet", columns=["record_id", "dob", "address_street_name"]).set_index("record_id")
    for k in "12":
        r = e["record_id_" + k]
        e["dob" + k] = r.map(m.dob).fillna("").astype(str) != ""
        e["st" + k] = r.map(m.address_street_name).fillna("").astype(str) != ""
    th = {k: v["match_thresh"] for k, v in yaml.safe_load(open(d / "output/details/model/model.yaml")).items()}
    dob, st = e.dob1 & e.dob2, e.st1 & e.st2
    out = []
    for lab, s, col, t in [("name, birth year, address", e[dob & st], "basic_match_phat", th["basic"]),
                           ("no birth date, address on both", e[~dob & st], "no_dob_match_phat", th["no_dob"]),
                           ("no birth date, address missing", e[~dob & ~st], "no_dob_match_phat", th["no_dob"])]:
        pred = s[col] >= t; tp = (pred & (s.y == 1)).sum()
        out.append({"measure": f"held-out precision: {lab}", "value": round(tp / max(pred.sum(), 1), 3)})
        out.append({"measure": f"held-out recall: {lab}", "value": round(tp / max(s.y.sum(), 1), 3)})
        out.append({"measure": f"held-out true pairs: {lab}", "value": int(s.y.sum())})
    return out


rows = []
for arg in sys.argv[1:]:
    d = Path(arg); tag = "" if d.name == "namematch" else d.name.replace("namematch", "")
    a = pd.read_csv(f"data/private/donor-attributes{tag}.csv", dtype=str).fillna("")
    a["nm"] = a.match == "namematch"; a["rule"] = a.rule_match != "none"; a["same"] = a.agree_with_rule == "True"
    # Every key is name-only since D40, so the old split by ZIP is gone (review D15).
    for scope, s in [("2026 donors", a[a.donor_id.isin(Y26)]), ("all donors", a)]:
        for m, v in [("donors", len(s)), ("linked by rules", s.rule.sum()), ("linked after Name Match", (s.match != "none").sum()),
                     ("Name Match links", s.nm.sum()), ("both link", (s.nm & s.rule).sum()), ("both link, same voter", s.same.sum()),
                     ("new links", (s.nm & ~s.rule).sum()), ("rule links not confirmed", (s.rule & ~s.nm).sum())]:
            rows.append({"run": d.name, "scope": scope, "measure": m, "value": int(v)})
    rows += [{"run": d.name, "scope": "held-out voter pairs", **r} for r in held_out(d)]
R = pd.DataFrame(rows)
R.to_csv("output/namematch-comparison.csv", index=False)
print(R.pivot_table(index=["scope", "measure"], columns="run", values="value", sort=False).to_string())
