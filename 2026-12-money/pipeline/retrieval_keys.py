"""Donor-name cleaning, copied verbatim from retrieval.py so other scripts can use it without
running the retrieval. Keep the two in step."""
import re, unicodedata

SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "md", "phd", "esq", "dds", "cpa"}
ORG_WORDS = re.compile(r"\b(llc|inc|corp|co|company|ltd|lp|llp|pc|p\.c|group|associates|partners|properties|holdings|trust|foundation|fund|committee|pac|union|local \d+|realty|homes|development|enterprises|ventures|investments|management|design|construction|architects|consulting|services|bank|church|club|council|association|assn|society|alliance|coalition|action|dsa|afl|cio|ucc|neighbors|citizens|friends of|boulder county|city of)\b", re.I)

def norm_text(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().replace("&", " and ")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()

def clean_name(first, last):
    raw = f"{first} {last}"
    is_org = bool(ORG_WORDS.search(raw)) and not re.search(r"\b(jr|sr|iii)\b", raw, re.I)
    if is_org or not first.strip():
        return "", norm_text(last if norm_text(first) == norm_text(last) else raw), True
    f = norm_text(re.sub(r"[;,].*$", "", first)); l = norm_text(re.sub(r"[;,].*$", "", last))
    l = " ".join(w for w in l.split() if w not in SUFFIXES); f = " ".join(w for w in f.split() if w not in SUFFIXES)
    return (f.split()[0] if f else ""), l, False

