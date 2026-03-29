"""
scraper.py — Intégration API SIRENE (INSEE) pour LeadGen Pro AI.

Source : API officielle INSEE — 100% gratuite et légale.
Docs   : https://api.insee.fr/catalogue/site/themes/wso2/subthemes/insee/pages/item-info.jag?name=Sirene&version=V3&provider=insee

Fonctionnement :
  1. Recherche dans la base SIRENE via l'API officielle INSEE
  2. Enrichissement email depuis le site web détecté
  3. Fallback simulation si l'API est indisponible ou token manquant

Configuration :
  - Créez un compte sur https://api.insee.fr
  - Générez un token Bearer (gratuit)
  - Ajoutez SIRENE_TOKEN dans vos variables d'environnement ou secrets Streamlit
"""

import os
import re
import time
import random
import requests
from urllib.parse import quote

# ─── NAF : codes secteur → libellé court ─────────────────────────────────────
NAF_LABELS = {
    "56": "restaurant", "47": "commerce", "41": "construction",
    "62": "informatique", "69": "juridique", "70": "conseil",
    "73": "publicité", "74": "design", "78": "recrutement",
    "86": "santé", "85": "éducation", "49": "transport",
    "43": "travaux", "45": "automobile", "55": "hébergement",
    "58": "édition", "59": "audiovisuel", "64": "finance",
    "68": "immobilier", "71": "architecture", "72": "recherche",
    "81": "nettoyage", "82": "services admin",
}

SIRENE_BASE = "https://api.insee.fr/entreprises/sirene/V3.11"

HEADERS_EXTRACT = {
    "User-Agent": "Mozilla/5.0 (compatible; LeadGenProAI/1.0)",
    "Accept-Language": "fr-FR,fr;q=0.9",
}


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _get_token() -> str:
    """Récupère le token SIRENE depuis l'environnement ou les secrets Streamlit."""
    token = os.environ.get("SIRENE_TOKEN", "")
    if not token:
        try:
            import streamlit as st
            token = st.secrets.get("SIRENE_TOKEN", "")
        except Exception:
            pass
    return token


def _naf_to_sector(naf: str) -> str:
    """Convertit un code NAF (ex: '5610A') en libellé court."""
    prefix = naf[:2] if naf else ""
    return NAF_LABELS.get(prefix, "entreprise")


def _format_phone(phone_raw: str) -> str:
    """Formate un numéro brut (10 chiffres) en XX XX XX XX XX."""
    digits = re.sub(r"\D", "", phone_raw or "")
    if len(digits) == 10:
        return " ".join([digits[i:i+2] for i in range(0, 10, 2)])
    return "—"


def _format_address(unite: dict) -> str:
    """Construit une adresse lisible depuis les champs SIRENE."""
    adr = unite.get("adresseEtablissement", {})
    num   = adr.get("numeroVoieEtablissement", "") or ""
    type_ = adr.get("typeVoieEtablissement", "") or ""
    lib   = adr.get("libelleVoieEtablissement", "") or ""
    cp    = adr.get("codePostalEtablissement", "") or ""
    ville = adr.get("libelleCommuneEtablissement", "") or ""
    parts = [p for p in [num, type_, lib] if p]
    rue   = " ".join(parts)
    loc   = " ".join([p for p in [cp, ville] if p])
    return ", ".join([p for p in [rue, loc] if p]) or "—"


def _extract_email_from_site(url: str) -> str:
    """Tente d'extraire un email depuis la page d'accueil d'un site web."""
    if not url or url == "—":
        return "—"
    try:
        r = requests.get(url, headers=HEADERS_EXTRACT, timeout=6)
        emails = re.findall(
            r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", r.text
        )
        blacklist = ["sentry", "pixel", "cdn", "noreply", "example", "schema"]
        filtered = [e for e in emails if not any(b in e.lower() for b in blacklist)]
        return filtered[0] if filtered else "—"
    except Exception:
        return "—"


def _build_query(query: str) -> str:
    """
    Traduit une requête libre en filtre SIRENE.
    Ex : "restaurant Paris" → filtre sur libelleCommuneEtablissement + activitePrincipaleEtablissement
    """
    parts  = query.strip().split()
    # Heuristique : dernier mot long = ville
    if len(parts) >= 2 and len(parts[-1]) > 3:
        secteur = " ".join(parts[:-1])
        ville   = parts[-1].upper()
    else:
        secteur = query.strip()
        ville   = ""

    # Mapping secteur → code NAF partiel
    naf_map = {
        "restaurant": "56", "café": "56", "brasserie": "56",
        "boulangerie": "107", "traiteur": "56",
        "informatique": "62", "développeur": "62", "dev": "62",
        "agence": "73", "marketing": "73", "communication": "73",
        "plombier": "43", "électricien": "43", "artisan": "43",
        "architecte": "71", "architecture": "71",
        "avocat": "69", "notaire": "69", "juridique": "69",
        "médecin": "86", "dentiste": "86", "santé": "86",
        "transport": "49", "logistique": "52",
        "commerce": "47", "boutique": "47",
        "immobilier": "68", "agence immo": "68",
        "conseil": "70", "consultant": "70",
        "design": "74", "graphiste": "74",
        "recrutement": "78", "rh": "78",
        "formation": "85", "école": "85",
        "nettoyage": "81", "ménage": "81",
    }

    naf_prefix = ""
    for key, code in naf_map.items():
        if key in secteur.lower():
            naf_prefix = code
            break

    filters = ['etatAdministratifEtablissement:"A"']  # actifs uniquement

    if naf_prefix:
        filters.append(f'activitePrincipaleEtablissement:{naf_prefix}*')

    if ville:
        filters.append(f'libelleCommuneEtablissement:"{ville}"')
    elif not naf_prefix:
        # Recherche textuelle sur la dénomination
        filters.append(f'denominationUniteLegale:"{secteur}*"')

    return " AND ".join(filters)


# ─── API SIRENE ───────────────────────────────────────────────────────────────

def _search_sirene(query: str, max_results: int, token: str) -> list[dict]:
    """
    Interroge l'API SIRENE et retourne une liste de leads enrichis.
    """
    q = _build_query(query)
    url = f"{SIRENE_BASE}/etablissements"
    params = {
        "q":      q,
        "nombre": min(max_results, 20),
        "champs": (
            "denominationUniteLegale,"
            "nomUsageUniteLegale,"
            "activitePrincipaleEtablissement,"
            "numeroVoieEtablissement,"
            "typeVoieEtablissement,"
            "libelleVoieEtablissement,"
            "codePostalEtablissement,"
            "libelleCommuneEtablissement,"
            "trancheEffectifsEtablissement,"
            "etatAdministratifEtablissement"
        ),
    }
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }

    r = requests.get(url, params=params, headers=headers, timeout=10)
    if r.status_code == 401:
        raise ValueError("Token SIRENE invalide ou expiré.")
    if r.status_code == 429:
        raise ValueError("Quota API SIRENE dépassé — réessayez dans quelques minutes.")
    r.raise_for_status()

    data      = r.json()
    unites    = data.get("etablissements", [])
    leads     = []

    for u in unites:
        legal = u.get("uniteLegale", {})

        # Nom de l'entreprise
        nom = (
            legal.get("denominationUniteLegale")
            or legal.get("nomUsageUniteLegale")
            or (legal.get("prenom1UniteLegale", "") + " " + legal.get("nomUniteLegale", "")).strip()
            or "—"
        )

        naf     = u.get("activitePrincipaleEtablissement", "")
        secteur = _naf_to_sector(naf)
        adresse = _format_address(u)
        siret   = u.get("siret", "")

        leads.append({
            "nom":       nom,
            "email":     "—",   # enrichi ensuite
            "telephone": "—",   # SIRENE ne fournit pas les téléphones
            "site_web":  "—",   # SIRENE ne fournit pas les sites web
            "adresse":   adresse,
            "secteur":   secteur,
            "siret":     siret,
            "naf":       naf,
        })

    return leads


def _enrich_leads(leads: list[dict]) -> list[dict]:
    """
    Tente de trouver le site web via une recherche simple,
    puis extrait l'email depuis ce site.
    Note : sans Google/Bing API, cette étape reste limitée.
    """
    for lead in leads:
        nom_slug = re.sub(r"[^a-z0-9]", "", lead["nom"].lower())[:20]
        guessed_site = f"https://www.{nom_slug}.fr"
        email = _extract_email_from_site(guessed_site)
        if email != "—":
            lead["site_web"] = guessed_site
            lead["email"]    = email
        time.sleep(0.3)
    return leads


# ─── Simulation (fallback) ────────────────────────────────────────────────────

_LAST_NAMES = ["Martin","Bernard","Dubois","Thomas","Robert","Petit","Richard","Simon"]
_TLD        = [".fr",".com",".net"]
_SECTORS    = {
    "restaurant": ["Brasserie","Bistrot","Restaurant","Chez","La Table de"],
    "agence":     ["Agence","Studio","Créa","Digital","Communication"],
    "plombier":   ["Plomberie","Dépannage","Pro Plomberie","Artisan"],
    "default":    ["Société","Entreprise","Cabinet","Groupe","Services"],
}

def _guess_sector_sim(q: str) -> str:
    for key in _SECTORS:
        if key in q.lower(): return key
    return "default"

def _simulate(query: str, max_results: int) -> list[dict]:
    sector  = _guess_sector_sim(query)
    leads   = []
    streets = ["Rue de la Paix","Avenue des Fleurs","Boulevard Haussmann","Rue du Commerce"]
    for _ in range(max_results):
        prefix = random.choice(_SECTORS.get(sector, _SECTORS["default"]))
        suffix = random.choice(_LAST_NAMES)
        hints  = [w.capitalize() for w in query.split() if len(w) > 4]
        city   = random.choice(hints) if hints else "Paris"
        c      = f"{prefix} {suffix} {city}".strip()
        slug   = re.sub(r"[^a-z0-9]", "-", c.lower()).strip("-")[:20]
        leads.append({
            "nom":       c,
            "siret":     "⚠️ simulé",
            "secteur":   sector,
            "naf":       "—",
            "email":     f"contact@{slug}{random.choice(_TLD)}" if random.random() > 0.30 else "—",
            "telephone": "—",
            "site_web":  f"https://www.{slug}{random.choice(_TLD)}" if random.random() > 0.40 else "—",
            "adresse":   f"{random.randint(1,120)} {random.choice(streets)}, {city}",
        })
    return leads


# ─── Point d'entrée public ────────────────────────────────────────────────────

def scrape_leads(query: str, max_results: int = 15, use_real: bool = True) -> list[dict]:
    """
    Recherche des entreprises réelles via l'API SIRENE INSEE.
    Bascule automatiquement sur la simulation si le token est absent ou invalide.

    Args:
        query       : requête libre, ex. "restaurant Paris", "agence marketing Lyon"
        max_results : nombre max de leads à retourner
        use_real    : True = tente SIRENE d'abord, False = simulation directe

    Returns:
        Liste de dicts avec clés : nom, siret, secteur, naf, email,
                                    telephone, site_web, adresse
    """
    if use_real:
        token = _get_token()
        if token:
            try:
                leads = _search_sirene(query, max_results, token)
                if leads:
                    leads = _enrich_leads(leads)
                    return leads[:max_results]
            except ValueError as e:
                # Erreur token → on laisse passer vers simulation
                import streamlit as st
                st.warning(f"⚠️ API SIRENE : {e}")
            except Exception:
                pass
        else:
            try:
                import streamlit as st
                st.info("ℹ️ Token SIRENE absent — données simulées. Ajoutez SIRENE_TOKEN dans vos secrets.")
            except Exception:
                pass

    return _simulate(query, max_results)


def test_sirene_connection(token: str) -> tuple[bool, str]:
    """Teste la validité du token SIRENE."""
    try:
        r = requests.get(
            f"{SIRENE_BASE}/etablissements",
            params={"q": 'etatAdministratifEtablissement:"A"', "nombre": 1},
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=6,
        )
        if r.status_code == 200:
            return True, "✅ Connexion SIRENE réussie !"
        elif r.status_code == 401:
            return False, "❌ Token invalide ou expiré."
        else:
            return False, f"❌ Erreur {r.status_code}"
    except Exception as e:
        return False, f"❌ Exception : {str(e)[:60]}"