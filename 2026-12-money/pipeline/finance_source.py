"""Where this folder's campaign finance filings come from.

The only source is BoulderPublicData/Campaign-Finance, the public, cleaned copy of the city's
campaign-finance exports: split records joined, amendments resolved, names standardized, and
organizations flagged. This folder does not clean the city's files itself; it reads that
repository at a pinned commit, so a later change there cannot move these numbers unless
COMMIT changes too.

Reads: data/processed/campaign-finance/<table>.csv from BoulderPublicData/Campaign-Finance at
COMMIT, over the network the first time, then from the cache in the ignored data/raw/bpd/.
The files are plain CSVs (not Git LFS). Each download is checked against its SHA-256 below
before use, so a corrupt or swapped cache stops the run.
Writes: nothing but that cache. It is a module, not a script: retrieval.py, expenditures.py,
linkage_prep.py, and donor_precincts.py import it and call load() or repairs().

COMMIT has 64 hex characters because Campaign-Finance is a SHA-256 Git repository; it is a
full commit id, not a file hash.
"""
import hashlib
import urllib.request
from pathlib import Path

import pandas as pd

REPO = "BoulderPublicData/Campaign-Finance"
COMMIT = "c06529c43dcb0857362c04e9dd63e87952734d9d8265f832333eba3c0d6010a3"  # PR #12, consistency pass and schema cleanup (Dec. 17, 2026)
RAW = Path("data/raw/bpd")
# SHA-256 of each table at COMMIT. Change these with COMMIT, never alone.
SHA256 = {
    "committee-crosswalk": "448eff8db9ad619911e3f5d627ca6117e41728a963b9adb2c5d60dbc30ad6816",
    "contributions": "566e759e5301ae7e2d1cc08141a0964e5ae132217d1b7b33d7909a7d8b10a1e2",
    "expenditures": "2bedd68af0581e9575f2011fa54dcb73939a26b627b7969cfa585ae04a2a287a",
    "provenance": "0aead4244b92f328dc73499f5c80463c39a4993e9910ab00cac7591d7429b6b0",
}


def load(name):
    """One table from data/processed/campaign-finance/ at COMMIT, as strings ("" for blank).

    `name` is the table's file name without ".csv" (a key of SHA256). The file is downloaded
    once into data/raw/bpd/, named with the commit's first seven characters, and its SHA-256
    is checked on every call; a mismatch stops the run with a message.
    """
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
    """The repairs BoulderPublicData made to the city's exports, one row per kind, year, and repair.

    Reads the provenance table, whose `repairs` cell lists the repairs for one dataset and year
    as "what (rows); what (rows)". Returns a DataFrame with columns kind, year, repair, and rows;
    retrieval.py writes it to data/processed/source-repairs.csv.
    """
    p = load("provenance")
    rows = []
    for r in p.itertuples():
        # Split a cell such as "split record joined (8); ..." into (what, rows) pairs.
        for part in filter(None, (s.strip() for s in r.repairs.split(";"))):
            what, _, n = part.rpartition(" (")
            rows.append({"kind": r.dataset, "year": int(r.election_year), "repair": what, "rows": int(n.rstrip(")"))})
    return pd.DataFrame(rows, columns=["kind", "year", "repair", "rows"])
