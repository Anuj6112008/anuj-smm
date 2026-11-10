import requests
import subprocess
import sys
import os
import time
import json

# Make sure unicode box/arrow chars print on any Windows console
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# Enable ANSI colors on Windows CMD
if sys.platform == "win32":
    os.system("")

# ---------- Colors ----------
GREEN  = '\033[92m'
RED    = '\033[91m'
YELLOW = '\033[93m'
CYAN   = '\033[96m'
MAGENTA= '\033[95m'
WHITE  = '\033[97m'
RESET  = '\033[0m'
BOLD   = '\033[1m'
DIM    = '\033[2m'

# ---------- Big PYANUJ Banner ----------
BANNER = r"""
{G}{B}
██████╗ ██╗   ██╗ █████╗ ███╗   ██╗██╗   ██╗     ██╗
██╔══██╗╚██╗ ██╔╝██╔══██╗████╗  ██║██║   ██║     ██║
██████╔╝ ╚████╔╝ ███████║██╔██╗ ██║██║   ██║     ██║
██╔═══╝   ╚██╔╝  ██╔══██║██║╚██╗██║██║   ██║██   ██║
██║        ██║   ██║  ██║██║ ╚████║╚██████╔╝╚█████╔╝
╚═╝        ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═══╝ ╚═════╝  ╚════╝
{RESET}
{C}{B}        >>> Telegram Reactions Auto Order <<<{RESET}
{Y}        ---------------------------------------{RESET}
"""


def show_banner():
    print(BANNER.format(G=GREEN, B=BOLD, C=CYAN, Y=YELLOW, RESET=RESET))


# ---------- Endpoint + headers (shared with proxi.py) ----------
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
    'x-panel-referer': 'https://nicesmmpanel.com/free-telegram-reaction',
}

# Verified proxies written by proxi.py
PROXY_FILE = 'alive_proxies.txt'

# Full JSON of the last successful/failed order (for tracking)
LAST_ORDER_FILE = 'last_order_response.json'


def load_proxies(path=PROXY_FILE):
    """Load verified proxies from proxi.py output (alive_proxies.txt)."""
    if not os.path.exists(path):
        return []
    proxies = []
    try:
        with open(path, encoding='utf-8', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                if '://' not in line:
                    line = 'http://' + line      # bare ip:port = http proxy
                if line not in proxies:
                    proxies.append(line)
    except OSError:
        return []
    return proxies


def promote_proxy(proxy, path=None):
    """Move the winning proxy to the TOP of alive_proxies.txt.

    Next run loads it first, so a proven proxy is tried before any untested one.
    Returns True if the file was updated.
    """
    if path is None:
        path = PROXY_FILE
    if not proxy or not os.path.exists(path):
        return False
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            lines = f.read().splitlines()
    except OSError:
        return False

    NOTE = "# top entry = last successful proxy (auto-promoted by tgr.py)"

    header = [
        l for l in lines
        if l.strip().startswith("#") and NOTE not in l
    ]
    entries = []
    for l in lines:
        s = l.strip()
        if not s or s.startswith("#"):
            continue
        if "://" not in s:
            s = 'http://' + s          # same normalisation as load_proxies()
        if s not in entries:
            entries.append(s)

    if proxy not in entries:
        return False                   # never add proxies we didn't find in the file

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
    """pysocks is required for socks4/socks5 proxies."""
    if not any(p.startswith(('socks4', 'socks5')) for p in proxies):
        return
    try:
        import socks          # noqa: F401
    except ImportError:
        print(f"{YELLOW}[setup] installing pysocks (needed for socks proxies)...{RESET}")
        try:
            subprocess.check_call(
                [sys.executable, '-m', 'pip', 'install', '--quiet', 'pysocks']
            )
        except Exception:
            print(f"{RED}✗ Could not install pysocks - socks proxies will fail!{RESET}")


def place_order(link, quantity=50, provider_service_id='22176', username='guest', proxy=None):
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


def place_order_via_proxy(link, quantity, proxies):
    """Keep sending the order through proxies until ONE of them succeeds.

    Silent: no attempt logs - only the final result is shown.
    No fixed retry limit - walks through EVERY proxy in alive_proxies.txt
    and stops the moment the gateway answers with success.
    Returns (response, proxy_used).
    """
    if not proxies:
        print(f"{RED}{BOLD}✗ No proxies found in '{PROXY_FILE}'!{RESET}")
        print(f"{YELLOW}   Run 'py proxi.py' first to hunt working proxies.{RESET}")
        return None, None

    ensure_socks_support(proxies)

    response = None
    last = len(proxies) - 1
    for i, proxy in enumerate(proxies):
        response = place_order(link=link, quantity=quantity, proxy=proxy)

        if is_success(response):
            promote_proxy(proxy)        # silent: winner goes to #1 for next run
            return response, proxy

        if i < last:
            time.sleep(0.4)

    return response, None


# ---------- response helpers ----------
def _json(response):
    try:
        return response.json()
    except ValueError:
        return {}


def _looks_html(response):
    """Cloudflare / WAF block pages come back as HTML instead of API JSON."""
    raw = (response.text or "").lstrip().lower()
    ctype = (response.headers.get("content-type", "") or "").lower()
    return (
        raw.startswith("<!doctype")
        or raw.startswith("<html")
        or "text/html" in ctype
    )


def is_success(response):
    if response is None:
        return False
    return (
        response.status_code == 200
        and str(_json(response).get('status', '')).lower() == 'success'
    )


def show_result(response):
    if response is None:
        print(f"\n{RED}{BOLD}╔══════════════════════════════════════╗{RESET}")
        print(f"{RED}{BOLD}║      ✗  FAILED  - No Response        ║{RESET}")
        print(f"{RED}{BOLD}╚══════════════════════════════════════╝{RESET}")
        return

    data = _json(response)
    looks_html = _looks_html(response)
    ok = is_success(response)

    if ok:
        print(f"\n{GREEN}{BOLD}╔══════════════════════════════════════════════╗{RESET}")
        print(f"{GREEN}{BOLD}║           ✓  S U C C E S S  ✓                ║{RESET}")
        print(f"{GREEN}{BOLD}╠══════════════════════════════════════════════╣{RESET}")
        print(f"{GREEN}║  Status Code : {response.status_code:<28}║{RESET}")
        print(f"{GREEN}║  Order ID    : {str(data.get('order', data.get('order_id', 'N/A'))):<28}║{RESET}")
        print(f"{GREEN}║  Message     : {str(data.get('message', 'Order placed'))[:28]:<28}║{RESET}")
        print(f"{GREEN}║  Link        : {str(data.get('link', 'N/A'))[:28]:<28}║{RESET}")
        print(f"{GREEN}{BOLD}╚══════════════════════════════════════════════╝{RESET}\n")
        print(f"{GREEN}{BOLD}  >> Order placed successfully! <<{RESET}\n")

        # keep the FULL api response so the order can be tracked later
        if data:
            try:
                with open(LAST_ORDER_FILE, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                print(f"{DIM}  Full response saved -> {LAST_ORDER_FILE}{RESET}")
            except OSError:
                pass
        print(f"{YELLOW}  >> Delivery takes time (5-30+ min) - thodi der baad "
              f"post par reactions check karo! <<{RESET}\n")
    else:
        print(f"\n{RED}{BOLD}╔══════════════════════════════════════════════╗{RESET}")
        print(f"{RED}{BOLD}║              ✗  F A I L E D                  ║{RESET}")
        print(f"{RED}{BOLD}╠══════════════════════════════════════════════╣{RESET}")
        print(f"{RED}║  Status Code : {response.status_code:<28}║{RESET}")
        if looks_html:
            msg = "BLOCKED - proxy IP banned"
        else:
            msg = str(data.get('message', data.get('error', response.text)))[:28]
        print(f"{RED}║  Message     : {msg:<28}║{RESET}")
        print(f"{RED}{BOLD}╚══════════════════════════════════════════════╝{RESET}\n")
        if looks_html:
            print(f"{YELLOW}  >> This proxy IP is banned - re-run 'py proxi.py' "
                  f"to filter such proxies out! <<{RESET}\n")


if __name__ == "__main__":
    show_banner()

    print(f"{MAGENTA}{BOLD}┌─────────────────────────────────────────┐{RESET}")
    print(f"{MAGENTA}{BOLD}│           ORDER DETAILS INPUT           │{RESET}")
    print(f"{MAGENTA}{BOLD}└─────────────────────────────────────────┘{RESET}")

    link = input(f"{CYAN}{BOLD}➤ Enter Telegram post link: {RESET}").strip()
    if not link:
        print(f"{RED}{BOLD}✗ Error: Link cannot be empty!{RESET}")
        exit(1)

    quantity = 50                       # hardcoded - no quantity prompt

    proxies = load_proxies()
    if not proxies:
        print(f"\n{RED}{BOLD}✗ No proxies found in '{PROXY_FILE}'!{RESET}")
        print(f"{YELLOW}   Run 'py proxi.py' first to hunt working proxies.{RESET}")
        print(f"{YELLOW}   Every reaction MUST go through a proxy.{RESET}\n")
        exit(1)

    response, _ = place_order_via_proxy(link=link, quantity=quantity, proxies=proxies)
    show_result(response)