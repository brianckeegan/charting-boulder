# 2026-12-money

The data, code, and method behind Part 1 of a three-part
[Charting Boulder](https://boulderreportinglab.org) series in Boulder Reporting Lab on the
November 3, 2026 election: **money**, then **place** (how precincts voted), then **ballots**
(how individual ballots voted). Parts 2 and 3 will follow in their own folders.

## Question

How did the move to an even-year election change who gave to Boulder's city campaigns, how
much, and when? Did the two donor camps of 2015 to 2025 hold together in 2026?

## Peg

The post-election finance reports, due 30 days after the election (December 3, 2026).

## Sources

| Data | Source | Where |
|---|---|---|
| City contributions and expenditures, 2015–2026 | City of Boulder campaign-finance app, cleaned and published by [BoulderPublicData/Campaign-Finance](https://github.com/BoulderPublicData/Campaign-Finance), the only source, so the series reads one public, checked copy of the filings | read by `pipeline/finance_source.py` at commit `c06529c` (fetched Dec. 14–15, 2026) into `data/raw/bpd/` (ignored) |
| Candidate votes | Statements of Votes, cleaned and published by [BoulderPublicData/Election-Results](https://github.com/BoulderPublicData/Election-Results), at a pinned commit (`9d459ce`) | downloaded by `pipeline/retrieval.py` into `data/raw/bpd/` (ignored) |
| Candidate names, outcomes, and slates | The archive's `campaigns/` and `endorsements/`, and `data/lookups/candidates-2026.csv` | read in place |
| Consumer prices (for 2026 dollars) | Bureau of Labor Statistics CPI-U, U.S. city average, September of each year, via [FRED](https://fred.stlouisfed.org/series/CPIAUCNS) | `data/lookups/cpi-u-september.csv` |

## Plan

- **Over time.** Cumulative money raised and spent by days before the election, 2026 against
  2015–2025. Small and large gifts. Matching funds. Dollars per vote.
- **Between people.** The donor-to-candidate network over time: returning donors, side
  switches, and polarization in 2026 against earlier cycles. The code comes from the retired
  `2026-10-donations` folder, so the October column's networks and these are built the same
  way.

## Inputs from other folders

None. Figure 11 needs Part 2's precinct shapes, so a copy lives in this folder at
`data/lookups/precincts.geojson`, and the folder runs on its own. Part 2
(`2027-01-place/data/processed/precincts.geojson`) writes the original. When that folder is
present, `pipeline/donor_precincts.py` stops if the two files differ, so a change to Part 2's
shapes must be copied here.

## Layout

```
2026-12-money/
├── pipeline/finance_source.py reads BoulderPublicData's filings at a pinned commit
├── pipeline/retrieval.py       from the retired 2026-10-donations; adds 2026 and the daily ledger
├── pipeline/analysis.py        from 2026-10-donations: the donor and endorser networks
├── pipeline/ledger_analysis.py money over time
├── pipeline/expenditures.py   spending sorted into categories by purpose
├── pipeline/spending.py       campaign spending: totals, categories, 2026 candidates
├── pipeline/polarization.py    slate modularity and the strict cross-slate share
├── pipeline/network_pages.py   what the two network pages show; layout stability
├── pipeline/claims.py          tests of BRL's post-election money claims
├── pipeline/notebook.md        the notebook's narrative outline
├── pipeline/nb_build.py        builds money.ipynb from the outline and the scripts
├── pipeline/embed_snapshot.js  static snapshots of the two network pages
├── money.ipynb                 the method notebook (see "Methods" below)
├── data/lookups/               the 2026 candidate, slate, and measure lookups
├── data/raw/                   ignored by git
├── data/processed/             pseudonymous derived tables
├── data/DATA-DICTIONARY.md     every column of every table in data/
├── embed/                      the two interactive network pages
└── output/, output/datawrapper/
```

`data/`, `embed/`, `pipeline/`, and `output/` each have a `README.md` with one line per file.

## Methods

`money.ipynb` is the long-form method notebook: one section per analysis and chart, each with
its question, data, method, code, figure, findings, limits, and robustness checks, plus tests
of Boulder Reporting Lab's post-election money claims (paraphrased, with links). It reads only
`data/processed/` and needs no private data. Retrieval and cleaning (`retrieval.py`, `expenditures.py`), the
donor-to-voter linking (private, because it ties names to voter records), and the Node.js
layout bakes run as scripts and are not in it. To rebuild it after a change to a script:

```
python pipeline/nb_build.py pipeline/notebook.md money.ipynb --execute
```

The narrative's numbers are from BoulderPublicData's Dec. 14–15, 2026, fetch of the city's 2026 files (commit `c06529c`).
When the pin moves, rerun the scripts, rebuild, and check the numbers in the narrative cells,
which are written by hand.

## Charts

The charts that can run in the column, by ID (`STYLE-GUIDE.md`, section 7). Each ID names
the draft (`output/<id>.png`), the Datawrapper table (`output/datawrapper/<id>.csv`), the
chart's words for Datawrapper's fields (`output/datawrapper/<id>.txt`), and the notebook
heading. Add each chart's Datawrapper link here after the column runs.

| Figure | ID | Title | Made in | Datawrapper link |
|---|---|---|---|---|
| 1 | `fig1-raised-by-year` | Candidates raised more in 2026 than in any council year since 2015 | `ledger_analysis.py` | |
| 1b | `fig1b-candidates-by-year` | More candidates ran for city office in 2026 than in any election since 2015 | `ledger_analysis.py` | |
| 2 | `fig2-cumulative-share-raised` | 2026 candidates started raising early, but took in more of their money in the final two months than in any council year after 2015 | `ledger_analysis.py` | |
| 3 | `fig3-donors-both-slates` | Donors crossed slates more in 2025 and 2026; in 2026, mostly through the mayor's race | `polarization.py` | |
| 4 | `fig4-slate-modularity` | Slates still split the donor network in 2026, by the smallest margin since 2015 | `polarization.py` | |
| 5 | `fig5-donor-network-2026` | Who gave to whom in Boulder's 2026 city election | `network_embed.py` (iframe page, `embed/network-2026.zip`) | not Datawrapper |
| 6 | `fig6-campaign-network` | Boulder's city campaigns linked by shared donors, 2015–2026 | `projection_embed.py` (iframe page, `embed/campaign-network-2015-2026.zip`) | not Datawrapper |
| 7 | `fig7-maxed-out-vs-small-dollar` | Some 2026 candidates leaned on maxed-out donors, others on small ones | `ledger_analysis.py` | |
| 8 | `fig8-donors-by-total` | More people gave in 2026 than in any city election since 2015 | `ledger_analysis.py` | |
| 9 | `fig9-candidate-spending-by-category` | Candidates moved their advertising from newspapers to digital ads | `spending.py` | |
| 10 | `fig10-2026-candidate-spending` | Candidates who took matching funds had up to about \$25,000 to spend; 9 of 12 spent within \$1,000 of it | `spending.py` | |
| 11 | `fig11-donors-by-precinct-2026` | Boulder Progressives' picks drew 20% to 82% of a precinct's donors | `donor_precincts.py` | choropleth (custom precinct basemap) |

Figures 5 and 6 are interactive pages; their PNGs are snapshots from
`pipeline/embed_snapshot.js`, and their tables are the pages' node files in
`output/datawrapper/`. Every other chart in `output/` is exploratory: the network measures
(`fig-modularity`, `fig-retention`, `fig-side-transitions`, `fig-candidate-overlap-<year>`,
`fig-donor-vs-endorser`), the layout check (`fig-layout-stability`), and the donation-size table by year
(`donation-size-shares`; per candidate, `output/donation-sizes-by-candidate.csv`).

## How to run

From the repository root, install this folder's packages (`uv sync --group money`; a published copy
of this folder has `requirements.txt` for `pip install -r requirements.txt`), then run from this folder.

The analysis reads only `data/processed/` and needs no private data:

```
python pipeline/analysis.py
python pipeline/ledger_analysis.py
python pipeline/spending.py
python pipeline/polarization.py
python pipeline/network_pages.py
python pipeline/claims.py
python pipeline/nb_build.py pipeline/notebook.md money.ipynb --execute
```

`pipeline/donor_precincts.py` draws Figure 11 from `data/processed/` and Part 2's precinct
shapes; its donor-to-voter match runs only where the private voter archive is present, and then
also needs `pyarrow` (the script's header gives the command).

Retrieval (`retrieval.py`, `expenditures.py`) rebuilds `data/processed/` from
BoulderPublicData's filings and a private archive of slates, endorsements, and the county voter
list, which is not published. Donors are pseudonymous IDs throughout: a keyed hash of each
cleaned name, with the key kept private, so the public filings cannot regenerate the IDs. The network pages (`network_embed.py`,
`projection_embed.py`) bake their layouts with Node.js.
