"""Where this folder's campaign finance filings come from (decision-log.md, D39, D40).

The only source is BoulderPublicData/Campaign-Finance: the city's exports, cleaned there
(split records joined, amendments resolved, names standardized, organizations flagged) and
read here at a pinned commit, so a later change there cannot move these numbers unless
COMMIT changes too. The files are plain CSVs (not Git LFS). Downloads are cached in the
ignored data/raw/bpd/, and each is checked against its SHA-256 below before use (review D22),
so a corrupt or swapped cache stops the run.

COMMIT has 64 hex characters because Campaign-Finance is a SHA-256 Git repository; it is a
full commit id, not a file hash.
"""
import hashlib
import urllib.request
from pathlib import Path

import pandas as pd

REPO = "BoulderPublicData/Campaign-Finance"
COMMIT = "88f9ce7f2c23ac4fc287a66df9dbff00e7e134da4b9200878e557d85c30f2786"  # PR #9, late 2026 reports (D43; was 006afce, D40)
RAW = Path("data/raw/bpd")
# SHA-256 of each table at COMMIT. Change these with COMMIT, never alone.
SHA256 = {
    "committee-crosswalk": "4337f2ba097c00a65a12825ee079dc96090411cc1d91e37f1f451455e1485d65",
    "contributions": "60faaad13ade32dbab5b02ba791160a067eecd3710730f0ec8c8210084a01ef2",
    "expenditures": "fe579fd83bbfda4a4554846b2ade42cb9caacbd6860582829756b5b574f834dd",
    "provenance": "2fe6961ec98e83cb159591093ea7f5ac1ae1b8a1c9b1ff33ec2196aa2cc7918e",
}


def load(name):
    """One table from data/processed/campaign-finance/ at COMMIT, as strings ("" for blank)."""
    RAW.mkdir(parents=True, exist_ok=True)
    local = RAW / f"{COMMIT[:7]}-{name}.csv"
    if not local.exists():
        urllib.request.urlretrieve(f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"
                                   f"data/processed/campaign-finance/{name}.csv", local)
    digest = hashlib.sha256(local.read_bytes()).hexdigest()
    if digest != SHA256[name]:
        raise SystemExit(f"{local}: SHA-256 {digest[:12]} is not the pinned {SHA256[name][:12]}; "
                         f"delete the file to fetch it again, or update COMMIT and SHA256 together.")
    print(f"{REPO}@{COMMIT[:7]} {name}.csv: {local.stat().st_size:,} bytes, SHA-256 {digest[:12]} (checked)")
    return pd.read_csv(local, dtype=str, keep_default_na=False)


def repairs():
    """The repairs BoulderPublicData made to the city's exports, one row per kind, year, and repair."""
    p = load("provenance")
    rows = []
    for r in p.itertuples():
        for part in filter(None, (s.strip() for s in r.repairs.split(";"))):
            what, _, n = part.rpartition(" (")
            rows.append({"kind": r.dataset, "year": int(r.election_year), "repair": what, "rows": int(n.rstrip(")"))})
    return pd.DataFrame(rows, columns=["kind", "year", "repair", "rows"])
