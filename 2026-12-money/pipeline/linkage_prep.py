"""Inputs for linking donors to voter records with Name Match.

Name Match (Urban Labs, https://github.com/urban-labs/namematch, AGPL-3.0) learns a match
model from records that share a known id. The county's ballot reports give that: the same
VOTER_ID appears in the 2023, 2024 and 2026 reports, sometimes with a new address or a
changed name. Donor records have no id; the model links them to voter clusters.

Reads: BoulderPublicData's contributions (pipeline/finance_source.py) and the county's ballot
reports in the private boulder-voter-data archive (path in BOULDER_VOTER_DATA).
Writes data/private/namematch/ (ignored by git): donors.csv, voters.csv, voters_masked.csv, and
config.yaml.
Voters are kept only when the Soundex code of their last name is one that some donor has,
which keeps the run small without dropping spelling variants. Voters' birth years stand in for birth dates;
donors have none.

Run from the folder: python pipeline/linkage_prep.py; then pipeline/linkage_run.sh
With --era, the voter side also takes the 2015, 2017, 2019 and 2021 coordinated-election
reports, so a donor's 2015-2023 address can meet the voter's address from that era; inputs go
to data/private/namematch-era/ and the run is pipeline/linkage_run.sh data/private/namematch-era.
"""
import os, re, sys
from pathlib import Path
import pandas as pd, jellyfish, yaml

sys.path.insert(0, str(Path(__file__).parent))
import finance_source  # donor names come from BoulderPublicData/Campaign-Finance
from retrieval_keys import clean_name

ARCH = Path(os.environ.get("BOULDER_VOTER_DATA", "../../boulder-voter-data")).resolve()
ERA = "--era" in sys.argv
OUT = Path("data/private/namematch-era" if ERA else "data/private/namematch"); OUT.mkdir(parents=True, exist_ok=True)
# Upper case, letters, digits, and "#" only, spaces collapsed: Name Match's input form.
up = lambda s: re.sub(r"\s+", " ", re.sub(r"[^A-Z0-9 #]", " ", (s or "").upper())).strip()

# --- donors: one row per distinct name, with the donor key retrieval.py uses. BoulderPublicData's
# files have no addresses, so the address fields are blank and Name Match links on names.
rows = []
C = finance_source.load("contributions")
for r in C.itertuples():
    if r.is_anonymous == "True" or r.is_from_candidate == "True" or r.is_organization == "True": continue
    f, l, org = clean_name(r.contributor_first_name_as_filed, r.contributor_last_name_as_filed)
    if org or not f or not l: continue
    rows.append({"year": int(r.election_year), "first_name": f.upper(), "last_name": l.upper(), "street": "",
                 "city": "", "zip": "", "name_clean": f"{f} {l}".strip()})
D = pd.DataFrame(rows)
D = D.sort_values("year").drop_duplicates(["first_name", "last_name", "street", "city", "zip"], keep="last").reset_index(drop=True)
D.insert(0, "donor_rec_id", [f"d{i:06d}" for i in range(len(D))])
D["dob"] = ""; D["age"] = ""
D.to_csv(OUT / "donors.csv", index=False)
codes = set(D.last_name.map(jellyfish.soundex))

# --- voters: ballot reports, last-name Soundex in the donors' set. The 2015 and 2017 reports
# are comma-separated; the rest use "|".
V = []
ERAS = (["2015-coordinated", "2017-coordinated", "2019-coordinated", "2021-coordinated"] if ERA else [])
for e in ERAS + ["2023-coordinated", "2024-general", "2026-general"]:
    f = ARCH / "ballot-reports" / f"{e}.txt.gz"
    # Read the header line whole to tell which separator this report uses.
    pipe = "|" in pd.read_csv(f, nrows=0, sep="\t", encoding="latin-1").columns[0]
    b = pd.read_csv(f, sep="|" if pipe else ",", dtype=str, encoding="latin-1", quoting=3 if pipe else 0,
                    usecols=["VOTER_ID", "FIRST_NAME", "MIDDLE_NAME", "LAST_NAME", "RES_ADDRESS", "RES_CITY", "RES_ZIP", "YOB"]).fillna("")
    b["vintage"] = e
    V.append(b)
V = pd.concat(V, ignore_index=True)
V["last_name"] = V.LAST_NAME.map(up); V["first_name"] = V.FIRST_NAME.map(up).str.split().str[0].fillna("")
V = V[V.last_name.map(lambda s: bool(s) and jellyfish.soundex(s) in codes)]
V = V.assign(street=V.RES_ADDRESS.map(up), city=V.RES_CITY.map(up), zip=V.RES_ZIP.str[:5])
# Name Match requires a date of birth and blocks on it. Voters have only a birth year: it is
# passed as a year-only date (January 1) and as an age; donors have neither, so every
# donor-voter pair goes to Name Match's missing-birth-date model.
yob = pd.to_numeric(V.YOB, errors="coerce")
V["dob"] = [f"{int(y)}-01-01" if pd.notna(y) else "" for y in yob]
V["age"] = [str(2026 - int(y)) if pd.notna(y) else "" for y in yob]
V = V.drop_duplicates(["VOTER_ID", "first_name", "last_name", "street", "city", "zip"]).reset_index(drop=True)
V.insert(0, "voter_rec_id", [f"v{i:07d}" for i in range(len(V))])
V[["voter_rec_id", "VOTER_ID", "first_name", "last_name", "dob", "age", "street", "city", "zip", "vintage"]].to_csv(OUT / "voters.csv", index=False)
# Donor-like training records (added for the second run). The first run linked no donor: Name Match
# learns only from records that share an id, and every voter record has a birth year and,
# nearly always, an address, while no donor has a birth date and 2024-2026 donors have no
# address. Copies of a sample of voter records with those fields blanked carry the voter id,
# so the model sees labeled pairs with the donors' missingness. Half keep street, city, and
# ZIP (like 2015-2023 filings); half keep only the name (like 2024-2026).
M = V.sample(n=min(20000, len(V)), random_state=20261203).copy()
M["dob"] = ""; M["age"] = ""
half = M.index[: len(M) // 2]
M.loc[half, ["street", "city", "zip"]] = ""
M["voter_rec_id"] = ["m" + r[1:] for r in M.voter_rec_id]
M[["voter_rec_id", "VOTER_ID", "first_name", "last_name", "dob", "age", "street", "city", "zip"]].to_csv(OUT / "voters_masked.csv", index=False)
print("donor records", len(D), "voter records", len(V), "distinct voters", V.VOTER_ID.nunique(), "masked copies", len(M))

# Name Match's settings: the three input files, the fields it compares and how, and VOTER_ID
# as the shared id it learns from.
cfg = {
    "data_files": {
        "donors": {"filepath": str((OUT / "donors.csv").resolve()), "record_id_col": "donor_rec_id", "delim": ",",
                   "cluster_type": "person", "output_file_stem": "donors"},
        "voters": {"filepath": str((OUT / "voters.csv").resolve()), "record_id_col": "voter_rec_id", "delim": ",",
                   "cluster_type": "person", "output_file_stem": "voters"},
        "voters_masked": {"filepath": str((OUT / "voters_masked.csv").resolve()), "record_id_col": "voter_rec_id", "delim": ",",
                   "cluster_type": "person", "output_file_stem": "voters_masked"}},
    "variables": [
        {"name": "first_name", "compare_type": "String", "donors_col": "first_name", "voters_col": "first_name", "voters_masked_col": "first_name", "drop": [""]},
        {"name": "last_name", "compare_type": "String", "donors_col": "last_name", "voters_col": "last_name", "voters_masked_col": "last_name", "drop": [""]},
        {"name": "dob", "compare_type": "Date", "donors_col": "dob", "voters_col": "dob", "voters_masked_col": "dob", "check": "Date - %Y-%m-%d"},
        {"name": "age", "compare_type": "Number", "donors_col": "age", "voters_col": "age", "voters_masked_col": "age"},
        {"name": "street_address", "compare_type": "Address", "donors_col": "street", "voters_col": "street", "voters_masked_col": "street"},
        {"name": "city", "compare_type": "Category", "donors_col": "city", "voters_col": "city", "voters_masked_col": "city"},
        {"name": "zip", "compare_type": "Category", "donors_col": "zip", "voters_col": "zip", "voters_masked_col": "zip"},
        {"name": "voter_id", "compare_type": "UniqueID", "donors_col": "", "voters_col": "VOTER_ID", "voters_masked_col": "VOTER_ID"}],
    "num_workers": 4, "pct_train": 0.9, "allow_clusters_w_multiple_unique_ids": False, "verbose": 50000}
yaml.safe_dump(cfg, open(OUT / "config.yaml", "w"), sort_keys=False)
