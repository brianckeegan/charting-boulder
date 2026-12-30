"""Links donors to county voters by name and filed address. A module, not a script:
donor_precincts.py uses it to place donors in Figure 11, and linkage_splink.py to test the rules.

The rules, for one donor:
  Name rules: take the only voter with the donor's cleaned first and last name, in four tries:
  the name as filed, among county voters, then among City of Boulder voters; then the same with
  BoulderPublicData's standardized first name (Jim -> James).
  Three added rules:
    1. drop a link that rests on a name alone when the name is common: more than MAX_NAMESAKES
       voters would have it by chance (first name's share of voters x last name's share x voters);
    2. drop a link when the donor has addresses on file and none fits the voter's street or ZIP code;
    3. link a donor the name rules left out when exactly one voter by that name has lived at a street
       address the donor filed.

City filings have had no addresses since 2024. A donor's addresses are those filed under the same
name in the city's 2015-2023 filings and in the state's campaign finance files (TRACER) from 2016
on. Two people with one name share them, a limit of the method. A voter's addresses are those on
the ballot reports of 2015 to 2026.

Reads the private boulder-voter-data archive (its path is passed in): ballot reports, city filings, and the
TRACER tables, which are Parquet files and need pyarrow. Writes nothing.
"""
import re
import pandas as pd
from retrieval_keys import clean_name

MAX_NAMESAKES = 0.2
YEARS = ["2015-coordinated", "2017-coordinated", "2019-coordinated", "2021-coordinated", "2022-general",
         "2023-coordinated", "2024-general", "2026-general"]
UNIT = re.compile(r"\b(APT|UNIT|STE|SUITE|SPC|LOT|BLDG|TRLR)\b.*$|#.*$")


def person(first, last):
    """(first word of the first name, last name) as clean_name gives them; ("", "") for an organization."""
    f, l, org = clean_name(first or "", last or "")
    return ("", "") if org or not f or not l else (f, l)


def street(s):
    """House number and the next two words of a street address ("1234 N BROADWAY"); "" for a PO box."""
    w = re.sub(r"[^A-Z0-9 ]", " ", UNIT.sub("", (s or "").upper())).split()[:3]
    return " ".join(w) if len(w) == 3 and w[0].isdigit() else ""


def nickname_table(contributions):
    """Filed first name -> standardized first name (jim -> james), from BoulderPublicData's contributions."""
    C = contributions[(contributions.is_organization != "True") & (contributions.is_anonymous != "True")]
    pairs = {(person(a, "x")[0], person(b, "x")[0]) for a, b in zip(C.contributor_first_name_as_filed, C.contributor_first_name_std)}
    return {a: b for a, b in sorted(pairs) if a and b and a != b}


def load_voters(arch, city_precincts):
    """Everyone on the 2026 ballot report, one row each, with every street and ZIP code the county had for them."""
    frames = []
    for y in YEARS:
        f = arch / "ballot-reports" / f"{y}.txt.gz"
        # The 2015 and 2017 reports are comma-separated; the rest use "|".
        pipe = "|" in pd.read_csv(f, nrows=0, sep="\t", encoding="latin-1").columns[0]
        cols = ["VOTER_ID", "RES_ADDRESS", "RES_ZIP"] + (["FIRST_NAME", "MIDDLE_NAME", "LAST_NAME", "PRECINCT"] if y == YEARS[-1] else [])
        frames.append(pd.read_csv(f, sep="|" if pipe else ",", dtype=str, encoding="latin-1", quoting=3 if pipe else 0, usecols=cols).fillna(""))
    v26 = frames[-1].drop_duplicates("VOTER_ID").copy()
    hist = pd.concat([x[["VOTER_ID", "RES_ADDRESS", "RES_ZIP"]] for x in frames]).drop_duplicates()
    hist = hist[hist.VOTER_ID.isin(set(v26.VOTER_ID))].copy()
    hist["street"] = hist.RES_ADDRESS.map(street); hist["zip5"] = hist.RES_ZIP.str[:5]
    lists = hist.groupby("VOTER_ID").agg(streets=("street", lambda s: sorted(set(s) - {""})), zips=("zip5", lambda s: sorted(set(s) - {""})))
    nm = [person(f, l) for f, l in zip(v26.FIRST_NAME, v26.LAST_NAME)]
    # A voter whose name reads like an organization's ("Bank", "Church") keeps the plain name.
    v26["first_name"] = [a or re.sub(r"[^a-z]", "", f.lower()) for (a, _), f in zip(nm, v26.FIRST_NAME)]
    v26["last_name"] = [b or re.sub(r"[^a-z ]", "", l.lower()) for (_, b), l in zip(nm, v26.LAST_NAME)]
    v26["middle_name"] = v26.MIDDLE_NAME.str.lower().str.replace(r"[^a-z]", "", regex=True)
    v26["name"] = v26.first_name + " " + v26.last_name
    v26["in_city"] = v26.PRECINCT.isin(city_precincts)
    return v26.merge(lists, left_on="VOTER_ID", right_index=True, how="left")


def filed_addresses(arch):
    """One row per name and address in the city's 2015-2023 filings and TRACER from 2016 on."""
    try:
        import pyarrow  # noqa: F401
    except ImportError:
        raise SystemExit("The donor-to-voter match reads Parquet files and needs pyarrow: run it with "
                         "`uv run --group money --with pyarrow==27.0.0 python pipeline/donor_precincts.py`.")
    names = {"LastName": "last", "FirstName": "first", "Street": "addr", "Zip": "zip"}
    city = pd.concat([pd.read_csv(arch / f"contributions/city/{y}.csv.gz", dtype=str, usecols=list(names)) for y in range(2015, 2024)])
    city = city.rename(columns=names).fillna("").drop_duplicates().assign(src="city", mi="", recent=False)
    parts = []
    for f in sorted((arch / "contributions/state/parquet").glob("[0-9][0-9][0-9][0-9].parquet")):
        if int(f.stem) < 2016: continue
        x = pd.read_parquet(f, columns=["first_name", "last_name", "address1", "zip", "mi"])
        x.columns = ["first", "last", "addr", "zip", "mi"]
        x = x[x["first"].notna() & x["last"].notna() & x.addr.notna()].astype(object).fillna("")
        parts.append(x[x.addr != ""].drop_duplicates().assign(src="state", recent=int(f.stem) >= 2023))
    state = pd.concat(parts).drop_duplicates()
    A = pd.concat([city, state], ignore_index=True)
    u = A[["first", "last"]].drop_duplicates().copy()
    u["nm"] = [" ".join(person(f, l)).strip() for f, l in zip(u["first"], u["last"])]
    A = A.merge(u, on=["first", "last"])
    A = A[A.nm != ""].copy()
    a = A[["addr"]].drop_duplicates().copy(); a["street"] = a.addr.map(street)
    A = A.merge(a, on="addr"); A["zip5"] = A.zip.str[:5]
    return A


class Links:
    """The rules, for a voter table from load_voters() and a nickname table."""

    def __init__(self, V, nicknames):
        self.nick, self.n = nicknames, len(V)
        self.unique = [(lab, x.drop_duplicates("name", keep=False).set_index("name").VOTER_ID.to_dict())
                       for lab, x in (("county", V), ("city", V[V.in_city]))]
        self.first, self.last = V.first_name.value_counts().to_dict(), V.last_name.value_counts().to_dict()
        self.voter_name = dict(zip(V.VOTER_ID, zip(V.first_name, V.last_name)))
        self.places = dict(zip(V.VOTER_ID, zip(map(set, V.streets), map(set, V.zips))))
        self.same_name = V.groupby("name").VOTER_ID.agg(list).to_dict()

    def std_name(self, name):
        f, l = name.split(" ", 1)
        return f"{self.nick.get(f, f)} {l}"

    def by_name(self, name, name_std=None):
        """The name rules: the voter id, or "" if no try finds exactly one voter."""
        for key in (name, name_std or self.std_name(name)):
            for _, t in self.unique:
                if key in t: return t[key]
        return ""

    def namesakes(self, voter):
        """How many voters would have this voter's name by chance."""
        f, l = self.voter_name[voter]
        return self.first[f] * self.last[l] / self.n

    def at_address(self, name, streets):
        """Voters by this name, or its standardized form, who have lived at one of these streets."""
        for key in (name, self.std_name(name)):
            at = [v for v in self.same_name.get(key, []) if self.places[v][0] & set(streets)]
            if at: return at
        return []

    def place(self, name, streets, zips, name_std=None, limit=MAX_NAMESAKES):
        """(voter id or "", how) under the name rules plus the three added rules."""
        v = self.by_name(name, name_std)
        if v:
            if set(streets) & self.places[v][0]: return v, "linked: unique name, same street address"
            if zips and not set(zips) & self.places[v][1]: return "", "not linked: no filed address fits the voter"
            if self.namesakes(v) > limit: return "", "not linked: common name, no street address to confirm it"
            return v, "linked: unique name, same ZIP code" if zips else "linked: unique and uncommon name, no address filed"
        at = self.at_address(name, streets)
        if len(at) == 1: return at[0], "linked: filed street address picks one voter"
        known = name in self.same_name or (name_std or self.std_name(name)) in self.same_name
        return "", "not linked: several voters by that name" if known else "not linked: no voter by that name"


def address_book(A):
    """{name: (streets, ZIP codes)} from filed_addresses()."""
    return {n: (sorted(set(x.street) - {""}), sorted(set(x.zip5) - {""})) for n, x in A.groupby("nm")}
