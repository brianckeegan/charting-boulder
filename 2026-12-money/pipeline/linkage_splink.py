"""Trial: link 2026 donors to county voters with Splink, and with three added rules, using
addresses from other filings.

Splink (Ministry of Justice, https://github.com/moj-analytical-services/splink, MIT) gives each
donor-voter pair a match probability from how well the fields agree and how common each value is.
The city's filings have had no addresses since 2024. This trial borrows them: a donor takes every
address filed under the same name in the city's 2015-2023 filings and in the state's campaign
finance files (TRACER) from 2016 on.

Reads: BoulderPublicData's contributions (pipeline/finance_source.py); from the private
boulder-voter-data archive (path in BOULDER_VOTER_DATA), the city filings of 2015-2023, the TRACER
tables, and the ballot reports of 2015-2026; and data/private/donor-precinct-matches-2026.csv, the
donors and their matches from pipeline/donor_precincts.py; run that first.
Writes: output/splink-trial.csv (totals only), and in the ignored data/private/:
donor-splink-matches-2026.csv and splink-review.csv (cases to check by hand; names people).

The three added rules take Splink's most useful ideas and need no model. They are in
pipeline/donor_links.py, which also places the donors in Figure 11; this script is the test behind
that choice, and draws no figure. Its "name rules" are the ones Figure 11 used before.

Three groups of people are linked at once:
  - real: the 2026 donors;
  - known: 2015-2023 city donors whose filed street address and name both fit one voter on the 2026
    list. That city address is hidden from the model, so its answer can be checked;
  - placebo: people who gave to state campaigns in 2023-2026 from a ZIP code outside the county.
    Few should be on the county's voter list, so nearly every link is a wrong person. They run
    twice: with their addresses, and with none, as 4 in 10 real donors are.

This is a one-off trial, so its packages stay out of the shared environment. Make one anywhere
outside the repository (SPLINK_ENV is its path) and run from this folder; it takes about a minute:
  uv venv --python 3.12 "$SPLINK_ENV"
  uv pip install --python "$SPLINK_ENV/bin/python" splink==5.0.0 pandas pyarrow jellyfish
  "$SPLINK_ENV/bin/python" pipeline/linkage_splink.py
"""
import contextlib, io, json, logging, os, re, sys
from pathlib import Path
import jellyfish, numpy as np, pandas as pd, pyarrow as pa
import splink.comparison_level_library as cll, splink.comparison_library as cl
from splink import DuckDBAPI, Linker, SettingsCreator, block_on

sys.path.insert(0, str(Path(__file__).parent))
import donor_links, finance_source
from donor_links import MAX_NAMESAKES, person

ARCH = Path(os.environ.get("BOULDER_VOTER_DATA", "../../boulder-voter-data")).resolve()
PRIV = Path("data/private")
SEED = 20261230
N_PLACEBO = 3000
MIN_P = 0.90     # the least probability that counts as a link


def middle(first, mi=""):
    """The middle initial, from its own field or the second word of the first name; "" if none."""
    w = re.sub(r"[^a-z ]", " ", (first or "").lower()).split()
    m = re.sub(r"[^a-z]", "", (mi or "").lower())
    return m[:1] or (w[1][0] if len(w) > 1 else "")


# --- voters: everyone on the 2026 ballot report, with every address the county had for them
city_p = {f["properties"]["precinct"] for f in json.load(open("data/lookups/precincts.geojson"))["features"] if f["properties"]["in_city"]}
V = donor_links.load_voters(ARCH, city_p)
zips = V.RES_ZIP.str[:5].value_counts()
LOCAL = set(zips[zips >= 200].index)  # ZIP codes with 200 or more county voters

# --- the donors of 2026, and a nickname table read from BoulderPublicData's standardized names
with contextlib.redirect_stdout(io.StringIO()):
    C = finance_source.load("contributions")
NICK = donor_links.nickname_table(C)
std = lambda f: NICK.get(f, f)
L = donor_links.Links(V, NICK)
C = C[(C.is_organization != "True") & (C.is_anonymous != "True")]
rules = pd.read_csv(PRIV / "donor-precinct-matches-2026.csv", dtype=str).fillna("")
c26 = C[(C.election_year == "2026") & (C.is_from_candidate != "True")]
mids = {}
for f, l in zip(c26.contributor_first_name_as_filed, c26.contributor_last_name_as_filed):
    n = " ".join(person(f, l)); m = middle(f)
    if m: mids.setdefault(n, set()).add(m)
real = pd.DataFrame({"name": rules.name, "group": "real"})
real["own_mid"] = [sorted(mids.get(n, ())) for n in real.name]

# --- addresses by name: city filings 2015-2023 and TRACER 2016 on
A = donor_links.filed_addresses(ARCH)
A["m"] = [middle(f, m) for f, m in zip(A["first"], A.mi)]

# --- known donors: a filed city street and a similar name fit exactly one voter
k = A[(A.src == "city") & (A.street != "")][["nm", "street"]].drop_duplicates()
k[["f", "l"]] = k.nm.str.split(" ", n=1, expand=True)
j = k.merge(V[["VOTER_ID", "first_name", "last_name", "streets"]].explode("streets").rename(columns={"streets": "street"}), on="street")
j = j[(j.l == j.last_name) & ((j.f == j.first_name) | (j.f.map(std) == j.first_name.map(std))
      | np.array([jellyfish.jaro_winkler_similarity(a, b) >= 0.9 for a, b in zip(j.f, j.first_name)], dtype=bool))]
j = j.drop_duplicates(["nm", "VOTER_ID"]).drop_duplicates("nm", keep=False)
known = pd.DataFrame({"name": j.nm, "group": "known", "true_voter": j.VOTER_ID})

# --- placebo donors: recent state donors from outside the county
o = A[(A.src == "state") & (A.recent == True) & (A.zip5.str.len() == 5) & ~A.zip5.isin(LOCAL)]
o = o[["nm", "zip5"]].drop_duplicates().sort_values(["nm", "zip5"]).sample(N_PLACEBO * 2, random_state=SEED).drop_duplicates("nm")
o = o[~o.nm.isin(set(real.name))]
fresh = pd.DataFrame({"name": o.nm.iloc[N_PLACEBO:2 * N_PLACEBO], "group": "fresh"})  # only the rules see these
o = o.head(N_PLACEBO)
placebo = pd.DataFrame({"name": o.nm, "group": "placebo"})

D = pd.concat([real, known, placebo, placebo.assign(group="placebo, no address")], ignore_index=True)
D["own_mid"] = [x if isinstance(x, list) else [] for x in D.own_mid]
F = pd.concat([fresh, fresh.assign(group="fresh, no address")], ignore_index=True)
F["own_mid"] = [[] for _ in range(len(F))]
for t in (D, F): t[["first_name", "last_name"]] = t.name.str.split(" ", n=1, expand=True)


def pool(rows):
    g = rows.groupby("nm")
    return {n: (sorted(set(x.street) - {""}), sorted(set(x.zip5) - {""}), sorted(set(x.m) - {""})) for n, x in g}
names = {n for t in (D, F) for f, l in zip(t.first_name, t.last_name) for n in (f"{f} {l}", f"{std(f)} {l}")}
A = A[A.nm.isin(names)]
full, state_only = pool(A), pool(A[A.src == "state"])


def add_addresses(T):
    """Give each row the streets, ZIP codes, and middle initials filed under its name."""
    cols = []
    for r in T.itertuples():
        # The known group sees state filings only: its city addresses are the answer key.
        src = state_only if r.group == "known" else {} if r.group.endswith("no address") else full
        got = [src[n] for n in {r.name, f"{std(r.first_name)} {r.last_name}"} if n in src]
        cols.append([sorted({x for g in got for x in g[i]}) for i in range(3)])
    T["streets"], T["zips"], T["pool_mid"] = zip(*cols)
for t in (D, F): add_addresses(t)
D["mids"] = [a or b for a, b in zip(D.own_mid, D.pool_mid)]
D["unique_id"] = [f"d{i}" for i in range(len(D))]


def shared(T, uid, voters):
    """Splink's input: both sides with the same columns."""
    t = pd.DataFrame({"unique_id": T[uid].astype(str), "first_name": T.first_name, "last_name": T.last_name})
    t["first_std"] = t.first_name.map(std); t["initial"] = t.first_name.str[:1]
    t["last_parts"] = [[w for w in l.split() if len(w) > 2] if " " in l else [l] for l in t.last_name]
    t["last_sound"] = [jellyfish.soundex(l) if l else "" for l in t.last_name]
    t["middle_name"] = T.middle_name if voters else ""
    t["mids"] = [[m[:1]] if m else [] for m in T.middle_name] if voters else list(T.mids)
    t["streets"] = [x if isinstance(x, list) else [] for x in T.streets]; t["zips"] = [x if isinstance(x, list) else [] for x in T.zips]
    t["local_zip"] = [any(z in LOCAL for z in x) for x in t.zips]
    s, ls = pa.string(), pa.list_(pa.string())
    return pa.Table.from_pandas(t, preserve_index=False, schema=pa.schema(
        [("unique_id", s), ("first_name", s), ("last_name", s), ("first_std", s), ("initial", s), ("last_parts", ls), ("last_sound", s),
         ("middle_name", s), ("mids", ls), ("streets", ls), ("zips", ls), ("local_zip", pa.bool_())]))


# --- the model. Donors sort before voters ("a_donors" < "b_voters"), so _l is the donor.
first = cl.CustomComparison(output_column_name="first_name", comparison_levels=[
    cll.NullLevel("first_name"),
    cll.ExactMatchLevel("first_name").configure(tf_adjustment_column="first_name"),
    cll.CustomLevel("first_std_l = first_std_r", "same after nicknames"),
    cll.CustomLevel("middle_name_r = first_name_l and length(first_name_l) > 1", "goes by middle name"),
    cll.JaroWinklerLevel("first_name", 0.9),
    cll.CustomLevel("initial_l = initial_r and least(length(first_name_l), length(first_name_r)) = 1", "initial only"),
    cll.ElseLevel()])
last = cl.CustomComparison(output_column_name="last_name", comparison_levels=[
    cll.NullLevel("last_name"),
    cll.ExactMatchLevel("last_name").configure(tf_adjustment_column="last_name"),
    cll.CustomLevel("list_has_any(last_parts_l, last_parts_r)", "one part of a double name"),
    cll.JaroWinklerLevel("last_name", 0.93),
    cll.ElseLevel()])
mid = cl.CustomComparison(output_column_name="mids", comparison_levels=[
    cll.CustomLevel("len(mids_l) = 0 or len(mids_r) = 0", "no middle initial").configure(is_null_level=True),
    cll.CustomLevel("list_has_any(mids_l, mids_r)", "same middle initial"), cll.ElseLevel()])
addr = cl.CustomComparison(output_column_name="address", comparison_levels=[
    cll.CustomLevel("len(zips_l) = 0", "no address filed").configure(is_null_level=True),
    cll.CustomLevel("list_has_any(streets_l, streets_r)", "same street address"),
    cll.CustomLevel("list_has_any(zips_l, zips_r)", "same ZIP code"),
    cll.CustomLevel("local_zip_l", "another ZIP code in the county"), cll.ElseLevel()])
settings = SettingsCreator(link_type="link_only", comparisons=[first, last, mid, addr], retain_intermediate_calculation_columns=True,
    blocking_rules_to_generate_predictions=[block_on("last_name", "initial"), block_on("last_name", "first_std"),
        "l.last_name = r.last_name and l.first_name = r.middle_name", block_on("last_sound", "first_std"),
        block_on("last_parts", "first_std", arrays_to_explode=["last_parts"]), block_on("streets", "first_std", arrays_to_explode=["streets"])])
logging.getLogger("splink").setLevel(logging.ERROR)


def linker_for(donors):
    db = DuckDBAPI()
    return Linker([db.register(shared(donors, "unique_id", False), dataset_display_name="a_donors"),
                   db.register(shared(V, "VOTER_ID", True), dataset_display_name="b_voters")], settings, log_level=40)


# Train on the real donors alone, then score all three groups with the saved model.
R = D[D.group == "real"]
lk = linker_for(R)
lk.training.estimate_probability_two_random_records_match(
    [block_on("last_name", "first_std"), block_on("streets", "first_std", arrays_to_explode=["streets"])], recall=0.9)
lk.training.estimate_u_using_random_sampling(max_pairs=2e7, seed=SEED)
# Each pass holds some fields equal and learns how often the others agree for true matches.
for rule in ("l.last_name = r.last_name and l.first_std = r.first_std",                # learns address, middle initial
             "l.last_name = r.last_name and list_has_any(l.streets, r.streets)",       # learns first name, middle initial
             "l.first_std = r.first_std and list_has_any(l.streets, r.streets)"):      # learns last name, middle initial
    lk.training.estimate_parameters_using_expectation_maximisation(rule)
model = lk.misc.save_model_to_json()
for c in model["comparisons"]:
    print(c["output_column_name"])
    for x in c["comparison_levels"]:
        if not x.get("is_null_level"): print(f"   {x['label_for_charts'][:45]:45s} m={x.get('m_probability')} u={x.get('u_probability')}")
print("prior", model["probability_two_random_records_match"], "x voters =", round(model["probability_two_random_records_match"] * len(V), 3))
if "--train-only" in sys.argv: raise SystemExit
settings = model
P = linker_for(D).inference.predict(threshold_match_weight=-15).as_pandas_dataframe()
P = P[P.gamma_first_name > 0].copy()  # first names must agree somehow, or a spouse at the address would link

# --- from pair scores to donors. Splink scores each pair alone; a donor is at most one voter, so the
# pairs of one donor share one probability with "not on the list". The share of real donors on the
# list (pi) is the value that agrees with the average it implies.
lam = model["probability_two_random_records_match"]
P["factor"] = 2.0 ** (P.match_weight - np.log2(lam / (1 - lam)))
D = D.set_index("unique_id"); P["group"] = P.unique_id_l.map(D.group)


def probability(pairs, pi):
    w = pi / len(V) * pairs.factor
    return w / ((1 - pi) + w.groupby(pairs.unique_id_l).transform("sum"))
pi, pr = 0.7, P[P.group == "real"]
for _ in range(500):
    new = probability(pr, pi).sum() / len(real)
    if abs(new - pi) < 1e-6: break
    pi = new
P["p"] = probability(P, pi)
best = P.sort_values(["p", "unique_id_r"], ascending=[False, True]).drop_duplicates("unique_id_l").set_index("unique_id_l")
D["p"] = best.p; D["p"] = D.p.fillna(0.0)
D["voter"] = best.unique_id_r; D["voter"] = D.voter.fillna("")
LEVEL = {3: "same street address", 2: "same ZIP code", 1: "another ZIP code in the county", 0: "only addresses outside the county", -1: "no address filed"}
D["address"] = best.gamma_address.map(LEVEL); D["has_address"] = [bool(z) for z in D.zips]

# --- the name rules, and the name rules plus three (pipeline/donor_links.py), for every group
std_name = dict(zip(rules.name, rules.name_std))
for t in (D, F):
    t["rule"] = [L.by_name(n, std_name.get(n)) for n in t.name]
    t["three"] = [L.place(d.name, d.streets, d.zips, std_name.get(d.name))[0] for d in t.itertuples()]
VI = V.set_index("VOTER_ID")
D["splink"] = D.voter.where(D.p >= MIN_P, "")
METHODS = {"name rules": "rule", "name rules + three": "three", "splink": "splink"}
precinct = VI.PRECINCT
r = D[D.group == "real"].copy()
mapped = rules.set_index("name").precinct  # Figure 11's placement
gap = int((r.three.map(precinct).fillna("").values != mapped.reindex(r.name).values).sum())
assert gap == 0, f"{gap} donors placed differently from donor_precincts.py"

# --- totals: one column for each method
rows = []
def add(test, measure, values): rows.append({"test": test, "measure": measure, **dict(zip(METHODS, values))})
M = list(METHODS.values())
few = lambda n: int(n) if n == 0 or n >= 10 else "under 10"
add("2026 donors", "donors", [len(r)] * 3)
add("2026 donors", "linked", [int((r[m] != "").sum()) for m in M])
add("2026 donors", "linked to the same voter as the name rules", [few(((r[m] != "") & (r[m] == r.rule)).sum()) for m in M])
add("2026 donors", "linked to the same voter as Splink", [few(((r[m] != "") & (r[m] == r.splink)).sum()) for m in M])
add("2026 donors", "links Splink gives a probability under 0.5", [few(((r[m] != "") & ((r.p < 0.5) | (r.voter != r[m]))).sum()) for m in M])
add("2026 donors", "share on the voter list, estimated by Splink's model", ["", "", round(pi, 3)])
kn = D[D.group == "known"]
add("known donors", "donors", [len(kn)] * 3)
add("known donors", "linked to the right voter", [int((kn[m] == kn.true_voter).sum()) for m in M])
add("known donors", "linked to another voter", [few(((kn[m] != "") & (kn[m] != kn.true_voter)).sum()) for m in M])
# An outsider with a county voter's street address on file may really be that voter: left out.
at_home = lambda t: {d.name for d in t.itertuples() if L.at_address(d.name, d.streets)}
moved = at_home(D[D.group == "placebo"]) | set(D[(D.group == "placebo") & (D.address == "same street address") & (D.p >= 0.5)].name)
moved_fresh = at_home(F[F.group == "fresh"])
rate = {}
for g, t, gone, label in (("placebo", D, moved, "outsiders, address on file"), ("placebo, no address", D, moved, "outsiders, no address"),
                          ("fresh", F, moved_fresh, "fresh outsiders, address on file"), ("fresh, no address", F, moved_fresh, "fresh outsiders, no address")):
    d = t[(t.group == g) & ~t.name.isin(gone)]
    rate[g] = [(d[m] != "").mean() if m in d else None for m in M]
    add(label, "people with no filed address that fits a county voter", [len(d) if x is not None else "" for x in rate[g]])
    add(label, "linked (wrongly) to a county voter", ["" if x is None else f"{x:.1%}" for x in rate[g]])
# Real donors not on the list, by whether an address is on file, times the outsiders' rate of wrong links.
p_on = pr.assign(p=P.p).groupby("unique_id_l").p.sum().reindex(r.index).fillna(0)
off = (1 - p_on).groupby(r.has_address).sum()
wrong = [off[True] * a + off[False] * b for a, b in zip(rate["placebo"], rate["placebo, no address"])]
add("2026 donors", "estimated links to an outsider's namesake (from the outsiders' rates)", [int(round(x, -1)) if x >= 10 else "under 10" for x in wrong])

# --- what Figure 11 would show with each method's links
T = {}
gifts = pd.read_csv(PRIV / "donor-precinct-matches-2026.csv").set_index("name")
for m in M:
    t = pd.DataFrame({"precinct": r[m].map(precinct).fillna("").values}, index=r.name).join(gifts[["dollars", "supports_bp"]])
    t = t[t.precinct.isin(city_p)]
    T[m] = t.groupby("precinct").agg(donors=("dollars", "size"), dollars=("dollars", "sum"), bp=("supports_bp", "sum")).reindex(sorted(city_p)).fillna(0)
sh = pd.DataFrame({m: (100 * T[m].bp / T[m].donors)[T[m].donors >= 10] for m in M})
add("Figure 11", "donors placed in city precincts", [int(T[m].donors.sum()) for m in M])
add("Figure 11", "precincts with 10 or more donors", [int((T[m].donors >= 10).sum()) for m in M])
add("Figure 11", "share to a Boulder Progressives pick, lowest and highest precinct (%)", [f"{sh[m].min():.0f} to {sh[m].max():.0f}" for m in M])
add("Figure 11", "share to a Boulder Progressives pick, all placed donors (%)", [round(100 * T[m].bp.sum() / T[m].donors.sum(), 1) for m in M])
add("Figure 11", "donors by precinct, correlation with the name rules' map", ["", *[round(T[m].donors.corr(T["rule"].donors), 3) for m in M[1:]]])
add("Figure 11", "share by precinct, correlation with the name rules' map", ["", *[round(sh[m].corr(sh.rule), 3) for m in M[1:]]])
add("Figure 11", "median change in a precinct's share (points)", ["", *[round((sh[m] - sh.rule).abs().median(), 1) for m in M[1:]]])
add("Figure 11", "largest change in a precinct's share (points)", ["", *[round((sh[m] - sh.rule).abs().max(), 1) for m in M[1:]]])
O = pd.DataFrame(rows); O.to_csv("output/splink-trial.csv", index=False)
print(O.to_string(index=False))
print("other cutoffs (2026 donors linked | known right, wrong | outsiders wrongly linked: with, without address)")
q = D[~D.name.isin(moved)]
def line(label, v):
    print(f"  {label}: {((v != '') & (D.group == 'real')).sum()} | {(v == D.true_voter).sum()}, {((v != '') & (D.group == 'known') & (v != D.true_voter)).sum()} | "
          + ", ".join(f"{(v[q.index][q.group == g] != '').mean():.1%}" for g in ("placebo", "placebo, no address")))
for t in (0.5, 0.8, 0.9, 0.95, 0.99): line(f"Splink {t}", D.voter.where(D.p >= t, ""))
for t in (0.1, 0.2, 0.3, 0.5, 1): line(f"three rules, {t}", pd.Series([L.place(d.name, d.streets, d.zips, std_name.get(d.name), t)[0] for d in D.itertuples()], index=D.index))

# --- private files: every match, and the cases to check by hand
r["name_rules_voter"], r["three_rules_voter"], r["splink_voter"] = r.rule, r.three, r.voter
r[["name", "name_rules_voter", "three_rules_voter", "splink_voter", "p", "address"]].to_csv(PRIV / "donor-splink-matches-2026.csv", index=False)
addr_of = A.groupby("nm").apply(lambda x: "; ".join(sorted({f"{a} {z}".strip() for a, z in zip(x.addr, x.zip5)})[:6]), include_groups=False)
def describe(v): return "" if v not in VI.index else f"{VI.name[v]} (middle {VI.middle_name[v] or 'none'}): {VI.RES_ADDRESS[v]} {VI.RES_ZIP[v]}"
case = np.select([(r.rule != "") & (r.p >= MIN_P) & (r.voter != r.rule), (r.rule != "") & ((r.p < 0.5) | (r.voter != r.rule)), (r.rule == "") & (r.p >= MIN_P),
                  (r.rule != "") & (r.p < MIN_P), r.three != r.splink],
                 ["1 methods pick different voters", "2 name-rule link looks doubtful", "3 new link from Splink", "4 name-rule link, some doubt",
                  "5 only the three rules and Splink differ"], "")
r["case"] = case; w = r[r.case != ""].sort_values(["case", "p", "name"])
review = pd.DataFrame({"case": w.case, "donor": w.name, "donor_middle_initials": w.mids.map(", ".join), "addresses_filed_under_that_name": w.name.map(addr_of).fillna("none"),
              "name_rules_voter": w.rule.map(describe), "splink_voter": w.voter.map(describe), "splink_probability": w.p.round(3), "address_evidence": w.address,
              "linked_by_three_rules": np.where(w.three == "", "no", np.where(w.three == w.rule, "yes, the name rules' voter", "yes, Splink's voter")), "same_person_yes_no": ""})
assert w.three.isin(["", *w.rule, *w.voter]).all() and ((w.three == "") | (w.three == w.rule) | (w.three == w.voter)).all()
# Keep any answers already written in the list.
OUT = PRIV / "splink-review.csv"
if OUT.exists():
    old = pd.read_csv(OUT, dtype=str).fillna("").set_index("donor").same_person_yes_no
    review["same_person_yes_no"] = review.donor.map(old).fillna("")
review.to_csv(OUT, index=False)
print("cases to check by hand:", len(w)); print(review.case.value_counts().sort_index().to_string())
print("three rules agree with Splink, by case:"); print(pd.crosstab(w.case, w.three == w.splink).to_string())
