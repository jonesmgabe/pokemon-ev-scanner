"""eBay Browse API (official). Needs a free eBay developer app:
EBAY_CLIENT_ID / EBAY_CLIENT_SECRET as repo secrets. Without them this source
is skipped. Each watchlist entry is a specific PriceCharting product (set +
number + language); listings are accepted only when the title clearly matches
that exact card."""
from __future__ import annotations
import base64, os, re
import requests
from scanner.titles import is_reprint

TOKEN_URL = "https://api.ebay.com/identity/v1/oauth2/token"
SEARCH_URL = "https://api.ebay.com/buy/browse/v1/item_summary/search"
GR = r"(PSA|CGC|BGS|BECKETT|SGC|TAG|ACE)"

# Keywords that usually mean a different card/print than a vintage English holo.
# A pattern is ignored for an entry when it also matches that entry's own
# name/set/aliases (so "Umbreon ex" may contain \bex\b, "Dark Charizard" may
# contain Dark, "Prismatic Evolutions" may contain Evolutions).
_REJECT_PATTERNS = [
    r"celebrations",
    r"classic\s*collection",
    r"legendary\s*collection",
    r"\bjapanese\b",
    r"\bjpn\b",
    r"\bjp\b",
    r"\bgx\b",
    r"\bvmax\b",
    r"\bvstar\b",
    r"\bradiant\b",
    r"\bdark\b",
    r"\bevolutions\b",  # XY Evolutions; Prismatic Evolutions targets keep it via allow
    r"\bex\b",
    r"\bpromo\b",
    r"\breverse\s*holo\b",
    r"\bshadowless\b",  # distinct comps from unlimited; opt-in via entry if wanted
    r"\b1st\s*ed(?:ition)?\b",  # distinct comps; opt-in via entry if wanted
]


def available():
    return bool(os.environ.get("EBAY_CLIENT_ID") and os.environ.get("EBAY_CLIENT_SECRET"))


def _token():
    auth = base64.b64encode(f"{os.environ['EBAY_CLIENT_ID']}:{os.environ['EBAY_CLIENT_SECRET']}".encode()).decode()
    r = requests.post(TOKEN_URL, headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
                      data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"}, timeout=60)
    r.raise_for_status(); return r.json()["access_token"]


def parse_grade(title):
    m = re.search(GR + r"\s*(?:GEM\s*MINT\s*|MINT\s*|NM-MT\s*|NM\s*|EX-MT\s*|VG-EX\s*)?(\d{1,2}(?:\.5)?)\b", title.upper())
    if not m: return None, None
    g = m.group(1).replace("BECKETT", "BGS"); v = float(m.group(2))
    return (g, v) if 1 <= v <= 10 else (None, None)


def search_query(entry):
    """Tight Browse API query for one watchlist card."""
    return f'{entry["name"]} {entry["number"]} {entry["set"]} graded'


def listing_matches(title: str, entry: dict) -> bool:
    """True only when the listing title is clearly the watchlist card.

    Requires the exact collector number (e.g. 4/102), a set alias, English
    (unless the entry is non-English), a parseable grader+grade (checked by
    callers via parse_grade), and none of the reprint/other-set reject
    keywords unless those words are part of the target itself.
    """
    if not title or not entry:
        return False
    number = entry.get("number") or ""
    if "/" not in number:
        return False
    left, right = number.split("/", 1)
    if not re.search(rf"\b{re.escape(left.strip())}\s*/\s*{re.escape(right.strip())}\b", title, re.I):
        return False

    aliases = entry.get("set_aliases") or [entry.get("set", "")]
    if not any(a and re.search(re.escape(a), title, re.I) for a in aliases):
        return False

    lang = (entry.get("language") or "English").lower()
    if lang == "english" and re.search(r"\bjapanese\b|\bjpn\b|\bjp\b", title, re.I):
        return False

    allow_blob = " ".join([
        entry.get("name") or "",
        entry.get("set") or "",
        " ".join(aliases),
        " ".join(entry.get("allow_keywords") or []),
    ])
    # Skip 30th / Celebrations / KSA reprints unless the watchlist target is itself a reprint.
    if is_reprint(title) and not is_reprint(allow_blob):
        return False
    for pat in _REJECT_PATTERNS:
        if re.search(pat, title, re.I) and not re.search(pat, allow_blob, re.I):
            return False
    return True


def search(query, limit=50):
    tok = _token()
    r = requests.get(SEARCH_URL, headers={"Authorization": f"Bearer {tok}", "X-EBAY-C-MARKETPLACE-ID": "EBAY_US"},
                     params={"q": query, "category_ids": "183454", "filter": "buyingOptions:{FIXED_PRICE},conditionIds:{2750}", "limit": limit}, timeout=60)
    r.raise_for_status()
    out = []
    for it in r.json().get("itemSummaries", []):
        title = it.get("title") or ""
        g, v = parse_grade(title)
        if not g:
            continue
        pv = (it.get("price") or {}).get("value")
        if pv is None:
            continue
        try:
            price = float(pv)
        except (TypeError, ValueError):
            continue
        ship_raw = None
        opts = it.get("shippingOptions") or []
        if opts:
            ship_raw = (opts[0].get("shippingCost") or {}).get("value")
        ship = None
        if ship_raw is not None:
            try:
                ship = float(ship_raw)
            except (TypeError, ValueError):
                ship = None
        total = price + (ship if ship is not None else 0)
        out.append({"title": title, "grader": g, "grade": v, "price": total,
                    "url": it.get("itemWebUrl"), "shipping_included": ship})
    return out
