"""Colors, the chart's words, and the Datawrapper table helper shared by the Part 1 analysis scripts.

Reads nothing. It is a module, not a script: ledger_analysis.py, analysis.py, spending.py,
polarization.py, network_pages.py, and donor_precincts.py import it. datawrapper() writes each
chart's wide table and words to output/datawrapper/<name>.csv and <name>.txt.

Colors come from Tableau 10, as on the network pages. Endorsement sides keep the network
pages' group colors (PLAN-Boulder green, Boulder Progressives blue), so one color means one
group everywhere. Series that are not endorsement sides take other Tableau colors, so green,
blue, and orange always mean the groups. Each set was run through the dataviz validator:
- SIDE (all pairs): passes the colorblind and normal-vision floors.
- KIND (adjacent pairs, for stacked bars): passes; teal is under 3:1 contrast on white,
  so the chart's table is always shown beside it.
- LINES (all pairs): passes.
"""
from pathlib import Path

import pandas as pd
import matplotlib

# Chart text is plain text: a "$" is a dollar sign, never the start of matplotlib math.
matplotlib.rcParams["text.parse_math"] = False

# Endorsement sides of the two-pole analysis: A = PLAN-Boulder side, B = Better Boulder and
# Boulder Progressives side, AB = both, "" = neither. A and B take the network pages'
# PLAN-Boulder green and Boulder Progressives blue.
SIDE = {"A": "#59a14f", "B": "#4e79a7", "AB": "#4d4f51", "": "#bab0ac"}
# The three endorsing groups the network pages color by (PLAN-Boulder County, Boulder
# Progressives, Better Boulder), for charts that split them.
GROUP = {"P": "#59a14f", "BP": "#4e79a7", "BB": "#f28e2b"}
# Committee kinds, in this order for stacked bars: candidate, slate, issue, independent.
KIND = {"candidate": "#e15759", "slate": "#76b7b2", "issue": "#9c755f", "independent": "#4d4f51"}
# Series that are not sides: up to three lines on one chart, in this order.
LINES = ["#191919", "#b07aa1", "#76b7b2"]
INK, MUTED, GRID = "#191919", "#bab0ac", "#e6e6e6"
HIGHLIGHT = "#e15759"  # the one series a chart calls out against gray context lines


# The chart's words (STYLE-GUIDE.md, sections 8 and 9). The city's filings are named the same
# way on every chart, and every chart carries the same credit line.
CREDIT = "Chart: Brian C. Keegan, Ph.D."
# The two committees in the 2016 fight over Ballot Issue 2H, the sugary-drink tax. Together they
# raised about $2.2 million, about eight times the most issue money in any other year, so the yearly
# charts leave them out to show the trend, and say so in a note. Totals keep them.
SUGARY_DRINK_TAX_2016 = {"2016|issue|No on 2H: Stop the Beverage and Grocery Tax", "2016|issue|Healthy Boulder Kids"}
FILINGS = "City of Boulder campaign-finance filings, via BoulderPublicData"
FILINGS_AND_SLATES = "City of Boulder campaign-finance filings, via BoulderPublicData; endorsing groups' published slates"


def chart_words(title=None, subtitle=None, source=None, notes=None, credit=CREDIT):
    """The words that go into Datawrapper's fields, one per line, with empty ones skipped."""
    pairs = [("Title", title), ("Subtitle", subtitle), ("Source", source), ("Notes", notes), ("Credit", credit)]
    return [f"{label}: {text}" for label, text in pairs if text]


def frame(fig, *, title, subtitle=None, source=None, notes=None, credit=CREDIT):
    """Put a chart's words on a matplotlib draft, the way Datawrapper will show them.

    The title (the finding, in sentence case) and the subtitle (measure, unit, place, and
    years) sit above the plot; the source, notes, and credit sit below it. Call it after
    plotting and before saving: it also lays the figure out.
    """
    import textwrap
    w_in, h_in = fig.get_size_inches()

    def wrap(text, size):
        """Wrap text to the figure's width at `size` points."""
        # Wrap by hand, so the margins below can be sized from the real number of lines
        # (matplotlib's own wrap happens at draw time, after the layout is fixed). A character
        # averages about half the font size in width.
        return textwrap.fill(text, width=max(20, int(0.97 * w_in * 72 / (0.52 * size))))

    def height(lines, size):
        """Height of `lines` lines of text at `size` points, as a fraction of the figure's height."""
        return lines * size * 1.3 / 72 / h_in  # as a fraction of the figure's height

    # Plain text, not suptitle: tight_layout would reserve room for a suptitle a second time.
    fig.text(0.01, 0.99, title, ha="left", va="top", fontsize=12, fontweight="bold")
    # `top` walks down from the title: the plot area starts below the title and subtitle.
    top = 0.99 - height(1.4, 12)
    if subtitle:
        sub = wrap(subtitle, 8.5)
        fig.text(0.01, top, sub, ha="left", va="top", fontsize=8.5, color="#555555")
        top -= height(sub.count("\n") + 1.5, 8.5)
    foot = "\n".join(wrap(line, 6.5) for line in (f"Source: {source}" if source else "",
                                                  f"Notes: {notes}" if notes else "", credit or "") if line)
    fig.text(0.01, 0.01, foot, ha="left", va="bottom", fontsize=6.5, color="#555555")
    # Fit the plot between the footer (source, notes, credit) and the title block.
    fig.tight_layout(rect=(0, 0.015 + height(foot.count("\n") + 1.6, 6.5), 1, top))


MAX_ROWS_SHOWN = 30  # a longer table is only written to its CSV


def datawrapper(df, name, *, title=None, subtitle=None, source=None, notes=None,
                credit=CREDIT, setup=None, dw_dir=Path("output/datawrapper")):
    """Save a chart's wide table for Datawrapper and show it, with the chart's words, to copy.

    The table must already be wide: the first column is the x value or region key, then one
    column per series (STYLE-GUIDE.md, section 9). A named index, or one of labels, becomes
    the first column; plain row numbers are dropped, even when a sort has shuffled them. The
    chart's words (title, subtitle, source, notes, credit) are written to `<dw_dir>/<name>.txt`
    and shown in the notebook. A table of MAX_ROWS_SHOWN rows or fewer is shown there too, without
    the row index: select it and paste it into Datawrapper's "Paste your data" step, then copy the
    words into its fields. For a longer table the CSV's path and size are shown instead: upload that
    file. Returns nothing, so a notebook cell that ends with this call does not print the table twice. `setup`, if given, is an instruction for the editor (such as reversing an
    axis); it is written last, as "Setup: ...", and is not shown to readers. Run as a script, the same is printed as text. Copies:
    2027-01-place and 2027-01-ballots pipeline/dw_table.py; keep them in step.
    """
    named = any(n is not None for n in df.index.names)
    if named or not pd.api.types.is_integer_dtype(df.index.dtype):
        df = df.reset_index()           # row labels are data: keep them as the first column
    else:
        df = df.reset_index(drop=True)  # plain row numbers, even shuffled by a sort: drop them
    dw_dir = Path(dw_dir); dw_dir.mkdir(parents=True, exist_ok=True)
    path = dw_dir / f"{name}.csv"
    df.to_csv(path, index=False)
    words = chart_words(title, subtitle, source, notes, credit) + ([f"Setup: {setup}"] if setup else [])
    # The words file holds Datawrapper's fields, one per line ("Title: ...", "Notes: ...").
    (dw_dir / f"{name}.txt").write_text("\n".join(words) + "\n")
    # Outside a notebook, print the words and the CSV; inside one, show them as HTML below.
    short = len(df) <= MAX_ROWS_SHOWN
    try:
        get_ipython  # noqa: F821  (defined only inside IPython and Jupyter)
    except NameError:
        print(f"Datawrapper table {path}:")
        print("\n".join(words))
        print(df.to_csv(index=False) if short else f"{len(df)} rows, {df.shape[1]} columns, in the file only.")
        return
    from html import escape
    from IPython.display import HTML, display
    # Jupyter and GitHub read a pair of $ signs as LaTeX; these classes tell MathJax 2 and 3
    # to leave the table and its words alone, so "$1.2 million" stays a dollar amount.
    _html = lambda s: HTML('<div class="tex2jax_ignore mathjax_ignore">' + s + '</div>')
    words_html = "<br>".join("<b>{}:</b> {}".format(*map(escape, w.split(": ", 1))) for w in words)
    display(_html(f"<p><b>Datawrapper table</b> <code>{path}</code>: {len(df)} rows, {df.shape[1]} columns. "
                 + ("Select the table and paste it into Datawrapper; copy the words into its fields." if short
                    else "Too long to show here: upload the file to Datawrapper, and copy the words into its fields.")
                 + f"</p><p>{words_html}</p>" + (df.to_html(index=False, na_rep="") if short else "")))
