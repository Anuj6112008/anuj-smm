import requests
import subprocess
import sys
import os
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

# ---------- Endpoint + headers (SAME as tgr.py) ----------
ENDPOINT = 'https://test.socialfruit.co/api/gateway'

HEADERS = {
    'accept': 'application/json',
    'accept-language': 'en-US,en;q=0.9',
    'content-type': 'application/json',
    'origin': 'https://nicesmmpanel.com',
    'priority': 'u=1, i',
    'referer': 'https://nicesmmpanel.com/',
    'sec-ch-ua': '"Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"',
    'sec-ch-ua-mobile': '?0',
    'sec-ch-ua-platform': '"Windows"',
    'sec-fetch-dest': 'empty',
    'sec-fetch-mode': 'cors',
    'sec-fetch-site': 'cross-site',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36',
    'x-panel-origin': 'https://nicesmmpanel.com',
    'x-panel-referer': 'https://nicesmmpanel.com/free-instagram-likes',
}

PROXY_FILE = 'alive_proxies.txt'
LAST_ORDER_FILE = 'last_order_response.json'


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
                # strip trailing comments like "  # throttled"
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
    return raw.startswith("<!doctype") or raw.startswith("<html") or "text/html" in ctype


def is_success(response):
    if response is None:
        return False
    return (
        response.status_code == 200
        and str(_json(response).get('status', '')).lower() == 'success'
    )


def place_order(link, quantity=20, provider_service_id='3235', username='guest', proxy=None):
    """Send ONE order request through the given proxy."""
    json_data = {
        'link': link,
        'quantity': quantity,
        'provider_service_id': provider_service_id,
        'username': username,
    }
    proxy_map = {'http': proxy, 'https': proxy} if proxy else None

    try:
        response = requests.post(
            ENDPOINT,
            headers=HEADERS,
            json=json_data,
            proxies=proxy_map,
            timeout=30
        )
        return response
    except requests.exceptions.RequestException:
        return None


# ---------- MAIN LOOP: keep trying until success (SILENT) ----------
def place_order_until_success(link, quantity, proxies):
    """
    Silent single pass like tgr.py: walk through EVERY proxy and stop the
    moment one gets a real success. No logs - only the result is shown.
    Returns (response, proxy_used) or (None, None) if none worked.
    """
    if not proxies:
        print(f"{RED}{BOLD}✗ No proxies in '{PROXY_FILE}'!{RESET}")
        print(f"{YELLOW}   Run 'py proxi.py' first.{RESET}")
        return None, None

    ensure_socks_support(proxies)

    response = None
    last = len(proxies) - 1
    for i, proxy in enumerate(proxies):
        response = place_order(link=link, quantity=quantity, proxy=proxy)

        if is_success(response):
            promote_proxy(proxy)      # silent: winner goes to #1 for next run
            return response, proxy

        if i < last:
            time.sleep(0.3)           # tiny gap between attempts

    return response, None


# ---------- Result display (same style as tgr.py) ----------
def show_result(response, proxy_used=None):
    if response is None:
        print(f"\n{RED}{BOLD}╔══════════════════════════════════════╗{RESET}")
        print(f"{RED}{BOLD}║      ✗  FAILED  - No Response        ║{RESET}")
        print(f"{RED}{BOLD}╚══════════════════════════════════════╝{RESET}")
        return

    data = _json(response)
    ok = is_success(response)

    if ok:
        print(f"\n{GREEN}{BOLD}╔══════════════════════════════════════════════╗{RESET}")
        print(f"{GREEN}{BOLD}║           ✓  S U C C E S S  ✓                ║{RESET}")
        print(f"{GREEN}{BOLD}╠══════════════════════════════════════════════╣{RESET}")
        print(f"{GREEN}║  Status Code : {response.status_code:<28}║{RESET}")
        print(f"{GREEN}║  Order ID    : {str(data.get('order', data.get('order_id', 'N/A'))):<28}║{RESET}")
        print(f"{GREEN}║  Message     : {str(data.get('message', 'Order placed'))[:28]:<28}║{RESET}")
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
        print(f"\n{RED}{BOLD}╔══════════════════════════════════════════════╗{RESET}")
        print(f"{RED}{BOLD}║              ✗  F A I L E D                  ║{RESET}")
        print(f"{RED}{BOLD}╠══════════════════════════════════════════════╣{RESET}")
        print(f"{RED}║  Status Code : {response.status_code:<28}║{RESET}")
        msg = "BLOCKED - proxy banned" if _looks_html(response) else \
              str(data.get('message', data.get('error', response.text)))[:28]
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
        print(f"{YELLOW}   Run 'py proxi.py' first.{RESET}")
        sys.exit(1)

    response, used = place_order_until_success(link=link, quantity=20, proxies=proxies)
    show_result(response, used)