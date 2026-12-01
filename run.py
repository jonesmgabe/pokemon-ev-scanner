#!/usr/bin/env python3
"""Scan -> site/index.html + site/steals.json.
  python3 run.py --out site [--prev-url https://jonesmgabe.github.io/pokemon-ev-scanner/]"""
from __future__ import annotations
import argparse, hashlib, html, json, os, re, sys, traceback
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from scanner import pricecharting as pcm, ebay
from scanner.titles import is_reprint

ROOT = Path(__file__).resolve().parent
ET = ZoneInfo("America/New_York")


def evaluate(src, card, set_, grader, grade, price, link, prod, cfg, extra=None, variant=""):
    if price is None:
        return None
    try:
        price = float(price)
    except (TypeError, ValueError):
        return None
    if grade is None or not (cfg["min_grade"] <= grade <= cfg["max_grade"]): return None
    listing_title = (extra or {}).get("listing_title") or ""
    # Reprints that share a collector number with the original are not priced
    # against the original product; skip them (no separate reprint watchlist).
    if is_reprint(listing_title):
        return None
    fv, basis, ncomps = pcm.fair_value(prod, grade, grader, cfg, variant, listing_title=listing_title)
    if not fv or fv < cfg["min_fair_value"]: return None
    pop = pcm.pop_for(prod, grade, grader, variant)
    if pop is not None and pop > cfg["max_pop"]: return None
    disc = round(100 * (1 - price / fv), 1)
    item = {"id": hashlib.sha1(f"{src}|{link}|{price}".encode()).hexdigest()[:16], "source": src, "card": card, "set": set_,
            "grader": grader or "?", "grade": grade, "variant": variant, "pop": pop, "list_price": price, "fair_value": fv,
            "discount_pct": disc, "confidence": basis.split(":")[0], "fair_value_basis": basis, "comps_used": ncomps, "link": link}
    item.update(pcm.comp_snapshot(prod, grade, grader, variant, listing_title=listing_title))
    item.update(extra or {})
    return item if disc >= cfg["min_discount_pct"] else None


def scan(cfg):
    pc = pcm.PC(cfg["request_delay_s"]); steals, status = [], {}
    # 1) PriceCharting marketplace
    try:
        n = 0
        for cid in cfg["pricecharting_condition_ids"]:
            for o in pc.offers(cid):
                grade = pcm.grade_from_label(o["label"])
                if grade is None or not (cfg["min_grade"] <= grade <= cfg["max_grade"]): continue
                n += 1
                try:
                    d = pc.offer_detail(o["offer_url"])
                    if not d["product_url"] or "InStock" not in d["availability"]: continue
                    prod = pc.product(d["product_url"])
                    listing_title = f'{o["card"]} {o["set"]} {o.get("label") or ""}'.strip()
                    s = evaluate("PriceCharting Marketplace", o["card"], o["set"], d["grader"], grade, o["price"],
                                 o["offer_url"], prod, cfg, {"cert": d["cert"], "price_includes_shipping": o["shipping_included"], "comps_url": d["product_url"], "listing_title": listing_title}, pcm.variant_from_label(o["label"]))
                    if s: steals.append(s)
                except Exception as e:
                    print("offer error", o["offer_url"], e, file=sys.stderr)
        status["PriceCharting Marketplace"] = f"ok: {n} graded {cfg['min_grade']}-{cfg['max_grade']} listings checked"
    except Exception as e:
        status["PriceCharting Marketplace"] = f"error: {e}"
    # 2) eBay Browse API (key-gated) — strict set+number match per watchlist entry
    if ebay.available():
        try:
            n = 0
            matched = 0
            for entry in cfg["ebay_watchlist"]:
                url = entry["product_url"]
                prod = pc.product(url)
                card_label = f'{entry["name"]} #{entry["number"]}'
                for it in ebay.search(ebay.search_query(entry)):
                    n += 1
                    if it.get("price") is None:
                        continue
                    if not ebay.listing_matches(it["title"], entry):
                        continue
                    matched += 1
                    s = evaluate("eBay", card_label, entry["set"], it["grader"], it["grade"], it["price"], it["url"], prod, cfg,
                                 {"price_includes_shipping": it["shipping_included"], "comps_url": url,
                                  "match": "exact set+number title match", "listing_title": it["title"]})
                    if s: steals.append(s)
            status["eBay"] = (f"ok: {n} graded listings fetched, {matched} exact set+number matches "
                              f"across {len(cfg['ebay_watchlist'])} watchlist cards")
        except Exception as e:
            status["eBay"] = f"error: {e}"
    else:
        status["eBay"] = "skipped: needs EBAY_CLIENT_ID / EBAY_CLIENT_SECRET repo secrets (free eBay developer app)"
    for k, v in {"TCGplayer": "no public graded-listing API (partner API closed to new devs); not scraped",
                 "Fanatics Collect / Goldin / Alt / Courtyard": "listings render via private JS APIs; no public API -> not used",
                 "Heritage": "403 to automated requests; no public API",
                 "130point / PSA pop / eBay sold pages": "403 to automated requests; PriceCharting comps + pop used instead",
                 "Facebook Marketplace": "no API, login-walled, ToS bans scraping -> not feasible"}.items():
        status[k] = v
    # Never emit steals with a null/missing price
    steals = [s for s in steals if s.get("list_price") is not None]
    steals.sort(key=lambda s: -s["discount_pct"])
    return steals, status


def _fmt_grade(s):
    g = str(s["grade"]).removesuffix(".0")
    if s.get("variant"):
        g += " " + s["variant"]
    return g


def _comps_block(s, e):
    """Compact HTML for own + peer comps under a steal."""
    own = s.get("own_comps") or []
    peers = s.get("peer_comps") or []
    if not own and not peers:
        return '<p class="m comps-empty">No recent sold comps on PriceCharting for this grade.</p>'
    parts = ['<div class="comps">']
    if own:
        parts.append(f'<div class="comps-col"><div class="comps-h">Own ({e(s.get("grader") or "?")} {_fmt_grade(s)})</div><table class="ct">')
        parts.append("<tr><th>Date</th><th>Price</th><th>Sale</th></tr>")
        for c in own:
            title = e((c.get("title") or "")[:80])
            price = c.get("price")
            price_s = f"${price:,.2f}" if isinstance(price, (int, float)) else ""
            date_s = e(c.get("date") or "")
            if c.get("link"):
                sale = f'<a href="{e(c["link"])}" target=_blank title="{title}">{title or "sold"}</a>'
            else:
                sale = f'<span title="{title}">{title or "sold"}</span>'
            parts.append(f"<tr><td>{date_s}</td><td>{price_s}</td><td class=m>{sale}</td></tr>")
        parts.append("</table></div>")
    if peers:
        parts.append('<div class="comps-col"><div class="comps-h">Peer graders (same grade)</div><table class="ct">')
        parts.append("<tr><th>Grader</th><th>Last sale</th><th>Median</th></tr>")
        for p in peers:
            sales = p.get("sales") or []
            last = sales[0] if sales else {}
            last_price = last.get("price")
            last_s = ""
            if last.get("date") is not None and isinstance(last_price, (int, float)):
                last_s = f'{e(last["date"])} · ${last_price:,.2f}'
                if last.get("link"):
                    last_s = f'<a href="{e(last["link"])}" target=_blank>{last_s}</a>'
            med = p.get("median")
            med_s = f"${med:,.2f}" if isinstance(med, (int, float)) else ""
            parts.append(f'<tr><td>{e(p.get("grader") or "")}</td><td>{last_s}</td><td>{med_s}</td></tr>')
        parts.append("</table></div>")
    parts.append("</div>")
    return "".join(parts)


def write_site(out, steals, status, cfg):
    out.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc)
    doc = {"generated_at": now.isoformat(timespec="seconds"), "count": len(steals), "criteria": {k: cfg[k] for k in
           ["min_grade", "max_grade", "max_pop", "min_discount_pct", "min_fair_value", "min_comps", "comp_max_age_days"]},
           "sources": status, "steals": steals}
    (out / "steals.json").write_text(json.dumps(doc, indent=2))
    e = html.escape
    cards = []
    for s in steals:
        pop = "" if s["pop"] is None else s["pop"]
        comps_link = f' · <a href="{e(s["comps_url"])}" target=_blank>PC comps</a>' if s.get("comps_url") else ""
        cards.append(
            f'<article class="steal">'
            f'<div class="steal-main">'
            f'<div><b>{e(s["card"])}</b><br><span class=m>{e(s["set"])}</span></div>'
            f'<div>{e(_fmt_grade(s))}<br><span class=m>{e(s["grader"])}</span></div>'
            f'<div>pop {pop}<br><span class=m>{e(s["source"])}</span></div>'
            f'<div><b>${s["list_price"]:,.2f}</b><br><span class=m title="{e(s["fair_value_basis"])}">fair ${s["fair_value"]:,.2f}</span></div>'
            f'<div><b>{s["discount_pct"]}%</b> off<br><span class=m>{e(s["confidence"])}</span></div>'
            f'<div><a href="{e(s["link"])}" target=_blank>listing</a>{comps_link}</div>'
            f"</div>"
            f"{_comps_block(s, e)}"
            f"</article>"
        )
    body_steals = "".join(cards) or '<p class=m>No listings meet the steal criteria right now.</p>'
    srcs = "".join(f"<li><b>{e(k)}</b>: {e(v)}</li>" for k, v in status.items())
    c = doc["criteria"]
    (out / "index.html").write_text(f"""<!doctype html><html><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Pokemon Graded +EV Steals</title><style>
body{{font-family:system-ui,sans-serif;margin:16px;background:#111;color:#eee}}
a{{color:#6cf}}.m{{color:#aaa;font-size:13px}}
.steal{{border:1px solid #333;border-radius:8px;padding:10px 12px;margin:12px 0;background:#181818}}
.steal-main{{display:grid;grid-template-columns:2fr 1fr 1fr 1fr 1fr 1fr;gap:8px;align-items:start}}
@media(max-width:800px){{.steal-main{{grid-template-columns:1fr 1fr}}}}
.comps{{display:flex;flex-wrap:wrap;gap:16px;margin-top:10px}}
.comps-col{{flex:1;min-width:240px}}
.comps-h{{font-size:13px;color:#bbb;margin-bottom:4px}}
.ct{{border-collapse:collapse;width:100%;font-size:12px}}
.ct td,.ct th{{border-bottom:1px solid #333;padding:3px 6px;text-align:left}}
.ct th{{color:#aaa;font-weight:600}}
</style></head><body>
<h1>Pokemon Graded +EV Steals</h1><p class=m>Updated {now.astimezone(ET):%Y-%m-%d %I:%M %p} ET · {len(steals)} steals · grades {c['min_grade']}-{c['max_grade']}, pop &le; {c['max_pop']} (PSA/CGC where known; filter skipped when unknown),
&ge;{c['min_discount_pct']}% below fair value, fair value &ge; ${c['min_fair_value']} · <a href=steals.json>steals.json</a></p>
{body_steals}
<p class=m>Fair value = median of recent same-grader same-grade eBay sold comps (via PriceCharting); else PriceCharting grade guide &times; grader haircut. Own comps = last sales of this grader/grade; peer comps = other graders at the same numeric grade (median of recent sales). Always verify the card, variant, and slab before buying.</p>
<h3>Sources</h3><ul class=m>{srcs}</ul></body></html>""")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="site"); a = ap.parse_args()
    cfg = json.loads((ROOT / "config.json").read_text())
    steals, status = scan(cfg)
    write_site(Path(a.out), steals, status, cfg)
    print(json.dumps({"steals": len(steals), "sources": status}, indent=1))


if __name__ == "__main__":
    main()
