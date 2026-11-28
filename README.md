# anuj-smm

**All-in-one SMM order placer + proxy hunter** — one command gives you an
interactive menu for Telegram reactions, Instagram likes and a free-proxy
hunter that keeps `alive_proxies.txt` fresh.

```
pip install anuj-smm
anuj-smm
```

Author: **anuj**

## Menu

```
┌─────────────────────────────────────────┐
│            SELECT SERVICE               │
├─────────────────────────────────────────┤
│  1) Telegram Reactions    (qty 50)      │
│  2) Instagram Likes       (qty 20)      │
│  3) Proxy Hunter          (refresh)     │
│  0) Exit                                │
└─────────────────────────────────────────┘
➤ Your choice:
```

* **1) Telegram Reactions** — qty hardcoded to 50
* **2) Instagram Likes** — qty hardcoded to 20, sends through the
  `leofame.com` free-likes endpoint (fresh form token per proxy, every
  request proxied, silent rotation until one gets through)
* **3) Proxy Hunter** — fetches 28 free proxy lists, verifies every
  candidate against **both** order gateways (Telegram + Instagram) and
  rewrites `alive_proxies.txt`

## Commands

| Command | What it does |
|---|---|
| `anuj-smm` | interactive menu (all three services) |
| `anuj-smm --version` | show version |
| `anuj-smm-hunter` | proxy hunter only |
| `python -m anuj_smm` | same as `anuj-smm` |

Hunter options pass through any of the commands:

```
anuj-smm --workers 120 --limit 500 --deadline 1800     (then pick 3)
anuj-smm-hunter --workers 120
```

## How orders are sent

* Every order **must** go through a proxy from `alive_proxies.txt`
* On failure it **silently rotates** to the next proxy until one succeeds
* The winning proxy is **promoted to #1** in the file (next run tries it first)
* Last response is saved: `last_order_telegram.json` / `last_order_instagram.json`
* Only the result box is printed — no noisy logs

## What counts as an "alive" proxy

The hunter probes **both gateways** with the *exact requests production
sends* — Telegram (socialfruit, empty link) and Instagram (leofame,
garbage link) — so **no order is ever placed**. Both must answer with a
real API response; a failed side is retried once (free exits drop
packets). Rejected:

* connection errors / timeouts
* HTTP 403 / 407 (banned / auth required)
* HTML block pages (Cloudflare / WAF)
* `VPN / Proxy usage detected` answers
* telegram-only or instagram-only exits (unusable for both services)

## First run

```
anuj-smm          → pick 3 (Proxy Hunter) → alive_proxies.txt ban jayega
anuj-smm          → pick 1 or 2 → link daalo → result box
```

## Requirements

Python 3.8+ with `requests` and `PySocks` (installed automatically).

## License

MIT
