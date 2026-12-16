# embed/

The column's two interactive network pages (Figures 5 and 6). Each is one self-contained HTML
file with no outside requests: the data and the baked layout are inside it. Each zip holds the
same page as `index.html`, for Newspack's Iframe Block. Open an HTML file in a browser to use
it.

- `network-2026.html`: Figure 5, every 2026 donor and campaign as a spring-layout network, with a menu that colors donors by the groups whose candidates they gave to, by first gift against returning, or by party, age, and homeownership (shown only for donors to campaigns with 10 or more donors). Donors are small squares and carry no name or ID, only counts. Candidates are circles and ballot-measure committees are diamonds; a campaign is filled when it won (for a committee, when its side won). Each line's width grows with the donor's total gift to that campaign that year, on a square-root scale. Hovering or tapping any node highlights it and its neighbors and dims the rest; the page has no table view. Written by `pipeline/network_embed.py`.
- `network-2026.zip`: the same page as `index.html`. Written by `pipeline/network_embed.py`.
- `campaign-network-2015-2026.html`: Figure 6, candidates and ballot-issue committees from 2015 to 2026 linked by shared donors, with a menu of thresholds (1, 5, 10, or 20 shared donors), a "drop isolates" switch, a menu that highlights one year, and a table view. A ballot-issue committee's diamond is filled when its side won. Written by `pipeline/projection_embed.py`.
- `campaign-network-2015-2026.zip`: the same page as `index.html`. Written by `pipeline/projection_embed.py`.

Both builders bake the layout in Node.js (`pipeline/network_bake.js`) with the same code the
page runs while a reader drags a node. The page tables are in `output/datawrapper/`
(`network-2026-nodes.csv` and `campaign-network-nodes.csv`), and static snapshots are
`output/fig5-donor-network-2026.png` and `output/fig6-campaign-network.png`.
