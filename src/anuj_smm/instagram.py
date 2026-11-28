import requests
import subprocess
import sys
import os
import re
import time
import json

# Unicode + ANSI colors on Windows
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
if sys.platform == "win32":
    os.system("")

# ---------- Colors ----------
GREEN   = '\033[92m'
RED     = '\033[91m'
YELLOW  = '\033[93m'
CYAN    = '\033[96m'
MAGENTA = '\033[95m'
WHITE   = '\033[97m'
RESET   = '\033[0m'
BOLD    = '\033[1m'
DIM     = '\033[2m'

# ---------- Endpoint (leofame free instagram likes) ----------
ENDPOINT = 'https://leofame.com/free-instagram-likes'
PARAMS = {'api': '1'}

HEADERS = {
    'accept': '*/*',
    'accept-language': 'en-US,en;q=0.9',
    'content-type': 'application/x-www-form-urlencoded',
    'origin': 'https://leofame.com',
    'priority': 'u=1, i',
    'referer': 'https://leofame.com/free-instagram-likes',
    'sec-ch-ua': '"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'same-origin',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36',
}

GET_HEADERS = {
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'accept-language': 'en-US,en;q=0.9',
    'referer': 'https://leofame.com/free-instagram-likes',
    'sec-ch-ua': '"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'document',
    'sec-fetch-mode': 'navigate',
    'sec-fetch-site': 'same-origin',
    'upgrade-insecure-requests': '1',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36',
}

COOKIES = {
    'ci_session': 'dc42585a19f59fe3784ea5fc6437fe99bb51d55c',
    'cf_zaraz_client': '',
    'token': '511152b286244e657657fad86ff5b89f',
    'cf_clearance': 'Cu6TojVEc4D1D6F8KTw9YRhxUnclyMeu3y28fRRj6QMoB_Klh2HoPQHkbaNI7pdU-ThZauDq09ohGZ0mY9z8BMyts4nYUVwNYlMcXPalkOGaa1xiqdWod5-D2vRaaMnTrjW1Kvw5h9f6vnkB4ThoyFZqLaBGNu4ilxefwPszcn4G2AaSXVZzTUr2NSx4ZAQT-HvcEQXAwypnGLQ0oQg58XyiZFlBZ3Ln1iRZEEWTyByFI84xactVL166rYTmxJSq9G8GK54uWNHy1dCz0Q3OWj0yZfBkno4D4627oJiP2FOsU_iLIznjkgpt5b2V3vxya3L9aETQ333P02NK',
    'cfzs_google-analytics_v4': '%7B%22mHFS_pageviewCounter%22%3A%7B%22v%22%3A%224%22%7D%7D',
    'cfz_google-analytics_v4': '%7B%22mHFS_engagementDuration%22%3A%7B%22v%22%3A%220%22%2C%22e%22%3A1827391716359%7D%2C%22mHFS_engagementStart%22%3A%7B%22v%22%3A1795855722391%2C%22e%22%3A1827391722008%7D%2C%22mHFS_counter%22%3A%7B%22v%22%3A%2227%22%2C%22e%22%3A1827391716359%7D%2C%22mHFS_session_counter%22%3A%7B%22v%22%3A%222%22%2C%22e%22%3A1827391716359%7D%2C%22mHFS_ga4%22%3A%7B%22v%22%3A%22866afdaf-3cd4-4599-adaf-d65d14718a3f%22%2C%22e%22%3A1827391716359%7D%2C%22mHFS_let%22%3A%7B%22v%22%3A%221795855716359%22%2C%22e%22%3A1827391716359%7D%2C%22mHFS_ga4sid%22%3A%7B%22v%22%3A%22430564897%22%2C%22e%22%3A1795857516359%7D%7D',
}

STATIC_TOKEN = '511152b286244e657657fad86ff5b89f'

PROXY_FILE = 'alive_proxies.txt'
LAST_ORDER_FILE = 'last_order_instagram.json'


# ---------- Proxy loading (same logic as tgr.py) ----------
def load_proxies(path=PROXY_FILE):
    if not os.path.exists(path):
        return []
    proxies = []
    try:
        with open(path, encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '#' in line:
                    line = line.split('#', 1)[0].strip()
                if not line:
                    continue
                if '://' not in line:
                    line = 'http://' + line
                if line not in proxies:
                    proxies.append(line)
    except OSError:
        return []
    return proxies


def promote_proxy(proxy, path=None):
    """Move winning proxy to top of alive_proxies.txt for next run."""
    if path is None:
        path = PROXY_FILE
    if not proxy or not os.path.exists(path):
        return False
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
    except OSError:
        return False

    NOTE = "# top entry = last successful proxy (auto-promoted)"
    header = [l for l in lines if l.strip().startswith("#") and NOTE not in l]
    entries = []
    for l in lines:
        s = l.strip()
        if not s or s.startswith("#"):
            continue
        if '#' in s:
            s = s.split('#', 1)[0].strip()
        if not s:
            continue
        if "://" not in s:
            s = 'http://' + s
        if s not in entries:
            entries.append(s)

    if proxy not in entries:
        return False

    entries.remove(proxy)
    entries.insert(0, proxy)

    try:
        with open(path, "w", encoding="utf-8") as f:
            for l in header:
                f.write(l.rstrip() + "\n")
            f.write(NOTE + "\n")
            for u in entries:
                f.write(u + "\n")
    except OSError:
        return False
    return True


def ensure_socks_support(proxies):
    if not any(p.startswith(('socks4', 'socks5')) for p in proxies):
        return
    try:
        import socks  # noqa: F401
    except ImportError:
        print(f"{YELLOW}[setup] installing pysocks...{RESET}")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--quiet', 'pysocks'])
        except Exception:
            print(f"{RED}✗ Could not install pysocks!{RESET}")


# ---------- Request helpers ----------
def _json(response):
    try:
        return response.json()
    except ValueError:
        return {}


def _looks_html(response):
    raw = (response.text or "").lstrip().lower()
    ctype = (response.headers.get("content-type", "") or "").lower()
    return raw.startswith("<!doctype") or raw.startswith("<html") or "text/html" in ctype and not raw.startswith("{")


def _extract_token(html):
    """Pull a fresh form token out of the leofame page (if present)."""
    if not html:
        return None
    patterns = [
        r'name=["\']token["\']\s+value=["\']([a-f0-9]{32})["\']',
        r'value=["\']([a-f0-9]{32})["\']\s+name=["\']token["\']',
        r'token["\']?\s*[:=]\s*["\']([a-f0-9]{32})["\']',
        r'token=([a-f0-9]{32})',
    ]
    for pat in patterns:
        m = re.search(pat, html, re.I)
        if m:
            return m.group(1)
    return None


def _proxy_map(proxy):
    return {'http': proxy, 'https': proxy} if proxy else None


def is_success(response):
    """leofame answers with JSON: errors carry an 'error' key
    (e.g. rate-limit), a real order comes back without one."""
    if response is None or response.status_code != 200:
        return False
    data = _json(response)
    if not isinstance(data, dict) or not data:
        return False                      # html challenge / empty / blocked
    if data.get('error'):
        return False                      # rate-limit, invalid link, ...
    status = str(data.get('status', '')).lower()
    if status in ('success', 'ok'):
        return True
    if data.get('success') or data.get('order') or data.get('order_id'):
        return True
    if data.get('message') or data.get('msg'):
        return True                       # accepted answer without 'error'
    return False


def place_order(link, quantity=20, proxy=None, cookies=None, token=None,
                timeout=45):
    """Send ONE order request through the given proxy."""
    data = {
        'token': token or STATIC_TOKEN,
        'timezone_offset': 'Asia/Calcutta',
        'timezone_offset_2': '1234',
        'free_link': link,
        'quantity': str(quantity),
    }
    try:
        response = requests.post(
            ENDPOINT,
            params=PARAMS,
            cookies=cookies or COOKIES,
            headers=HEADERS,
            data=data,
            proxies=_proxy_map(proxy),
            timeout=timeout,
        )
        return response
    except requests.exceptions.RequestException:
        return None


def bootstrap(proxy, timeout=30):
    """GET the form page through the proxy first: fresh ci_session cookie
    + fresh form token (sessions/tokens are often bound to the IP)."""
    try:
        r = requests.get(ENDPOINT, headers=GET_HEADERS,
                         proxies=_proxy_map(proxy), timeout=timeout)
    except requests.exceptions.RequestException:
        return dict(COOKIES), STATIC_TOKEN

    cookies = dict(COOKIES)
    try:
        cookies.update(requests.utils.dict_from_cookiejar(r.cookies))
    except Exception:
        pass
    token = _extract_token(r.text) or STATIC_TOKEN
    return cookies, token


# ---------- MAIN LOOP: keep trying until success (SILENT) ----------
def place_order_until_success(link, quantity, proxies):
    """
    Silent single pass: walk through EVERY proxy and stop the moment one
    gets a real success. No logs - only the result is shown.
    Returns (response, proxy_used) or (None, None) if none worked.
    """
    if not proxies:
        print(f"{RED}{BOLD}✗ No proxies in '{PROXY_FILE}'!{RESET}")
        print(f"{YELLOW}   Run 'anuj-smm-hunter' first.{RESET}")
        return None, None

    ensure_socks_support(proxies)

    response = None
    last = len(proxies) - 1
    for i, proxy in enumerate(proxies):
        cookies, token = bootstrap(proxy)
        response = place_order(link=link, quantity=quantity, proxy=proxy,
                               cookies=cookies, token=token)

        if is_success(response):
            promote_proxy(proxy)      # silent: winner goes to #1 for next run
            return response, proxy

        if i < last:
            time.sleep(0.3)           # tiny gap between attempts

    return response, None


# ---------- Result display ----------
def show_result(response, proxy_used=None):
    if response is None:
        print(f"\n{RED}{BOLD}╔══════════════════════════════════════╗{RESET}")
        print(f"{RED}{BOLD}║      ✗  FAILED  - No Response        ║{RESET}")
        print(f"{RED}{BOLD}╚══════════════════════════════════════╝{RESET}")
        return

    data = _json(response)
    ok = is_success(response)

    if ok:
        msg = str(data.get('message', data.get('msg',
                data.get('success', 'Order placed'))))
        print(f"\n{GREEN}{BOLD}╔══════════════════════════════════════════════╗{RESET}")
        print(f"{GREEN}{BOLD}║           ✓  S U C C E S S  ✓                ║{RESET}")
        print(f"{GREEN}{BOLD}╠══════════════════════════════════════════════╣{RESET}")
        print(f"{GREEN}║  Status Code : {response.status_code:<28}║{RESET}")
        print(f"{GREEN}║  Message     : {msg[:28]:<28}║{RESET}")
        print(f"{GREEN}║  Proxy       : {str(proxy_used or 'N/A')[:28]:<28}║{RESET}")
        print(f"{GREEN}{BOLD}╚══════════════════════════════════════════════╝{RESET}")
        print(f"\n{YELLOW}  Delivery 5-30+ min — post check karna!{RESET}\n")

        if data:
            try:
                with open(LAST_ORDER_FILE, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                print(f"{DIM}  Saved -> {LAST_ORDER_FILE}{RESET}")
            except OSError:
                pass
    else:
        if response.status_code == 200 and data.get('error'):
            msg = str(data.get('error'))[:28]
        elif _looks_html(response):
            msg = "BLOCKED - proxy banned"
        else:
            msg = str(data.get('message', data.get('error',
                    response.text)))[:28]
        print(f"\n{RED}{BOLD}╔══════════════════════════════════════════════╗{RESET}")
        print(f"{RED}{BOLD}║              ✗  F A I L E D                  ║{RESET}")
        print(f"{RED}{BOLD}╠══════════════════════════════════════════════╣{RESET}")
        print(f"{RED}║  Status Code : {response.status_code:<28}║{RESET}")
        print(f"{RED}║  Message     : {msg:<28}║{RESET}")
        print(f"{RED}{BOLD}╚══════════════════════════════════════════════╝{RESET}\n")


# ---------- Entry ----------
if __name__ == "__main__":
    print(f"{CYAN}{BOLD}")
    print("  ╔══════════════════════════════════════════╗")
    print("  ║   Instagram Likes — Proxy Order Placer   ║")
    print("  ╚══════════════════════════════════════════╝")
    print(f"{RESET}")

    link = input(f"{CYAN}{BOLD}➤ Enter Instagram post link: {RESET}").strip()
    if not link:
        print(f"{RED}✗ Link cannot be empty!{RESET}")
        sys.exit(1)

    proxies = load_proxies()
    if not proxies:
        print(f"\n{RED}✗ No proxies in '{PROXY_FILE}'{RESET}")
        print(f"{YELLOW}   Run 'anuj-smm-hunter' first.{RESET}")
        sys.exit(1)

    response, used = place_order_until_success(link=link, quantity=20, proxies=proxies)
    show_result(response, used)
