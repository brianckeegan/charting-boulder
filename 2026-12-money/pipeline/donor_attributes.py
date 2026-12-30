"""Party, age group, and homeownership for the donor network page (Figure 5's color menu).

Reads: BoulderPublicData's contributions (pipeline/finance_source.py); data/processed/donor-campaign-edges.csv;
data/lookups/precincts.geojson; the donor-id key and data/private/donor-precinct-matches-2026.csv;
and, from the private boulder-voter-data archive (path in BOULDER_VOTER_DATA), the ballot reports,
past filings, and the assessor's owner file.
Writes: data/private/donor-attributes.csv, which git ignores. It is keyed by the pseudonymous
donor id and holds no name or address. network_embed.py reads it, and shows it only for donors to
campaigns with 10 or more donors.

Each donor is linked to a voter on the 2026 ballot report by the rules in pipeline/donor_links.py, the
same ones that place donors in Figure 11; this script stops if the two disagree. A donor with no
reliable link has no attributes. "Homeowner" means the voter's last name is among the owner names
of a residential property at the voter's street address.

Private step: needs the archive and pyarrow. Run after retrieval.py and donor_precincts.py:
  cd 2026-12-money && uv run --group money --with pyarrow==27.0.0 python pipeline/donor_attributes.py
"""
import contextlib, hashlib, hmac, io, json, os, re, sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import donor_links, finance_source
from retrieval_keys import norm_text

ARCH = Path(os.environ.get("BOULDER_VOTER_DATA", "../../boulder-voter-data")).resolve()
PRIV = Path("data/private")
PARTY = {"DEM": "Democrat", "REP": "Republican", "UAF": "Unaffiliated"}


def bucket(yob):
    """An age group in 2026 from a birth year: "18-29", "30-44", "45-64", "65+", or "" if unknown."""
    try: a = 2026 - int(yob)
    except ValueError: return ""
    return "18-29" if a < 30 else "30-44" if a < 45 else "45-64" if a < 65 else "65+"


def street_key(s):
    """An address in upper case without its unit or apartment number, to match voters to properties."""
    return re.sub(r"\s+\d+[A-Z]?$", "", donor_links.UNIT.sub("", norm_text(s).upper()).strip())


# --- donors: the people in the network's edge list, by the cleaned name their id was made from
with contextlib.redirect_stdout(io.StringIO()):
    C = finance_source.load("contributions")
P = C[(C.is_organization != "True") & (C.is_anonymous != "True") & (C.is_from_candidate != "True")]
P = P.assign(name=[" ".join(donor_links.person(f, l)).strip() for f, l in zip(P.contributor_first_name_as_filed, P.contributor_last_name_as_filed)],
             name_std=[" ".join(donor_links.person(f, l)).strip() for f, l in zip(P.contributor_first_name_std, P.contributor_last_name_std)])
P = P[P.name != ""].sort_values("election_year", ascending=False, kind="stable")  # the latest year's standardized name
SECRET = bytes.fromhex((PRIV / "donor-id-key").read_text().strip())
N = P.groupby("name", sort=False).name_std.first().reset_index()
# The same keyed hash as retrieval.py: the donor key is the cleaned name and a "|".
N["donor_id"] = ["d" + hmac.new(SECRET, (n + "|").encode(), hashlib.sha256).hexdigest()[:12] for n in N.name]
E = pd.read_csv("data/processed/donor-campaign-edges.csv")
N = N[N.donor_id.isin(set(E.donor_id))]
lost = set(E.donor_id) - set(N.donor_id)  # one-word names, which cannot be matched to a voter
assert len(lost) < 0.01 * E.donor_id.nunique(), f"{len(lost)} donor ids not rebuilt: is this the key retrieval.py used?"

# --- the links
city = {f["properties"]["precinct"] for f in json.load(open("data/lookups/precincts.geojson"))["features"] if f["properties"]["in_city"]}
V = donor_links.load_voters(ARCH, city)
L = donor_links.Links(V, donor_links.nickname_table(C))
filed = donor_links.filed_addresses(ARCH)
book = donor_links.address_book(filed[filed.nm.isin(set(N.name) | set(N.name.map(L.std_name)))])
voter = []
for r in N.itertuples():
    found = [book.get(n, ((), ())) for n in {r.name, L.std_name(r.name)}]
    voter.append(L.place(r.name, *({x for f in found for x in f[i]} for i in (0, 1)), r.name_std)[0])
N["voter"] = voter
precinct = dict(zip(V.VOTER_ID, V.PRECINCT))
fig11 = pd.read_csv(PRIV / "donor-precinct-matches-2026.csv", dtype=str).fillna("").set_index("name").precinct
both = N[N.name.isin(fig11.index)]
off = int((both.voter.map(precinct).fillna("").values != fig11.reindex(both.name).values).sum())
assert off == 0, f"{off} donors are linked differently from Figure 11: run donor_precincts.py first"

# --- the voters' party, age group, and homeownership
b = pd.read_csv(ARCH / "ballot-reports" / "2026-general.txt.gz", sep="|", dtype=str, encoding="latin-1", quoting=3,
                usecols=["VOTER_ID", "YOB", "PARTY"]).fillna("").drop_duplicates("VOTER_ID").set_index("VOTER_ID")
own = pd.read_csv(ARCH / "assessor" / "2026" / "owner-address.csv.gz", dtype=str,
                  usecols=["str_num", "str_pfx", "str", "str_sfx", "owner_name", "account_type"]).fillna("")
own = own[own.account_type.isin(["RESIDENTIAL", "RESIDENTIAL CONDO", "MANUFACTURED HOME", "RESIDENT LAND"])]
own["street"] = (own.str_num + " " + own.str_pfx + " " + own.str + " " + own.str_sfx).map(street_key)
owners_at = own.groupby("street").owner_name.agg(lambda s: f" {' '.join(norm_text(x).upper() for x in s)} ").to_dict()
W = V.set_index("VOTER_ID")[["last_name", "RES_ADDRESS"]].loc[sorted(set(N.voter) - {""})].join(b)
W["home"] = [f" {l.upper()} " in owners_at.get(street_key(a), "") for l, a in zip(W.last_name, W.RES_ADDRESS)]
linked = N.voter != ""
N["party"] = N.voter.map({v: PARTY.get(p, "Other party") for v, p in W.PARTY.items()}).fillna("")
N["age_bucket"] = N.voter.map({v: bucket(y) for v, y in W.YOB.items()}).fillna("")
N["homeowner"] = N.voter.map({v: "Homeowner" if h else "Not an owner at that address" for v, h in W.home.items()}).fillna("")
N[["donor_id", "party", "age_bucket", "homeowner"]].sort_values("donor_id").to_csv(PRIV / "donor-attributes.csv", index=False)
y26 = N.donor_id.isin(set(E[E.year == 2026].donor_id))
print(f"2026 donors in the network: {E[E.year == 2026].donor_id.nunique():,}; linked to a voter {int((y26 & linked).sum()):,}")
print(f"donors of all years: {E.donor_id.nunique():,}; linked to a 2026 voter {int(linked.sum()):,}")
