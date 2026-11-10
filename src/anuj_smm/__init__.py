"""anuj-smm - all-in-one SMM order placer + proxy hunter.

Modules:
    menu       interactive menu (Telegram / Instagram / Proxy Hunter)
    telegram   Telegram reactions order engine
    instagram  Instagram likes order engine
    hunter     free proxy hunter (verifies exits against the gateway)
"""
from .version import __version__
from .menu import main

__all__ = ["main", "__version__"]
