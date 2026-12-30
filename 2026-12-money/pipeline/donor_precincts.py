"""Where the 2026 donors live: donors matched to the county voter file by name and filed address,
mapped by City of Boulder precinct (Figure 11).

Reads: BoulderPublicData's 2026 contributions and committee crosswalk (pipeline/finance_source.py),
data/processed/donor-campaign-edges.csv and campaigns.csv, data/lookups/bp-measures-2026.csv,
a copy of Part 2's precinct shapes (data/lookups/precincts.geojson), and, from the private
boulder-voter-data archive (path in BOULDER_VOTER_DATA), the ballot reports, the city's 2015-2023
filings, and the state's campaign finance files.
Writes: data/processed/donors-by-precinct-2026.csv and donors-by-precinct-2026-summary.csv,
output/donor-count-reconciliation.csv, output/donor-precincts-pinned.json, Figure 11
(fig11-donors-by-precinct-2026) and its Datawrapper table, and the private, ignored
data/private/donor-precinct-matches-2026.csv.

Run from the folder: python pipeline/donor_precincts.py
Without the private archive (as in a public copy), the match is skipped and the map section
draws Figure 11 from the committed precinct totals. The map section is what money.ipynb shows;
it reads only data/processed/ and Part 2's precinct shapes. With the archive, the match also needs
pyarrow, which the shared environment leaves out (from the repository root):
  cd 2026-12-money && uv run --group money --with pyarrow==27.0.0 python pipeline/donor_precincts.py

The match, private: each 2026 donor (a person who gave to a 2026 city campaign) is matched to
the 2026 ballot report, the county's list of voters sent a ballot, by the rules in
pipeline/donor_links.py. A donor is linked to the only voter with that name, unless an address
filed under the name points elsewhere or the name is too common to trust without an address; a
filed street address can also pick one voter among several. The voter's precinct places the donor.
pipeline/linkage_splink.py tests these rules. The donor-to-voter table names people, so it is
written only to the ignored data/private/; data/processed/ gets precinct totals.
"""
# %% [donor-precinct-match]
import io, contextlib, json, os, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent) if "__file__" in globals() else "pipeline")
import donor_links, finance_source
from retrieval_keys import clean_name

ARCH = Path(os.environ.get("BOULDER_VOTER_DATA", "../../boulder-voter-data")).resolve()
PROC, PRIV = Path("data/processed"), Path("data/private")
PRECINCTS = Path("data/lookups/precincts.geojson")  # a copy of Part 2's shapes; in_city marks the city's 60
# Without the private voter archive (a public clone), skip the match: the map below reads the
# precinct totals committed in data/processed/.
if not (ARCH / "ballot-reports" / "2026-general.txt.gz").exists():
    print("No voter archive here: the donor-to-voter match is skipped; the map reads data/processed/.")
else:
    C = finance_source.load("contributions")
    C = C[(C.election_year == "2026") & (C.is_organization != "True") & (C.is_anonymous != "True")
          & (C.is_from_candidate != "True") & C.contribution_type.isin(["Monetary", "In-Kind"])].copy()
    C["amount"] = pd.to_numeric(C.amount, errors="coerce").fillna(0.0)
    C = C[C.amount > 0]
    cl = [clean_name(f, l) for f, l in zip(C.contributor_first_name_as_filed, C.contributor_last_name_as_filed)]
    C["name"] = [f"{f} {l}".strip() for f, l, _ in cl]
    std = [clean_name(f, l) for f, l in zip(C.contributor_first_name_std, C.contributor_last_name_std)]
    C["name_std"] = [f"{f} {l}".strip() for f, l, _ in std]
    one_word = C[~C.name.str.contains(" ")]
    C = C[C.name.str.contains(" ")]  # a first and a last name

    # Reconciliation with Section 1.6's donor count. That count is the donors in the
    # network's edge list: gifts to candidate and ballot-measure committees only. This map counts
    # gifts to any city committee, slate committees included, but
    # needs a first and a last name. The difference is computed here, not described from memory.
    EDGE_TYPES = {"Official Candidate Committee", "Issue Committee", "Ballot Measure Committee"}
    E26 = pd.read_csv(PROC / "donor-campaign-edges.csv").query("year == 2026")
    edge_names = set(C[C.committee_type.isin(EDGE_TYPES)].name) | set(one_word[one_word.committee_type.isin(EDGE_TYPES)].name)
    assert len(edge_names) == E26.donor_id.nunique(), (len(edge_names), E26.donor_id.nunique())
    map_names = set(C.name)
    recon = pd.Series({"donors in the edge list (Section 1.6)": len(edge_names),
                       "donors on this map's list": len(map_names),
                       "on both": len(edge_names & map_names),
                       "map only: gave only to slate committees": len(map_names - edge_names),
                       "edge list only: a one-word name, which cannot be matched to a voter": len(edge_names - map_names)})
    recon.to_csv("output/donor-count-reconciliation.csv", header=["donors"])
    print(recon.to_string())

    # Which gifts support a Boulder Progressives pick: its council and mayoral candidates (Part 1's
    # campaigns.csv), its own slate committee, and committees backing a measure it endorsed yes, per
    # BoulderPublicData's committee crosswalk (data/lookups/bp-measures-2026.csv). In 2026 that
    # means the committees for 2J and 2L; the committee against 2K opposed one. (Independent-
    # expenditure committees report no gifts, so they add no donors here.)
    with contextlib.redirect_stdout(io.StringIO()):
        XW = finance_source.load("committee-crosswalk")
    XW = XW[XW.election_year == "2026"]
    camp = pd.read_csv(PROC / "campaigns.csv")
    bp_cands = set(camp[(camp.year == 2026) & camp.endorsed_by.fillna("").str.contains("BP")].candidate_sov)
    bp_yes = set(pd.read_csv("data/lookups/bp-measures-2026.csv").query("position == 'yes'").measure.astype(str))
    bp_committees = set(XW[(XW.target_kind == "candidate") & XW.candidate_name_ballot.isin(bp_cands)].committee_number) | \
        set(XW[(XW.target_kind == "measure") & XW.measure.isin(bp_yes) & (XW.side == "support")].committee_number) | \
        set(C[C.committee_name.str.contains("Boulder Progressives") & (C.committee_type == "Unofficial Candidate Committee")].committee_number)
    C["supports_bp"] = C.committee_number.isin(bp_committees)

    # The voter file and the addresses filed under each donor's name (pipeline/donor_links.py).
    shapes = json.load(open(PRECINCTS))["features"]
    city_precincts = {f["properties"]["precinct"] for f in shapes if f["properties"]["in_city"]}
    vb = donor_links.load_voters(ARCH, city_precincts)
    with contextlib.redirect_stdout(io.StringIO()):
        links = donor_links.Links(vb, donor_links.nickname_table(finance_source.load("contributions")))

    donors = C.groupby("name").agg(name_std=("name_std", "first"), gifts=("amount", "size"), dollars=("amount", "sum"),
                                   supports_bp=("supports_bp", "max")).reset_index()
    filed = donor_links.filed_addresses(ARCH)
    book = donor_links.address_book(filed[filed.nm.isin(set(donors.name) | set(donors.name.map(links.std_name)))])
    none = ((), ())
    precinct_of = vb.set_index("VOTER_ID").PRECINCT.to_dict()
    pl = []
    for r in donors.itertuples():
        found = [book.get(n, none) for n in {r.name, links.std_name(r.name)}]
        streets, zips = ({x for f in found for x in f[i]} for i in (0, 1))
        pl.append(links.place(r.name, streets, zips, r.name_std))
    donors["precinct"] = [precinct_of.get(v, "") for v, _ in pl]; donors["how"] = [h for _, h in pl]
    # The precinct by the name rules alone, kept for linkage_splink.py's comparison.
    donors["name_rules_precinct"] = [precinct_of.get(links.by_name(n, s), "") for n, s in zip(donors.name, donors.name_std)]
    donors["in_city"] = donors.precinct.isin(city_precincts)
    PRIV.mkdir(exist_ok=True)
    donors.to_csv(PRIV / "donor-precinct-matches-2026.csv", index=False)  # names: never staged
    print(f"{len(donors):,} 2026 donors (people); matched {int((donors.precinct != '').sum()):,} "
          f"({(donors.precinct != '').mean():.1%}); in City of Boulder precincts {int(donors.in_city.sum()):,}")
    print(donors.how.value_counts().to_string())

    # Precinct totals, city precincts only; voters (sent a 2026 ballot) give a rate per 1,000.
    m = donors[donors.in_city]
    T = (m.groupby("precinct").agg(donors=("name", "size"), dollars=("dollars", "sum"),
                                   donors_supporting_bp=("supports_bp", "sum"))
         .reindex(sorted(city_precincts)).fillna(0))
    T["voters"] = vb[vb.in_city].groupby("PRECINCT").size().reindex(T.index).fillna(0).astype(int)
    T["donors_per_1000_voters"] = (1000 * T.donors / T.voters.replace(0, np.nan)).round(1)
    # A precinct with 1 to 9 placed donors shows "fewer than 10": its donor count, dollars, Boulder
    # Progressives count, rate, and share are blank, and the map draws it gray (the series' rule for
    # small groups, so a few donors cannot be singled out). A precinct with no donors shows 0.
    MIN_DONORS = 10
    T["share_supporting_bp"] = (100 * T.donors_supporting_bp / T.donors).round(1)
    T["fewer_than_10_donors"] = (T.donors > 0) & (T.donors < MIN_DONORS)
    T.loc[T.fewer_than_10_donors, ["donors", "dollars", "donors_supporting_bp", "donors_per_1000_voters",
                                   "share_supporting_bp"]] = np.nan
    T = T.astype({"donors": "Int64", "donors_supporting_bp": "Int64"}).round({"dollars": 0})
    T.rename_axis("precinct").to_csv(PROC / "donors-by-precinct-2026.csv")
    summary = pd.Series({"2026 donors (people)": len(donors), "matched to a voter": int((donors.precinct != "").sum()),
                         "in City of Boulder precincts": int(donors.in_city.sum()),
                         "in other Boulder County precincts": int(((donors.precinct != "") & ~donors.in_city).sum()),
                         "not matched": int((donors.precinct == "").sum()),
                         "not matched: no voter by that name": int((donors.how == "not linked: no voter by that name").sum()),
                         "not matched: several voters by that name": int((donors.how == "not linked: several voters by that name").sum()),
                         "not matched: one voter by that name, but the match is not reliable":
                             int(donors.how.isin(["not linked: no filed address fits the voter",
                                                  "not linked: common name, no street address to confirm it"]).sum())})
    summary.to_csv(PROC / "donors-by-precinct-2026-summary.csv", header=["donors"])
    print(summary.to_string())


# %% [donor-precinct-map]
# Figure 11: three maps of the city's 60 precincts, from the precinct totals above: the number of
# 2026 donors who live there, their total gifts to city campaigns, and the share of them who gave
# to a Boulder Progressives pick. Only donors matched to a voter are counted. The shapes
# are Part 2's GeoJSON, drawn with matplotlib alone (no GIS package needed).
import json
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon
from chartkit import datawrapper, frame, FILINGS
# Part 2's precinct shapes, copied into this folder so it runs on its own. Part 2
# (2027-01-place) writes the original; where that folder is present, the two must match, so a change to
# Part 2's shapes cannot leave this map on stale ones.
PRECINCTS = Path("data/lookups/precincts.geojson")
if not PRECINCTS.exists():
    raise SystemExit("Missing data/lookups/precincts.geojson: copy 2027-01-place/data/processed/precincts.geojson here.")
PART2 = Path("../2027-01-place/data/processed/precincts.geojson")
if PART2.exists() and PART2.read_bytes() != PRECINCTS.read_bytes():
    raise SystemExit("data/lookups/precincts.geojson differs from Part 2's: copy "
                     "2027-01-place/data/processed/precincts.geojson here again.")
T = pd.read_csv("data/processed/donors-by-precinct-2026.csv", dtype={"precinct": str}).set_index("precinct")
assert not ((T.donors > 0) & (T.donors < 10)).any()  # no published count of 1 to 9
S = pd.read_csv("data/processed/donors-by-precinct-2026-summary.csv", index_col=0).donors
feats = [f for f in json.load(open(PRECINCTS))["features"] if f["properties"]["in_city"]]


def rings(geom):
    """Outer rings of a Polygon or MultiPolygon, as lists of (lon, lat)."""
    polys = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
    return [poly[0] for poly in polys]


sh = T.share_supporting_bp.dropna()  # precincts with 10 or more placed donors
# Every number the figure's words cite, pinned so the text traces to a file.
pin = {"donors_2026": int(S["2026 donors (people)"]), "matched": int(S["matched to a voter"]),
       "in_city": int(S["in City of Boulder precincts"]),
       "share_supporting_bp_range": [float(sh.min()), float(sh.max())], "precincts_with_share": int(len(sh)),
       "donors_per_precinct_range": [int(T.donors.min()), int(T.donors.max())],
       "precincts_fewer_than_10_donors": int(T.fewer_than_10_donors.sum()),
       "donors_in_edge_list": int(pd.read_csv("output/donor-count-reconciliation.csv", index_col=0).donors.iloc[0]),
       "dollars_per_precinct_range": [float(T.dollars.min()), float(T.dollars.max())]}
json.dump(pin, open("output/donor-precincts-pinned.json", "w"), indent=1)
FIG11 = dict(title=(f"Boulder Progressives' picks drew {sh.min():.0f}% to {sh.max():.0f}% of a precinct's donors"),
             subtitle=("2026 donors to City of Boulder campaigns by the precinct where they are registered to vote: "
                       "number of donors, total given (dollars), and share who gave to a Boulder Progressives pick (%)"),
             source=FILINGS + "; Boulder County 2026 voter list; endorsing groups' published slates",
             notes=(f"People only. Donors are matched to the voter list by name and by addresses in past filings; "
                    f"doubtful matches are left out. {pin['in_city']:,} of {pin['donors_2026']:,} donors are placed in a city precinct. "
                    "A Boulder Progressives pick: its six council candidates, its mayoral candidate, its slate "
                    "committee, or the committees for 2J and 2L, measures it endorsed. A precinct with 1 to 9 placed donors "
                    f"is gray and its values are blank ({pin['precincts_fewer_than_10_donors']} precincts). "
                    f"This count of donors ({pin['donors_2026']:,}) is {pin['donors_2026'] - pin['donors_in_edge_list']} "
                    f"more than Figure 8's ({pin['donors_in_edge_list']:,}): it includes people who gave only to slate "
                    "committees."))
datawrapper(T.drop(columns="fewer_than_10_donors").rename(columns={"donors": "Donors", "dollars": "Total given ($)",
                              "donors_supporting_bp": "Donors to a Boulder Progressives pick",
                              "voters": "Voters sent a 2026 ballot", "donors_per_1000_voters": "Donors per 1,000 voters",
                              "share_supporting_bp": "Share to a Boulder Progressives pick (%)"}).rename_axis("Precinct"),
            "fig11-donors-by-precinct-2026", **FIG11)
fig, axes = plt.subplots(1, 3, figsize=(15, 6.2))
for ax, (col, cmap, label, fmt) in zip(axes, [("donors", "Purples", "Donors", "{:,.0f}"),
                                             ("dollars", "Purples", "Total given ($)", "${:,.0f}"),
                                             ("share_supporting_bp", "Blues", "Share to a Boulder Progressives pick (%)", "{:.0f}%")]):
    patches, vals = [], []
    for f in feats:
        v = T[col].get(f["properties"]["precinct"], np.nan)
        # One patch per outer ring; a MultiPolygon precinct repeats its value on each ring.
        for ring in rings(f["geometry"]):
            patches.append(Polygon(ring, closed=True)); vals.append(v)
    pc = PatchCollection(patches, cmap=plt.get_cmap(cmap).with_extremes(bad="#d9d9d9"), edgecolor="white", linewidth=0.4)
    pc.set_array(np.ma.masked_invalid(np.array(vals, dtype=float)))  # blank shares draw gray
    ax.add_collection(pc); ax.autoscale_view(); ax.set_aspect(1 / np.cos(np.radians(40.0)))
    cb = fig.colorbar(pc, ax=ax, shrink=0.6, format=plt.FuncFormatter(lambda v, _, f=fmt: f.format(v)))
    cb.set_label(label); ax.set_title(label, fontsize=10); ax.set_axis_off()
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color="#d9d9d9")], labels=["Fewer than 10 donors"],
              loc="lower left", fontsize=7, frameon=False)
frame(fig, **FIG11)
fig.savefig("output/fig11-donors-by-precinct-2026.png", dpi=200)
plt.close(fig)
