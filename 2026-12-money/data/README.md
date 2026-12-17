# data/

The tables this folder's analysis reads. Every column of every file here is described in
[`DATA-DICTIONARY.md`](DATA-DICTIONARY.md).

Donors and individual endorsers are never named: each is a pseudonymous ID. Campaigns,
committees, candidates, and organizations keep their names, because they are public actors on
public filings. `data/raw/` (downloads) and `data/private/` (anything that ties a name to a
record) are ignored by git and are not published.

## processed/

Written by the pipeline scripts named on each line. The analysis and the notebook read only
these files.

- `campaigns.csv`: one row per campaign (a candidate's committee, or an issue or ballot-measure committee, in one year), with its ballot name, contest, votes, outcome, and endorsement side. Written by `pipeline/retrieval.py`.
- `candidates-on-ballot.csv`: the number of candidates on the ballot for council and mayor in each city election, from the Statements of Votes. Written by `pipeline/retrieval.py`.
- `donor-campaign-edges.csv`: one row per donor, campaign, and year, with the dollars given; the donor network's edges. Written by `pipeline/retrieval.py`.
- `donors.csv`: one row per pseudonymous donor, with first and last year given, campaigns, and total dollars. Written by `pipeline/retrieval.py`.
- `endorser-campaign-edges.csv`: one row per endorser named on a candidate's endorsement page in a year, with yes-or-no flags for public office. Written by `pipeline/retrieval.py`.
- `endorser-nodes.csv`: one row per pseudonymous endorser (or named organization), with its years and candidates. Written by `pipeline/retrieval.py`.
- `group-slates.csv`: one row per endorsing group's pick in a council or mayoral race. Written by `pipeline/retrieval.py`.
- `group-alignment.csv`: for each endorsing group other than the two poles, the side its picks fell on in each year. Written by `pipeline/retrieval.py`.
- `ledger-daily.csv`: contributions and expenditures of every city committee, summed by campaign, day, type, source, and gift size; it names no donor or payee. Written by `pipeline/retrieval.py`.
- `source-repairs.csv`: the repairs BoulderPublicData made to the city's exports, by kind, year, and repair. Written by `pipeline/retrieval.py`.
- `expenditures-by-category.csv`: spending summed by campaign, spending category, and day. Written by `pipeline/expenditures.py`.
- `expenditures-coverage.csv`: for each year, the latest filing and how many candidate committees had filed the final report. Written by `pipeline/expenditures.py`.
- `payments-to-boulder-reporting-lab.csv`: what committees paid Boulder Reporting Lab, which publishes the column, by year and kind of committee. Written by `pipeline/expenditures.py`.
- `expenditures-likely-duplicates.csv`: expenditure rows that repeat the same committee, date, payee, amount, and purpose, without the payee or purpose. Written by `pipeline/expenditures.py`.
- `donors-by-precinct-2026.csv`: 2026 donors placed in each City of Boulder precinct, with dollars and support for Boulder Progressives' picks. Written by `pipeline/donor_precincts.py` (its private match step).
- `donors-by-precinct-2026-summary.csv`: how many 2026 donors were matched to a voter and placed in a city precinct. Written by `pipeline/donor_precincts.py` (its private match step).

## lookups/

Small tables made by hand or copied from a public source, read by `pipeline/retrieval.py`,
`pipeline/donor_precincts.py`, and `pipeline/ledger_analysis.py`.

- `candidates-2026.csv`: each 2026 candidate committee's candidate, the name on the ballot, the contest, and the outcome, because the archive's 2026 list was written before the results.
- `slates-2026-supplement.csv`: PLAN-Boulder County's 2026 picks, from its own pages, which the archive does not hold.
- `bp-measures-2026.csv`: Boulder Progressives' 2026 positions on ballot measures, from its voter guide, used for Figure 11.
- `precincts.geojson`: a copy of Part 2's City of Boulder and Boulder County precinct shapes (`2027-01-place/data/processed/precincts.geojson`), for Figure 11. `pipeline/donor_precincts.py` stops if it differs from Part 2's file when that folder is present.
- `cpi-u-september.csv`: the national consumer price index (CPI-U) for September of each year, 2015–2026, from the Bureau of Labor Statistics via FRED, used by `pipeline/ledger_analysis.py` to restate candidate money in 2026 dollars.

## manifest.csv

A record of source files saved by hand or by a retired fetch script, with their URLs, fetch
times, sizes, and SHA-256 hashes: the city's 2026 exports of Dec. 3, 2026 (no longer read; the
filings now come from BoulderPublicData), and PLAN-Boulder County's two 2026 endorsement pages
behind `lookups/slates-2026-supplement.csv`.

## Not published

- `raw/`: downloads from BoulderPublicData, cached by `pipeline/finance_source.py` and `pipeline/retrieval.py`.
- `private/`: the donor-ID key and the results of matching donors to voter records.
