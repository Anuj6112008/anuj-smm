"""
anuj-smm - all-in-one SMM order placer + proxy hunter.

Commands (after `pip install anuj-smm`):
    anuj-smm                 interactive menu (Telegram / Instagram / Hunter)
    anuj-smm-hunter          proxy hunter only
    python -m anuj_smm       same as anuj-smm

Menu:
    1) Telegram Reactions      quantity = 50 (hardcoded)
    2) Instagram Likes         quantity = 20 (hardcoded)
    3) Proxy Hunter            refreshes alive_proxies.txt (built-in engine)
    0) Exit

Hunter options pass through, e.g.:
    anuj-smm --workers 120 --limit 500        (then pick 3 in the menu)

All orders go through a proxy from alive_proxies.txt (silent rotation
until success), the winning proxy is promoted to #1, and the last response
is saved per service:
    last_order_telegram.json
    last_order_instagram.json
"""
import argparse
import sys
import os

# Unicode + ANSI colors on Windows
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass
if sys.platform == "win32":
    os.system("")

from .version import __version__
from . import telegram
from . import instagram
from . import hunter

HUNTER_NAME = f"built-in hunter (anuj-smm v{__version__})"

# ---------- Colors ----------
GREEN  = '\033[92m'
RED    = '\033[91m'
YELLOW = '\033[93m'
CYAN   = '\033[96m'
MAGENTA= '\033[95m'
RESET  = '\033[0m'
BOLD   = '\033[1m'
DIM    = '\033[2m'

BANNER = f"""{CYAN}{BOLD}
  ╔══════════════════════════════════════════════╗
  ║     A N U J   S M M   -   P R O X Y          ║
  ╚══════════════════════════════════════════════╝{RESET}"""

MENU = f"""{MAGENTA}{BOLD}┌─────────────────────────────────────────┐{RESET}
{MAGENTA}{BOLD}│            SELECT SERVICE               │{RESET}
{MAGENTA}{BOLD}├─────────────────────────────────────────┤{RESET}
{MAGENTA}│  1) Telegram Reactions    (qty 50)      │{RESET}
{MAGENTA}│  2) Instagram Likes       (qty 20)      │{RESET}
{MAGENTA}│  3) Proxy Hunter          (refresh)     │{RESET}
{MAGENTA}│  0) Exit                                │{RESET}
{MAGENTA}{BOLD}└─────────────────────────────────────────┘{RESET}"""

# choice -> service definition
SERVICES = {
    "1": {
        "label": "Telegram Reactions",
        "module": telegram,
        "quantity": 50,
        "prompt": "➤ Enter Telegram post link: ",
        "last_order": "last_order_telegram.json",
        "aliases": ("t", "tg", "telegram", "tgr"),
    },
    "2": {
        "label": "Instagram Likes",
        "module": instagram,
        "quantity": 20,
        "prompt": "➤ Enter Instagram post link: ",
        "last_order": "last_order_instagram.json",
        "aliases": ("i", "ig", "instagram", "igl"),
    },
}

HUNT_ALIASES = ("3", "p", "proxy", "proxiech", "proxi", "hunter")


def ask(prompt):
    """input() that exits cleanly on EOF (piped/finished input)."""
    try:
        return input(prompt)
    except EOFError:
        print()
        sys.exit(0)


def pick_choice(choice):
    """-> service key | 'hunt' | 'exit' | None (invalid)"""
    choice = (choice or "").strip().lower()
    if choice in ("0", "q", "quit", "exit"):
        return "exit"
    if choice in HUNT_ALIASES:
        return "hunt"
    if choice in SERVICES:
        return choice
    for key, svc in SERVICES.items():
        if choice in svc["aliases"]:
            return key
    return None


def run_hunter():
    """Run the built-in proxy hunter. Extra CLI args pass through, e.g.
    `anuj-smm --limit 500` then choose 3 in the menu."""
    print(f"{DIM}  Engine : {HUNTER_NAME}{RESET}")
    print(f"{DIM}  Proxy Hunter: probes free lists and rewrites "
          f"{telegram.PROXY_FILE}{RESET}")
    print(f"{DIM}  (tip: Ctrl+C stops early and still saves results){RESET}\n")
    hunter.main()          # parses sys.argv itself (--workers/--limit/--deadline)


def run_order(choice, svc):
    mod = svc["module"]
    mod.LAST_ORDER_FILE = svc["last_order"]     # keep responses separate

    print(f"\n{DIM}  Service  : {svc['label']}{RESET}")
    print(f"{DIM}  Quantity : {svc['quantity']}{RESET}\n")

    link = ask(f"{CYAN}{BOLD}{svc['prompt']}{RESET}").strip()
    if not link:
        print(f"{RED}{BOLD}✗ Error: Link cannot be empty!{RESET}")
        sys.exit(1)

    proxies = mod.load_proxies()
    if not proxies:
        print(f"\n{RED}{BOLD}✗ No proxies found in '{mod.PROXY_FILE}'!{RESET}")
        print(f"{YELLOW}   Run option 3 (Proxy Hunter) first to hunt working proxies.{RESET}")
        print(f"{YELLOW}   Every order MUST go through a proxy.{RESET}\n")
        sys.exit(1)

    # silent rotation until success
    if choice == "1":
        response, _ = mod.place_order_via_proxy(
            link=link, quantity=svc["quantity"], proxies=proxies
        )
        mod.show_result(response)
    else:
        response, used = mod.place_order_until_success(
            link=link, quantity=svc["quantity"], proxies=proxies
        )
        mod.show_result(response, used)


def main():
    ap = argparse.ArgumentParser(
        prog="anuj-smm",
        description="All-in-one SMM order placer (Telegram reactions, "
                    "Instagram likes) + proxy hunter.",
    )
    ap.add_argument("--version", action="version",
                    version=f"anuj-smm {__version__}")
    # unknown args (like --limit/--workers) are left for the hunter
    ap.parse_known_args()

    while True:
        print(BANNER)
        print(MENU)

        choice = pick_choice(ask(f"{CYAN}{BOLD}➤ Your choice: {RESET}"))

        if choice == "exit":
            print(f"{DIM}  Bye!{RESET}")
            sys.exit(0)

        if choice is None:
            print(f"{RED}{BOLD}✗ Invalid choice - enter 1, 2, 3 or 0!{RESET}")
            sys.exit(1)

        if choice == "hunt":
            run_hunter()
            print()                      # loop back to the menu
            continue

        run_order(choice, SERVICES[choice])
        return                            # order placed -> done


if __name__ == "__main__":
    main()
