#!/usr/bin/env python3
"""Amazon comparison shopping through Canopy (canopyapi.co), using your own key.

Two steps, so Claude can judge relevance in between:

  python3 compare.py search "cordless vacuum"            # 1 request
  python3 compare.py details B0GVRVCKZH B0F2B29SPC ...    # 1 request per ASIN

Options: --domain US|UK|CA|DE|...  (default US), --pages N on search (1 request per page).
Responses are cached for 24 hours in ~/.cache/amazon-price-compare, so re-running
the same search or ASIN costs nothing.

Needs a Canopy API key: CANOPY_API_KEY in the environment, or saved once with `compare.py setup`.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://rest.canopyapi.co/api/amazon"
CACHE = os.path.expanduser("~/.cache/amazon-price-compare")
CACHE_TTL = 24 * 3600
MIN_RATING = 4.0
MIN_RATINGS = 50

REQUESTS = {"sent": 0, "cached": 0}


class SkipProduct(Exception):
    pass


# ---------------------------------------------------------------- fetching

def _cache_path(path, params):
    h = hashlib.sha1(json.dumps([path, params], sort_keys=True).encode()).hexdigest()[:16]
    return os.path.join(CACHE, f"{h}.json")


def fetch(path, params, key, fatal=True):
    cp = _cache_path(path, params)
    if os.path.exists(cp) and time.time() - os.path.getmtime(cp) < CACHE_TTL:
        REQUESTS["cached"] += 1
        with open(cp) as f:
            return json.load(f)
    url = f"{BASE}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"API-KEY": key, "Accept": "application/json"})
    REQUESTS["sent"] += 1
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code in (401, 402, 429) or fatal:
            msg = {401: "API key rejected. Run compare.py setup --force to paste a new one.",
                   402: "Out of Canopy credits (free plan used up for this month).",
                   429: "Canopy rate limit hit. Wait a minute and retry."}.get(e.code, e.read().decode()[:300])
            sys.exit(f"Canopy error {e.code}: {msg}")
        raise SkipProduct(f"HTTP {e.code}")
    except (TimeoutError, urllib.error.URLError, OSError) as e:
        if fatal:
            sys.exit(f"Canopy request failed: {e}")
        raise SkipProduct(f"timeout or network error: {e}")
    os.makedirs(CACHE, exist_ok=True)
    with open(cp, "w") as f:
        json.dump(data, f)
    return data


# ---------------------------------------------------------------- pricing

def price_value(p):
    return p.get("value") if isinstance(p, dict) else None


def coupon_saving(coupon, price):
    """Turn a coupon label into dollars off. 'Apply $37 coupon' -> 37, 'Save 10%' -> 10% of price."""
    label = (coupon or {}).get("label") if isinstance(coupon, dict) else coupon
    if not label or price is None:
        return 0.0, label
    m = re.search(r"\$\s?(\d+(?:\.\d+)?)", label)
    if m:
        return min(float(m.group(1)), price), label
    m = re.search(r"(\d+(?:\.\d+)?)\s?%", label)
    if m:
        return round(price * float(m.group(1)) / 100, 2), label
    return 0.0, label


UNIT_PATTERNS = [
    r"pack of (\d+)", r"(\d+)\s*-?\s*pack\b", r"(\d+)\s*-?\s*pk\b", r"(\d+)\s*(?:count|ct)\b",
    r"set of (\d+)", r"(\d+)\s*(?:pcs|pieces|pairs)\b",
]


def unit_count(title):
    t = (title or "").lower()
    for pat in UNIT_PATTERNS:
        m = re.search(pat, t)
        if m and 1 < int(m.group(1)) <= 1000:
            return int(m.group(1))
    return 1


def priced(title, price, coupon):
    off, label = coupon_saving(coupon, price)
    eff = round(price - off, 2) if price is not None else None
    units = unit_count(title)
    return {
        "price": price,
        "coupon": label,
        "coupon_off": off or None,
        "effective_price": eff,
        "units_guess": units,
        "price_per_unit": round(eff / units, 2) if eff is not None else None,
    }


AMAZON_HOSTS = {"US": "amazon.com", "UK": "amazon.co.uk", "CA": "amazon.ca", "DE": "amazon.de",
                "FR": "amazon.fr", "IT": "amazon.it", "ES": "amazon.es", "AU": "amazon.com.au",
                "IN": "amazon.in", "MX": "amazon.com.mx", "BR": "amazon.com.br", "JP": "amazon.co.jp",
                "PL": "amazon.pl", "AE": "amazon.ae"}


def clean_url(asin, domain, fallback=None):
    """Plain product link. Never pass through the provider's URL: it can carry someone else's affiliate tag."""
    host = AMAZON_HOSTS.get(domain)
    if host:
        return f"https://www.{host}/dp/{asin}"
    return (fallback or "").split("?")[0] or None


def quality_ok(rating, count):
    return (rating or 0) >= MIN_RATING and (count or 0) >= MIN_RATINGS


# ---------------------------------------------------------------- commands

def cmd_search(a, key):
    results = []
    for page in range(1, a.pages + 1):
        s = fetch("search", {"searchTerm": a.keyword, "domain": a.domain, "page": page}, key)
        rs = (((s.get("data") or {}).get("amazonProductSearchResults") or {})
              .get("productResults") or {}).get("results") or []
        results.extend(rs)

    organic_asins = {r.get("asin") for r in results if not r.get("sponsored")}
    ad_positions = {}
    for pos, r in enumerate(results, 1):
        if r.get("sponsored") and r.get("asin"):
            ad_positions.setdefault(r["asin"], pos)
    cands, seen = [], {}
    for pos, r in enumerate(results, 1):
        asin = r.get("asin")
        if not asin:
            continue
        spon = bool(r.get("sponsored"))
        # An ASIN that also ranks organically is judged as organic: it earned the spot.
        if spon and asin in organic_asins:
            continue
        if asin in seen:
            continue
        c = {
            "pos": pos,
            "asin": asin,
            "sponsored": spon,
            "title": r.get("title"),
            "rating": r.get("rating"),
            "ratings": r.get("ratingsTotal"),
            "prime": r.get("isPrime"),
            **priced(r.get("title"), price_value(r.get("price")), r.get("coupon")),
        }
        if not spon and asin in ad_positions:
            c["also_ad_at_pos"] = ad_positions[asin]
        c["quality_ok"] = quality_ok(c["rating"], c["ratings"])
        c["has_price"] = c["price"] is not None
        seen[asin] = c
        cands.append(c)

    first_ad = next((r for r in results if r.get("sponsored")), None)
    out = {
        "step": "search",
        "keyword": a.keyword,
        "domain": a.domain,
        "results_on_page": len(results),
        "sponsored_count": sum(1 for r in results if r.get("sponsored")),
        "first_result": {
            "asin": results[0].get("asin"), "title": results[0].get("title"),
            "price": price_value(results[0].get("price")), "sponsored": bool(results[0].get("sponsored")),
        } if results else None,
        "first_ad": {
            "asin": first_ad.get("asin"), "title": first_ad.get("title"),
            "price": price_value(first_ad.get("price")),
        } if first_ad else None,
        "quality_floor": f"rating >= {MIN_RATING} and ratings >= {MIN_RATINGS}",
        "candidates": cands,
        "requests": REQUESTS,
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))


def cmd_details(a, key):
    products, failed = [], []
    for asin in a.asins:
        try:
            d = fetch("product", {"asin": asin, "domain": a.domain}, key, fatal=False)
        except SkipProduct as e:
            failed.append({"asin": asin, "error": e.args[0]})
            continue
        p = (d.get("data") or {}).get("amazonProduct") or {}
        if not p:
            failed.append({"asin": asin, "error": "empty product response"})
            continue
        price = price_value(p.get("price"))
        sns = p.get("subscribeAndSaveDiscountPrice")
        products.append({
            "asin": asin,
            "title": p.get("title"),
            "brand": p.get("brand"),
            **priced(p.get("title"), price, p.get("coupon")),
            "list_price": price_value(p.get("recommendedRetailPrice")),
            "subscribe_and_save_price": price_value(sns) if isinstance(sns, dict) else sns,
            "rating": p.get("rating"),
            "ratings": p.get("ratingsTotal"),
            "quality_ok": quality_ok(p.get("rating"), p.get("ratingsTotal")),
            "in_stock": p.get("isInStock"),
            "prime": p.get("isPrime"),
            "seller": (p.get("seller") or {}).get("name"),
            "feature_bullets": p.get("featureBullets") or [],
            "specs": {t.get("name"): t.get("value") for t in (p.get("technicalSpecifications") or [])},
            "url": clean_url(asin, a.domain, p.get("url")),
        })
    print(json.dumps({"step": "details", "products": products, "failed_lookups": failed,
                      "requests": REQUESTS}, indent=2, ensure_ascii=False))


KEY_FILE = os.path.join(os.path.expanduser("~"), ".config", "amazon-price-compare", "canopy_key")
SIGNUP_URL = "https://www.canopyapi.co/dashboard"


def load_key():
    key = os.environ.get("CANOPY_API_KEY", "").strip()
    if key:
        return key
    try:
        with open(KEY_FILE) as f:
            return f.read().strip()
    except OSError:
        return ""


def save_key(key):
    os.makedirs(os.path.dirname(KEY_FILE), mode=0o700, exist_ok=True)
    fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(key.strip() + "\n")
    os.chmod(KEY_FILE, 0o600)


def ask_key_hidden():
    """Ask for the key without it ever showing on screen or in a chat."""
    if sys.platform == "darwin":
        import subprocess
        script = ('text returned of (display dialog "Paste your Canopy API key. It shows as dots and is saved on this computer only." '
                  'default answer "" with hidden answer with title "amazon-price-compare setup" '
                  'buttons {"Cancel", "Save"} default button "Save")')
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    if sys.stdin.isatty():
        import getpass
        return getpass.getpass("Paste your Canopy API key (hidden): ").strip()
    return None  # no way to ask privately from here


def cmd_setup(a):
    if load_key() and not a.force:
        print(json.dumps({"setup": "already_done", "key_file": KEY_FILE}))
        return
    if not a.no_browser:
        import webbrowser
        webbrowser.open(SIGNUP_URL)
    key = ask_key_hidden()
    if key is None:
        print(json.dumps({"setup": "needs_terminal",
                          "message": "Run this in your own terminal to paste the key privately: "
                                     f"python3 \"{os.path.abspath(__file__)}\" setup --no-browser"}))
        sys.exit(2)
    if not key:
        print(json.dumps({"setup": "cancelled"}))
        sys.exit(1)
    if len(key) < 16 or any(c.isspace() for c in key):
        print(json.dumps({"setup": "invalid", "message": "That doesn't look like a Canopy API key. Run setup again."}))
        sys.exit(1)
    save_key(key)
    print(json.dumps({"setup": "saved", "key_file": KEY_FILE}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("setup", help="first run: open Canopy sign-up and save your key privately")
    st.add_argument("--no-browser", action="store_true")
    st.add_argument("--force", action="store_true", help="replace a saved key")
    s = sub.add_parser("search")
    s.add_argument("keyword")
    s.add_argument("--pages", type=int, default=1)
    s.add_argument("--domain", default="US")
    d = sub.add_parser("details")
    d.add_argument("asins", nargs="+")
    d.add_argument("--domain", default="US")
    a = ap.parse_args()

    if a.cmd == "setup":
        return cmd_setup(a)
    key = load_key()
    if not key:
        print(json.dumps({"error": "no_key", "next": f"python3 \"{os.path.abspath(__file__)}\" setup"}))
        sys.exit(3)
    (cmd_search if a.cmd == "search" else cmd_details)(a, key)


if __name__ == "__main__":
    main()
