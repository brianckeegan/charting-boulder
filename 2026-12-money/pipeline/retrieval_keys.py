"""Donor-name cleaning, copied verbatim from retrieval.py so other scripts can use it without
running the retrieval. Keep the two in step.

Reads and writes nothing. It is a module, not a script: polarization.py, linkage_prep.py, and
donor_precincts.py import clean_name() so a name is cleaned the same way everywhere a donor is
keyed or matched to a voter.
"""
import re, unicodedata

SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "md", "phd", "esq", "dds", "cpa"}
ORG_WORDS = re.compile(r"\b(llc|inc|corp|co|company|ltd|lp|llp|pc|p\.c|group|associates|partners|properties|holdings|trust|foundation|fund|committee|pac|union|local \d+|realty|homes|development|enterprises|ventures|investments|management|design|construction|architects|consulting|services|bank|church|club|council|association|assn|society|alliance|coalition|action|dsa|afl|cio|ucc|neighbors|citizens|friends of|boulder county|city of)\b", re.I)

def norm_text(s):
    """Lowercase ASCII text: accents dropped, "&" spelled "and", punctuation to spaces, spaces collapsed."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()

def clean_name(first, last):
    """Clean a filed first and last name into (first word of first name, last name, is_org).

    An organization (a name with a word in ORG_WORDS, or no first name) comes back as
    ("", its whole cleaned name, True). For a person, text after a comma or semicolon and
    suffixes such as "jr" or "md" are dropped, and only the first word of the first name is
    kept, so "Mary Ann" and "Mary" give the same key.
    """
    raw = f"{first} {last}"
    # "Jr", "Sr", and "III" look like a person even if another word matches ORG_WORDS.
    is_org = bool(ORG_WORDS.search(raw)) and not re.search(r"\b(jr|sr|iii)\b", raw, re.I)
    if is_org or not first.strip():
        # Some filers repeat the organization's name in both fields; keep it once.
        return "", norm_text(last if norm_text(first) == norm_text(last) else raw), True
    f = norm_text(re.sub(r"[;,].*$", "", first)); l = norm_text(re.sub(r"[;,].*$", "", last))
    l = " ".join(w for w in l.split() if w not in SUFFIXES); f = " ".join(w for w in f.split() if w not in SUFFIXES)
    return (f.split()[0] if f else ""), l, False

