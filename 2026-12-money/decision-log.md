# Decision log

Dated decisions, with the reason and what would reverse each one. Newest last. An entry
marked **Private** stays in this repository when the folder moves.

## D1 — A series of three columns on the 2026 election — 2026-12-02

The owner asked for three columns on the November 3, 2026 election, published one to three
weeks apart and named as a series: money (this folder), place (`2027-01-place`), and ballots
(`2027-01-ballots`). Each is about 1,100 words with 3 to 6 charts. The owner approved the plan
on 2026-12-02 and fixed the names and the targets: mid-December, early January, and mid to
late January.

**Why.** The owner's request.

**What would reverse it.** The owner.

## D2 — A new folder that copies the 2026-10-donations code — 2026-12-02

This folder copies `retrieval.py`, `analysis.py`, and `nb_build.py` from
`2026-10-donations` at commit `b3a3908`. `2026-10-donations` stays as it is. The copied code
keeps the donor key (cleaned name and ZIP code), the seeded random IDs, and the side labels.

**Why.** The owner's choice. The copied code is tested, and it already keeps people private.

**What would reverse it.** The owner. If `2026-10-donations` is dropped, its code could move
here whole.

## D3 — 2026 filings from the city, not the archive — 2026-12-02

The archive's 2026 files stop at the filings of November 2, 2026. The post-election report is
due 30 days after the election. `pipeline/fetch_city.py` fetches the city's 2026 exports
again into `data/raw/`, with a manifest. It does not write to the archive.

On 2026-12-03 (UTC) the fresh contributions export had the same 2,434 rows as the archive,
with $56 less in total (amended rows). The fresh expenditures export had 658 rows against
643, with the first 15 rows of the 30-day post-election report.

**Why.** The column's peg is the post-election report.

**What would reverse it.** The archive takes in the post-election filings. Then the code
can read the archive again.

**Open.** The post-election reports are due on December 3. Fetch again after that, before
any number is pinned.

## D4 — Integrity: split records in the 2026 exports — 2026-12-02

The city's 2026 exports do not quote a committee name that has a line break in it, so a
standard reader splits that record over two lines and shifts its columns. `city_csv.py` joins
the two lines and counts each repair in `data/processed/source-repairs.csv`: 8 contribution
records and 14 expenditure records in the fetch of 2026-12-03. The expenditure exports also end
their header with an empty column name, which is dropped. The archive's own 2026 file has the
same split records.

**Why.** Shifted rows would put money in the wrong period or the wrong campaign.

**What would reverse it.** The city quotes its exports.

## D5 — No news peg: why election data must be public, and how it is at risk — 2026-12-02

The column does not wait for an upcoming event. Its frame is the ordinary but important
reasons that election data has to stay public and easy to check, and the ways it is at risk.
The findings on money come first; the frame follows from what the data shows and from what
it took to get it (see D4, D10).

**Why.** The owner's choice.

**What would reverse it.** The owner, or a decision that becomes scheduled before the column
runs.

## D6 — Scope: candidate committees and issue committees — 2026-12-02

The column counts official candidate committees, issue committees, and ballot measure
committees. Slate committees ("Unofficial Candidate Committee" in the city's files) are kept
in the ledger with their own label, so they can be shown or left out. The donor network keeps
the rule from `2026-10-donations`: slate committees, anonymous gifts, candidates' own money,
loans, reimbursements, and organizations are not edges.

**Why.** The owner's choice.

**What would reverse it.** The owner.

## D7 — Baseline: every cycle since 2015; a daily ledger — 2026-12-02

2026 is compared with every city election from 2015 on. Council years (2015, 2017, 2019,
2021, 2023, 2025, 2026) for candidates; every year for issue committees. `retrieval.py` now
also writes `data/processed/ledger-daily.csv`: contributions and expenditures summed by
campaign, date, type, source (person, organization, candidate, anonymous), and gift size. It
names no donor and no payee. `ledger_analysis.py` computes the money-over-time results from
it. "Raised" counts monetary and in-kind gifts, not loans or reimbursements. Days before the
election count from the first Tuesday after the first Monday of November.

**Why.** The owner's choice of baseline. The ledger is the smallest table that the curves,
gift sizes, and dollars per vote need.

**What would reverse it.** The owner.

## D8 — A 2026 candidate lookup — 2026-12-02

The archive's `campaigns/2026/candidates.csv` was written before the results. It lacks most
committee names, votes, and winners, and it puts four mayoral candidates under council.
`data/lookups/candidates-2026.csv` replaces it for 2026: each committee's candidate, the name
on the ballot, the contest, the votes from the 2026 Statement of Votes (the final round for
mayor, or round 1 for a candidate eliminated earlier; the total for council), and the winner
(the five council candidates with the most votes; Aaron Brockett for mayor).

Two matches are not checked: the committee of "Michael Smith" to the ballot name "Grateful
Fred Instead" (mayor), and the committee of "David Rendleman" to the ballot name "Scott
Rendleman" (council). Both have `verified = False`.

Slates are now matched on either the ballot name or the committee name, because the slate
pages use either one. The results before 2026 do not change: the same 12,530 donor edges and
no change in 140 candidate-years' side labels.

**Why.** Without it, 2026 has no votes and wrong contests.

**What would reverse it.** The archive's file is brought up to date.

## D9 — Open: the 2026 slates of side A — 2026-12-02

The archive has one 2026 slate: Boulder Progressives (six council candidates and Aaron
Brockett). It has none from PLAN-Boulder County or the groups aligned with it, so in 2026 no
candidate is labelled `A`. The 2026 measures that need both sides (slate modularity, the E-I
index, donors' sides, cross-side donors) are empty until the 2026 slates of the other side are
added. The 2025-to-2026 side transitions (79 percent same side, against 85 to 95 percent in
earlier pairs) are not comparable until then.

**Why.** A one-sided label set would make 2026 look less divided than it is.

**What would reverse it.** The owner supplies the slates, or they are captured from the
groups' pages.

## D10 — The city's exports since 2024 carry no addresses — 2026-12-02

The archive's 2015-2023 city files are the reports from the city's document portal, with the
contributor's city, state, and ZIP code. The 2024-2026 files are exports from the city's
election finance app, which carry no address. So the share of money from outside Boulder can
be measured through 2023 and not after. This is a change in what the archive could get, not
yet a finding about what the city publishes: the filed reports may still carry addresses.
Check before the column says anything about it.

**Why.** It limits the analysis, and it may be part of the column's frame (D5).

**What would reverse it.** The 2024-2026 reports with addresses are found.

## D11 — All three columns by December 11 — 2026-12-03

The owner pitched the series to the editor as three columns of about 1,000 words with 3 to 5
charts each, all three delivered by December 11, 2026. The editor may run them together or
spread them out. The sprint is the week of December 7. The owner expects every source to be
posted by December 4. This replaces the targets in D1.

The series has three threads: no single kind of data tells the whole story of an election;
public election data matters and is at risk, with an example in each part; and post-election
claims are tested against the data, starting with Boulder Reporting Lab's coverage.

**Why.** The owner's pitch.

**What would reverse it.** The owner or the editor.

## D12 — A spring-layout network chart, outside Datawrapper — 2026-12-03

The donor network is shown as a spring-embedded network of about 1,000 nodes that is as easy
to embed as a Datawrapper chart. This is an exception to `STYLE-GUIDE.md` §1, which the owner
approved on 2026-12-03. The layout is computed once in Python and saved, so the page does not
run a physics simulation and every reader sees the same picture. The page is one
self-contained HTML file for the Newspack Iframe Block, like the budget tool. Donors are
random IDs; a donor node shows only counts (campaigns, years), never a name or a ZIP code.

**Why.** The owner's choice: a heatmap of shared donors hides the shape of the network.

**What would reverse it.** The page does not work in Newspack, or the editor prefers a static
image.

## D13 — The network page, first build — 2026-12-03

`pipeline/network_embed.py` builds `embed/network-2026.html` (116 KB, no outside files) and
the same page as `index.html` in `embed/network-2026.zip`, for the Newspack Iframe Block
(method B of `charting-boulder/2026-11-budget-tool/embed/NEWSPACK-EMBED-GUIDE.md`). The
layout is Fruchterman-Reingold (networkx `spring_layout`, seed 20261203, 300 iterations).
Donors are dots: blue for a first gift to a city campaign, orange for a donor who gave in an
earlier city election. Candidates are circles, filled if they won, sized by donors. Ballot-
measure committees are outlined diamonds. Hover or tap shows counts; a table view is built
in, because the orange is below 3:1 contrast on white. The page posts its height to the
parent page, for an iframe that resizes.

2026 has 1,760 nodes (1,740 donors and 20 campaigns) and 2,198 edges, above the owner's
"about 1,000". **Open:** keep the whole 2026 network, or cut it (for example, candidates only,
or donors who gave to two or more campaigns plus one node for each campaign's single-campaign
donors).

**Why.** The owner's choice of form (D12).

**What would reverse it.** The owner.

## D14 — The network page uses Paperraven's layout — 2026-12-03

The owner asked for the lightweight embedding of Paperraven
([`src/paperraven/network.py`](https://github.com/aaronclauset/paperraven/blob/main/src/paperraven/network.py),
Aaron Clauset, BSD 3-Clause). Its damped spring simulation (edges as springs, repulsion with
a collision term, a pull to the centre, damping and cooling from a fixed sunflower spiral) is
copied with its notice into `pipeline/network_layout.js`, changed only to take the radius and
constants as arguments. The same file runs twice:

- at build time, in Node (`pipeline/network_bake.js`), to compute the layout; and
- in the page, only while a reader drags a dot, so its neighbours follow and it settles back.

The page is SVG with zoom (wheel) and pan (drag the background), as in Paperraven; labels keep
a 12-pixel size at any zoom and move with their dots. Constants for this network: spring
length 18, charge -30, centre 0.12. Paperraven caps the final settling at
`2e8 / n^2` steps (64 for 1,760 nodes) so a browser can afford it; the bake raises it to 3,000
(76 seconds), so the page starts at rest and a drag moves only what it pulls. Page size: 124
KB. `python pipeline/network_embed.py 2026 spring` still builds the first canvas page (D13).

**Why.** The owner's choice: an interactive page in the style of Paperraven that loads
without computing the layout.

**What would reverse it.** The page is too slow to drag on a phone (each step compares every
pair of the 1,760 nodes), or the network is cut (D13, open).

## D15 — PLAN-Boulder County's 2026 slates; two committees unlinked — 2026-12-03

The owner gave PLAN-Boulder County's 2026 pages:
[candidates](https://planboulder.org/2026-city-council-candidate-endorsements) (September 28)
and [ballot issues](https://planboulder.org/2026-ballot-issue-endorsements) (September 27).
Saved in `data/raw/` with SHA-256 in `data/manifest.csv`; the picks are in
`data/lookups/slates-2026-supplement.csv`.

- Mayor: Aquiles La Grave and Taishya Adams, endorsed. Jameson Goldstein: "recommend
  consideration", coded `consider` and **not** counted as an endorsement (**Assumed**).
- Council: Dave Martus and Ryan Jamieson ("New faces"); Tina Marquis, Tara Winer, and Ryan
  Schuchard ("Some continuity").
- Measures: 2J no, 2K no, County Question 200 yes, County Issue 1A no position, Proposition
  137 no. The page's other measures were not found by the reader; check by hand.

With the pole rule, 2026 now has five `A`-only candidates (La Grave, Adams, Martus,
Jamieson, Winer), two `AB` (Marquis, Schuchard), and five `B`-only. Open Boulder's 2026
picks (BRL reported its endorsement of Winer) are not in the archive.

The owner says the committees of "Michael Smith" and "David Rendleman" are not the people
on the ballot as "Grateful Fred Instead" and "Scott Rendleman". The lookup now leaves both
committees without a ballot name, contest, or votes, and those two ballot names have no
committee. This replaces the two unchecked matches in D8.

**Why.** The owner's sources and answer. They settle D9.

**What would reverse it.** The owner.

## D16 — A campaign-to-campaign network, 2015-2026 — 2026-12-03

The owner asked to keep the whole 2026 donor network (up to 2,000 nodes is fine) and to add
the one-mode projection onto campaigns over the whole period, with ballot issues alongside
candidates. `pipeline/projection_embed.py` builds `embed/campaign-network-2015-2026.html`
(60 KB) and its zip:

- 155 nodes: 97 candidate-years (a candidate who ran twice is two nodes) and 58 ballot-issue
  committees. Color is the slate side that year (violet `A`, green `B`, dark gray both, light
  gray neither; checked with the palette validator); filled means won, outline lost; issue
  committees are gray diamonds.
- An edge joins two campaigns when at least 5 donors gave to both, in any years
  (pseudonymous donor keys carry across cycles; D2). 1,477 of 4,411 edges are drawn; all are
  in `output/campaign-network-projection-edges.csv`. Line width and spring strength grow with
  shared donors (`network_layout.js` takes an optional weight, capped at twice Paperraven's
  strength). Campaigns with no edge at that threshold sit in a strip below, as in Paperraven.
- The same Paperraven layout, baked at build time (233 ms), with a year filter, hover
  details of the three strongest links, and a table.
- Both pages carry the disclosure in `pipeline/footer.txt` in their footer. The owner asked
  for the standard disclosure in the footer and not in the column's copy.

First look (draft): the `A` and `B` campaigns of 2015 to 2026 form two clear blocs, with the
`AB` campaigns between them.

**Why.** The owner's request; 155 nodes draw fast and read well.

**What would reverse it.** The owner, or a different threshold (`python
pipeline/projection_embed.py <min_shared>`).

## D17 — No disclosure on the charts; a threshold menu — 2026-12-03

The disclosure is in the footer of every Charting Boulder article, so the owner asked to
take it off the charts. Both network pages no longer carry it, and `pipeline/footer.txt` is
gone. This replaces that part of D16.

The campaign network now has a menu: link campaigns that share at least 1, 2, 3, 5, 10, or 20
donors (4,411, 2,962, 2,224, 1,477, 714, and 215 lines). Each threshold has its own layout,
baked at build time with the same code; switching redraws the lines, moves the campaigns to
that layout, and rebuilds the table. The default is 5. The page is 184 KB.

**Why.** The owner's request.

**What would reverse it.** The owner.

## D18 — Polarization by year — 2026-12-03

`pipeline/polarization.py` writes `output/datawrapper/fig-polarization-modularity.csv` and a
draft chart. For each council year:

- **Slate modularity** of the donor projection (from `analysis.py`): 0.44 (2015), 0.46,
  0.43, 0.48 (2021), 0.44, 0.40 (2025), 0.41 (2026). Shuffled-label and rewired nulls are
  near 0 every year.
- **Donors who gave to candidates of both slates**, strictly: at least one candidate endorsed
  only by side `A` and one only by side `B`. 4.7 percent (2015), 1.3 to 1.9 percent
  (2017-2023), 4.2 percent (2025), 5.8 percent (2026). The looser share in `analysis.py`
  (12 to 13 percent in 2025-2026) also counts a donor whose money went to a candidate both
  slates endorsed; it rises with the number of such candidates (1 in 2015, 2023, and 2025; 2
  in 2026), so the column uses the strict share.
- **Name-only keys.** From 2024 donors are matched by name alone. Re-keying 2015-2023 by name
  alone raises the strict share by 0.2 to 0.8 points a year
  (`output/polarization-name-key-sensitivity.csv`), so the 2025-2026 rise is not a keying
  artifact; up to about 1 point of it may be.
- Modularity depends on the number of campaigns and donors in a year (2025 had 10
  candidates and 873 donors); compare years with care (**limit**).

`pipeline/retrieval_keys.py` copies the donor-name cleaner from `retrieval.py` for this
check; keep the two in step.

**Why.** The owner asked for an annual series of polarization in the donor networks.

**What would reverse it.** A different polarization measure, such as the E-I index, which is
also in `output/donor-network-annual.csv`.

## D19 — Drop isolates — 2026-12-03

The campaign network has one on-off control, "Drop isolates": it hides the campaigns with no
line at the current threshold and fits the view to the rest (at 5 shared donors, 111 of 155
campaigns remain). The owner first asked for a filter to the largest connected group or no
isolates, then for a single on-off option. The donor map has no isolates (every donor has a
gift), so it has no such control.

**Why.** The owner's request.

**What would reverse it.** The owner.

## D20 — BRL's colors; donors colored by side — 2026-12-03

The owner asked to base the network colors on Boulder Reporting Lab's logo, which has blue
`#438bca`, lime `#ccdb2c`, and gray `#818385`. The lime has 1.5:1 contrast on white, so it is
darkened in the same hue to `#8a9a10` (3:1 or more); the gray is darkened to `#4d4f51`, so it
stays apart from the blue (the brand gray and blue fail the validator's normal-vision floor).
Light gray `#c9cacb` is "neither". Sides: `A` (PLAN-Boulder County and allies) lime, `B`
(Better Boulder, Boulder Progressives, and allies) blue, both dark gray. The lime-blue pair
passes the palette validator (CVD separation 23.5, normal vision 24.4, contrast 3:1 or more).

Both pages now use the same side colors. On the donor map the campaigns take their side's
color (filled if won), and a menu colors the donors by the side of the candidates they gave to
(default) or by first gift against returning (blue and dark gray). A donor is "both" when they
gave to an `A` and a `B` candidate or to a candidate both slates endorsed. Ballot-measure
committees are dark gray outlined diamonds.

**Why.** The owner's request; one color scheme across the two network pages.

**What would reverse it.** The owner, or BRL's exact brand values if they differ from the
logo's pixels.

## D21 — Thresholds 1, 5, 10, 20, with layouts anchored to one union layout — 2026-12-03

The owner asked for four thresholds (1, 5, 10, and 20 shared donors) and for layouts that
move less between them. Independent layouts are nearly unrelated: after the best rotation,
shift, and scale (Procrustes), nodes move 93 to 95 percent of the layout's spread between the
threshold-1 layout and the others (`output/campaign-network-layout-stability.csv`).

**Method.** Threshold 1 holds every edge of the higher thresholds: it is the union graph. It
is laid out once, from the spiral. Each higher threshold starts every node at its union
position and adds a spring toward that position (strength 0.25, scaled by warmth like the
other forces), then settles. Isolates at a threshold stay where the union put them. This is a
foresighted layout (Diehl and Gorg 2002, laying out the union of a sequence of graphs once)
with an anchoring force so each view can still adapt. The page keeps the same anchor while a
reader drags, so a drag moves only what it pulls (median movement of the other campaigns
after a drag: 1.5 units, against 58 when the anchor ignored warmth).

**Result.** Movement from the union layout falls to 14 to 17 percent. Fidelity (Spearman
correlation of on-screen distance with network distance) falls only a little: 0.692 against
0.727 (threshold 5), 0.751 against 0.765 (10), 0.776 against 0.819 (20). Strength 0.5 cuts
movement to about 10 percent at a fidelity cost of up to 0.06; `python
pipeline/projection_embed.py 5 <anchor>` rebuilds with another strength.

**Why.** The owner's request: readers compare thresholds, and a campaign should stay where
they last saw it.

**What would reverse it.** The owner, or another strength.

## D22 — Part 1 leads with more donors on both sides — 2026-12-03

The owner chose the lead: more donors gave to candidates of both slates in 2025 and 2026 (the
strict share of D18: 4.2 and 5.8 percent, against 1.3 to 1.9 percent in 2017-2023), while the
slate split itself held (modularity 0.40 to 0.48). The BRL-based colors of D20 are accepted.

**Why.** The owner's choice.

**What would reverse it.** The owner, or the December 4 refetch changing the 2026 figures.

## D23 — Donors matched to voter and property records — 2026-12-03

The owner asked for more options in the donor map's color menu: party, an age bucket, and
homeownership. `retrieval.py` now matches each donor key to the county's 2026 ballot report
(the voters sent a 2026 ballot):

- by cleaned name and ZIP code when the key has one (2015-2023 filings) and the pair is
  unique among voters; else by a cleaned name unique among all 233,992 voters; else no match.
- 892 of the 1,740 donors of 2026 match (249 by name and ZIP, 643 by a unique name); 848 do
  not (common names, donors outside the county, people not sent a 2026 ballot). A unique-name
  match can still be the wrong person when the donor lives outside the county (**limit**).
- party (Democrat, Unaffiliated, Republican, other), an age bucket from birth year (18-29,
  30-44, 45-64, 65 and over), and homeowner: the voter's last name is among the owner names of
  a residential assessor account at the voter's street address (56.9 percent of all voters).
- Matched 2026 donors: 62 percent Democrat, 33 percent unaffiliated, 3 percent Republican;
  47 percent 45-64 and 31 percent 65 and over; 72 percent homeowners.

The matches are in `data/private/donor-attributes.csv`, which git ignores; it is keyed by the
pseudonymous donor id and holds no names or addresses. The page shows the attributes only
for donors to campaigns with 10 or more donors that year; the rest read "not shown". The
public node table in `output/datawrapper/` leaves the attributes out. Colors: party in
conventional party hues (blue, purple, red; validated), age in four steps of BRL blue,
homeowner blue against a dark orange (validated, 3:1 or more).

**Settled (D45).** Every attribute is public record, but tying them to donor dots links two
sets of records, so the owner had to decide before publication whether these menu options go
out. On Dec. 16, 2026, the owner kept them (D45). The publication check for this folder must
still confirm that `data/private/` is not staged.

**Why.** The owner's request.

**What would reverse it.** The owner; a 2026 voter file with registration dates and ZIP codes
for every donor would raise the match rate.

## D25 — A no-overlap pass on every baked layout — 2026-12-03

The owner asked for a no-overlap pass on the baked positions of every threshold, so that no
node hides under another, after Gephi's Noverlap layout
([`NoverlapLayout.java`](https://github.com/gephi/gephi/blob/1e209fab97237af41f5119726b7f05e3af8ea7d0/modules/LayoutPlugin/src/main/java/org/gephi/layout/plugin/noverlap/NoverlapLayout.java),
Gephi Consortium, CDDL 1.0 or GPL 3). `noverlap()` in `pipeline/network_layout.js` re-implements
the algorithm (it does not copy the code): each node takes a disc of radius r x ratio +
margin; every overlapping pair is pushed apart along the line between centres, each node
moving by the share set by the other's area plus a small overshoot; moves are summed and
applied together until no pair overlaps (at most 500 steps). Coincident nodes get a seeded
jitter, so every build gives the same picture. Gephi's speed of 3 is applied as 3/5 of the
summed move, so a step never overshoots the whole overlap.

`network_bake.js` runs it after the force layout. Settings: ratio 1 with margin 0.6 world
units on the donor map, margin 2 on the campaign network. Overlaps removed in the build of
2026-12-03: 10 on the donor map; 5, 8, and 15 at thresholds 5, 10, and 20 (the union layout,
threshold 1, had none). The anchors of D21 are the union layout after its pass.

The pass runs at build time only, in `pipeline/network_noverlap.js`, which the pages do not
embed. During a drag the pages rely on the layout's own repulsion and collision force (owner,
2026-12-03).

**Why.** The owner's request.

**What would reverse it.** The owner, or larger margins if labels still crowd.

## D24 — Name Match to link donors and voters — 2026-12-03

The owner asked to expand the matching with Name Match (Urban Labs,
[urban-labs/namematch](https://github.com/urban-labs/namematch), version 1.2.1, AGPL-3.0,
used as a tool and not distributed). It learns a match model from records that share an id,
then clusters records into people.

- **Inputs** (`pipeline/linkage_prep.py`, written to the ignored `data/private/namematch/`):
  11,937 distinct donor records (name; street, city, and ZIP for 2015-2023); 290,182 voter
  records from the 2023, 2024, and 2026 ballot reports (253,638 voters, `VOTER_ID` as the
  shared id), kept when the Soundex code of the last name is one that some donor has.
- **Environment.** Name Match pins pandas 1.3, scikit-learn 1.0, and nmslib 2.1, so it runs
  in its own Python 3.8 environment (`pipeline/linkage_run.sh`, with `lxml_html_clean` added
  for its report).
- **Birth dates.** Name Match requires a date of birth and blocks on it. Voters have only a
  birth year, passed as January 1 of that year and as an age; donors have neither.
- **Run 1 linked no donor.** All 48,992 donor-voter pairs that passed blocking went to Name
  Match's no-birth-date model, which scored them low (99th percentile 0.32, maximum 0.79)
  against a threshold near 0.9. That model reported precision 0.987 and recall 0.953, but on
  voter-voter pairs only: it had never seen a record with no age and no address, which is
  every 2024-2026 donor record.
- **Run 2.** 20,000 copies of voter records, with their `VOTER_ID`, have the birth date and
  age blanked; half also lose street, city, and ZIP. The model then trains on labeled pairs
  with the donors' kind of missingness. Its no-birth-date model set a threshold of 0.76, with
  precision 0.983 and recall 0.81 on held-out pairs. All 51,210 donor-voter pairs went to that
  model; 9,214 passed the threshold, and 4,683 of 11,937 donor records joined a voter's cluster.
- **Run 2 against the rules** (aggregate counts; 2026 donors, then all donors 2015-2026):

  | | 2026 | All years |
  |---|---:|---:|
  | Donors | 1,740 | 8,889 |
  | Linked by the rules of D23 | 892 | 4,013 |
  | Linked after Name Match | 931 | 4,237 |
  | Name Match and a rule both link; same voter | 825 of 826 | 3,158 of 3,168 |
  | New links (no rule match) | 39 | 224 |
  | Rule link that Name Match did not confirm | 66 | 845 |

  Name Match adds few links, because most unmatched donors are not in the voter file under the
  name they gave. Its main value is a check: where both methods link, they pick the same voter
  more than 99% of the time.
- **Address in place of birth date** (owner's question). Name Match cannot drop birth date,
  and donors never have one, so its no-birth-date model already matches on name plus address
  where a filing has one. On held-out labeled voter pairs it does about as well without birth
  year as with it (precision 0.968 and recall 0.968, against 0.983 and 0.969). Among pairs
  with no birth date, an address on both records raises precision from 0.973 to 0.995 but not
  recall (0.80 and 0.81). On real donors, records with an address link to a voter no more
  often than records without one (39% and 40%), and all 10 keys where Name Match and a rule
  pick different voters have a ZIP. Filings from 2024 on carry no address, so address can
  reach a 2026 donor only through that donor's 2015-2023 filings, matched against 2023-2026
  voter addresses.
- **Era-matched address test** (owner's request). `linkage_prep.py --era` adds the 2015,
  2017, 2019, and 2021 coordinated-election ballot reports (507,387 voter records, 369,853
  voters), so a donor's 2015-2023 address can meet the voter's address from that era. Model
  fitting ran out of memory at 8.27 million feature rows; `linkage_run.sh` with
  `NM_MAX_ROWS=4000000` loads a 4-million-row sample as float32 (Name Match trains on at most
  3 million). Results (`output/namematch-comparison.csv`, counts only):

  | | Run 2 | Era run |
  |---|---:|---:|
  | 2026 donors linked after Name Match (of 1,740) | 931 | 969 |
  | 2026: both link, same voter | 825 of 826 | 853 of 856 |
  | 2026: rule links not confirmed | 66 | 36 |
  | All donors linked (of 8,889) | 4,237 | 4,521 |
  | Held-out precision, no birth date, address missing | 0.973 | 0.879 |
  | Held-out precision, no birth date, address on both | 0.995 | 0.991 |
  | No-birth-date model threshold | 0.76 | 0.46 |

  The era run links 38 more 2026 donors and confirms more rule links, but its no-birth-date
  model is less precise on name-only pairs, the kind every 2024-2026 filing is. Run 2 stays the
  source of the donor map until the owner decides; the era run's private files are
  `data/private/donor-attributes-era.csv` and `data/private/namematch-era-review.csv`.
- **Hand check.** `retrieval.py` writes the cases where the two differ to the ignored
  `data/private/namematch-review.csv` (new links, rule links not confirmed, and different
  voters), with names, for the owner to check by hand. Rule links that Name Match did not
  confirm stay in, since a missed link is not a wrong one; the hand check decides.
- **Use.** `retrieval.py` takes a Name Match link for a donor key only when all of its donor
  records fall in clusters with one voter; otherwise the rules of D23 apply. It records the
  rule's answer beside Name Match's, to report how many links are new and how often the two
  agree.

**Why.** The owner's request: the rules of D23 match about half of 2026 donors.

**What would reverse it.** A hand check finds wrong people among the new links (drop Name
Match) or among the rule links it did not confirm (drop those links).

## D26 — Maps color by three groups; overlaps drawn split — 2026-12-03

The owner asked to separate Better Boulder from Boulder Progressives in the network maps:
green for PLAN-Boulder County, blue for Boulder Progressives, orange for Better Boulder (from
Tableau 10). A first version gave each overlap its own mixed color (teal, yellow, purple); the
owner then asked for split two-color nodes instead.

- **Groups.** `retrieval.py` writes `endorsed_by` to `campaigns.csv`: which of PLAN-Boulder
  County (P), Boulder Progressives (BP), and Better Boulder (BB) endorsed a candidate that
  year. Allied groups (D20) no longer color the maps. A donor's code is the union over the
  candidates they gave to, so "PLAN-Boulder and Boulder Progressives" covers a gift to a
  candidate both endorsed and gifts to one pick of each.
- **Colors.** P `#59a14f` green, BP `#4e79a7` blue, BB `#f28e2b` orange; none `#bab0ac` gray.
  An overlap node is split left to right into hard-edged bands, one per group, by an SVG
  gradient; lost candidates' rings split the same way, and legend swatches match. Legends list
  only the codes in the data.
- **Combinations by year.** 2015-2026 has P, BP, BB, P+BP, P+BB, and BP+BB; never all three.
  The 2026 map has only P, BP, P+BP, and none: the data have no Better Boulder endorsement
  in 2026.
- **Validator** (all pairs, since any two nodes can touch). The normal-vision floor passes
  (20.1). Green and orange are close for red-green colorblind readers (Delta E 3.8, a fail),
  and orange is below 3:1 against white. Relief: candidates are labeled, the tooltip names the
  endorsing groups, and the table has an "Endorsed by" column.
- **Analysis unchanged.** The polarization and cross-slate measures (D18, D22) still use the
  two sides with allied groups.

**Why.** The owner's requests.

**What would reverse it.** A Better Boulder 2026 slate turns up (add it to
`data/lookups/slates-2026-supplement.csv`), or readers cannot tell PLAN-Boulder from Better
Boulder on the 2015-2026 map (change Better Boulder's color).

## D27 — One long-form method notebook, built from the scripts — 2026-12-03

The owner asked for a detailed, long-form notebook for each part of the series, for readers
who want to rerun the work: narrative markdown, a section per analysis and chart, and
well-commented code.

- **Built from the scripts.** `pipeline/nb_build.py` (shared with Parts 2 and 3) combines the
  narrative outline `pipeline/notebook.md` with the `# %% [name]` sections of
  `ledger_analysis.py`, `analysis.py`, `polarization.py`, `network_pages.py`, and the new
  `claims.py`. The scripts stay the source and still run on their own.
- **Starts from `data/processed/`.** Retrieval, cleaning, the donor-to-voter linking (D23, D24),
  and the Node.js layout bakes stay as scripts. The name-key check of D18 reads the archive,
  so the notebook reads its saved counts. Nothing private is used or shown.
- **Script changes, results unchanged.** Charts moved next to the analysis they draw, with a
  source line and a wide Datawrapper table each (STYLE-GUIDE.md): `fig-modularity`,
  `fig-retention`, `fig-side-transitions`, `fig-candidate-overlap-{2023,2025,2026}`,
  `fig-donor-vs-endorser`, `fig-layout-stability`. The 2026 overlap heat map is new. Every
  pinned number and network table was compared before and after; they match (the
  donor-endorser comparison differs only in the last floating-point digits).
  `output/dollars-per-vote.csv` was stale and now carries the current slate labels.
- **Claims.** `claims.py` tests five money claims from BRL's post-election coverage; the
  notebook paraphrases each, links the article, and never quotes it.
- **A correction the notebook surfaced.** The strict cross-slate share (D18) was 4.7 percent
  in 2015, above 2025's 4.2 percent. Only 2026 (5.8 percent) is the high of the series; 2025 is
  a return toward 2015's level after 1.3 to 1.9 percent in 2017-2023. The lead (D22) should say
  so.
- **Snapshots.** `pipeline/embed_snapshot.js` makes the static images of the two network pages
  that the notebook shows, since GitHub cannot run the pages.

**Why.** The owner's request; the scripts stay the one place to fix code during the sprint.

**What would reverse it.** The December 4 refetch changes the numbers: rerun the scripts,
rebuild the notebook, and update the narrative's numbers, which are as of December 3.


## D28 — Analysis charts take D26's colors; every chart shows its Datawrapper table — 2026-12-03

The owner asked to switch the analysis charts to D26's colors and to have the notebook show
each chart's wide table, ready to paste into Datawrapper.

- **Colors** (`pipeline/chartkit.py`). Endorsement sides keep D26's Tableau 10 colors:
  PLAN-Boulder side green `#59a14f`, Better Boulder and Boulder Progressives side blue
  `#4e79a7`, both dark gray `#4d4f51`, neither light gray `#bab0ac`. Series that are not sides
  never take a side color: up to three lines are black `#191919`, purple `#b07aa1`, and teal
  `#76b7b2`; one called-out series against gray context is red `#e15759`. Committee kinds in
  the stacked bar are red, teal, brown `#9c755f`, and dark gray, in a fixed order. Heat maps
  (side transitions, candidate overlap) use turbo with a color bar, per `STYLE-GUIDE.md`.
- **Validator.** Sides pass the colorblind and normal-vision floors on all pairs; the line set
  passes on all pairs; the kind order passes on adjacent pairs. Teal is under 3:1 against
  white, so its chart's table is always shown beside it.
- **Tables.** `chartkit.datawrapper()` writes each chart's wide CSV to `output/datawrapper/`
  and, in the notebook, shows the whole table without the row index, to select and paste into
  Datawrapper; run as a script, it prints the CSV. `money.ipynb` shows 12 such tables. The
  polarization table for Datawrapper now holds only the chart's three series with labeled
  headers; the full table, with nulls and counts, moves to `output/polarization-modularity.csv`.
- **Numbers unchanged.** Rerunning every script changed no result (one comparison file differed
  only in the 16th decimal place and was left as committed).

**Why.** The owner's request; D26 and the style guide.

**What would reverse it.** The owner prefers BRL's colors for the analysis charts, or
Datawrapper's paste step needs CSV text rather than a table.

## D29 — 2026-10-donations is retired; this folder carries its pipeline — 2026-12-03

The owner retired the `2026-10-donations` folder (repository pull request #45). D2 had copied
its code here at commit `b3a3908` and left it as it was; this folder's scripts never read its
files. Its outputs were the October versions of tables this folder reruns with the final
filings, and `money.ipynb` supersedes its two notebooks. Its last state is commit `b3a3908`
in this repository, and the public repository's history has it to `20f56e6`. The October
column's publication, if it is ever needed, starts from that commit; this folder's tracking
issue (#37) is the one place the money work is tracked now.

**Why.** The owner's reorganization of the repository.

**What would reverse it.** The October column needs its own published folder: restore it
from `b3a3908`.

## D30 — The notebook follows the revised style guide — 2026-12-03

The owner asked to apply the revised `STYLE-GUIDE.md` (repository pull request #47) to
`money.ipynb`.

- **Column charts by ID** (style guide, section 7). Six charts can run in the column, each with
  one ID used for its draft, its Datawrapper table, its words file, its notebook heading, and
  the README's "Charts" list: `fig1-raised-by-year`, `fig2-cumulative-share-raised`,
  `fig3-donors-both-slates`, `fig4-slate-modularity`, `fig5-donor-network-2026`, and
  `fig6-campaign-network`. Every other chart is marked exploratory and has no figure number.
- **One chart, one measure.** The two-panel polarization draft (`fig-polarization-modularity`)
  becomes Figures 3 and 4, so each has one y-axis and one Datawrapper table (sections 8 and 9).
  The page snapshots `network-2026-draft.png` and `campaign-network-draft.png` become Figures
  5 and 6 by name (`pipeline/embed_snapshot.js` writes the new names). The gift-size table,
  which has no chart, loses its `fig3-` prefix (`gift-size-shares`).
- **The chart's words** (section 8). `chartkit.frame()` puts a title that states the finding,
  a subtitle (measure, unit, place, and years), the source, notes, and the credit "Chart: Brian
  C. Keegan, Ph.D." on each draft. `chartkit.datawrapper()` takes the same words, shows them
  above the table, and writes them to `output/datawrapper/<id>.txt`. The city's filings are
  named one way on every chart. Shares in the Datawrapper tables are now percentages, with the
  unit in each header.
- **Mechanics and claims** (sections 4 and 6). The narrative uses AP dates ("Nov. 3, 2026"),
  "%" with numerals, "percentage points," spelled-out abbreviations on first use (BRL, RMS),
  and ranges as "2015 to 2026" in prose. Three narrative statements did not match the outputs
  and were corrected; no computed number changed:
  - Gift sizes: "at least 98 percent in every year" becomes at least 97.8% in every council
    year (2025 is 97.8%), and the unsourced "about $527" for 2026's larger gifts is dropped.
  - Layout fidelity: the cost of anchoring is 0.01 to 0.04, not 0.02 to 0.04
    (`campaign-network-layout-stability.csv`).
  - Cumulative networks: "about two-thirds of the best split" becomes 68% to 80%, and the
    annual "two-thirds to four-fifths" becomes 64% to 80%, the ratios in the outputs.
- **No forecasts.** None of this folder's series is a forecast, so section 9's two-column
  observed and forecast layout does not apply.

**Why.** The owner's request; the style guide, revised from the audit of published columns.

**What would reverse it.** A change to the style guide's chart or mechanics rules.

## D31 — Donation sizes replace gift sizes, with maxed-out and small-dollar donors — 2026-12-03

The owner asked to turn section 1.3 into "donation sizes": under the city's \$100 cap, bands of
\$0–24, \$25–49, and \$50–100, and a look by candidate at donors who gave the maximum (\$100)
against small-dollar donors (under \$50).

- **Unit.** A donation is one person's total to one candidate committee in one election, from
  `data/processed/donor-campaign-edges.csv`. The cap limits that total, so it is the unit to
  band; the old section banded single gifts from the ledger, which counted a donor who split
  \$100 into two gifts twice. Candidate committees only, council years only.
- **Bands.** \$0–24, \$25–49, \$50–100, and "Over \$100" for totals above the cap (0.1% to
  0.8% a year: two-committee candidates, refunds, or merged namesakes).
- **Maxed out and small dollar.** Exactly \$100, and under \$50. Per candidate, the share of
  donors in each and the share of dollars from each, every council year
  (`output/donation-sizes-by-candidate.csv`). Figure 7 shows 2026 candidates on the ballot with
  10 or more donors; the committees that match no one on the ballot (D15) are left out.
- **Results** (pinned in `output/ledger-pinned.json`). Maxed-out donations: 60.6% in 2026,
  46.8% to 50.4% in 2015 to 2019, 64.1% to 67.6% in 2021 to 2025. Small-dollar: 21.6% in 2026,
  26.8% to 30.0% in 2015 to 2019. By candidate in 2026, maxed-out shares run from 24.7% (Rachel
  Rose Isaacson) to 85.8% (Aquiles La Grave), and the spread does not follow the slates.
- **Removed.** The gift-size table (`gift-size-shares`) and its "at least 97.8%" sentence (D30).

**Why.** The owner's request: under a \$100 cap, the size of a donor's total says more than the
size of a gift.

**What would reverse it.** A finding that donor keys merge or split enough people to move the
bands (the polarization name-key check moves crossing shares by under one point).

## D32 — The timing curve is measured against gifts received by election day; 2016 explained — 2026-12-03

The owner asked why the share of money raised passed 100% for several elections. Figure 2 divided
the money raised by each day before the election by the year's net total. Candidate committees
in 2015 to 2021 recorded refunds (\$2,353 to \$10,994 a year) as negative gifts, most of them after
election day in 2015 to 2019, so the net total fell below what had come in before the vote, and
the curves peaked at up to 106.2% (2015).

- **Change.** The curve now counts each gift as it came in, out of all gifts received through
  election day, so every year ends at exactly 100%. Refunds are left out of the curve and
  pinned as `candidate_refunds_by_year` in `output/ledger-pinned.json`.
- **Numbers that moved.** Shares by 60 days out: 2015 41.7% to 39.0%; 2017 to 2025, 71.1% to
  86.8% became 65.7% to 86.0%; 2026 58.9% unchanged. By 30 days out, 2026 83.5% to 83.6%.
  Figure 2's finding holds: 2026 is later than every council year since 2015 except 2015.
- **2016.** Figure 1's tallest bar has no council race: the two committees on Ballot Issue 2H,
  the sugary-drink tax, raised about \$2.2 million. "No on 2H" raised \$1.15 million, 93% of it
  from the American Beverage Association; Healthy Boulder Kids raised \$1.04 million. Figure 1's
  notes and Section 1.1 now say so, and the script comment that called it "the 2016 utility
  measures" is corrected.

**Why.** The owner's question; a share of a whole should not pass 100%.

**What would reverse it.** A reason to count refunds against the day they were issued, which
would need a net curve with a stated base.

## D33 — The rewired null is dropped — 2026-12-03

The owner asked to remove the degree-preserving rewired null from Section 2.1 (now 3.1).
`analysis.py` no longer computes it (it was most of the script's run time), the exploratory
modularity chart draws the shuffled-label null as a dashed line in place of the rewired band,
and the Datawrapper table and `polarization.py` drop its column. The shuffled-label null (50
shuffles of the side labels among the same donors) remains the test that the slate split is not
chance; it sits at zero in every council year.

**Why.** The owner's request; one null that answers the question is enough.

**What would reverse it.** A reviewer who asks whether the split survives holding each donor's
and campaign's number of gifts fixed.

## D34 — Donors per cycle, by what each gave — 2026-12-03

The owner asked to turn the donors-per-cycle count into a stacked bar chart by amount. Figure 8
counts each year's donors to any city candidate or ballot-measure committee and bands each by
everything they gave that year: \$0–24, \$25–49, \$50–100, \$101–250, and over \$250. Donor totals
take two bands above \$100 because the cap applies per candidate (three maximum gifts make \$300).
The bands are ordered, so the chart uses one hue from light to dark. Pinned as
`donors_by_year_and_total`.

**Why.** The owner's request.

**What would reverse it.** Banding by each donor's largest single donation instead of their
total, if the column's point is the cap rather than the donor.

## D35 — A section on reported spending — 2026-12-03

The owner asked for a new top-level section on campaign expenditures. It is Section 2, and the
sections after it moved up by one.

- **Data.** `pipeline/expenditures.py` reads the city's expenditure exports and writes
  `data/processed/expenditures-by-category.csv` by year, committee, category, and day. It does
  not write payees or the free-text purposes, because either can name a private person.
- **Categories.** Ten, from keyword rules on each purpose, applied in order (first match wins),
  written from the most common purposes by dollars and refined until 2.4% of candidate spending
  stayed unplaced. The charts fold four small categories into "Other."
- **Charts.** Figure 9, candidate spending by category and council year; Figure 10, each 2026
  candidate on the ballot by category (the title, that the top spender lost, is checked by an
  assert). Colors are Tableau 10 without the endorsement colors, ordered to pass the adjacent-pair
  color-vision check. Pinned in `output/spending-pinned.json`.
- **A gap to watch.** 2026 spending is \$77,054 less than gifts plus matching funds; in earlier
  council years the two came within \$3,000 (2023 within \$14,717). The post-election reports
  should close part of it after the Dec. 4 refetch.

**Why.** The owner's request.

**What would reverse it.** A hand check that finds the keyword rules misplacing a large share of
dollars.


## D36 — Money that is not spending, and the unfinished 2026 reports — 2026-12-03

The owner noted that the 2026 candidates' spending in Figure 10 looked wrong: candidates who took
matching funds should each be near \$25,000. Two things explain it.

- **The 2026 reports are not final.** The latest filing in the Dec. 3 fetch is dated Nov. 19, and
  only 1 of 19 candidate committees had filed the final report, due 30 days after the election.
  `pipeline/expenditures.py` now writes `data/processed/expenditures-coverage.csv` (latest filing
  and final reports by year), and Figure 10's notes cite it. The six candidates at the matching cap
  had \$23,789 to \$25,342 to spend (gifts plus matching funds); most had reported spending less.
- **Some outflows are not spending.** Loan repayments, refunds to donors, transfers, donations of
  leftover money, and returned matching funds leave a committee without buying anything for the
  campaign. A new first keyword rule sets them apart as "Not campaign spending," and
  `pipeline/spending.py` leaves them out of every total and chart, pinning them by year and kind of
  committee. Across all years and kinds of committee they net to \$56,985 (\$12,352 for candidate committees); in 2026, \$1,960 for candidates. No 2026 filing
  reports a loan repayment yet. The old "Contributions and refunds" category is gone, so the charts
  now fold three small categories into "Other," not four.
- **Figure 10.** It now draws what each candidate had to spend (gifts, matching funds, and loans)
  as a tick on each bar, and the title says that: "2026 candidates had up to about \$25,000 to
  spend; by Nov. 19, most had reported spending less." An assert checks that at least five
  candidates had \$24,000 to \$26,000 and that most reported at least \$1,000 less than they had.

**Why.** Spending that counts a repaid loan or a refund overstates what a campaign bought, and a
chart of unfinished reports read as final would understate it.

**What would reverse it.** The Dec. 4 refetch: if the final reports bring most candidates near
what they had, the title changes to say so. A hand check that finds the first rule catching real
spending (a purpose such as "donation to a food bank event" that bought a sponsorship) would
narrow the rule.

## D37 — Advertising broken out by where it ran — 2026-12-03

The owner asked to break "other or unspecified ads" into distinct kinds of advertising. That
category held 35.7% of candidate spending, and about 60% of its dollars were on entries whose
purpose says only "advertising," "ads," or "advertisement," so new purpose rules alone could not
split it.

- **Categories.** Advertising now has five: newspaper ads; digital ads and websites; TV, radio,
  and outdoor ads; ads placed through an agency (medium not reported); and other or unspecified
  ads. Purpose rules come first (a purpose naming a newspaper, a voter guide, cable, or radio).
- **Payee rules.** An ad whose purpose names no outlet is placed by the payee's name, but only
  when the payee is a business (no first name given): newspapers and their publisher (Prairie
  Mountain Media, in its many spellings), platforms (Facebook, Google, and others), broadcasters
  and outdoor companies, and then generic agency words (media, strategies, communications,
  marketing, creative). The rules name businesses only. The payee is never written to
  `data/processed/` or any output. The matched payees were checked by hand, by dollars, before
  the rules were kept.
- **Result.** For candidates, across all years: newspaper ads 28.2%, digital ads and websites
  14.0%, agencies 1.1%, TV, radio, and outdoor \$38 in all, and 3.8% left unspecified. Newspaper
  ads fell from 42.0% of candidate spending in 2015 to 10.1% in 2026; digital ads rose from 5.8%
  to 23.4%, passing newspapers in 2025. Figure 9's title says this, checked by asserts.
- **Charts.** Figure 9 and Figure 10 keep seven colors: newspaper ads, print and signs, mail,
  digital ads and websites, consultants, "Other ads" (agencies, TV, radio, outdoor, and
  unspecified), and "Other" (field work, events, fees, and unplaced entries). Field work moved
  into "Other" to free a color; it is 0.6% of candidate spending. The outside-spending table
  (Section 2.4) and the pinned numbers keep every category apart.

**Why.** The owner's request, and the bare "advertising" entries hid the main change in how
candidates spend: from newspapers to digital ads.

**What would reverse it.** A hand check that finds the payee rules misplacing a large share of
dollars, or newspapers' online ads being large enough that "newspaper ads" should be split by
print and web (the filings rarely say which).

## D38 — Candidate votes come from BoulderPublicData — 2026-12-03

The owner asked that the series defer to the canonical cleaned datasets in BoulderPublicData.
`pipeline/retrieval.py` now takes every candidate's votes, 2015 to 2026, from
[BoulderPublicData/Election-Results](https://github.com/BoulderPublicData/Election-Results)
(`data/processed/statements-of-votes/<election>-boulder-county.csv`) at a pinned commit
(`9d459ce`), cached in the ignored `data/raw/bpd/`. The vote columns of the archive's
`campaigns/<year>/candidates.csv` and of `data/lookups/candidates-2026.csv` are no longer read;
those files still give names, contests, committees, and outcomes.

- **Rule.** A council candidate's votes are the precinct total. A mayoral candidate's are the
  final round, or round 1 for a candidate eliminated earlier, as before (that file's later
  rounds are transfers, not running totals).
- **Test.** All 91 vote counts the archive and the lookup gave are the same as before. BoulderPublicData
  writes three 2021 names with non-breaking spaces; the join treats them as spaces.
- **One change.** The four 2023 mayoral candidates now have votes (the archive had none), so they
  join the dollars-per-vote table. The medians by year do not change (2023: \$1.48).
- Three committees still have no votes, as before: one 2019 candidate who is not in the 2019
  Statement of Votes and two 2026 committees that match no one on the ballot (D15).

**Why.** One public, checked source for election results across the series (see Part 2, D17).

**What would reverse it.** The owner. Moving the pinned commit is its own entry here.

## D39 — Campaign finance filings come only from BoulderPublicData — 2026-12-04

The owner made [BoulderPublicData/Campaign-Finance](https://github.com/BoulderPublicData/Campaign-Finance)
the canonical source for the city's campaign finance filings, raw and cleaned. On Dec. 4, 2026,
that repository held only its first commit (`9db763b`, a README), with no data.

- **Removed.** `pipeline/fetch_city.py` (this folder's pull from the city's app) and
  `pipeline/city_csv.py` (its reader and repairs: split records joined, dates, committee
  types). The scheduled Dec. 4 refetch was canceled, so the post-election reports were never
  pulled here.
- **Stopped until rewired.** `retrieval.py`, `expenditures.py`, and `linkage_prep.py` exit with
  the message in `pipeline/finance_source.py`. `polarization.py` skips its name-key check and
  keeps the saved counts. The code after each stop stays as the plan for the rewiring.
- **Kept here.** Donor linking to the voter file (private), the pseudonymous donor ids, the
  spending categories (D35–D37; the owner keeps these even if BoulderPublicData publishes its
  own), and all analysis.
- **The committed tables stand** as the Dec. 3 pull, so the notebook still runs, but no number
  is final: Part 1 is on hold until BoulderPublicData publishes. If its first release covers
  only some years, the analysis narrows to those years and says so.
- **Watch.** A scheduled check reads the repository at about 8 a.m., 11 a.m., 2 p.m., and 5 p.m.
  MT on weekdays through Dec. 11. When data appears, it reports what was published and how it
  compares, and waits for the owner before rewiring anything.

**Why.** One public, cleaned source for the filings, like the Statements of Votes (D38) and the
cast vote records in Part 3.

**What would reverse it.** The owner.

## D40 — The filings are read from BoulderPublicData; donors keyed by name alone — 2026-12-04

BoulderPublicData/Campaign-Finance published its first data on Dec. 4, 2026 (commit `006afce`,
pull request #1): contributions and expenditures for every committee type, 2015–2026, with
amendments resolved, the city's two export defects repaired, names standardized, and
organizations flagged. Its 2026 files were fetched Dec. 4, after the final post-election
reports were due. The owner approved the switch.

- **Pinned read.** `pipeline/finance_source.py` downloads its tables at `006afce` into the
  ignored `data/raw/bpd/` (plain CSVs, not LFS). `retrieval.py`, `expenditures.py`, and
  `linkage_prep.py` read them; `source-repairs.csv` comes from its `provenance.csv`.
- **Its cleaning is used as published:** amounts, contribution types, dates, committees, and
  the organization, anonymous, and from-candidate flags. Its standardized names (Jim → James)
  are not the donor key, because the voter-file matching cleans names this folder's way.
- **No addresses (the owner's choice: name only, all years).** Its files have no ZIP codes for
  any year; the city's current exports dropped them. The Dec. 3 tables had used the private
  archive's 2015–2023 ZIPs. Donors are now keyed by cleaned name alone in every year, so
  same-name donors in 2015–2023 merge: 8,889 donors became 7,820. The archive's ZIPs are not
  used anywhere. The name-key check in `polarization.py` cannot be rerun; its saved counts
  (from the archive) stand, and its name-only shares equal the new strict shares exactly.
- **Comparison with the Dec. 3 tables.** Identical totals for 2016–2022 and 2024–2025.
  2015 expenditures fell \$4,381 (rows replaced by amendments are dropped); 2023 moved (−\$933
  raised, +\$7,045 spent; the city changed those filings after the archive's copy); 2026 rose
  \$2,670 raised and \$25,619 spent (the post-election reports). Two issue committees' names
  differ only in punctuation.
- **What changed in the findings.** Every chart title still holds (the asserts pass). 2026
  candidate spending is \$229,685, \$63,479 below gifts plus matching funds, and the five
  candidates with a final report spent nearly all they had (Figure 10). Digital ads passed
  newspaper ads in 2023, not 2025 (D37's year). The strict cross-slate share is 1.6% to 2.7% in
  2017–2023 and 5.1% in 2015 (was 1.3% to 1.9% and 4.7%); 2025 and 2026 are unchanged (4.2%,
  5.8%), now against years keyed the same way. Returning donors are 24% to 31% of 2017–2023
  donors (was 19% to 24%). Anchored campaign layouts move 0.37 to 0.38 (was 0.14 to 0.17). The
  narrative numbers are updated by hand.
- **Not rerun.** Name Match (D24) was not rerun; its Dec. 3 run still feeds the private donor
  attributes, joined by cleaned name. A rerun on name-only inputs is the owner's call (#37).
- **Note for BoulderPublicData.** Its Election-Results 2021 file writes three candidate names
  with non-breaking spaces (D38); not a Campaign-Finance issue.

**Why.** The owner made BoulderPublicData the canonical source (D39) and chose name-only keys.

**What would reverse it.** A new BoulderPublicData commit (a new entry, moving the pin), or
BoulderPublicData adding the archived addresses.

## D41 — 2026 donors mapped by precinct through the voter list — 2026-12-04

The owner's matching strategy: match 2026 donors to the county voter list by name, place each
at the voter's precinct, and map the city's precincts by donors, dollars, and support for
Boulder Progressives' picks.

- **Match.** `pipeline/donor_precincts.py`, four tries, stopping at the first that finds exactly
  one voter: the cleaned name as filed, unique countywide; unique among City of Boulder voters;
  then both with BoulderPublicData's standardized first name. The voter list is the 2026 ballot
  report (archive). 1,016 of 1,757 donors (58%) matched; 831 are in city precincts. The match
  names people and stays in `data/private/`; `data/processed/donors-by-precinct-2026.csv` holds
  precinct totals only. Name Match (D24) is not used.
- **Boulder Progressives' picks.** Its council and mayoral candidates (Part 1's slates), its slate
  committee, and committees backing a measure it endorsed yes, from BoulderPublicData's committee
  crosswalk and `data/lookups/bp-measures-2026.csv` (its guide: yes on 2J, 2K, 2L, 2M, 1A, 201;
  neutral on 200). In 2026 only the 2L committee qualifies; the crosswalk says Vacancy to Vitality
  did not campaign for 2J.
- **Small precincts.** The share is left blank where fewer than 10 donors are placed (28 of 60
  precincts have a share). Counts and dollars are shown for all.
- **Map.** Drawn from Part 2's GeoJSON with matplotlib, so the money folder needs no GIS package.
- **Count.** 1,757 donors here against 1,743 in Part 1's networks: this count includes gifts to
  slate committees, which the networks leave out.

**Why.** The owner's request.

**What would reverse it.** The owner. A match that uses addresses (if BoulderPublicData adds
them) or a rule that places shared names by precinct would place more donors.

## D42 — Fixes from the nine-model review — 2026-12-04

The review in #63 raised these points about this folder. Each is fixed here; the owner chose
the option for M4 and D10.

- **Both-slates base (review M2).** Figure 3's share is of donors who gave to a candidate
  endorsed by one slate alone. The subtitle, the text, and the table now say so, and the table
  and `polarization-modularity.csv` give that base by year.
- **Two donor counts (review M3).** Figure 8 counts 1,743 2026 donors (the edge list: candidate
  and ballot-measure committees); Figure 11 counts 1,757 (any city committee). The 14 extra gave
  only to slate or independent-expenditure committees. `donor_precincts.py` computes this and
  writes `output/donor-count-reconciliation.csv`; Sections 1.6 and 3.7 and Figure 11 cite it.
- **Small precincts (review M4, the owner's option a).** A precinct with 1 to 9 placed donors is
  gray on all three maps, and its count, dollars, Boulder Progressives count, rate, and share
  are blank. 31 precincts are gray; a precinct with none shows 0.
- **Dollars per vote (review D7).** Spending is now Section 2's, without "Not campaign spending"
  (loan repayments, refunds, transfers, donations). The 2026 median is \$1.05, from \$1.07; the
  odd years run \$1.32 to \$1.73.
- **Retention note (review D8).** The note said 2026 retention was a lower bound, a rule from
  before D40. Donors are keyed by name alone in every year, so the error can go either way.
- **Modularity ratio (review D9).** The slate split is scored on sided donors, so Leiden now
  runs on the same subgraph for the comparison. The slate split is 67% to 88% of that best split
  in council years (was 68% to 83% against the whole network), and 71% to 83% in the cumulative
  networks. Leiden's result moves slightly with node order, so new donor IDs move the full
  network's best split by up to 0.03 (2025: 0.589 to 0.560); the slate split does not move.
- **Donor IDs (review D10, the owner's option a).** IDs were a seeded shuffle of sorted names,
  which anyone with the public filings could redo. They are now HMAC-SHA256 of the key under a
  secret in the ignored `data/private/donor-id-key`. Every ID changed; no count changed. The
  network page was rebuilt.
- **Figure 10 title (review D11).** "Candidates who took matching funds had up to about
  \$25,000": La Grave took none and had more. The checks run on the 12 matched candidates.
- **Name-only keys (review D12).** A second bound: leaving out donors whose name two or more
  2026 voters share moves the both-slates share by at most 0.2 points and retention by at most
  0.9 points (`output/name-sharing-bound.csv`).
- **Dead ZIP fields (review D15).** `key_has_zip` and `zip` are gone from the processed tables,
  and `linkage_compare.py` no longer splits by them.
- **File checksums (review D22).** `finance_source.py` holds each table's SHA-256 at the pinned
  commit and stops on a mismatch.
- **Inputs from other folders (review D3).** The README lists Part 2's precinct shapes, and
  `donor_precincts.py` stops with a message if they are missing.

A rerun also refreshed `donor-vs-endorser-comparison.csv`, which had not been rewritten since
before D40; the notebook's text already cited the current values.

**Why.** The review's majority and dissent findings, checked against the code (#63).

**What would reverse it.** The owner. Option b for M4 (blank all three values under 10) or for
D10 (keep the seeded shuffle and say IDs can be regenerated) is a small change.

## D43 — The filings move to Campaign-Finance 88f9ce7; the 2016 tax fight leaves the yearly charts — 2026-12-16

**The pin moves.** `finance_source.py` now reads BoulderPublicData/Campaign-Finance at commit
`88f9ce7` (Dec. 16, 2026), from `006afce` (D40), with each table's SHA-256 checked. The eight
commits between add late 2026 reports: 15 more contribution rows and 150 more expenditure rows.
15 of 19 candidate committees have now filed the final report, against 5 before. The latest
filing is Dec. 14.

What changed:

- **2026 candidate spending** is \$283,473, from \$229,685: the most of any council year. Gifts
  plus matching funds came to \$295,490, so the gap is \$12,017, from \$63,479. Digital ads and
  websites are 28.9% of 2026 candidate spending (from 25.0%) and newspaper ads 7.7% (from 9.4%).
- **Figure 10's finding reversed.** On the Dec. 3 data most matched candidates had reported
  spending at least \$1,000 less than they had. With the final reports, 8 of 12 spent within
  \$1,000. The title is now computed from that count: "8 of 12 spent within \$1,000 of it."
  La Grave's committee repaid its \$13,675 loan on Dec. 3; the text no longer says the loan was not repaid.
- **Small moves.** Candidates raised \$170,510 (from \$168,234); 1,749 donors in the edge list
  and 1,763 on the map list (each 6 more; the gap stays 14); matching funds \$124,980; dollars
  per vote \$1.06. The network, polarization, and retention measures move by less than their
  rounding in the text.

**The 2016 sugary-drink tax leaves the yearly charts (the owner's request).** The two committees
on Ballot Issue 2H raised \$2.19 million and spent \$2.0 million in a year with no council race,
more than ten times any other year's issue money. Figure 1 and the yearly spending totals now
leave them out (`SUGARY_DRINK_TAX_2016` in `chartkit.py`), so the other years can be read, and
the chart's note gives their total. `totals-by-year-kind.csv` and `raised_by_year_kind` keep them;
`raised_2016_sugary_drink_tax` and `spent_2016_sugary_drink_tax` pin them.

**Why.** The newest public filings, and a chart in which the trend is visible.

**What would reverse it.** A later pin (its own entry). Putting 2H back in Figure 1 is one line
in `ledger_analysis.py`; a second, full-scale version could sit beside it if the column wants
the 2016 contrast.

## D44 — Figure 1b counts candidates on the ballot — 2026-12-16

The owner asked for a chart of the number of candidates in each election since 2015, after
Figure 1. It is Figure 1b, so the other figures keep their numbers.

The count comes from the Statements of Votes (BoulderPublicData/Election-Results, the pin of
D38): every candidate in the city's council and mayoral contests. `retrieval.py` writes it to
`data/processed/candidates-on-ballot.csv`. It is not the count of candidate committees in
`campaigns.csv`, because a candidate can be on the ballot without filing one. In 2026, 19
candidates were on the ballot (13 council, 6 mayor), against 16 committees with votes. The
`elected` column in `campaigns.csv` is incomplete for some years (2017 marks only 3 winners),
and the Statements of Votes do not give seats, so the chart shows neither winners nor seats.

**Why.** The owner's request; the ballot is the complete list of who ran.

**What would reverse it.** Counting committees instead, or adding seats per election from
another source, which would allow candidates per seat.

## D45 — The folder moves to the public repository before the column runs — 2026-12-16

The owner approved moving this folder to the public charting-boulder repository before the
column runs, so the network pages can be shared during production. `AGENTS.md` now allows an
owner-approved early move that follows the same steps and checks.

- **The donor page keeps its party, age, and homeowner menu (D23).** The owner decided to
  publish the options. The page shows them only for donors to campaigns with 10 or more donors
  that year, keyed by pseudonymous ID; the matches themselves stay in `data/private/`.
- **What stays:** the series' internal list of news claims (it quotes coverage), `data/raw/`,
  and `data/private/`, including the donor-ID key.
- **What moves:** `README.md` (now written for readers), this log, `pipeline/`, `money.ipynb`,
  `data/manifest.csv`, `data/lookups/`, `data/processed/`, `output/`, and `embed/`. Part 2's
  `precincts.geojson` moves too, at the same relative path, because Figure 11 reads it.

**Why.** Production needs public copies of the network pages before the column runs.

**What would reverse it.** The owner. Taking the menu out of the public page means rebuilding it
without `data/private/donor-attributes.csv` and moving it again.

## D46 — The endorser table drops the page section — 2026-12-16

The privacy check for the move (D45) scanned every file that moves for the names of the
city's donors and of individual endorsers. It found one leak: `endorser-campaign-edges.csv`
kept `page_section`, the heading a name appeared under on a candidate's endorsement page.
127 of its 262 headings were an endorser's own name, on 1,357 rows, which would undo the
pseudonymous endorser ids. Nothing downstream read the column. `retrieval.py` no longer writes
it; every other processed table is unchanged.

The scan's remaining matches are public or not people: candidates, committees, and campaign
ids; one advocacy group's id whose tail matches a mis-parsed endorser record; and the words
"first name" and "last name". No file has a street address.

**Why.** Individual endorsers are pseudonymous in every public file (D2).

**What would reverse it.** Nothing in this folder needs the column. If a later analysis does,
keep only headings that name no person.
