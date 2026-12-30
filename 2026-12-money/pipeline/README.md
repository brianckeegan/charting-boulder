# pipeline/

The code for Part 1. Run every script from the folder (`2026-12-money/`), not from here. Each
Python script's docstring says what it reads, what it writes, and how to run it. The folder's
[`README.md`](../README.md) gives the order to run them in.

## Retrieval and cleaning

These rebuild `data/processed/`. They need the network. `retrieval.py` and the match step of
`donor_precincts.py` also need a private archive (slates, endorsement pages, and the county
voter list) that is not published. That match step and `donor_attributes.py` also need `pyarrow`;
their headers give the command.

- `finance_source.py`: reads BoulderPublicData's campaign-finance tables at a pinned commit, checks each file's SHA-256, and caches it in the ignored `data/raw/bpd/`; imported by the scripts below.
- `retrieval.py`: builds the donor network, campaign, endorser, slate, and daily-ledger tables in `data/processed/` from BoulderPublicData's filings, the Statements of Votes, the lookups, and the private archive.
- `retrieval_keys.py`: the donor-name cleaner, copied from `retrieval.py` so other scripts can key and match names the same way without running the retrieval.
- `expenditures.py`: sorts every expenditure into a spending category by keyword rules and writes `data/processed/expenditures-by-category.csv` and `expenditures-coverage.csv`.
- `donor_links.py`: the rules that link a donor to a voter by name and filed address; imported by `donor_precincts.py`, `donor_attributes.py`, and `linkage_splink.py`.
- `donor_precincts.py`: matches 2026 donors to the voter list by name and filed address (private), writes the precinct totals to `data/processed/`, and draws Figure 11; without the archive it only draws the figure.
- `donor_attributes.py`: writes the party, age, and homeowner colors of the donor network page to the ignored `data/private/`, using the same links as Figure 11 (private). Run it after `donor_precincts.py` and before `network_embed.py`.

## Analysis

These read only `data/processed/` (and `output/` files the earlier ones write) and write
`output/`. Their `# %% [name]` sections are the notebook's code cells.

- `ledger_analysis.py`: money over time: totals, candidates on the ballot, the timing curve, donation sizes, matching funds, dollars per vote, and donors per cycle (Figures 1, 1b, 2, 7, and 8).
- `spending.py`: campaign spending by kind of committee and category, and each 2026 candidate's spending against what they had (Figures 9 and 10).
- `analysis.py`: the donor and endorsement networks: modularity, crossing, retention, side loyalty, concentration, and candidate overlap (exploratory charts).
- `polarization.py`: slate modularity and the strict share of donors who gave to both slates, with the name-key checks (Figures 3 and 4).
- `network_pages.py`: what the two network pages show, and how stable the campaign page's layouts are across thresholds.
- `claims.py`: tests of Boulder Reporting Lab's post-election money claims against the filings.
- `chartkit.py`: shared chart colors, the chart's words (`frame()`), and `datawrapper()`, which saves each chart's wide table and words to `output/datawrapper/`.

## The notebook

- `notebook.md`: the narrative outline of `money.ipynb`, with directives that pull in script sections and figures.
- `nb_build.py`: builds `money.ipynb` from `notebook.md` and the scripts' sections, and with `--execute` runs it (`python pipeline/nb_build.py pipeline/notebook.md money.ipynb --execute`).

## The network pages

These build the two pages in `embed/` (Figures 5 and 6). They need Node.js.

- `network_embed.py`: builds the 2026 donor network page (`embed/network-2026.html` and `.zip`) and its node table.
- `projection_embed.py`: builds the 2015-2026 campaign network page (`embed/campaign-network-2015-2026.html` and `.zip`), its edge and node tables, and the layout-stability table.
- `network_layout.js`: the damped spring layout, adapted from Paperraven (BSD 3-Clause), shared by the bake and the pages.
- `network_noverlap.js`: a pass that moves any node sitting on another, after Gephi's Noverlap (re-implemented, not copied); build time only.
- `network_bake.js`: runs the layout and the no-overlap pass in Node and writes the baked positions; called by the two builders.
- `network_template_svg.html`: the HTML template of the donor network page.
- `projection_template.html`: the HTML template of the campaign network page.
- `network_template.html`: the template of the first, canvas-drawn donor page (`network_embed.py 2026 spring`), kept for comparison.
- `embed_snapshot.js`: takes the static snapshots of the two pages (`output/fig5-donor-network-2026.png` and `output/fig6-campaign-network.png`) with Playwright.

## Linking donors to voters with Name Match

Private steps: they read the county voter list and write only to the ignored `data/private/`,
except for aggregate counts. Name Match runs in its own Python 3.8 environment.

- `linkage_prep.py`: writes Name Match's donor and voter input files and its settings.
- `linkage_run.sh`: runs Name Match on those inputs.
- `linkage_compare.py`: compares Name Match runs with each other and with the name rules, and writes aggregate counts to `output/namematch-comparison.csv`.

## Testing the donor-to-voter rules against Splink

A private step, like the ones above. It is the test behind the rules that place donors in Figure 11.

- `linkage_splink.py`: links 2026 donors to voters with Splink, borrowing addresses from the city's 2015-2023 filings and the state's campaign finance files; links them again with the name rules alone and with the rules in `donor_links.py`; tests all three methods on known donors and on people from outside the county; and writes totals to `output/splink-trial.csv`. Its header says how to make its environment.
