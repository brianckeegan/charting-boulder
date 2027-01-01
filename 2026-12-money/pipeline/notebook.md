# Charting Boulder, Part 1 of 3: the money in Boulder's 2026 city election

[Brian C. Keegan, Ph.D.](http://www.brianckeegan.com) · December 2026 · Released under the [MIT License](https://opensource.org/licenses/MIT)

This notebook is the method behind Part 1 of a three-part *Charting Boulder* series on the
Nov. 3, 2026, election, for [Boulder Reporting Lab](https://boulderreportinglab.org/) (BRL).
Part 2 (`2027-01-place/`) maps the results by precinct. Part 3 (`2027-01-ballots/`) reads the
ballots themselves.

**The question.** Boulder moved its city council election from odd years to even years. The
first even-year election was Nov. 3, 2026. How did the move change who gave to city
campaigns, how much, and when? And did the two donor camps of 2015 to 2025 hold together?

**Who this is for.** People who want to rerun, check, or extend the analysis. It assumes you
read Python and know what a network projection is. Every number in the column comes from a
cell below or from a file the cell writes.

**The column's charts.** Twelve numbered charts can run in the column. Each has one ID, used for its draft
(`output/<id>.png`), its Datawrapper table and words (`output/datawrapper/<id>.csv` and
`.txt`), and its heading below:

| Figure | ID | Title |
|---|---|---|
| 1 | `fig1-raised-by-year` | Candidates raised more in 2026 than in any council year since 2015 |
| 1b | `fig1b-candidates-by-year` | More candidates ran for city office in 2026 than in any election since 2015 |
| 2 | `fig2-cumulative-share-raised` | 2026 candidates started raising early, but took in more of their money in the final two months than in any council year after 2015 |
| 3 | `fig3-donors-both-slates` | Donors crossed slates more in 2025 and 2026; in 2026, mostly through the mayor's race |
| 4 | `fig4-slate-modularity` | Slates still split the donor network in 2026, by the smallest margin since 2015 |
| 5 | `fig5-donor-network-2026` | Who gave to whom in Boulder's 2026 city election (interactive page) |
| 6 | `fig6-campaign-network` | Boulder's city campaigns linked by shared donors, 2015–2026 (interactive page) |
| 7 | `fig7-maxed-out-vs-small-dollar` | Some 2026 candidates leaned on maxed-out donors, others on small ones |
| 8 | `fig8-donors-by-total` | More people gave in 2026 than in any city election since 2015 |
| 9 | `fig9-candidate-spending-by-category` | Candidates moved their advertising from newspapers to digital ads |
| 10 | `fig10-2026-candidate-spending` | Candidates who took matching funds had up to about \$25,000 to spend; 9 of 12 spent within \$1,000 of it |
| 11 | `fig11-donors-by-precinct-2026` | Boulder Progressives' picks drew 20% to 82% of a precinct's donors |

Every other chart is exploratory, marked so in its heading, and carries no figure number.

{{cell}}

## How to run it

1. Clone the repository and open this folder (`2026-12-money/`).
2. Install the packages. In this repository, run `uv sync --group money` from its root
   (`pyproject.toml`); a published copy of this folder has `requirements.txt`
   (`pip install -r requirements.txt`).
3. Run every cell from the top. The notebook needs no network connection and no private data.
   It reads only `data/processed/` and writes tables and charts to `output/`. The network
   section takes about three minutes; the rest takes seconds.

The notebook is built from the scripts in `pipeline/` by `pipeline/nb_build.py`. The scripts
are the source: each `# %% [name]` section of a script becomes one code cell here, and the
scripts also run on their own (`python pipeline/ledger_analysis.py`, and so on). To change the
analysis, change the script and rebuild the notebook.

Each chart's words (title, subtitle, source, notes, and credit) are set once in its script.
The same words go on the matplotlib draft and, through `datawrapper()` in
`pipeline/chartkit.py`, below the chart, ready to copy into Datawrapper's fields. A chart's table is
shown there when it has 30 rows or fewer; every table is a CSV in `output/datawrapper/`.

**What is not in this notebook, and why.**

- *Retrieval and cleaning.* The filings come only from
  [BoulderPublicData/Campaign-Finance](https://github.com/BoulderPublicData/Campaign-Finance),
  which pulls the city's exports, repairs them, and resolves amendments, so the series reads
  one public, checked copy. `pipeline/retrieval.py` reads its tables at a pinned commit and writes the anonymized
  tables in `data/processed/`. It runs as a script. The repairs are listed below and in
  `data/processed/source-repairs.csv`.
- *Linking donors to voter and property records.* That step reads the county's voter file and
  the assessor's owner names, which stay private. Nothing from it is used here.
- *Baking the network page layouts.* `pipeline/network_embed.py` and
  `pipeline/projection_embed.py` compute node positions in Node.js and write the interactive
  pages in `embed/`. They are slow and need Node, so this notebook reads their outputs.

{{cell}}

## Sources

| Data | Source | In this folder |
|---|---|---|
| Contributions and expenditures of every City of Boulder candidate, slate, issue, and independent-expenditure committee, 2015–2026 | The city's [campaign-finance app](https://webapps.bouldercolorado.gov/election/), cleaned and published by [BoulderPublicData/Campaign-Finance](https://github.com/BoulderPublicData/Campaign-Finance) (commit `c06529c`, fetched Dec. 14 and 15, 2026) | `data/processed/ledger-daily.csv` (by committee and day), `data/processed/donor-campaign-edges.csv` (pseudonymous donors) |
| Candidates, results, and votes | Boulder County Statements of Votes | `data/processed/campaigns.csv` |
| Endorsement slates of PLAN-Boulder County, Better Boulder, Boulder Progressives, and other groups | The groups' published slates, captured from their sites and the Wayback Machine; PLAN-Boulder's 2026 picks from its own pages | `data/processed/group-slates.csv`, `data/lookups/` |
| Names on candidates' endorsement pages | The candidates' own sites | `data/processed/endorser-campaign-edges.csv` (people pseudonymous) |

On the charts, the first source is named "City of Boulder campaign-finance filings, via BoulderPublicData" every
time, and the slates "endorsing groups' published slates."

**Donors are never named.** Each donor is a pseudonymous ID (`d` and 12 hex digits), a keyed
hash of the cleaned key whose secret stays in the ignored `data/private/`. Without that
secret, the public filings cannot regenerate the IDs; a fresh clone makes its own secret and
gets different IDs but the same results. A donor key is the cleaned first and
last name alone, in every year: the city's exports have no addresses. Campaigns, committees, candidates, and groups keep
their names: they are public actors on public filings.

{{cell}}

## Public election data at risk: the money files

Each part of the series carries one example of how fragile public election data is. For money,
the city's own export is the example.

- **Records split by line breaks.** The export is a CSV whose text fields are not quoted. When
  a donor's occupation or a payee's description holds a line break, the record splits into two
  rows, and every column after the break shifts. In 2026, eight contribution records and 22
  expenditure records were split this way. BoulderPublicData's cleaning joins them back.
- **No addresses.** The city's exports now carry no street, city, or ZIP code for any year.
  Copies saved before 2024 had ZIP codes for 2015 to 2023; the city's current files do not.
  Two donors with the same name cannot be told apart, and a donor cannot be matched to the same
  person in another year with confidence. Section 4.3 measures how much this could matter.
- **Dates that cannot be right.** Some filings carry transaction dates such as 2917 or 1923, or
  a 2027 date on a 2026 report. BoulderPublicData now leaves a date blank when it falls more than
  3 years before or 2 years after the election, or more than 180 days after the report was
  filed, and keeps the filed date in `transaction_date_as_filed`. That blanks 44 contributions
  and 17 expenditures across 2015 to 2026. They still count in every total, but not in the
  timing of Figure 2, which needs a date.
- **Totals that move.** Committees amend reports after the election, and the app shows the
  current version only. A total read in November can differ from one read in December. The
  files here were fetched by BoulderPublicData on Dec. 14 and 15, 2026, when 17 of 19 candidate
  committees had filed the final post-election report, and every number below should be read as
  of that fetch.

The repairs the retrieval script made, by file and year:

```python cell
# Every repair retrieval.py made to the city's files, with the rows affected.
import pandas as pd
print(pd.read_csv("data/processed/source-repairs.csv").to_string(index=False))
```

{{cell}}

# 1. Money over time

The city's filings, summed by committee and day, 2015 to 2026. "Raised" means monetary and
in-kind gifts. Loans and reimbursements are left out of "raised": a loan is usually the
candidate's own money, and a reimbursement returns money already counted.

{{code pipeline/ledger_analysis.py#ledger-setup}}

## 1.1 How much was raised

**Question.** Did more money flow into the first even-year council race than into the odd-year
races before it?

**Data.** `ledger-daily.csv`, monetary and in-kind contributions, by year and kind of committee.

**Method.** The city's committee types fold into four kinds: candidate committees, slate
committees (the city's "unofficial candidate committees"), issue committees, and
independent-expenditure committees. Sum raised and spent by year and kind.

### Figure 1. Candidates raised more in 2026 than in any council year since 2015

{{code pipeline/ledger_analysis.py#totals}}

{{image output/fig1-raised-by-year.png}}

**What it shows.** Candidate committees raised \$170,510 in 2026, the most of any council year since
2015 in nominal dollars (the next highest is \$149,137 in 2023). Issue committees swing far more
than candidates.

**In 2026 dollars.** Restated with the national consumer price index for September of each year
(`data/lookups/cpi-u-september.csv`), 2019's candidates raised \$173,543, about the same as
2026's \$170,510, and every other council year raised less. Counting the city's matching funds
too, 2017 (\$332,575) and 2019 (\$310,009) had more than 2026 (\$295,490). So "the most" holds
in nominal dollars only. The city raises its matching cap with inflation, so matching funds are
best compared in real dollars.

**What "raised" includes.** Candidates' gifts to their own campaigns count: \$5,577 in 2026,
about 3% of candidate money. Their loans do not: candidate committees took \$16,464 in loans in
2026, \$13,090 of them from the candidates themselves. Both are pinned in
`output/ledger-pinned.json`.

**Left out of the chart: the 2016 sugary-drink tax.** 2016 had no council race, but the fight
over Ballot Issue 2H, the city's sugary-drink tax, raised \$2.19 million, about eight times the most
issue money in any other year (\$270,677 in 2015). Drawn with it, every other bar is too short to read, so the chart
and its table leave out the two 2H committees, and the chart's note gives their total.
`output/totals-by-year-kind.csv` keeps them. The committee against the tax, "No on 2H: Stop the
Beverage and Grocery Tax," raised \$1.15 million, 97% of it from the American Beverage
Association, based in Washington, D.C., counting its in-kind gifts; the committee for it, Healthy
Boulder Kids, raised \$1.04 million, 99% of it from organizations: \$882,070 (84.5%) from Healthier
Colorado and \$146,512 from the American Heart Association. People gave it \$7,786. That one
measure drew about 13 times what 2026's candidates raised.

**Limits.** Dollars are nominal, not adjusted for inflation. Independent-expenditure committees
report spending, not gifts, so they show zero raised. In-kind gifts are valued by the
committees themselves.

### Figure 1b. More candidates ran for city office in 2026 than in any election since 2015

**Question.** How many candidates ran in each city election? More candidates can mean more
money, so the count is the context for Figure 1.

**Data and method.** Every candidate for council and mayor in each election's Statement of
Votes, from BoulderPublicData/Election-Results (`retrieval.py` writes
`candidates-on-ballot.csv`). This counts candidates on the ballot, whether or not they filed a
campaign committee, so it can exceed the committee count in `campaigns.csv`.

{{code pipeline/ledger_analysis.py#candidates-per-cycle}}

{{image output/fig1b-candidates-by-year.png}}

**What it shows.** 19 candidates ran in 2026: 13 for council and 6 for mayor, the most of any
city election since 2015. The council race alone was larger in 2015 (17), 2017 (14), and 2019
(15). It fell to 10 in 2021 and 2023 and has grown since, to 11 in 2025 and 13 in 2026. Boulder
has elected its mayor directly since 2023, with 4 candidates that year and 6 in 2026.

**Limits.** The number of seats is not in the Statements of Votes, so the chart counts
candidates, not candidates per seat. A candidate on the ballot may have run no campaign.

## 1.2 When the money came in

**Question.** With the council race on the same ballot as state and federal races, did
candidates raise their money earlier or later?

**Data.** Candidate committees' monetary and in-kind gifts, by days before the election.

**Method.** For each council year and each day d from 0 to 180 days out, the share of that
year's gifts received at least d days before the election, out of all the gifts received
through election day. Refunds, which committees report as negative gifts, are left out of the
curve and counted separately. Read the chart from left (early) to right (election day).

**Why not the year's net total.** An earlier version divided by each year's net total, and
several curves rose above 100%. Candidate committees in 2015 to 2021 refunded \$2,353 to
\$10,994 a year, most of it after election day in 2015 to 2019; the refunds lowered the net total below what had come in before the
vote, so the money raised by election day came to more than 100% of it. The refunds are in
`candidate_refunds_by_year` in `output/ledger-pinned.json`.

### Figure 2. 2026 candidates started raising early, but took in more of their money in the final two months than in any council year after 2015

{{code pipeline/ledger_analysis.py#timing}}

{{image output/fig2-cumulative-share-raised.png}}

**What it shows.** The 2026 money started early and finished late. At 100 days out, 2026
candidates had received 15.4% of their money, more than in any council year (the next was 8.5%,
in 2025). Then it slowed: by 60 days out they had 58.7%, against 65.7% to 86.0% from 2017 to
2025. Only 2015 was later (39.0%). So 41% of the 2026 money came in the final two months. The
2026 campaign was longer at both ends, and its center of gravity was late.

**Limits.** The date is the date a committee reports for the gift, not the date a donor
decided. The matching funds of Section 1.4 are not in these shares.

**Robustness.** At 30 days out (`by 30 days out` above) the order holds: 2026's share (83.3%)
is lower than every council year's from 2017 to 2025 (91.6% to 98.5%), and only 2015's (76.5%)
is lower.

## 1.3 Donation sizes

**Question.** Under the city's \$100 cap, are candidates funded by donors who give the
maximum, or by many small donors?

**Data.** A donation here is one person's total to one candidate committee in one election
(`data/processed/donor-campaign-edges.csv`: gifts from named people, summed by donor and
committee). The cap limits that total, not a single gift, so the total is the unit that
matters. Gifts from organizations, candidates' own money, loans, and anonymous gifts are
left out, as in the networks.

**Method.** Each donation falls in one band: \$0–24, \$25–49, or \$50–100, plus "over \$100"
for the few totals above the cap. Then, for each candidate, the share of donors who gave
exactly \$100 ("maxed out") and the share who gave under \$50 ("small dollar"), with the
share of the candidate's dollars from each.

### Figure 7. Some 2026 candidates leaned on maxed-out donors, others on small ones

{{code pipeline/ledger_analysis.py#donation-sizes}}

{{image output/fig7-maxed-out-vs-small-dollar.png}}

**What it shows.** In every council year, most donations to candidates are \$50 to \$100,
and most of those are exactly \$100: 60.9% of 2026 donations were maxed out, against 47.2% to
50.5% in 2015 to 2019 and 64.1% to 67.7% in 2021 to 2025. Small-dollar donations (under \$50)
made up 21.4% in 2026, below the 26.9% to 29.9% of 2015 to 2019. Within 2026 the campaigns
differed widely. Aquiles La Grave's donors were 86.1% maxed out and 3.8% small dollar; Rachel
Rose Isaacson's were 24.7% maxed out and 61.4% small dollar. The split does not follow the
slates: the PLAN-Boulder-endorsed field ran from La Grave and Ryan Jamieson (over 80% maxed
out) to Dave Martus and Taishya Adams (36% and 40%), and Boulder Progressives' from Aaron
Brockett (74.8%) to Isaacson. The winners fall in between, from 45.6% to 75.2% maxed out;
both ends of the range lost.

**Limits.** A donor key can merge two namesakes or split one person across two keys
(Section 4's name-key check), which moves a few donations across bands. The "over \$100" band is 0.6% of 2026 donations,
and no 2026 candidate had two committees. Most of those totals are \$103.90 to \$106.08, which
look like a \$100 gift that also covered a card fee; the rest, up to \$200, are likely
namesakes merged by the name key. Shares for candidates
with few donors are noisy, so Figure 7 shows only candidates on the 2026 ballot with 10 or
more donors. The per-candidate table for every council year is in
`output/donation-sizes-by-candidate.csv`.

**Dead end.** Earlier drafts banded single gifts (\$100 or less, \$101–250, and up) and found
that gifts of \$100 or less were at least 97.8% of candidates' money. Under a \$100 cap that
says little, and it counted a donor who split \$100 into two gifts twice.

## 1.4 Matching funds

The city matches small gifts to candidates who opt in and accept spending limits.

{{code pipeline/ledger_analysis.py#matching-funds}}

**What it shows.** The city paid \$124,980 in matching funds to 12 of the 2026 candidates, the most
of any year. For most of them the matching dollars came close to their gifts. Four reached
\$12,366, the most the city paid any candidate in 2026. Aquiles La Grave, the mayoral candidate
PLAN-Boulder endorsed, took none; Taishya Adams, also running for mayor, took \$10,853.

## 1.5 Dollars per vote

**Question.** How much did a vote cost, and did that change in a larger electorate?

**Method.** Each candidate committee's campaign spending over its votes in the Statement of
Votes, as BoulderPublicData/Election-Results publishes it. Spending is Section 2's: loan
repayments, refunds, transfers, and donations are not campaign spending and are left out. A mayoral candidate's votes are the final
round, or the first round for a candidate eliminated earlier.

{{code pipeline/ledger_analysis.py#dollars-per-vote}}

**What it shows.** The median candidate spent \$1.07 a vote in 2026, against \$1.34 to \$1.73 in
the odd years. Spending rose, but votes rose faster: the council race shared the ballot with
state and federal races, and far more people voted in it.

**Limits.** Votes for a candidate are not votes caused by spending. The mayoral race uses ranked
choice; the vote count is the one in `campaigns.csv`.

## 1.6 Donors per cycle

**Question.** How many people gave in each election, and how much did each give?

**Method.** Count the donors with a gift that year to any city candidate or ballot-measure
committee, on the pseudonymous donor ids of the edge list, and band each by everything they gave
that year: \$0–24, \$25–49, \$50–100, \$101–250, and over \$250. The \$100 cap applies per
candidate, so a donor who gave three candidates the maximum gave \$300.

### Figure 8. More people gave in 2026 than in any city election since 2015

{{code pipeline/ledger_analysis.py#donors-per-cycle}}

{{image output/fig8-donors-by-total.png}}

**What it shows.** 1,749 people gave to a 2026 city campaign, more than in any year since 2015
(the most before was 1,557 in 2023) and about twice the 873 of 2025. Against 2025, the growth is
in the middle bands: donors who gave \$50 to \$100 rose from 535 to 1,140, more than 2023's
1,054, and 329 gave \$25 to \$49, the most of any year. Donors who gave more than \$250 in all
were 89 in 2026, fewer than in 2015 (140) or 2021 (138). Years without a council race vary with
their ballot measures: 684 donors in 2020, but 76 in 2016, when the sugary-drink tax money came
mostly from organizations, and 5 in 2018.

This count is of donors to candidate and ballot-measure committees, the network's edge list.
Figure 11 counts 1,763 2026 donors, 14 more: people who gave only to slate committees.
(Independent-expenditure committees report no gifts.) Every donor counted here is also counted there
(`output/donor-count-reconciliation.csv`).

**Limits.** A donor key can merge namesakes or split one person (Section 4's name-key check). All
pinned numbers are in `output/ledger-pinned.json`.

{{cell}}

# 2. Campaign spending

The filings report every expenditure with an amount, a date, a payee, and a short "purpose" in
the committee's own words. This section sorts the purposes into categories and asks what the
money bought. No payee is named: some payees are people (staff, volunteers reimbursed), and the
purposes are not published either, since one can name a person.

**Data.** `data/processed/expenditures-by-category.csv`, written by `pipeline/expenditures.py`
from the city's expenditure exports: one row per year, committee, category, and day, with the
number of expenditures and their dollars.

**Method.** Each purpose falls in one of twelve spending categories by keyword rules, applied
in order, so an entry with several purposes counts under the first that matches. A first rule
sets apart money that leaves a committee without buying anything for the campaign: loan
repayments, refunds to donors, transfers, and donations of leftover money. It is not counted as
spending anywhere below, since a repaid loan or a refund buys nothing for the campaign. That
rule skips purposes that also name a cost, such as a processing fee, postage, or a domain, so
those stay spending. A refund from a vendor nets against the category of that committee's
other payments to the same vendor.
Advertising has five categories: newspaper ads;
digital ads and websites; TV, radio, and outdoor ads; ads placed through an agency, whose medium
the filing does not say; and other or unspecified ads. Most ad purposes say only "advertising,"
so for those the payee decides: an ad paid to a newspaper is a newspaper ad, and one paid to a
platform such as Facebook or Google is a digital ad, one paid to a printer is print, and one paid
to a texting service is voter contact. A payee that is a newspaper decides even when the purpose
names another medium, such as "print advertising." Texts and email to voters count as field and
voter contact, not digital ads: they reach voters one by one, like a phone bank. The rules read the payee only when it
is a business, and no payee is written out. The charts fold the small categories into "Other
ads" (agencies, TV, radio, outdoor, and unspecified) and "Other" (field work, events, fees, and
entries the rules cannot place).

{{code pipeline/spending.py#spending-setup}}

## 2.1 How much was spent, and by whom

{{code pipeline/spending.py#spending-totals}}

**What it shows.** Candidate committees spent \$285,191 in 2026, more than in any earlier
council year (\$157,406 in 2025 to \$243,737 in 2017). Candidates spend more than they raise
in gifts because the city's matching funds (Section 1.4) are money to spend that is not a gift.
From 2015 to 2025, spending came within \$1,500 of gifts plus matching funds in every council year
but 2023 (\$12,374 less). In 2026 it was \$10,299 less: \$285,191 spent against \$170,510 in
gifts and \$124,980 in matching funds. The 2026 reports are nearly final. The latest filing
in BoulderPublicData's copy is dated Dec. 14, and 17 of 19 candidate committees had filed the
final report, due 30 days after the election. Across all years, newspaper ads are the largest
share of candidate spending (29.5%), then print and signs (25.4%), digital ads and websites
(13.3%), and mail (12.3%). Candidates reported almost no TV, radio, or outdoor ads (\$38 in
all), and 1.1% through agencies; 1.7% are ads whose purpose and payee name no medium. Field work and
voter contact, mostly texts to voters, is 2.7%; volunteers' time does not appear in the filings.

## 2.2 What candidates spent on

### Figure 9. Candidates moved their advertising from newspapers to digital ads

{{code pipeline/spending.py#spending-by-category}}

{{image output/fig9-candidate-spending-by-category.png}}

**What it shows.** Newspaper ads were 42.3% to 44.1% of candidate spending from 2015 to 2019.
They fell to 30.7% in 2021, 21.8% in 2023, 16.9% in 2025, and 10.6% in 2026. Digital ads and
websites rose from 5.2% in 2015 to 14.6% in 2021 and 23.9% in 2026, and passed newspaper ads in
2025. Print and signs (18.9% to 32.6%) and mail (7.5% to 16.4%) held their place. Some newspaper
money paid for ads on the papers' websites; an ad counts as digital only when its purpose says
so, so the shift to online advertising is, if anything, larger than shown.

## 2.3 The 2026 candidates

### Figure 10. Candidates who took matching funds had up to about \$25,000 to spend; 9 of 12 spent within \$1,000 of it

{{code pipeline/spending.py#spending-2026}}

{{image output/fig10-2026-candidate-spending.png}}

**What it shows.** The black tick on each bar is what the candidate had to spend: gifts, matching
funds, and loans in 2026, less reimbursements (money a committee paid back on a gift). The four
candidates whose matching funds reached \$12,366, and two who came close, had about the same
amount: \$23,789 to \$24,732.
Aquiles La Grave took no matching funds, so no spending limit applied; the committee had \$48,095,
from \$34,420 in gifts and a \$13,675 loan. It reported \$34,326 in campaign spending and
repaid the loan on Dec. 3.

With 17 of 19 final reports filed, 9 of the 12 candidates who took matching funds had spent
within \$1,000 of what they had. (On the Dec. 3 data, before most final reports, most had
reported spending less; the gap was reports not yet filed.) Three are further off: Jamillah
Richmond (\$11,632 of \$13,808), Sam Fuqua (\$19,002 of \$20,767), and Rachel Rose Isaacson
(\$13,721 of \$15,056). For all three, most of the gap is loan repayments and money given away
or refunded, which this chart does not count as campaign spending (\$1,860, \$1,765, and
\$1,335). The mixes differ: Fuqua's spending was
three-quarters digital ads and websites, Ryan Jamieson's about half digital ads and two-fifths
mail, and Marquis's spread across mail, digital ads, print, and newspapers.

## 2.4 Spending outside the candidates' committees

{{code pipeline/spending.py#spending-outside}}

**What it shows.** In 2026, independent-expenditure committees spent \$44,699, most of it on digital
ads (\$11,321), mail (\$10,838), and consultants, staff, and polling (\$8,775). Ballot-measure and
issue committees spent \$57,946, more than half of it (\$31,716) on consultants, staff, and
polling. The 2016 sugary-drink tax committees are left out of the yearly
totals above, as in Figure 1; they spent \$2.0 million.
Independent spending was largest in 2022, when one committee reported \$163,771 for a consulting
contract that, by its own description, covered advocacy on CU South and three unrelated
projects, so less than that went to CU South.

**Disclosure.** Boulder Reporting Lab, which publishes this column, is one of the newspapers in
Figure 9. Candidate committees paid it \$6,400 in 2025 and \$9,900 in 2026, and a ballot-measure
committee paid it \$250 in 2025 (`data/processed/payments-to-boulder-reporting-lab.csv`).

**Likely duplicates.** 58 groups of expenditure rows, 2015 to 2026, repeat the same committee,
date, payee, amount, and purpose: 78 extra rows, \$17,522 in all
(`data/processed/expenditures-likely-duplicates.csv`). They are left in, since a committee can
buy the same thing twice in a day, and were reported to BoulderPublicData
([Campaign-Finance issue 11](https://github.com/BoulderPublicData/Campaign-Finance/issues/11)).

**Limits.** The categories rest on how each committee chose to describe a payment, and on
keyword rules; a reader can check them in `pipeline/expenditures.py`. A payment is counted when
reported, which can lag the work. Spending is not adjusted for inflation. Candidates' unspent
money and debts at the end of a campaign are not shown.

{{cell}}

# 3. Who gave to whom: donor networks

Every year's gifts form a two-mode (bipartite) network: donors on one side, campaigns on the
other, and an edge where a donor gave. Projected onto donors, two donors are linked when they
gave to the same campaign; the link's weight is the number of campaigns they share.

**Sides.** Boulder's council races have had two poles for a decade: PLAN-Boulder County (side A)
against Better Boulder and Boulder Progressives (side B). Other endorsing groups are aligned to a
side year by year from their own picks, and only in years when their picks did not cross the
divide. A candidate is A, B, both (AB), or neither. A donor's side in a year is where most of
their candidate dollars went (the 60/40 rule); a donor whose dollars split more evenly is AB.

**Modularity** measures how much more often links fall inside groups than chance would give.
The slate modularity uses the A/B sides as the groups; the best split uses the groups that
Leiden community detection finds. A slate modularity close to the best split means the slates
explain most of the network's structure.

Every chart in this section is exploratory, except Figure 11 in Section 3.7.

{{code pipeline/analysis.py#network-setup}}

{{code pipeline/analysis.py#network-helpers}}

## 3.1 The annual networks: how split were the donors?

**Question.** Each council year, how strongly did the donor network split along slate lines,
and how many donors crossed?

**Data.** `donor-campaign-edges.csv`, one year at a time; sides from `campaigns.csv`.

**Method.** Project, run Leiden, and compute the slate modularity. The slate split is scored
on the donors with a side, so the best split it is compared with is found by Leiden on those
same donors, so like is compared with like. A null tests whether the
slate split is real: shuffle the A/B labels among the same donors (50 times) and recompute the
slate modularity, which keeps the network and breaks only the link between donors and sides. The E-I
index is (links across sides minus links within) over all links: -1 means all links within.

### Exploratory chart: slates explain most of the donor network's structure

{{code pipeline/analysis.py#annual-networks}}

{{image output/fig-modularity.png}}

**What it shows.** In every council year the slate split has a modularity of 0.40 to 0.48,
67% to 88% of the best split Leiden finds among the same sided donors (0.52 to 0.61), and far
above the shuffled-label null,
which sits at zero. The E-I index is between -0.90 and -0.97: nearly every donor-to-donor link stays
within a side. The donor network is organized by slate. The loose share of donors whose money
went to both sides is in the last columns; Section 4 replaces it with a stricter count.

**Limits.** Sides come from endorsements, not from donors' views. A donor to one unendorsed
candidate has no side. Modularity grows with the size of groups, so it is compared across
years against the null, not taken at face value.

## 3.2 The cumulative networks

**Question.** Does the divide hold when each donor's whole history from 2015 counts?

{{code pipeline/analysis.py#cumulative-networks}}

**What it shows.** Over the whole period the slate split keeps a modularity of 0.40 to 0.44,
70% to 83% of the best split among the same sided donors, and the largest connected group holds more than 98% of donors.
The two camps are linked by a thin layer of shared donors, not separated.

## 3.3 Do donors come back, and do they keep their side?

### Exploratory charts: returning donors, and the sides they keep

{{code pipeline/analysis.py#donor-consistency}}

{{image output/fig-retention.png}}

{{image output/fig-side-transitions.png}}

**What it shows.** From 2017 to 2023, 24% to 31% of each council year's donors had given in an
earlier council election; in 2025 and 2026 the share was 48% and 36%. Returning donors gave
more than half of the dollars in 2025 and 2026 (58% and 55%). Repeat donors who had a side
mostly kept it: 80% of PLAN-side donors and 83% of Better Boulder and Progressives-side donors
stayed on the same side in the next council election.

**Limits.** A donor is matched across years by cleaned name alone, in every year, because the
filings have no addresses. Two people with one name count as one
returning donor, and a donor who changed names counts as new, so the shares can err either way.

## 3.4 Concentration, and which candidates share donors

### Exploratory chart: in 2026, candidates on the same side shared more donors

{{code pipeline/analysis.py#concentration-overlap}}

{{image output/fig-candidate-overlap-2026.png}}

**What it shows.** The money is spread thin. The median donor gave \$100 in total in every
council year, and the top tenth of donors gave 34% to 53% of the dollars (38% in 2026). The
2026 heat map orders candidates by side; pairs on the same side share more donors than pairs
across sides, the pattern Section 3.6 averages. The same charts for 2023 and 2025 are in
`output/`.

## 3.5 Endorsement networks

The same construction from the names on candidates' endorsement pages, for the years whose
pages were captured. People are pseudonymous; organizations keep their names.

{{code pipeline/analysis.py#endorsement-networks}}

## 3.6 Donors against endorsers

**Question.** Do candidates who share donors also share endorsers?

**Method.** The Jaccard overlap of donor sets and of endorser sets between each pair of
candidates in a year, compared with a Mantel test (2,000 permutations of candidate labels).

### Exploratory chart: slates explain shared donors better than shared endorsers

{{code pipeline/analysis.py#donors-vs-endorsers}}

{{image output/fig-donor-vs-endorser.png}}

**What it shows.** From 2019, candidates who share donors also tend to share endorsers (Mantel
r from 0.51 to 0.84, with p no larger than 0.04). The slate split explains the donor overlap
better than the endorser overlap in every year with both. Within-side pairs share more donors
than cross-side pairs in every year, but the gap narrowed in 2026, when two candidates were
endorsed by both sides and the slate modularity of the candidate-level donor network fell to
0.07.

**Limits.** Endorsement pages exist only for some candidates and years, so the comparison is
small.

{{cell}}

## 3.7 Where the 2026 donors live

### Figure 11. Boulder Progressives' picks drew 20% to 82% of a precinct's donors

**Question.** Where in the city do the 2026 donors live, and where did they give to Boulder
Progressives' picks?

**Data.** BoulderPublicData's 2026 contributions (people only: no organizations, anonymous
gifts, or candidates' own money) and the county's 2026 ballot report, the list of voters sent a
ballot, which gives each voter's precinct. City filings have had no addresses since 2024, so
a donor's addresses are those filed under the same name in the city's 2015-2023 filings and in
the state's campaign finance files since 2016. Precinct shapes are Part 2's, copied to
`data/lookups/precincts.geojson`.

**Method.** `pipeline/donor_precincts.py` matches each donor to the voter list with the rules in
`pipeline/donor_links.py`. It starts from the only voter with the donor's cleaned first and last
name: as filed, among county voters; then among City of Boulder voters; then the same two tries
with BoulderPublicData's standardized first name (Jim becomes James). Three rules then use the
addresses:

1. A match on a name alone is dropped when the name is common: when more than 0.2 voters would
   have it by chance, from how common the first and last names are.
2. A match is dropped when the donor has addresses on file and none fits the voter's street or
   ZIP code, past or present.
3. A donor still unmatched is placed when exactly one voter by that name has lived at a street
   address the donor filed.

`pipeline/linkage_splink.py` tested the rules on state donors from outside the county, who should
match no one. With no address to go on, a unique name alone wrongly matched 7.7% of them, and these
rules matched 2.2% (`output/splink-trial.csv`). The match
names people, so it stays in the ignored `data/private/` and runs only as a script; the notebook
reads the precinct totals. A gift supports a Boulder Progressives pick when it went to one of its
six council candidates, its mayoral candidate, its slate committee, or a committee backing a
measure it endorsed (BoulderPublicData's committee crosswalk: in 2026, the committees for 2J and
2L).

{{code pipeline/donor_precincts.py#donor-precinct-map}}

{{image output/fig11-donors-by-precinct-2026.png}}

This list counts gifts to every city committee, so it has 14 more donors than Figure 8's 1,749:
people who gave only to slate committees
(`output/donor-count-reconciliation.csv`). A precinct with 1 to 9 placed donors is gray, and
its count, dollars, and share are blank, so a few donors cannot be singled out.

**What it shows.** Of 1,763 people who gave to a 2026 city campaign, 911 (52%) matched one
voter, and 755 live in City of Boulder precincts; 156 live elsewhere in the county. Most of the
rest have no voter by that name in the county (669), likely people who live outside it or file
under another name. Another 55 share a name with several voters, and 128 share a name with one
voter, but the match is not reliable: the name is common or no filed address fits. The donors
cluster in a few precincts: one had 85 donors who gave \$10,218, and the next had 55. 26
precincts have 10 or more placed donors, and 33 have 1 to 9 and are gray. In the 26, the share
who gave to a Boulder Progressives pick ran from 20% to 82%; the highest share, in the north of
the city, rests on 17 donors, and the next highest is 68%.

**Limits.** Only 43% of donors are placed in a city precinct, and the match favors people with
uncommon names and people whose address is on file. Most of the 26 precincts have fewer than 20
placed donors, so one or two donors can move a share by 10 points. Two people with one name share the
addresses filed under it. Donor counts follow precinct size; the table gives donors per 1,000 voters for a
fair comparison. A donor who moved since registering is placed at the voter-list address.

# 4. Polarization: more crossers, a weaker split

The column's lead is that more donors gave across the two slates in 2025 and 2026, and that the
slate split, though still there, was weaker in 2026 than in any council year since 2015. This
section is the test.

## 4.1 Slate modularity and two measures of crossing

**Two ways to count a crosser.** The share in Section 3.1 (`share_cross_slate`) counts a donor
as crossing when their candidate dollars split within 60/40 between the sides. A candidate
endorsed by both sides counts half to each, so that share rises with the number of such
candidates, even when no donor gave to both camps. The strict measure counts only donors who
gave to at least one candidate endorsed by side A alone and at least one endorsed by side B
alone. The strict measure is the one the column uses.

{{code pipeline/polarization.py#polarization-table}}

## 4.2 A stricter test of the split

Section 3.1's null shuffles the slate labels on a fixed network. It sits near zero in every
year, so the slate split beats it every time; it cannot tell a strong split from a weak one.
This null keeps each donor's number of gifts and each campaign's number of donors, and
shuffles which campaign each gift went to. Big campaigns and frequent givers then link donors
by chance, and the null's modularity is well above zero. What the slates add is the slate
modularity minus this null (`excess_over_rewired`).

{{code pipeline/polarization.py#rewired-null}}

**What it shows.** The slate split beats the shuffled-gifts null in every council year, by 0.10
to 0.12 from 2015 to 2021, then 0.06 in 2023, 0.05 in 2025, and 0.04 in 2026, the smallest of
the series. The split did not disappear, but it explains less of who gave with whom than in any
council year since 2015.

**What it shows.** The strict share counts donors to candidates endorsed by one slate alone; of
those, the share who also gave to a candidate of the other slate was 1.6% to 2.7% from 2017 to
2023 (the base, by year, is `donors_to_one_side_candidates`). It rose to 4.2% in 2025 and 5.8%
in 2026. The 2015 share (5.1%) was also high, so 2025 came back near 2015's level.

**The mayor's race.** Boulder has elected its mayor directly since 2023, so in 2023 and 2026 a
donor could cross by giving to one slate's council candidate and the other slate's mayoral
candidate. In 2026, 49 of the 82 crossers crossed only that way. Counting council races alone
(`share_council_only`), the 2026 share is 3.8% (33 of 872 donors), below 2025 (4.2%) and 2015
(5.1%). So most of 2026's rise came through the first mayor's race on an even-year ballot, not
through the council race. The 2026 share is not clearly above 2015's: with council races only it
is lower, and with all races Fisher's exact test of 2026 against 2015 gives p = 0.52 (printed
above), well within chance for groups this size.

## 4.3 Robustness: could the name-only keys make crossers?

The filings have no addresses, so donors are keyed by name alone in every year. Two
people with the same name merge into one donor, and if they gave to opposite slates the merged
donor looks like a crosser. Before the switch to BoulderPublicData, this folder's own copy of
the 2015 to 2023 files had ZIP codes, from a private archive. A check then keyed those donors
both ways and measured how much name-only keys raise the cross-slate share. It cannot be rerun
on BoulderPublicData's files, which have no ZIP codes; its saved counts are read here.

```python cell
# Name-only against name-and-ZIP keys, 2015 to 2023 (written by polarization.py's name-key check).
S = pd.read_csv("output/polarization-name-key-sensitivity.csv")
print(S.to_string(index=False))
print("largest inflation, percentage points:", round(S.inflation_pts.max(), 2))
```

**What it shows.** Name-only keys raised the cross-slate share by 0.2 to 0.8 percentage points
in 2015 to 2023. Its name-only shares are the shares in Section 4.1, to the tenth of a point. The
rise in 2025 and 2026 is larger than that, against years keyed the same way, so merged
namesakes do not explain it. This bound covers 2015 to 2023 only: the 2026 files never had ZIP
codes, so for 2026 the voter-list check below is the only bound.

A second bound uses the 2026 voter list. Donor names that two or more voters share are the
likeliest to merge two people. Leaving every such donor out (65 to 128 a year) moves the strict
both-slates share by at most 0.2 percentage points (2026: 5.8% to 6.0%) and retention by at
most 0.9 points. `retrieval.py` writes the flag to the ignored `data/private/`, so only the
script runs this check; the notebook reads its counts.

```python cell
# Results without donor names that two or more 2026 voters share (polarization.py's name-sharing bound).
print(pd.read_csv("output/name-sharing-bound.csv").to_string(index=False))
```

**Dead end, kept for the record.** The first version of the lead used the loose share of
Section 3.1. It rose sharply in years with several candidates endorsed by both sides, which
inflated it. The strict measure replaced it.

## 4.4 The charts

One draft used to show both measures side by side. It is now two charts, one measure each, so
each has one y-axis and one Datawrapper table, as the style guide asks. Figure 3 shows the
strict share in all races and in council races alone. Figure 4 shows the slate split against
both nulls.

### Figure 3. Donors crossed slates more in 2025 and 2026; in 2026, mostly through the mayor's race

### Figure 4. Slates still split the donor network in 2026, by the smallest margin since 2015

{{code pipeline/polarization.py#polarization-chart}}

{{image output/fig3-donors-both-slates.png}}

{{image output/fig4-slate-modularity.png}}

{{cell}}

# 5. The two network pages

The column embeds two interactive pages (Newspack Iframe Block zips in `embed/`). They are
iframes, not Datawrapper charts, so their tables are the pages' own node files
(`output/datawrapper/network-2026-nodes.csv` and `campaign-network-nodes.csv`).

- `embed/network-2026.html`: every 2026 donor and campaign, 1,769 nodes.
- `embed/campaign-network-2015-2026.html`: candidates and ballot-issue committees from 2015 to
  2026, linked when enough of the same people gave to both, with a threshold menu (1, 5, 10,
  and 20 shared donors) and a "drop isolates" switch.

GitHub cannot run the pages inside a notebook, so the snapshots below stand in for them. Open
the HTML files in a browser to use them.

{{code pipeline/network_pages.py#network-pages-setup}}

## 5.1 What the pages show

{{code pipeline/network_pages.py#page-composition}}

### Figure 5. Who gave to whom in Boulder's 2026 city election

{{image output/fig5-donor-network-2026.png}}

### Figure 6. Boulder's city campaigns linked by shared donors, 2015–2026

{{image output/fig6-campaign-network.png}}

The snapshot shows the 10-shared-donor threshold, which reads better as a still image. The page
opens at 5.

**Colors.** The pages color campaigns by which of three groups endorsed them:
PLAN-Boulder County (green, `#59a14f`), Boulder Progressives (blue, `#4e79a7`), and Better
Boulder (orange, `#f28e2b`), from the Tableau 10 palette. On the 2026 donor page, donors open
colored by slate as the column counts them: green for PLAN-Boulder's slate only, blue for
Boulder Progressives' and Better Boulder's only, yellow (`#edc948`) for the 82 who gave to a
candidate endorsed by each slate alone, green and blue for donors who gave only to candidates
both slates endorsed, and gray for none. A menu switches to the endorsing groups behind each
donor's candidates, a looser view in which 331 donors gave to more than one group's picks. A candidate endorsed by two groups is
drawn as a split node, half in each color; donors take the union of the groups behind the
candidates they gave to. Allied groups do not color the pages, though they do set the A/B sides
of Sections 3 and 4. Filled circles won; rings lost; diamonds are ballot-measure committees,
filled when their side won (support for a measure that passed, or opposition to one that
failed), from BoulderPublicData's committee crosswalk. On the 2026 donor page, donors are small
squares, and each line's width grows with the donor's total gift to that campaign.

**Color check.** A network is a chart where any two colors can touch, so the palette was tested
on all pairs. Green, blue, and orange pass the normal-vision floor. Green and orange are close
for red-green colorblind readers. Orange (2.4:1) and the gray of unendorsed campaigns (2.1:1)
are below 3:1 contrast on white; green is just above it (3.2:1). The yellow for donors who gave
to both slates passes against green and blue for every kind of color vision, but it is light on
white (about 1.6:1), so the legend names each group. Labels, tooltips,
and the campaign page's table view name the groups, so color is never the only cue. On the
2026 donor page, hovering or tapping any donor or campaign highlights it and its direct
connections and dims everything else; the page has no table view.

**Dead ends.** A first version gave each overlap its own color (teal, yellow, and purple); six
colors cannot all stay distinct in a network, and split nodes replaced them. An earlier version
used BRL's logo colors with two sides only; it could not tell Better Boulder from Boulder
Progressives.

## 5.2 How the layouts are made, and how stable they are

**Method.** Positions come from a damped spring layout adapted from
[Paperraven](https://github.com/aaronclauset/paperraven) (BSD 3-Clause, Aaron Clauset): links
pull, nodes repel, and the motion is damped until it settles. Positions are baked at build time
in Node.js and stored in the page; the page runs the physics only while a reader drags a node.

- *Settle budget.* The first bake stopped after 64 steps for about 1,760 nodes, so a drag set the
  whole layout moving again. The bake now runs up to 3,000 steps, so the page starts at rest.
- *Anchoring.* The campaign map shows four networks, one per threshold. Baked independently,
  each landed somewhere new, and switching thresholds scrambled the picture. Each threshold is
  now baked from the threshold-1 union layout, with a spring back to each node's union position
  whose strength fades as the layout cools.
- *No overlap.* A pass adapted from Gephi's Noverlap (re-implemented, not copied) moves any node
  that sits on another, at build time only. In the page, ordinary repulsion keeps nodes
  apart while dragging.

### Exploratory chart: anchoring keeps campaigns in place across the threshold menu

{{code pipeline/network_pages.py#layout-stability}}

{{image output/fig-layout-stability.png}}

**What it shows.** Independent layouts move campaigns by a root-mean-square (RMS) displacement
of 0.950 to 0.975, after rotating and scaling each layout onto the union layout. Anchored layouts
move them by 0.360 to 0.377, about two-fifths as much. Anchoring costs no fidelity here: it rises
by 0.01 to 0.03.

{{cell}}

# 6. Testing post-election claims

BRL's post-election coverage made several claims about money. Each is paraphrased here, with a
link to the article, and tested against the filings. The claims are the reporters' and
sources'; the tests are this notebook's.

{{code pipeline/claims.py#claims-setup}}

## 6.1 The top fundraiser

**Claim.** The [Nov. 4 report on the mayor's race](https://boulderreportinglab.org/2026/11/04/boulder-mayor-aaron-brockett-wins-reelection/)
said the mayoral challenger raised more than any other candidate, about \$44,500 by late October.

{{code pipeline/claims.py#claim-top-fundraiser}}

**Test.** True if loans count as raised. Through election day the committee reported \$33,820 in
gifts, the most of any candidate, and \$10,625 in loans from the candidate; together, \$44,445.
By the final reports the totals were \$34,420 and \$13,675 (\$48,095). The committee took no
matching funds, as reported.

## 6.2 The largest independent spender

**Claim.** The same report said one resident spent about \$16,000 on the city election.

{{code pipeline/claims.py#claim-independent-spender}}

**Test.** Consistent: \$16,313 in independent expenditures through election day, the most of any
such committee in 2026. Its final reports add spending dated after the election, for \$24,513 in
all.

## 6.3 Spending on the 2K bond

**Claim.** BRL reported ([Nov. 4](https://boulderreportinglab.org/2026/11/04/boulders-400-million-bond-measure-trails-as-most-other-ballot-measures-look-set-to-pass/),
[Nov. 6](https://boulderreportinglab.org/2026/11/06/boulders-near-final-election-results-who-won-what-passed-and-what-failed/))
that the committee against the \$400 million bond spent more than \$20,000, and that no campaign
spent money promoting it.

{{code pipeline/claims.py#claim-2k-spending}}

**Test.** Both parts hold for committees that filed. The committee against 2K spent \$28,633.
The filings name each committee but not the measure it backs; BoulderPublicData's committee
crosswalk ties the three 2026 measure committees to measures. One opposed 2K, and the other two
backed 2J and 2L. No committee backed 2K.

## 6.4 Even-year money

**Claim.** In a [Nov. 6 column](https://boulderreportinglab.org/2026/11/06/across-the-aisle-what-boulders-2026-election-results-really-tell-us/),
the author of this notebook argued that even-year council races call for different strategies
and draw different constituencies.

{{code pipeline/claims.py#claim-even-year-money}}

**Test.** On the money side, yes: more donors than any odd year, the most candidate money, a
lower cost per vote, and money raised later. Whether the donors are a different constituency is
Section 3.3's question: most 2026 donors (64%) had not given before, on name-only keys that can
err either way.

## 6.5 The council's makeup

**Claim.** BRL described the result two ways: as widening one side's council majority, and as
leaving the council's political makeup about the same.

{{code pipeline/claims.py#claim-winners-by-group}}

**Test.** Not settled here. The 2026 winners are listed by endorsing group above, but the seats
not on the 2026 ballot come from the city's records, not from the filings.

{{cell}}

# 7. Limits, in one place

- **Donor identity.** Donors are keyed by cleaned name alone in every year. Namesakes can merge;
  a donor who changes how they write their name splits. Section 4.3 bounds the effect on the
  cross-slate share at less than 1 percentage point for 2015 to 2023, with ZIP codes. For 2026,
  which has none, leaving out names shared by two or more voters moves the share by 0.2 points.
- **Sides.** The A/B sides come from endorsement slates. A candidate no group endorsed has no
  side, and neither does a donor who gave only to such candidates or to issue committees.
- **Endorsement data.** PLAN-Boulder's 2026 picks come from its own pages; Better Boulder made
  no endorsements in the 2026 data. "Recommend consideration" is not counted as an endorsement.
- **Amendments.** The numbers are as of BoulderPublicData's Dec. 14 and 15, 2026, fetch (commit
  `c06529c`). Later filings and amendments can change them; 2 of 19 candidates had not yet
  filed the final report.
- **Ecological reading.** These are donors, not voters. Part 2 maps votes by precinct and Part 3
  reads ballots; neither is implied by the donor networks.

The numbers in the narrative cells are from BoulderPublicData commit `c06529c`; when the pinned
commit moves, rerun the notebook and check them against the outputs.
