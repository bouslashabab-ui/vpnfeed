# VPN feed generator

Builds a country-grouped list of free ss/vless/vmess configs, tests each host with a TCP connect, geolocates the reachable ones and keeps the 12 fastest per country.

- `gen.py` writes `vpn.json.new` as `{"updated": <epoch>, "countries": {"CC": [uri, ...]}}`.
- The Egypt pass at the end fetches a wider pool and keeps any host inside Egypt's allocated IP ranges (AFRINIC + RIPE, cached 7 days). Public lists almost never carry Egyptian servers, so EG is usually empty.
- Deploy: copy `vpn.json.new` to `dist/vpn.json` and push `dist` to the Cloudflare Pages project `vpn-eg-feed` (token and account id live in the vault, never in this repo).
- Cadence used: every 3 hours.
