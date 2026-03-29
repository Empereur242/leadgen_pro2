"""
email_enricher.py — Enrichissement email multi-sources pour LeadGen Pro AI.

3 sources combinées dans l'ordre de priorité :
  1. Extraction directe depuis le site web (gratuit, sans compte)
  2. Apollo.io API — endpoint /api/v1/people/match (correct en 2026)
  3. Snov.io API (free tier — 50 crédits/mois)
"""

import os
import re
import time
import requests

HEADERS_WEB = {
    "User-Agent": "Mozilla/5.0 (compatible; LeadGenProAI/1.0)",
    "Accept-Language": "fr-FR,fr;q=0.9",
}


def _get_secret(key: str) -> str:
    val = os.environ.get(key, "")
    if not val:
        try:
            import streamlit as st
            val = st.secrets.get(key, "")
        except Exception:
            pass
    return val


# ─── Source 1 : Extraction depuis site web ───────────────────────────────────

def extract_from_website(url: str) -> str:
    if not url or url == "—":
        return "—"
    blacklist = ["sentry", "pixel", "cdn", "noreply", "example",
                 "schema", "wix", "wordpress", "jquery"]
    for page_url in [url, url.rstrip("/") + "/contact",
                     url.rstrip("/") + "/nous-contacter"]:
        try:
            r = requests.get(page_url, headers=HEADERS_WEB, timeout=6)
            if r.status_code != 200:
                continue
            emails = re.findall(
                r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", r.text
            )
            filtered = [e for e in emails
                        if not any(b in e.lower() for b in blacklist)]
            if filtered:
                return filtered[0]
        except Exception:
            continue
    return "—"


# ─── Source 2 : Apollo.io ────────────────────────────────────────────────────
# Endpoint correct (2026) : /api/v1/people/match  (enrichment, pas search)
# Docs : https://docs.apollo.io/reference/people-enrichment

def search_apollo(company_name: str, domain: str = "") -> str:
    api_key = _get_secret("APOLLO_API_KEY")
    if not api_key:
        return "—"
    try:
        params = {
            "reveal_personal_emails": "false",
            "reveal_phone_number":    "false",
        }
        if domain:
            params["domain"] = domain
        if company_name:
            params["organization_name"] = company_name

        r = requests.post(
            "https://api.apollo.io/api/v1/people/match",
            headers={
                "Content-Type":  "application/json",
                "Cache-Control": "no-cache",
                "x-api-key":     api_key,
            },
            json=params,
            timeout=8,
        )
        if r.status_code != 200:
            return "—"
        person = r.json().get("person") or {}
        return person.get("email") or "—"
    except Exception:
        return "—"


def test_apollo_connection(api_key: str) -> tuple[bool, str]:
    try:
        r = requests.post(
            "https://api.apollo.io/api/v1/people/match",
            headers={
                "Content-Type":  "application/json",
                "Cache-Control": "no-cache",
                "x-api-key":     api_key,
            },
            json={"organization_name": "test", "reveal_personal_emails": "false"},
            timeout=6,
        )
        if r.status_code == 200:
            return True, "✅ Apollo.io connecté !"
        elif r.status_code == 401:
            return False, "❌ Clé Apollo invalide."
        elif r.status_code == 422:
            return True, "✅ Apollo.io connecté ! (paramètres incomplets, normal en test)"
        else:
            return False, f"❌ Erreur {r.status_code} : {r.text[:80]}"
    except Exception as e:
        return False, f"❌ {str(e)[:60]}"


# ─── Source 3 : Snov.io ──────────────────────────────────────────────────────

def _get_snov_token(client_id: str, client_secret: str) -> str:
    try:
        r = requests.post(
            "https://api.snov.io/v1/oauth/access_token",
            json={
                "grant_type":    "client_credentials",
                "client_id":     client_id,
                "client_secret": client_secret,
            },
            timeout=6,
        )
        return r.json().get("access_token", "")
    except Exception:
        return ""


def search_snov(domain: str) -> str:
    client_id     = _get_secret("SNOV_CLIENT_ID")
    client_secret = _get_secret("SNOV_CLIENT_SECRET")
    if not client_id or not client_secret or not domain or domain == "—":
        return "—"
    domain = re.sub(r"https?://(www\.)?", "", domain).rstrip("/").split("/")[0]
    if not domain:
        return "—"
    token = _get_snov_token(client_id, client_secret)
    if not token:
        return "—"
    try:
        r = requests.post(
            "https://api.snov.io/v1/get-domain-emails-with-info",
            json={"access_token": token, "domain": domain,
                  "type": "all", "limit": 3},
            timeout=8,
        )
        if r.status_code != 200:
            return "—"
        emails_data = r.json().get("emails", [])
        return emails_data[0].get("email", "—") if emails_data else "—"
    except Exception:
        return "—"


def test_snov_connection(client_id: str, client_secret: str) -> tuple[bool, str]:
    token = _get_snov_token(client_id, client_secret)
    if token:
        return True, "✅ Snov.io connecté !"
    return False, "❌ Identifiants Snov.io invalides."


# ─── Orchestrateur ───────────────────────────────────────────────────────────

def enrich_email(lead: dict, use_website=True,
                 use_apollo=True, use_snov=True) -> str:
    site   = lead.get("site_web", "—")
    nom    = lead.get("nom", "")
    domain = ""
    if site and site != "—":
        domain = re.sub(r"https?://(www\.)?", "", site).rstrip("/").split("/")[0]

    if use_website and site != "—":
        email = extract_from_website(site)
        if email != "—":
            return email

    if use_apollo:
        email = search_apollo(nom, domain)
        if email != "—":
            return email
        time.sleep(0.2)

    if use_snov and domain:
        email = search_snov(domain)
        if email != "—":
            return email

    return "—"


def enrich_leads_batch(leads, use_website=True, use_apollo=True,
                       use_snov=True, progress_callback=None):
    total = len(leads)
    for i, lead in enumerate(leads):
        if lead.get("email", "—") == "—":
            leads[i]["email"] = enrich_email(
                lead, use_website=use_website,
                use_apollo=use_apollo, use_snov=use_snov,
            )
        if progress_callback:
            progress_callback(i + 1, total)
        time.sleep(0.15)
    return leads