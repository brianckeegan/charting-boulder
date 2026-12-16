"""Retrieval for 2026-12-money, Part 1 of the 2026 election series. Copied from
2026-10-donations/retrieval.py at b3a3908 (decision-log.md, D2), with a daily ledger of
contributions and expenditures (D7). The filings come only from BoulderPublicData/Campaign-Finance,
at the commit pinned in pipeline/finance_source.py (D39, D40); donors are keyed by cleaned name
alone in every year, because those files have no addresses (D40).

Also reads a local clone of the private boulder-voter-data archive (path in the BOULDER_VOTER_DATA
environment variable, default ../../boulder-voter-data) for slates, endorsers, and the voter file,
and writes anonymized, derived tables to
data/processed/. Nothing under data/processed names a donor or an individual endorser. Donor ids
are a keyed hash of the donor key, with a secret kept in the ignored data/private/donor-id-key
(review D10, decision-log.md D42): without that file, the public filings cannot regenerate them.
Endorser ids are a seeded shuffle of the archive's ids, which are not public.
Campaigns, committees, candidates and organizations keep their names: they are public actors.
"""
import gzip, csv, re, unicodedata, os, hashlib, hmac, secrets, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import finance_source
import numpy as np
import pandas as pd

ARCH = Path(os.environ.get("BOULDER_VOTER_DATA", "../../boulder-voter-data")).resolve()
PROC = Path("data/processed"); PROC.mkdir(parents=True, exist_ok=True)
YEARS = list(range(2015, 2027))
SEED = 20261003

# ----------------------------------------------------------------------------- contributions
SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "md", "phd", "esq", "dds", "cpa"}
ORG_WORDS = re.compile(r"\b(llc|inc|corp|co|company|ltd|lp|llp|pc|p\.c|group|associates|partners|properties|holdings|trust|foundation|fund|committee|pac|union|local \d+|realty|homes|development|enterprises|ventures|investments|management|design|construction|architects|consulting|services|bank|church|club|council|association|assn|society|alliance|coalition|action|dsa|afl|cio|ucc|neighbors|citizens|friends of|boulder county|city of)\b", re.I)

def norm_text(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()

def clean_name(first, last):
    raw = f"{first} {last}"
    is_org = bool(ORG_WORDS.search(raw)) and not re.search(r"\b(jr|sr|iii)\b", raw, re.I)
    if is_org or not first.strip():
        return "", norm_text(last if norm_text(first) == norm_text(last) else raw), True
    f = norm_text(re.sub(r"[;,].*$", "", first)); l = norm_text(re.sub(r"[;,].*$", "", last))
    l = " ".join(w for w in l.split() if w not in SUFFIXES); f = " ".join(w for w in f.split() if w not in SUFFIXES)
    return (f.split()[0] if f else ""), l, False

# Contributions from BoulderPublicData's current table (amendments resolved; D40). Its cleaning is
# used as published: amounts, types, dates, committees, and the organization, anonymous, and
# from-candidate flags. The donor key is this folder's: the cleaned first and last name as filed,
# with no address, in every year (the files have none). BoulderPublicData's standardized names
# (Jim -> James) are not the key, because the voter-file matches below clean names the same way.
C = finance_source.load("contributions")
num = lambda s: pd.to_numeric(s, errors="coerce").fillna(0.0)
cl = [clean_name(f, l) for f, l in zip(C.contributor_first_name_as_filed, C.contributor_last_name_as_filed)]
df = pd.DataFrame(dict(
    year=C.election_year.astype(int), committee=C.committee_name, committee_number=C.committee_number,
    committee_type=C.committee_type, candidate=C.candidate_name, first_clean=[f for f, _, _ in cl],
    last_clean=[l for _, l, _ in cl], is_org=C.is_organization.eq("True"), zip="", has_address=False,
    amount=num(C.amount), contribution_type=C.contribution_type, anonymous=C.is_anonymous.eq("True"),
    from_candidate=C.is_from_candidate.eq("True"), transaction_date=C.transaction_date,
    match_amount=num(C.match_submitted_amount), official_filing=C.report, election_date=C.election_date))
df = df[df.year.isin(YEARS)].reset_index(drop=True)
df["name_clean"] = (df.first_clean + " " + df.last_clean).str.strip()
df["donor_key"] = df.name_clean + "|"
df["link_method"] = "name only"

# campaign nodes: candidate committees by candidate (as the finance app spells them), issue committees by name
CAMPAIGN_TYPES = {"Official Candidate Committee", "Issue Committee", "Ballot Measure Committee"}
def campaign_id(r):
    if r.committee_type == "Official Candidate Committee" and r.candidate:
        return f"{r.year}|cand|{r.candidate}"
    return f"{r.year}|issue|{r.committee}"
df["campaign_id"] = [campaign_id(r) for r in df.itertuples()]
edge_mask = df.committee_type.isin(CAMPAIGN_TYPES) & ~df.anonymous & ~df.from_candidate & ~df.is_org & df.contribution_type.isin(["Monetary", "In-Kind"]) & (df.amount > 0)
E = df[edge_mask].groupby(["year", "donor_key", "campaign_id"], as_index=False).agg(dollars=("amount", "sum"), n_gifts=("amount", "size"), link_method=("link_method", "first"))

# Pseudonymous donor ids (D42): HMAC-SHA256 of the donor key under a secret in data/private/.
# A seeded shuffle of sorted keys could be redone by anyone with the public filings; a keyed
# hash cannot without the secret. A new clone makes its own secret, so its ids differ from
# these; every result is the same either way.
PRIV = Path("data/private"); PRIV.mkdir(exist_ok=True)
KEYFILE = PRIV / "donor-id-key"
if not KEYFILE.exists():
    KEYFILE.write_text(secrets.token_hex(32))
SECRET = bytes.fromhex(KEYFILE.read_text().strip())
def pseudonym(key):
    return "d" + hmac.new(SECRET, key.encode(), hashlib.sha256).hexdigest()[:12]
keys = sorted(E.donor_key.unique())
donor_id = {k: pseudonym(k) for k in keys}
assert len(set(donor_id.values())) == len(keys), "donor id collision"
E["donor_id"] = E.donor_key.map(donor_id)
E[["year", "donor_id", "campaign_id", "dollars", "n_gifts", "link_method"]].sort_values(["year", "campaign_id", "donor_id"]).to_csv(PROC / "donor-campaign-edges.csv", index=False)

# donors table: no names
D = E.groupby("donor_id").agg(first_year=("year", "min"), last_year=("year", "max"), n_years=("year", "nunique"), n_campaigns=("campaign_id", "nunique"),
                              total_dollars=("dollars", "sum")).reset_index()
D.to_csv(PROC / "donors.csv", index=False)

# campaigns table
camp = df[df.committee_type.isin(CAMPAIGN_TYPES)].groupby("campaign_id").agg(year=("year", "first"), committee_type=("committee_type", "first"),
        committee=("committee", "first"), committee_number=("committee_number", "first"), candidate=("candidate", "first")).reset_index()
camp["kind"] = np.where(camp.committee_type == "Official Candidate Committee", "candidate", "issue")
totals = df[edge_mask].groupby("campaign_id").agg(n_donors=("donor_key", "nunique"), dollars_itemized=("amount", "sum")).reset_index()
camp = camp.merge(totals, on="campaign_id", how="left").fillna({"n_donors": 0, "dollars_itemized": 0})

# candidate names as the Statement of Votes spells them, from campaigns/<year>/candidates.csv, and outcomes
cand_rows = []
for y in YEARS:
    p = ARCH / "campaigns" / str(y) / "candidates.csv"
    if p.exists():
        c = pd.read_csv(p, dtype=str).fillna("")
        cand_rows.append(c)
cands = pd.concat(cand_rows, ignore_index=True) if cand_rows else pd.DataFrame(columns=["year", "candidate", "committee_candidate", "contest", "votes", "elected"])
cands["year"] = cands.year.astype(int)
# 2026: the archive's candidates.csv predates the results and lacks most committee names, so
# this folder's lookup replaces it (decision-log.md, D8). Mayor votes are the final round
# (round 1 for candidates eliminated earlier); council votes are the Statement of Votes total.
lk = pd.read_csv("data/lookups/candidates-2026.csv", dtype=str).fillna("")
lk["votes"] = [v or r1 for v, r1 in zip(lk.votes, lk.votes_round1)]
cands = pd.concat([cands[cands.year != 2026], lk.rename(columns={"candidate_sov": "candidate"}).assign(year=2026)], ignore_index=True)
# Votes come from BoulderPublicData/Election-Results, the canonical cleaned Statements of Votes,
# at a pinned commit (D38); the archive's and the lookup's vote columns are not used. Council
# votes are the precinct total; mayor votes are the final round, or round 1 for a candidate
# eliminated earlier (that file's rounds after the first are transfers, not running totals).
import urllib.request
BPD_REPO, BPD_COMMIT = "BoulderPublicData/Election-Results", "9d459ce5664c0f21c4531f47ea9b42fe2a120e4b"
SOV_FILE = {2015: "2015-coordinated", 2017: "2017-coordinated", 2019: "2019-coordinated", 2021: "2021-coordinated",
            2023: "2023-coordinated", 2025: "2025-coordinated", 2026: "2026-general"}


def bpd_votes(y):
    name = f"{SOV_FILE[y]}-boulder-county.csv"
    local = Path("data/raw/bpd") / f"{BPD_COMMIT[:7]}-{name}"
    if not local.exists():
        local.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(f"https://raw.githubusercontent.com/{BPD_REPO}/{BPD_COMMIT}/"
                                   f"data/processed/statements-of-votes/{name}", local)
    s = pd.read_csv(local, dtype=str)
    s = s[s.contest.str.startswith("City of Boulder") & s.contest.str.contains("Council|Mayor")].copy()
    s["votes"] = pd.to_numeric(s.votes)
    rr = s.candidate_or_option.str.extract(r"^(.*?)(?: \| (Round \d+|Final))?$")
    s["name"] = rr[0].str.replace("\xa0", " ").str.strip()  # 2021 names carry non-breaking spaces
    s["rnd"] = rr[1].fillna("")
    v = s.pivot_table(index="name", columns="rnd", values="votes", aggfunc="sum").fillna(0)
    # A council candidate has a plain total; a mayoral candidate has rounds (the same file can hold both).
    get = lambda r, k: r[k] if k in r.index else 0
    return {n: int(get(r, "") or get(r, "Final") or get(r, "Round 1")) for n, r in v.iterrows()}


BV = {y: bpd_votes(y) for y in SOV_FILE}

# Candidates on the ballot in each city election (Figure 1b, D44): every name in the city's
# council and mayoral contests of the Statement of Votes, whether or not the candidate filed a
# committee, so this count is not the committee count of campaigns.csv. The files have no
# write-in or undervote lines in these contests; the assert stops the build if one appears.
def ballot_candidates(y):
    s = pd.read_csv(Path("data/raw/bpd") / f"{BPD_COMMIT[:7]}-{SOV_FILE[y]}-boulder-county.csv", dtype=str)
    s = s[s.contest.str.startswith("City of Boulder") & s.contest.str.contains("Council|Mayor")]
    name = s.candidate_or_option.str.replace(r" \| (Round \d+|Final)$", "", regex=True).str.replace("\xa0", " ").str.strip()
    assert not name.str.contains(r"write[- ]?in|^over ?votes?$|^under ?votes?$", case=False).any(), f"{y}: a non-candidate line"
    race = np.where(s.contest.str.contains("Mayor"), "mayor", "council")
    return pd.DataFrame({"race": race, "name": name.values}).drop_duplicates().groupby("race").size()
CB = pd.DataFrame([{"year": y, "race": r, "candidates": int(n)} for y in SOV_FILE for r, n in ballot_candidates(y).items()])
CB.to_csv(PROC / "candidates-on-ballot.csv", index=False)
print(CB.pivot(index="year", columns="race", values="candidates").fillna(0).astype(int).to_string())
cands["votes"] = [BV.get(r.year, {}).get(r.candidate, "") for r in cands.itertuples()]
missing = cands[(cands.votes == "") & cands.year.isin(list(SOV_FILE))]
print("candidates with no vote count in Election-Results:", len(missing))
cmap = {(r.year, r.committee_candidate): r for r in cands.itertuples() if r.committee_candidate}
camp["candidate_sov"] = [cmap[(r.year, r.candidate)].candidate if (r.year, r.candidate) in cmap else r.candidate for r in camp.itertuples()]
camp["contest"] = [cmap[(r.year, r.candidate)].contest if (r.year, r.candidate) in cmap else ("" if r.kind == "issue" else "council") for r in camp.itertuples()]
camp["votes"] = [cmap[(r.year, r.candidate)].votes if (r.year, r.candidate) in cmap else "" for r in camp.itertuples()]
camp["elected"] = [cmap[(r.year, r.candidate)].elected if (r.year, r.candidate) in cmap else "" for r in camp.itertuples()]

# ----------------------------------------------------------------------------- group slates -> slate labels
# Two sources, unioned: the positions read from the captured slate pages (parsed.csv, unchecked) and the checked
# cells of the reference charts (endorsements/reference/cells.csv, Eric Budd's comparison charts 2021-2025).
parsed = pd.read_csv(ARCH / "endorsements" / "guides" / "parsed.csv", dtype=str).fillna("")
parsed["year"] = parsed.year.astype(int)
POS = ["endorse", "rank-1", "rank-2"]
s1 = parsed[(parsed.level == "city") & parsed.contest.isin(["council", "mayor"]) & parsed.position.isin(POS)]
s1 = s1[["year", "group", "contest", "choice", "position", "reported_by"]].assign(source="parsed")
ref = pd.read_csv(ARCH / "endorsements" / "reference" / "cells.csv", dtype=str).fillna("")
ref["year"] = ref.year.astype(int)
s2 = ref[ref.position.isin(POS)][["year", "group", "contest", "choice", "position"]].assign(reported_by="eric_budd_chart", source="reference")
# 2026: the archive has only Boulder Progressives' slate; PLAN-Boulder County's 2026 picks come
# from its own pages, given by the owner (decision-log.md, D15).
s3 = pd.read_csv("data/lookups/slates-2026-supplement.csv", dtype=str).fillna("")
s3["year"] = s3.year.astype(int)
s3 = s3[s3.contest.isin(["council", "mayor"]) & s3.position.isin(POS)][["year", "group", "contest", "choice", "position", "reported_by"]].assign(source="owner_supplied")
slates = pd.concat([s1, s2, s3]).drop_duplicates(["year", "group", "contest", "choice"], keep="first")
slates.to_csv(PROC / "group-slates.csv", index=False)
# side labels. The axis is the decade's two poles: PLAN-Boulder County (A) against Better Boulder and Boulder
# Progressives (B). Every other endorsing group with a bloc in the archive's groups.csv (`orientation` growth-skeptic
# or progressive) is aligned year by year from its own picks: it labels a year on the side where all its
# pole-labelled picks fall, and does not label a year in which its picks split across the poles (the Sierra Club
# in 2015 and 2017, the labor council in 2019 and 2021, Open Boulder in 2025). A group with no pole-labelled pick in
# a year falls back to its bloc. Newspapers, questionnaires and the business groups (which sat on different sides in
# 2017 and 2023) never label. A candidate is A or B from the union of the poles and the aligned groups, AB when
# both sides endorsed them, blank when neither did.
groups = pd.read_csv(ARCH / "endorsements" / "groups.csv", dtype=str).fillna("")
BLOC = {r.slug: ("A" if r.orientation == "growth-skeptic" else "B" if r.orientation == "progressive" else "") for r in groups.itertuples()}
POLE_A = {"plan_boulder_county"}; POLE_B = {"better_boulder", "boulder_progressives"}
def pole_side(year, cand):
    g = set(slates[(slates.year == year) & (slates.choice == cand)].group)
    a, b = bool(g & POLE_A), bool(g & POLE_B)
    return "AB" if a and b else "A" if a else "B" if b else ""
pole = {(y, c): pole_side(y, c) for y, c in slates[["year", "choice"]].drop_duplicates().itertuples(index=False)}
align_rows = []
for (y, g), sub in slates.groupby(["year", "group"]):
    if g in POLE_A | POLE_B or not BLOC.get(g):
        continue
    labs = [pole[(y, c)] for c in sub.choice]
    na, nb = sum(v == "A" for v in labs), sum(v == "B" for v in labs)
    align = "A" if na and not nb else "B" if nb and not na else BLOC[g] if not (na or nb) else ""
    align_rows.append(dict(year=y, group=g, bloc=BLOC[g], picks=len(labs), picks_pole_A=na, picks_pole_B=nb, alignment=align,
                           basis="own picks" if (na or nb) else "bloc"))
ALIGN = pd.DataFrame(align_rows); ALIGN.to_csv(PROC / "group-alignment.csv", index=False)
ALIGNED = {(r.year, r.group): r.alignment for r in ALIGN.itertuples() if r.alignment}
def side_of(year, cand, rule="aligned"):
    # cand is a name or a set of names (ballot name and committee name; the slate pages use either)
    names = cand if isinstance(cand, (set, frozenset)) else {cand}
    if rule == "poles":
        labs = {pole.get((year, c), "") for c in names} - {""}
        return "AB" if "AB" in labs or labs == {"A", "B"} else (labs.pop() if labs else "")
    g = set(slates[(slates.year == year) & slates.choice.isin(names)].group)
    sides = {"A" for x in g if x in POLE_A} | {"B" for x in g if x in POLE_B} | {ALIGNED[(year, x)] for x in g if (year, x) in ALIGNED}
    a, b = "A" in sides, "B" in sides
    return "AB" if a and b else "A" if a else "B" if b else ""
camp["slate_side"] = [side_of(r.year, {r.candidate_sov, r.candidate}) if r.kind == "candidate" else "" for r in camp.itertuples()]
camp["slate_side_two_poles"] = [side_of(r.year, {r.candidate_sov, r.candidate}, "poles") if r.kind == "candidate" else "" for r in camp.itertuples()]
camp["slate_groups"] = [";".join(sorted(slates[(slates.year == r.year) & slates.choice.isin({r.candidate_sov, r.candidate})].group.unique())) if r.kind == "candidate" else "" for r in camp.itertuples()]
# The maps color campaigns by which of the three groups endorsed them (D26): P (PLAN-Boulder
# County), BP (Boulder Progressives), BB (Better Boulder), and their overlaps. Allied groups
# do not color the maps; the two-sided labels above still drive the polarization measures.
GROUP3 = [("P", "plan_boulder_county"), ("BP", "boulder_progressives"), ("BB", "better_boulder")]
camp["endorsed_by"] = ["+".join(c for c, g in GROUP3 if g in set(gs.split(";"))) for gs in camp.slate_groups]
cc = camp[camp.kind == "candidate"]
print(pd.crosstab(cc.year, cc.slate_side).to_string()); print("two-pole rule differs on", int((cc.slate_side != cc.slate_side_two_poles).sum()), "candidate-years")
camp.sort_values(["year", "kind", "campaign_id"]).to_csv(PROC / "campaigns.csv", index=False)

# ----------------------------------------------------------------------------- endorsers (candidate pages) -> anonymized edges
en = pd.read_csv(ARCH / "endorsements" / "endorsers.csv", dtype=str).fillna("")
en["year"] = en.year.astype(int)
feat = pd.read_csv(ARCH / "endorsements" / "endorser-features.csv", dtype=str).fillna("")
en = en[en.endorser_id != ""]
pids = sorted(en[en.endorser_type == "person"].endorser_id.unique())
perm = np.random.default_rng(SEED + 1).permutation(len(pids))
pmap = {p: f"e{perm[i]+1:05d}" for i, p in enumerate(pids)}
fe = feat.set_index("endorser_id")
def pub_id(r):
    return pmap[r.endorser_id] if r.endorser_type == "person" else "org:" + re.sub(r"[^a-z0-9]+", "-", r.endorser.lower()).strip("-")
en["node_id"] = [pub_id(r) for r in en.itertuples()]
en["held_boulder_council"] = [("Boulder City Council" in fe.loc[r.endorser_id, "elected_offices"] or "Boulder Mayor" in fe.loc[r.endorser_id, "elected_offices"]) if r.endorser_id in fe.index else False for r in en.itertuples()]
en["held_any_elected_office"] = [fe.loc[r.endorser_id, "elected_offices"] != "" if r.endorser_id in fe.index else False for r in en.itertuples()]
en["served_board_commission"] = [fe.loc[r.endorser_id, "boards_commissions"] != "" if r.endorser_id in fe.index else False for r in en.itertuples()]
en["org_type"] = [fe.loc[r.endorser_id, "org_type"] if r.endorser_id in fe.index else "" for r in en.itertuples()]
en["candidate_sov"] = en.candidate
# The page section a name appeared under is not written (D46): many sections are headed by an
# endorser's own name, which would undo the pseudonymous ids. Nothing downstream used it.
en[["year", "candidate_sov", "node_id", "endorser_type", "org_type", "office_status_at_endorsement", "held_boulder_council", "held_any_elected_office", "served_board_commission"]] \
    .sort_values(["year", "candidate_sov", "node_id"]).to_csv(PROC / "endorser-campaign-edges.csv", index=False)
nodes = en.groupby("node_id").agg(endorser_type=("endorser_type", "first"), org_type=("org_type", "first"), held_boulder_council=("held_boulder_council", "max"),
                                  held_any_elected_office=("held_any_elected_office", "max"), served_board_commission=("served_board_commission", "max"),
                                  first_year=("year", "min"), n_years=("year", "nunique"), n_candidates=("candidate", "nunique")).reset_index()
nodes.to_csv(PROC / "endorser-nodes.csv", index=False)

print("edges", len(E), "donors", len(D), "campaigns", len(camp), "slate rows", len(slates), "endorser edges", len(en), "endorser nodes", len(nodes))

# ----------------------------------------------------------------------------- daily ledger (D7)
# Contributions and expenditures of every candidate, slate and issue committee, summed by
# campaign and transaction date. No row names a donor or a payee. Contributions are split into
# gift sizes by the single gift. Loans, reimbursements and negative rows are kept and labelled,
# so the totals can be checked against the city's.
from datetime import datetime
BINS = [0, 100, 250, 1000, float("inf")]; BIN_LABELS = ["$100 or less", "$101-250", "$251-1,000", "over $1,000"]
def tdate(s):
    try: return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError: return None
led = []
for r in df.itertuples():
    led.append(dict(year=r.year, campaign_id=campaign_id(r), committee_type=r.committee_type, flow="contribution",
                    subtype=r.contribution_type, date=tdate(r.transaction_date), amount=r.amount, match=r.match_amount,
                    from_candidate=r.from_candidate, is_org=r.is_org, anonymous=r.anonymous))
X = finance_source.load("expenditures")
X = X[X.election_year.astype(int).isin(YEARS)]
for r in X.itertuples():
    y = int(r.election_year)
    led.append(dict(year=y, campaign_id=(f"{y}|cand|{r.candidate_name}" if r.committee_type == "Official Candidate Committee" and r.candidate_name else f"{y}|issue|{r.committee_name}"),
                    committee_type=r.committee_type, flow="expenditure", subtype="", date=tdate(r.transaction_date),
                    amount=float(r.amount or 0), match=0.0, from_candidate=False, is_org=False, anonymous=False))
L = pd.DataFrame(led)
ELECTION_DAY = {int(y): datetime.strptime(d, "%Y-%m-%d").date() for y, d in zip(C.election_year, C.election_date)}
L["election_day"] = L.year.map(ELECTION_DAY)
L["days_before"] = [(e - d).days if d else np.nan for e, d in zip(L.election_day, L.date)]
L["gift_size"] = np.where(L.flow == "contribution", pd.cut(L.amount, BINS, labels=BIN_LABELS, include_lowest=True).astype(str), "")
L["source"] = np.where(L.from_candidate, "candidate", np.where(L.anonymous, "anonymous", np.where(L.is_org, "organization", "person")))
LED = (L.groupby(["year", "election_day", "campaign_id", "committee_type", "flow", "subtype", "source", "gift_size", "date", "days_before"], dropna=False)
        .agg(n=("amount", "size"), dollars=("amount", "sum"), match_dollars=("match", "sum")).reset_index())
LED.to_csv(PROC / "ledger-daily.csv", index=False)
REP = finance_source.repairs(); REP.to_csv(PROC / "source-repairs.csv", index=False)
print("ledger rows", len(LED), "undated", int(L.date.isna().sum()), "repairs", REP[REP.repair == "split record joined"].values.tolist())

# ----------------------------------------------------------------------------- donors matched to voter and property records (D23)
# Each donor key is matched to the county's 2026 ballot report (voters sent a 2026 ballot): by
# cleaned name and ZIP code when the key has one and the pair is unique among voters, else by
# a cleaned name that is unique among all voters. Unmatched donors stay unmatched. From the
# match: party, an age bucket, and "homeowner" (the voter's last name is in the owner names of
# an assessor account at the voter's street address). Written to data/private/ (ignored by
# git), keyed by the pseudonymous donor id; names and addresses are not written.
PRIV = Path("data/private"); PRIV.mkdir(parents=True, exist_ok=True)
vb = pd.read_csv(ARCH / "ballot-reports" / "2026-general.txt.gz", sep="|", dtype=str, encoding="latin-1", quoting=3,
                 usecols=["VOTER_ID", "FIRST_NAME", "LAST_NAME", "RES_ADDRESS", "RES_ZIP", "YOB", "PARTY"]).fillna("")
cl = [clean_name(f, l) for f, l in zip(vb.FIRST_NAME, vb.LAST_NAME)]
vb["name_clean"] = [(f + " " + l).strip() for f, l, _ in cl]; vb["last_clean"] = [l for _, l, _ in cl]
vb["zip5"] = vb.RES_ZIP.str[:5]
UNIT = re.compile(r"\b(APT|UNIT|STE|SUITE|SPC|LOT|BLDG|TRLR)\b.*$|#.*$")
def street_key(s):
    s = UNIT.sub("", norm_text(s).upper()).strip()
    return re.sub(r"\s+\d+[A-Z]?$", "", s)  # a trailing unit number
vb["street"] = vb.RES_ADDRESS.map(street_key)
own = pd.read_csv(ARCH / "assessor" / "2026" / "owner-address.csv.gz", dtype=str,
                  usecols=["str_num", "str_pfx", "str", "str_sfx", "owner_name", "account_type"]).fillna("")
own = own[own.account_type.isin(["RESIDENTIAL", "RESIDENTIAL CONDO", "MANUFACTURED HOME", "RESIDENT LAND"])]
own["street"] = (own.str_num + " " + own.str_pfx + " " + own.str + " " + own.str_sfx).map(street_key)
owners_at = own.groupby("street").owner_name.agg(lambda s: " ".join(norm_text(x).upper() for x in s))
vb["homeowner"] = [bool(l) and (" " + l.upper() + " ") in (" " + owners_at.get(st, "") + " ") for l, st in zip(vb.last_clean, vb.street)]
by_nz = vb.groupby(["name_clean", "zip5"]); nz_n = by_nz.size(); nz_first = by_nz.head(1).set_index(["name_clean", "zip5"])
by_n = vb.groupby("name_clean"); n_n = by_n.size(); n_first = by_n.head(1).set_index("name_clean")
# Donor keys whose name two or more 2026 voters share (review D12): such a key is the likeliest
# to merge two people. Private, keyed by pseudonym; polarization.py's name-sharing bound reads it.
pd.DataFrame({"donor_id": list(donor_id.values()),
              "name_shared_by_voters": [n_n.get(k.split("|")[0], 0) >= 2 for k in donor_id]}) \
    .to_csv(PRIV / "donor-name-shared.csv", index=False)
def bucket(yob):
    try: a = 2026 - int(yob)
    except ValueError: return ""
    return "18-29" if a < 30 else "30-44" if a < 45 else "45-64" if a < 65 else "65+"
PARTY = {"DEM": "Democrat", "REP": "Republican", "UAF": "Unaffiliated"}
# Name Match links (D24), when pipeline/linkage_run.sh has run: a donor key takes the voter
# that all of its donor records' clusters point to; records that point to two voters, or to
# none, leave the key to the rules below.
# NAMEMATCH_DIR picks the run (default data/private/namematch; data/private/namematch-era for
# the era-matched test). Another run writes its own attribute and review files, named after it.
NM = Path(os.environ.get("NAMEMATCH_DIR", "data/private/namematch"))
TAG = "" if NM.name == "namematch" else NM.name.replace("namematch", "")
nm_voter = {}
if (NM / "output" / "donors_with_clusterid.csv").exists():
    dn = pd.read_csv(NM / "output" / "donors_with_clusterid.csv", dtype=str).fillna("")
    vn = pd.concat([pd.read_csv(f, dtype=str).fillna("") for f in sorted((NM / "output").glob("voters*_with_clusterid.csv"))])
    cl2v = vn.groupby("person_id").VOTER_ID.agg(lambda s: set(s))
    dn["voters"] = dn.person_id.map(cl2v)
    for k in donor_id:
        name, z = k.split("|")
        recs = dn[(dn.name_clean == name) & ((dn.zip == z) | (dn.zip == "") | (z == ""))]
        ids = set().union(*[v for v in recs.voters if isinstance(v, set)]) if len(recs) else set()
        if len(ids) == 1: nm_voter[k] = ids.pop()
    print("Name Match: donor keys linked to one voter:", len(nm_voter))
vb_id = vb.drop_duplicates("VOTER_ID").set_index("VOTER_ID") if "VOTER_ID" in vb else None
rows = []
for k, did in donor_id.items():
    name, z = k.split("|")
    r, how = None, "none"
    if k in nm_voter and vb_id is not None and nm_voter[k] in vb_id.index: r, how = vb_id.loc[nm_voter[k]], "namematch"
    elif z and nz_n.get((name, z), 0) == 1: r, how = nz_first.loc[(name, z)], "name+zip"
    elif n_n.get(name, 0) == 1: r, how = n_first.loc[name], "unique name"
    rule = ("name+zip" if z and nz_n.get((name, z), 0) == 1 else "unique name" if n_n.get(name, 0) == 1 else "none")
    rule_vid = (nz_first.loc[(name, z)].VOTER_ID if rule == "name+zip" else n_first.loc[name].VOTER_ID if rule == "unique name" else "")
    rows.append({"donor_id": did, "match": how, "rule_match": rule,
                 "agree_with_rule": (how == "namematch" and rule != "none" and rule_vid == nm_voter.get(k)),
                 "party": (PARTY.get(r.PARTY, "Other party") if r is not None else ""),
                 "age_bucket": (bucket(r.YOB) if r is not None else ""),
                 "homeowner": ("Homeowner" if r is not None and r.homeowner else "Not an owner at that address" if r is not None else "")})
DA = pd.DataFrame(rows); DA.to_csv(PRIV / f"donor-attributes{TAG}.csv", index=False)
# Hand-check list (D24), private: the cases where Name Match and the rules differ. It holds
# names, so it stays in data/private/ and is never staged.
rev = []
for k, did in donor_id.items():
    name, z = k.split("|")
    rule = ("name+zip" if z and nz_n.get((name, z), 0) == 1 else "unique name" if n_n.get(name, 0) == 1 else "none")
    rv = (nz_first.loc[(name, z)].VOTER_ID if rule == "name+zip" else n_first.loc[name].VOTER_ID if rule == "unique name" else "")
    nv = nm_voter.get(k, "")
    case = ("new link" if nv and rule == "none" else "rule link not confirmed" if rule != "none" and not nv
            else "different voter" if nv and rv != nv else "")
    if not case: continue
    vid = nv if nv in vb_id.index else rv if rv in vb_id.index else ""  # the voter shown is Name Match's when it has one
    v = vb_id.loc[vid] if vid else None
    rev.append({"donor_id": did, "case": case, "rule": rule, "donor_name": name, "donor_zip": z,
                "voter_name": "" if v is None else v.name_clean, "voter_zip": "" if v is None else v.zip5,
                "voter_yob": "" if v is None else v.YOB})
pd.DataFrame(rev).to_csv(PRIV / f"namematch{TAG}-review.csv", index=False)
print("donor matches:", DA.match.value_counts().to_dict(), "voters homeowner share", round(vb.homeowner.mean(), 3))
