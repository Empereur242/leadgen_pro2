# Pages package — LeadGen Pro AI v2
from importlib import import_module

def load(page_name):
    """Charge dynamiquement une page depuis le package pages/"""
    mod = import_module(f"pages.{page_name}")
    return mod