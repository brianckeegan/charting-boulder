"""Reported campaign spending by category, 2015-2026.

Reads the city's expenditures from BoulderPublicData/Campaign-Finance at the commit pinned in
pipeline/finance_source.py (cached in the ignored data/raw/bpd/).
Writes data/processed/expenditures-by-category.csv (one row per year, committee, category, and
day, with the number of expenditures and their dollars) and
data/processed/expenditures-coverage.csv (one row per year: the latest filing and how many
candidate committees had filed the final report). No row names a payee, and the free-text
purposes are not written, because a payee or a purpose can name a private person.

Each expenditure's "Purpose" text is sorted into one category by the keyword rules below, in
order: the first rule that matches wins (loan repayments, refunds, transfers, and donations
first, since they are not campaign spending), so an entry such as "consulting; digital ads; mail
piece" counts as digital ads. The rules were written from the most common purposes by dollars;
the share left in "Other or unclear" is printed and pinned, so a reader can see how much the
rules miss. Advertising whose purpose does not say where it ran is placed by the payee's name
when the payee is a business (AD_PAYEES); the payee itself is never written.

Run from the folder (needs the network the first time, to fill data/raw/bpd/):
  python pipeline/expenditures.py
"""
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import finance_source

PROC = Path("data/processed")

# Category rules, in priority order. Each pattern is matched against the lowercased purpose.
NOT_SPENDING = "Not campaign spending"  # loan repayments, refunds, transfers, donations
CATEGORIES = [
    # Checked first: money that leaves a committee without buying anything for the campaign.
    # spending.py reports it apart and leaves it out of the spending totals and charts, since
    # counting a repaid loan or a refund would overstate what a campaign bought.
    (NOT_SPENDING, r"loan|repay|refund|\breturn|donat|contribution|surplus|transfer|charit|"
                   r"scholarship|matching fund"),
    ("Digital ads and websites", r"digital|online|internet|facebook|\bmeta\b|google|instagram|social media|"
                                 r"pre-?roll|streaming|web ?site|\bweb\b|e-?mail|text(ing)?\b|\bsms\b|"
                                 r"youtube|hulu|spotify|boosted|\bposts?\b"),
    ("Mail", r"mail|postcard|postage|\busps\b|post office|stamps|letter"),
    ("Print and signs", r"print|yard ?signs?|\bsigns?\b|signage|banner|literat|\blit\b|leaflet|insert|"
                        r"door ?hanger|flyer|brochure|button|sticker|t-?shirt|palm ?card|rack ?card|"
                        r"business card|materials|copies|copying"),
    ("Newspaper ads", r"newspaper|nespaper|daily camera|boulder weekly|colorado daily|yellow scene|"
                      r"voter'?s? guide|vote guide|times-call|\bpaper\b"),
    ("TV, radio, and outdoor ads", r"cable|broadcast|television|\btv\b|radio|billboard|\bbus\b|audio"),
    ("Other or unspecified ads", r"advertis|\bads?\b|media placement|media buy|media|sponsor|marketing"),
    ("Field and voter contact", r"canvass|phone ?bank|gotv|get out the vote|voter (contact|outreach|engagement)|"
                                r"door|field|volunteer|walk"),
    ("Consultants, staff, and polling", r"consult|manag|salary|wage|staff|payroll|poll|survey|design|"
                                        r"strateg|research|photograph|video|production|graphic|writing|"
                                        r"communications|campaign services|professional services|admin|"
                                        r"assist|labor|creative|billable|film|\bdata\b|database|voter file"),
    ("Events", r"event|food|cater|venue|rent(al)?\b|room|coffee|refreshment|party|beverage|pizza|meeting|"
               r"celebration|launch"),
    ("Fees, legal, and administration", r"fee|bank|actblue|act blue|processing|merchant|legal|attorney|"
                                        r"lawyer|accounting|compliance|software|subscription|office|supplies|"
                                        r"hosting|domain|filing|travel|mileage|parking|insurance|reimburse|"
                                        r"correct|adjust"),
]
OTHER = "Other or unclear"


# Most advertising purposes say only "advertising" or "ads". For those, the payee says
# where the ad ran. The rules read only business payees (no first name given), match outlet
# and platform names or generic agency words, and never write the payee anywhere.
AD_PAYEES = [
    # Prairie Mountain Media publishes the Daily Camera; filers spell it many ways.
    ("Newspaper ads", r"camera|colorado daily|boulder weekly|\bpr(airie|arie|aire|arrie)\b|yellow scene|newspaper|"
                      r"times-call|longmont times|colorado hometown|denver post|colorado sun|"
                      r"boulder reporting|business report"),
    ("Digital ads and websites", r"facebook|\bmeta\b|google|instagram|nextdoor|youtube|hulu|spotify|"
                                 r"twitter|reddit|tiktok|adroll|simpli\.?fi|streaming|digital"),
    ("TV, radio, and outdoor ads", r"comcast|xfinity|spectrum|effectv|viamedia|kgnu|kbco|kunc|\bcpr\b|"
                                   r"public radio|radio|\bkdvr|\bkusa|9news|\bkmgh|\btv\b|broadcast|iheart|"
                                   r"audacy|entercom|bonneville|cumulus|\brtd\b|outfront|lamar|clear channel|"
                                   r"billboard"),
    ("Ad agencies (medium not reported)", r"media|strateg|communicat|advertis|marketing|agency|creative|"
                                          r"partners|group"),
]
ADS = "Other or unspecified ads"


def category(purpose, payee_last="", payee_first=""):
    """The spending category of one expenditure, from its purpose and, for bare ads, its payee.

    The first CATEGORIES rule that matches the purpose wins; no match is OTHER. An ad with no
    outlet in its purpose ("Other or unspecified ads") is placed by AD_PAYEES when the payee
    has no first name (a business, not a person).
    """
    p = (purpose or "").lower()
    for name, pattern in CATEGORIES:
        if re.search(pattern, p):
            break
    else:
        return OTHER
    if name == ADS and not (payee_first or "").strip():
        v = (payee_last or "").lower()
        for ad, pattern in AD_PAYEES:
            if re.search(pattern, v):
                return ad
        if re.search(r"media placement|media buy", p):
            return "Ad agencies (medium not reported)"
    return name


def tdate(s):
    """A "YYYY-MM-DD" date, or None when the filing has no valid date."""
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        return None


# The category rules above are this folder's own; BoulderPublicData does not categorize
# spending. The expenditures come from BoulderPublicData's current table (amendments
# resolved), at the commit pinned in finance_source.py.
E = finance_source.load("expenditures")
E = E[E.election_year.astype(int).between(2015, 2026)]
rows, cover = [], []
for y, recs in E.groupby(E.election_year.astype(int)):
    # How complete the year's reporting is: the latest filing date, and how many candidate
    # committees have filed the final report, due 30 days after the election. Figure 10's
    # notes cite it, so a reader knows whether the latest spending is final.
    cand_rows = recs[(recs.committee_type == "Official Candidate Committee") & (recs.candidate_name != "")]
    final = cand_rows[cand_rows.report.str.contains("30th day after")]
    filed = [d for d in map(tdate, recs.filing_date) if d]
    cover.append(dict(year=y, latest_filing=str(max(filed)) if filed else "",
                      candidates=cand_rows.candidate_name.nunique(), candidates_with_final_report=final.candidate_name.nunique()))
    eday = datetime.strptime(recs.election_date.iloc[0], "%Y-%m-%d").date()
    for r in recs.itertuples():
        # The same campaign key as the daily ledger (retrieval.py), so the two tables join.
        cid = (f"{y}|cand|{r.candidate_name}" if r.committee_type == "Official Candidate Committee" and r.candidate_name
               else f"{y}|issue|{r.committee_name}")
        d = tdate(r.transaction_date)
        rows.append(dict(year=y, campaign_id=cid, committee_type=r.committee_type,
                         category=category(r.purpose, r.payee_last_name_as_filed, r.payee_first_name_as_filed),
                         date=d, days_before=(eday - d).days if d else None, amount=float(r.amount or 0)))
X = pd.DataFrame(rows)
out = (X.groupby(["year", "campaign_id", "committee_type", "category", "date", "days_before"], dropna=False)
        .agg(n=("amount", "size"), dollars=("amount", "sum")).reset_index())
out.sort_values(["year", "campaign_id", "category", "date"]).to_csv(PROC / "expenditures-by-category.csv", index=False)
pd.DataFrame(cover).to_csv(PROC / "expenditures-coverage.csv", index=False)
print(pd.DataFrame(cover).tail(3).to_string(index=False))

# Each category's share of all dollars, printed so a reader can see how much "Other or unclear" holds.
share = X.groupby("category").amount.sum() / X.amount.sum()
print("expenditures", len(X), "dollars", round(X.amount.sum()))
print((100 * share).round(1).sort_values(ascending=False).to_string())
