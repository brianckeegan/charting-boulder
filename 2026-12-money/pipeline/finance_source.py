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
COMMIT = "88f9ce7f2c23ac4fc287a66df9dbff00e7e134da4b9200878e557d85c30f2786"  # PR #9, with the late 2026 reports (Dec. 16, 2026; was 006afce, Dec. 4)
RAW = Path("data/raw/bpd")
# SHA-256 of each table at COMMIT. Change these with COMMIT, never alone.
SHA256 = {
    "committee-crosswalk": "4337f2ba097c00a65a12825ee079dc96090411cc1d91e37f1f451455e1485d65",
    "contributions": "60faaad13ade32dbab5b02ba791160a067eecd3710730f0ec8c8210084a01ef2",
    "expenditures": "fe579fd83bbfda4a4554846b2ade42cb9caacbd6860582829756b5b574f834dd",
    "provenance": "2fe6961ec98e83cb159591093ea7f5ac1ae1b8a1c9b1ff33ec2196aa2cc7918e",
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
