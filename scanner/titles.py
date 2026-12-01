"""Listing/comp title guards for reprints and vintage editions.

2026 30th Celebration "Classic" reprints and 2021 Celebrations reprints reuse
original collector numbers (e.g. Charizard 4/102, Magikarp 203/193), so they
must never be priced against the original card's comps, and original listings
must not use reprint sales as comps.

Vintage Base Set / Neo / WOTC editions (1st Edition, Shadowless, Unlimited)
also have very different prices; a listing that names an edition should only
be priced from same-edition comps (or comps with no conflicting edition marker).
"""
from __future__ import annotations
import re

# 30th Classic / Celebrations / KSA reprints. "classic" alone is not enough
# (could be flavor text); require the 30th Classic or Classic Collection product.
_REPRINT_RE = re.compile(
    r"""
    \b30th\b
    | \bceleb(?:ration)?s?\b
    | \bksa\b
    | \bclsc\s*coll(?:ection)?\b
    | \bclassic\s*coll(?:ection)?\b
    | \b30th\s+classic\b
    | \bclassic\s+base\s+set\b
    | \b2026\b.{0,80}\bclassic\b
    | \bclassic\b.{0,80}\b2026\b
    | \b2021\b.{0,80}\b(?:celeb(?:ration)?s?|clsc|classic)\b
    | \b(?:celeb(?:ration)?s?|clsc|classic)\b.{0,80}\b2021\b
    """,
    re.IGNORECASE | re.VERBOSE,
)

_FIRST_ED_RE = re.compile(r"\b(?:1st|first)\s*ed(?:ition)?\b", re.IGNORECASE)
_SHADOWLESS_RE = re.compile(r"\bshadowless\b", re.IGNORECASE)
_UNLIMITED_RE = re.compile(r"\bunlimited\b", re.IGNORECASE)

EDITION_1ST = "1st"
EDITION_SHADOWLESS = "shadowless"
EDITION_UNLIMITED = "unlimited"


def is_reprint(title: str) -> bool:
    """True when the title looks like a Celebrations / 30th Classic / KSA reprint."""
    return bool(title and _REPRINT_RE.search(title))


def edition_of(title: str) -> str | None:
    """Return '1st', 'shadowless', 'unlimited', or None if no edition is named.

    1st Edition wins over Shadowless when both appear (people sometimes label
    1st Edition slabs as '1st Edition Shadowless').
    """
    if not title:
        return None
    if _FIRST_ED_RE.search(title):
        return EDITION_1ST
    if _SHADOWLESS_RE.search(title):
        return EDITION_SHADOWLESS
    if _UNLIMITED_RE.search(title):
        return EDITION_UNLIMITED
    return None


def edition_compatible(listing_edition: str | None, comp_edition: str | None) -> bool:
    """Whether a sold-comp edition may be used to price a listing.

    When the listing names an edition, allow same-edition comps and comps with
    no edition marker; reject a conflicting marker (e.g. 1st Ed comps for an
    Unlimited listing). When the listing does not name an edition, still reject
    1st Edition and Shadowless comps so those higher prints cannot inflate an
    unmarked / Unlimited card.
    """
    if listing_edition is None:
        return comp_edition in (None, EDITION_UNLIMITED)
    if comp_edition is None:
        return True
    return listing_edition == comp_edition


def title_compatible(listing_title: str, comp_title: str) -> bool:
    """True when a sold-comp title may be used to price this listing."""
    if is_reprint(listing_title) != is_reprint(comp_title):
        return False
    return edition_compatible(edition_of(listing_title), edition_of(comp_title))
