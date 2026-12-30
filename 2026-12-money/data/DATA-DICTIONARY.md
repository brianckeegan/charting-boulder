# Data dictionary

Every column of the tables in `data/processed/`, `data/lookups/`, and `data/manifest.csv`. The
meanings come from the code that writes each file, named under each heading. [`README.md`](README.md)
lists the files in one line each.

Types: **string** (text), **integer**, **number** (may have decimals), **boolean** (`True` or
`False`), and **date** (`YYYY-MM-DD`). A blank cell means the value does not apply or is not
known; the notes say which.

Shared conventions:

- A **campaign id** is `<year>|cand|<candidate>` for a candidate's committee, with the
  candidate's name as the city's finance app spells it, and `<year>|issue|<committee>` for any
  other committee (issue, ballot-measure, slate, or independent-expenditure), with the
  committee's name as filed.
- A **donor id** is `d` and 12 hex digits: a keyed hash of the donor's cleaned first and last
  name. The key is private, so the public filings cannot regenerate the ids. Donors are keyed
  by name alone in every year, because the public filings have no addresses: two people with
  one name share an id, and one person who files under two spellings has two.
- An **endorser id** is `e` and five digits for a person (a seeded shuffle of private archive
  ids) and `org:` and the organization's name, in lowercase with hyphens, for an organization.
- **Sides** are the two poles of Boulder's council races: `A` is PLAN-Boulder County and the
  groups aligned with it that year; `B` is Better Boulder, Boulder Progressives, and the groups
  aligned with them; `AB` is both; blank is neither.
- **Endorsing-group codes** on the network pages: `P` PLAN-Boulder County, `BP` Boulder
  Progressives, `BB` Better Boulder, joined with `+` for overlaps.
- Dollars are nominal, as filed, not adjusted for inflation.

## data/processed/

### campaigns.csv

Written by `pipeline/retrieval.py`. One row per campaign: a candidate's committee, or an issue
or ballot-measure committee, in one year, 2015 to 2026. Slate and independent-expenditure
committees are not campaigns here; they appear in `ledger-daily.csv`.

| Column | Type | Meaning |
|---|---|---|
| campaign_id | string | The campaign id (see conventions). |
| year | integer | Election year. |
| committee_type | string | The city's committee type: `Official Candidate Committee`, `Issue Committee`, or `Ballot Measure Committee`. |
| committee | string | The committee's name as filed. |
| committee_number | string | The city's committee number, such as `2015-OCC-008`. |
| candidate | string | The candidate as the finance app spells the name; blank for issue and ballot-measure committees. |
| kind | string | `candidate`, or `issue` for issue and ballot-measure committees. |
| n_donors | number | Donors with a network edge to the campaign that year (see `donor-campaign-edges.csv`). Written with a decimal point. |
| dollars_itemized | number | The dollars of those edge gifts. |
| candidate_sov | string | The candidate's name as the Statement of Votes spells it; the finance app's spelling when no ballot name matched. Blank for issue committees. |
| contest | string | `council` or `mayor`; blank for issue committees and for committees that match no one on the ballot. |
| votes | number | The candidate's votes: the total for council; for mayor, the final round, or round 1 for a candidate eliminated earlier. Blank where no vote count was found. |
| elected | boolean | Whether the candidate won. Written `TRUE`/`FALSE` for years from the archive and `True`/`False` for 2026; blank where unknown, and incomplete in some years. |
| side_won | boolean | Issue committees only: `True` when every measure the committee campaigned on went its way (it supported a measure that passed or opposed one that failed), from BoulderPublicData's committee crosswalk; `False` for a loss, mixed results, a measure that never qualified, or an unknown side; blank for candidates and for committees not in the crosswalk. The network pages fill a committee's diamond when this is `True`. |
| slate_side | string | The candidate's side (`A`, `B`, `AB`, or blank) from the two poles and the groups aligned with them that year. Blank for issue committees. |
| slate_side_two_poles | string | The same, from the two poles alone (PLAN-Boulder County; Better Boulder and Boulder Progressives). |
| slate_groups | string | Every endorsing group that picked the candidate that year, as group slugs joined with `;`. |
| endorsed_by | string | Which of PLAN-Boulder County, Boulder Progressives, and Better Boulder endorsed the candidate (`P`, `BP`, `BB`, joined with `+`); blank for none. |

### candidates-on-ballot.csv

Written by `pipeline/retrieval.py`. One row per city election and race: the number of
candidates on the ballot, from BoulderPublicData's Statements of Votes, whether or not each
filed a committee.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year (council years only). |
| race | string | `council` or `mayor`. Boulder has elected its mayor directly since 2023. |
| candidates | integer | Distinct candidates in that race. |

### donor-campaign-edges.csv

Written by `pipeline/retrieval.py`. One row per donor, campaign, and year: the edges of the
donor network. An edge is a person's monetary or in-kind gifts to a candidate, issue, or
ballot-measure committee. Gifts from organizations, anonymous gifts, candidates' own money,
loans, reimbursements, refunds, and gifts to slate or independent-expenditure committees are
not edges.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| donor_id | string | The donor id (see conventions). |
| campaign_id | string | The campaign id. |
| dollars | number | The donor's total to the campaign that year. The city caps this at \$100 for a candidate. |
| n_gifts | integer | The number of gifts in that total. |
| link_method | string | How donors were keyed: always `name only`. |

### donors.csv

Written by `pipeline/retrieval.py`. One row per donor id in `donor-campaign-edges.csv`.

| Column | Type | Meaning |
|---|---|---|
| donor_id | string | The donor id. |
| first_year | integer | The first year the donor gave. |
| last_year | integer | The last year the donor gave. |
| n_years | integer | The number of years with a gift. |
| n_campaigns | integer | The number of distinct campaigns the donor gave to, all years. |
| total_dollars | number | The donor's total, all years. |

### endorser-campaign-edges.csv

Written by `pipeline/retrieval.py`. One row per name listed on a candidate's endorsement page in
a year, for the years whose pages were captured. A name listed twice gives two rows. People are
pseudonymous; the page section a name appeared under is not written, because many sections are
headed by an endorser's own name.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| candidate_sov | string | The candidate whose page lists the endorser. |
| node_id | string | The endorser id (see conventions). |
| endorser_type | string | `person` or `organization`. |
| org_type | string | For an organization: `advocacy`, `business`, `coalition`, `environmental`, `labor`, `neighborhood`, `newspaper`, or `party`. Blank for people. |
| office_status_at_endorsement | string | For an endorser who has held public office, as the archive records it: `current` or `former` at the time of the endorsement. Blank otherwise. |
| held_boulder_council | boolean | The endorser has served on Boulder's city council or as mayor. |
| held_any_elected_office | boolean | The endorser has held any elected office. |
| served_board_commission | boolean | The endorser has served on a public board or commission. |

### endorser-nodes.csv

Written by `pipeline/retrieval.py`. One row per endorser id in `endorser-campaign-edges.csv`.

| Column | Type | Meaning |
|---|---|---|
| node_id | string | The endorser id. |
| endorser_type | string | `person` or `organization`. |
| org_type | string | For an organization, its type, as above. Blank for people. |
| held_boulder_council | boolean | True if any of the endorser's rows is true. |
| held_any_elected_office | boolean | True if any of the endorser's rows is true. |
| served_board_commission | boolean | True if any of the endorser's rows is true. |
| first_year | integer | The first year the endorser appears. |
| n_years | integer | The number of years the endorser appears. |
| n_candidates | integer | The number of distinct candidates the endorser endorsed, all years. |

### group-slates.csv

Written by `pipeline/retrieval.py`. One row per endorsing group's pick in a council or mayoral
race, from three sources: the groups' captured slate pages, the checked cells of published
comparison charts (2021 to 2025), and `data/lookups/slates-2026-supplement.csv`. When two
sources give the same pick, the first in that order is kept.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| group | string | The group's slug, such as `plan_boulder_county` or `boulder_progressives`. |
| contest | string | `council` or `mayor`. |
| choice | string | The candidate picked, as the source names them (the ballot name or the committee's name). |
| position | string | `endorse`, or `rank-1` and `rank-2` for a group that ranked its picks. |
| reported_by | string | Where the pick was reported, such as a newspaper, a group's own page, or a comparison chart. Blank for most picks read from captured pages. |
| source | string | `parsed` (read from a captured slate page, not checked by hand), `reference` (a checked chart cell), or `owner_supplied` (the 2026 lookup). |

### group-alignment.csv

Written by `pipeline/retrieval.py`. One row per endorsing group and year, for groups other than
the two poles that have a bloc. Each is aligned to a side from its own picks: the side where all
of its pole-labelled picks fall.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| group | string | The group's slug. |
| bloc | string | The group's usual side from the archive's list of groups: `A` (growth-skeptic) or `B` (progressive). |
| picks | integer | The group's picks that year. |
| picks_pole_A | integer | Of those, picks endorsed by side A's pole alone. |
| picks_pole_B | integer | Of those, picks endorsed by side B's pole alone. |
| alignment | string | `A` or `B`; blank when the group's picks fell on both sides, so it labels no one that year. |
| basis | string | `own picks`, or `bloc` when the group had no pole-labelled pick and falls back to its bloc. |

### ledger-daily.csv

Written by `pipeline/retrieval.py`. Every contribution and expenditure of every city committee,
2015 to 2026, summed by campaign, day, flow, type, source, and gift size. No row names a donor or
a payee. Loans, reimbursements, and negative rows are kept and labeled, so totals can be checked
against the city's.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| election_day | date | That year's election day. |
| campaign_id | string | The campaign id; slate and independent-expenditure committees take the `<year>\|issue\|<committee>` form. |
| committee_type | string | The city's committee type, one of five: `Official Candidate Committee`, `Unofficial Candidate Committee` (a slate committee), `Issue Committee`, `Ballot Measure Committee`, or `Independent Expenditure Only`. |
| flow | string | `contribution` or `expenditure`. |
| subtype | string | For a contribution, the city's type: `Monetary`, `In-Kind`, `Loan`, or `Reimbursement`. Blank for expenditures. |
| source | string | For a contribution, who gave: `person`, `organization`, `candidate` (the candidate's own money), or `anonymous`. Expenditures are all marked `person`, which means nothing for them. |
| gift_size | string | For a contribution, the size of the single gift: `$100 or less`, `$101-250`, `$251-1,000`, or `over $1,000`. Blank for expenditures and negative rows. |
| date | date | The transaction date as filed. A few are typos far from the election. |
| days_before | integer | Days from the date to election day; negative after the election. |
| n | integer | The number of filed rows summed. |
| dollars | number | Their sum. Negative rows are refunds and corrections. |
| match_dollars | number | Matching funds on these gifts (the filings' matching amount); 0 for expenditures. |

### source-repairs.csv

Written by `pipeline/retrieval.py`, from BoulderPublicData's provenance table. One row per kind of
file, year, and repair made to the city's exports.

| Column | Type | Meaning |
|---|---|---|
| kind | string | `contributions` or `expenditures`. |
| year | integer | Election year. |
| repair | string | The repair: `split record joined` (a record the export broke over two lines at a line break) or `empty last header column dropped`. |
| rows | integer | The rows affected. |

### expenditures-by-category.csv

Written by `pipeline/expenditures.py`. Every expenditure, sorted into one spending category by
keyword rules on its stated purpose (and, for ads that name no outlet, on the business paid),
then summed by campaign, category, and day. Neither payees nor purposes are written, because
either can name a private person.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| campaign_id | string | The campaign id, in the same form as `ledger-daily.csv`. |
| committee_type | string | The city's committee type, one of the five above. |
| category | string | One of 13: `Not campaign spending` (loan repayments, refunds, transfers, and donations), `Digital ads and websites`, `Mail`, `Print and signs`, `Newspaper ads`, `TV, radio, and outdoor ads`, `Ad agencies (medium not reported)`, `Other or unspecified ads`, `Field and voter contact`, `Consultants, staff, and polling`, `Events`, `Fees, legal, and administration`, or `Other or unclear`. |
| date | date | The transaction date as filed. A few are typos far from the election. |
| days_before | integer | Days from the date to election day; negative after the election. |
| n | integer | The number of expenditures summed. |
| dollars | number | Their sum. A few are negative (corrections). |

### expenditures-coverage.csv

Written by `pipeline/expenditures.py`. One row per year: how complete the year's spending
reports are.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| latest_filing | date | The latest filing date among that year's expenditures. |
| candidates | integer | Candidates whose committees reported any gift or expenditure. |
| candidates_with_final_report | integer | Of those, candidates with a gift or an expenditure on the final report, due 30 days after the election. |

### payments-to-boulder-reporting-lab.csv

Written by `pipeline/expenditures.py`. Payments to Boulder Reporting Lab, which publishes the
column, so the column can disclose them. Its publisher files under several names (Local
Reporting Lab Initiative, Inc., and shorter forms); only business payees are read.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| committee_type | string | The city's committee type. |
| payments | integer | Expenditure rows paid to it. |
| dollars | number | Their total. |

### expenditures-likely-duplicates.csv

Written by `pipeline/expenditures.py`. One row per group of positive expenditure rows that share
a committee, date, payee, amount, and purpose. They are kept in every total; this list is for
checking them against the filings. The payee and purpose are not written.

| Column | Type | Meaning |
|---|---|---|
| year | integer | Election year. |
| committee_name | string | The committee. |
| transaction_date | date | The date the rows report. |
| amount | number | The amount of each row. |
| copies | integer | How many rows repeat it (2 or more). |

### donors-by-precinct-2026.csv

Written by `pipeline/donor_precincts.py`. One row per City of Boulder precinct (60). 2026 donors
(people only) were matched to the county's 2026 ballot report by name and by addresses in past
filings, and placed at their voter's precinct; a doubtful match is not placed
(`pipeline/donor_links.py` has the rules). The match itself is private. Where a precinct has 1 to 9 placed donors, its donor values are blank, so a few donors
cannot be singled out.

| Column | Type | Meaning |
|---|---|---|
| precinct | integer | The county's 10-digit precinct number. |
| donors | integer | Placed 2026 donors who live in the precinct; blank for 1 to 9. |
| dollars | number | Their total 2026 gifts to city committees, rounded to the dollar; blank for 1 to 9 donors. |
| donors_supporting_bp | integer | Of those donors, the ones who gave to a Boulder Progressives pick (its council and mayoral candidates, its slate committee, or a committee for a measure it endorsed); blank for 1 to 9 donors. |
| voters | integer | Voters in the precinct sent a 2026 ballot. |
| donors_per_1000_voters | number | Donors per 1,000 voters; blank for 1 to 9 donors. |
| share_supporting_bp | number | The share of donors who gave to a Boulder Progressives pick, in percent; blank for fewer than 10 donors, including none. |
| fewer_than_10_donors | boolean | True when the precinct has 1 to 9 placed donors. |

### donors-by-precinct-2026-summary.csv

Written by `pipeline/donor_precincts.py`. Eight rows: how the 2026 donors were placed.

| Column | Type | Meaning |
|---|---|---|
| (first column, no name) | string | The count's label: `2026 donors (people)`, `matched to a voter`, `in City of Boulder precincts`, `in other Boulder County precincts`, or `not matched`; then the three reasons for no match, which add up to `not matched`. |
| donors | integer | The count. |

## data/lookups/

### candidates-2026.csv

Made by hand. One row per 2026 candidate committee, because the archive's 2026 list was written
before the results and lacked most committees. `pipeline/retrieval.py` reads it for ballot
names, contests, and outcomes; votes now come from the Statements of Votes instead.

| Column | Type | Meaning |
|---|---|---|
| committee_candidate | string | The candidate as the finance app spells the name. |
| candidate_sov | string | The name on the ballot. |
| contest | string | `mayor` or `council`; blank for two committees whose candidate is not the person on the ballot with the same name. |
| votes | integer | Council: the total; mayor: the final round. Blank for a mayoral candidate eliminated earlier. No longer read. |
| votes_round1 | integer | A mayoral candidate's first-round votes. No longer read. |
| elected | boolean | Whether the candidate won. |
| match_basis | string | How the committee was matched to the ballot name, such as `same name` or `middle name on ballot`. |
| verified | boolean | The match was checked. |

### precincts.geojson

A copy of Part 2's precinct shapes (`2027-01-place/data/processed/precincts.geojson`), so this
folder runs on its own. `pipeline/donor_precincts.py` draws Figure 11 from it and stops if it
differs from Part 2's file when that folder is present. One GeoJSON feature per 2026 Boulder
County precinct (193), with two properties:

| Property | Type | Meaning |
|---|---|---|
| precinct | string | The county's precinct ID. |
| in_city | true/false | True if any 2026 City of Boulder contest was on the precinct's ballot. |

### cpi-u-september.csv

Copied from FRED's `CPIAUCNS` series (Bureau of Labor Statistics, CPI for All Urban Consumers,
U.S. city average, not seasonally adjusted), recorded in `data/manifest.csv`. September is the
last month before each November election with a published index in every year: the October
2025 index was never released. `pipeline/ledger_analysis.py` reads it to restate candidate money
in 2026 dollars. A Denver-area index exists only twice a year, so the national index is used.

| Column | Type | Meaning |
|---|---|---|
| year | integer | 2015 to 2026. |
| cpi_u_september | number | The index for September of that year (1982–84 = 100). |

### slates-2026-supplement.csv

Made by hand from PLAN-Boulder County's two 2026 endorsement pages (saved, with hashes, in
`data/manifest.csv`). One row per pick. `pipeline/retrieval.py` reads the council and mayoral
picks with position `endorse` into `group-slates.csv`.

| Column | Type | Meaning |
|---|---|---|
| year | integer | 2026. |
| group | string | `plan_boulder_county`. |
| contest | string | `mayor`, `council`, or `measure`. |
| choice | string | The candidate or measure. |
| position | string | `endorse`, `consider` ("recommend consideration," not counted as an endorsement), or for a measure `yes`, `no`, or `no position`. |
| reported_by | string | `plan_boulder_page`. |
| source | string | `owner_supplied`. |
| source_url | string | The page the pick comes from. |
| note | string | The page's own words for the pick, or a note on how it was coded. |

### bp-measures-2026.csv

Made by hand from Boulder Progressives' 2026 voter guide. One row per ballot measure.
`pipeline/donor_precincts.py` reads it to find committees backing a measure the group endorsed.

| Column | Type | Meaning |
|---|---|---|
| measure | string | The measure's number, such as `2L`. |
| position | string | `yes` or `neutral`. |
| source | string | Where the position comes from. |

## data/manifest.csv

A record of saved source files. One row per file. The two `contributions` and `expenditures`
rows are the city's 2026 exports of Dec. 3, 2026, saved by a fetch script that has since been
retired; the analysis no longer reads them, because the filings now come from
BoulderPublicData. The two `slate-page` rows are PLAN-Boulder County's 2026 endorsement pages,
the source of `data/lookups/slates-2026-supplement.csv`.

| Column | Type | Meaning |
|---|---|---|
| kind | string | `contributions`, `expenditures`, or `slate-page`. |
| url | string | Where the file was fetched. |
| election_id | integer | The city finance app's id for the election; blank for slate pages. |
| fetched_utc | string | When the file was fetched, in UTC (`YYYY-MM-DDTHHMMSSZ`). |
| file | string | The saved file's name in the ignored `data/raw/`. |
| bytes | integer | The file's size. |
| sha256 | string | The file's SHA-256 hash. |

The two `slate-page` rows have one extra empty field after `file`, so in those rows the size
sits under `sha256` and the hash in an unnamed eighth field. A strict CSV reader stops at them.
