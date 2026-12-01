# Pokemon graded-card +EV steal scanner

Finds graded Pokemon cards (grades 1-10 incl. half grades, 9.5, and 10 variants such as CGC Pristine / BGS Black Label, low pop) listed well below fair value. Runs every 3 hours via GitHub Actions and publishes
https://jonesmgabe.github.io/pokemon-ev-scanner/ plus `steals.json` (stable `id` per listing+price, for new-item alerts).

- Listings: PriceCharting Marketplace (public pages), eBay Browse API (optional: add `EBAY_CLIENT_ID` / `EBAY_CLIENT_SECRET` repo secrets from a free developer.ebay.com app). `ebay_watchlist` entries are structured (set + number + PriceCharting URL + language); only titles that clearly match that exact set/number are kept, and reprint/other-set keywords are rejected. 30th Celebration Classic, 2021 Celebrations, and KSA reprints that reuse an original collector number are skipped rather than priced against the original.
- Fair value: median of recent same-grader, same-grade eBay sold comps shown on the card's PriceCharting page; fallback PriceCharting grade guide x grader haircut. `confidence` = high / medium / low. Sold comps whose titles are a reprint of the other kind, or a conflicting vintage edition (1st Edition / Shadowless vs Unlimited), are excluded.
- Pop: PSA/CGC pop from PriceCharting (0 is treated as unknown).
- Not used: TCGplayer, Fanatics Collect, Goldin, Alt, Courtyard, Heritage, 130point, PSA pop site, Facebook Marketplace (no public API, blocks bots, or ToS forbids scraping).

Tune thresholds in `config.json`. Run locally: `python3 run.py --out site`.
