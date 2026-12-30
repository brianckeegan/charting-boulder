# output/

Results, charts, and chart tables. Every file here is written by a script in `pipeline/` from
`data/processed/`, named on its line. Files for a year (`<year>`) come one per council year
(2015, 2017, 2019, 2021, 2023, 2025, and 2026), unless the line says otherwise. Numbers the
column cites are pinned in the three `*-pinned.json` files.

## Pinned numbers

- `ledger-pinned.json`: every money-over-time number the column may cite: money raised by year and kind, refunds, timing shares, donation sizes, matching funds, dollars per vote, and donors by year. Written by `ledger_analysis.py`.
- `spending-pinned.json`: spending by year, kind, and category, the 2026 candidates' spending and what they had, report coverage, and money that is not campaign spending. Written by `spending.py`.
- `donor-precincts-pinned.json`: Figure 11's counts and ranges: donors matched and placed, precinct ranges, and the Boulder Progressives share. Written by `donor_precincts.py`.

## Money over time and spending

- `totals-by-year-kind.csv`: money raised and spent by year and kind of committee, every committee included. Written by `ledger_analysis.py`.
- `donation-sizes-by-candidate.csv`: for each candidate and council year, donors, dollars, and the shares of donors and dollars that were maxed out (\$100) or small dollar (under \$50). Written by `ledger_analysis.py`.
- `dollars-per-vote.csv`: each candidate's campaign spending, votes, and dollars per vote. Written by `ledger_analysis.py`.
- `claims-money.csv`: one row per measure used to test a post-election money claim. Written by `claims.py`.

## Donor and endorsement networks

- `donor-network-annual.csv`: one row per year: donors, campaigns, modularity of the best and slate splits, the shuffled-label null, the E-I index, and crossing shares. Written by `analysis.py`.
- `donor-network-cumulative.csv`: the same measures on all gifts from 2015 through each council year. Written by `analysis.py`.
- `donor-retention.csv`: for each council year, the share of donors who gave in the previous or any earlier council election, and their share of dollars. Written by `analysis.py`.
- `donor-side-transitions.csv`: counts of repeat donors by side in one council election and the next. Written by `analysis.py`.
- `donor-side-loyalty.csv`: for each pair of consecutive council elections, the share of repeat sided donors who kept their side. Written by `analysis.py`.
- `donor-consistency.json`: how many council elections donors gave in. Written by `analysis.py`.
- `donor-concentration.csv`: for each year, the median donor total, the top tenth's share of dollars, the Gini index, and the share of donors at the \$100 cap. Written by `analysis.py`.
- `candidate-donor-overlap-<year>.csv`: the share of donors in common (Jaccard index) between each pair of candidates. Written by `analysis.py`.
- `candidate-endorser-overlap-<year>.csv`: the same for the names on candidates' endorsement pages. Written by `analysis.py`.
- `endorsement-network-annual.csv`: one row per year: the endorsement network's size and the same modularity and crossing measures. Written by `analysis.py`.
- `endorser-consistency.json`: how many years endorsers appear in. Written by `analysis.py`.
- `endorser-side-loyalty.csv`: for each pair of years, the share of repeat sided endorsers who kept their side. Written by `analysis.py`.
- `donor-vs-endorser-comparison.csv`: for each year, the Mantel test of donor overlap against endorser overlap and the slate split in each. Written by `analysis.py`.
- `polarization-modularity.csv`: slate modularity, its null, the best split, and the loose and strict crossing shares with their bases, by council year. Written by `polarization.py`.
- `polarization-name-key-sensitivity.csv`: saved counts of the check of name-only against name-and-ZIP donor keys, 2015 to 2023; it can no longer be rerun. Written by `polarization.py`.
- `name-sharing-bound.csv`: the strict crossing share and retention with and without donors whose name two or more 2026 voters share. Written by `polarization.py` (only where the private flag file exists).
- `namematch-comparison.csv`: aggregate counts comparing Name Match runs with the name rules. Written by `linkage_compare.py`.
- `splink-trial.csv`: totals from a trial of two other ways to link donors to voters, against the name rules: Splink, a record-linkage tool, and the name rules plus three added rules, which Figure 11 uses. It gives links made, links checked against known voters, wrong links among people from outside the county, and the effect on Figure 11. Written by `linkage_splink.py`.
- `donor-count-reconciliation.csv`: why Figure 11 counts 14 more 2026 donors than Figure 8. Written by `donor_precincts.py` (its private match step).

## The network pages

- `campaign-projection-edges.csv`: every pair of campaigns, 2015 to 2026, with the number of donors they share. Written by `projection_embed.py`.
- `campaign-network-layout-stability.csv`: for each threshold of the campaign page, how far its layout moves from the union layout and how faithful it is, independent against anchored. Written by `projection_embed.py`.

## Charts

Each chart is a matplotlib draft (`.png`). The column's charts carry a figure number; the rest
are exploratory.

- `fig1-raised-by-year.png`: Figure 1, money raised by kind of committee. Written by `ledger_analysis.py`.
- `fig1b-candidates-by-year.png`: Figure 1b, candidates on the ballot. Written by `ledger_analysis.py`.
- `fig2-cumulative-share-raised.png`: Figure 2, the share of candidate money raised by each day before the election. Written by `ledger_analysis.py`.
- `fig3-donors-both-slates.png`: Figure 3, the strict share of donors who gave to both slates. Written by `polarization.py`.
- `fig4-slate-modularity.png`: Figure 4, slate modularity against shuffled labels. Written by `polarization.py`.
- `fig5-donor-network-2026.png`: Figure 5, a snapshot of the 2026 donor network page. Written by `embed_snapshot.js`.
- `fig6-campaign-network.png`: Figure 6, a snapshot of the campaign network page. Written by `embed_snapshot.js`.
- `fig7-maxed-out-vs-small-dollar.png`: Figure 7, maxed-out and small-dollar donors by 2026 candidate. Written by `ledger_analysis.py`.
- `fig8-donors-by-total.png`: Figure 8, donors per year by what each gave. Written by `ledger_analysis.py`.
- `fig9-candidate-spending-by-category.png`: Figure 9, candidate spending by category and council year. Written by `spending.py`.
- `fig10-2026-candidate-spending.png`: Figure 10, each 2026 candidate's spending against what they had. Written by `spending.py`.
- `fig11-donors-by-precinct-2026.png`: Figure 11, three maps of 2026 donors by precinct. Written by `donor_precincts.py`.
- `fig-modularity.png`: exploratory, modularity and the loose crossing share. Written by `analysis.py`.
- `fig-retention.png`: exploratory, returning donors. Written by `analysis.py`.
- `fig-side-transitions.png`: exploratory, repeat donors' sides from one council election to the next. Written by `analysis.py`.
- `fig-candidate-overlap-<year>.png`: exploratory, heat maps of shared donors for 2023, 2025, and 2026. Written by `analysis.py`.
- `fig-donor-vs-endorser.png`: exploratory, slate modularity of donor overlap against endorser overlap. Written by `analysis.py`.
- `fig-layout-stability.png`: exploratory, how much the campaign page's layouts move across thresholds. Written by `network_pages.py`.

## datawrapper/

Each chart's wide table, ready to paste into Datawrapper, and its words for Datawrapper's
fields, written by `chartkit.datawrapper()` from the script that draws the chart.

- `<id>.csv`: the table for chart `<id>` (one per chart above, except Figures 5 and 6), plus `donation-size-shares.csv`, a table of donation sizes by year with no chart.
- `<id>.txt`: the chart's title, subtitle, source, notes, and credit, one per line.
- `network-2026-nodes.csv`: the donor page's node table, one row per node, with the x and y the page draws. Campaigns carry their totals; donors carry no name or ID, only their number of campaigns, first year, and side, and no voter attribute. Written by `network_embed.py`.
- `campaign-network-nodes.csv`: the campaign page's node table. Written by `projection_embed.py`.
