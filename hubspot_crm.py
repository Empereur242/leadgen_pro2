"""
hubspot_crm.py — Intégration HubSpot CRM pour LeadGen Pro AI.

Fonctionnalités :
  • Créer un contact HubSpot depuis un lead
  • Créer une company HubSpot depuis un lead
  • Vérifier si un contact existe déjà (dédoublonnage par email)
  • Exporter un batch de leads vers HubSpot

Prérequis :
  1. Créez un compte HubSpot (gratuit) : https://app.hubspot.com
  2. Générez un Access Token (Private App) :
     HubSpot → Settings → Integrations → Private Apps → Create
     Scopes nécessaires : crm.objects.contacts.write / read
                          crm.objects.companies.write / read
  3. Collez le token dans la sidebar de l'app.
"""

import requests

BASE = "https://api.hubapi.com"


def _headers(token: str) -> dict:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


# ─── Contacts ─────────────────────────────────────────────────────────────────

def contact_exists(email: str, token: str) -> bool:
    """Vérifie si un contact avec cet email existe déjà."""
    if email == "—" or not email:
        return False
    url = f"{BASE}/crm/v3/objects/contacts/search"
    body = {
        "filterGroups": [{
            "filters": [{
                "propertyName": "email",
                "operator": "EQ",
                "value": email,
            }]
        }]
    }
    try:
        r = requests.post(url, json=body, headers=_headers(token), timeout=8)
        return r.status_code == 200 and r.json().get("total", 0) > 0
    except Exception:
        return False


def create_contact(lead: dict, token: str) -> tuple[bool, str]:
    """
    Crée un contact HubSpot depuis un lead.
    Retourne (succès, message / id).
    """
    email = lead.get("email", "—")
    if email == "—":
        return False, "Pas d'email — contact non créé."

    if contact_exists(email, token):
        return False, f"Contact déjà existant : {email}"

    # Découpe du nom en prénom / nom de famille (heuristique)
    parts = lead.get("nom", "").split()
    firstname = parts[0] if parts else ""
    lastname  = " ".join(parts[1:]) if len(parts) > 1 else ""

    props = {
        "email":     email,
        "firstname": firstname,
        "lastname":  lastname,
        "phone":     lead.get("telephone", ""),
        "website":   lead.get("site_web", ""),
        "address":   lead.get("adresse", ""),
        "hs_lead_status": "NEW",
        # Champ personnalisé score (à créer dans HubSpot si nécessaire)
        # "leadgen_score": str(lead.get("score", "")),
    }

    try:
        r = requests.post(
            f"{BASE}/crm/v3/objects/contacts",
            json={"properties": props},
            headers=_headers(token),
            timeout=8,
        )
        if r.status_code in (200, 201):
            contact_id = r.json().get("id", "?")
            return True, f"Contact créé (id={contact_id})"
        else:
            err = r.json().get("message", r.text)
            return False, f"Erreur HubSpot : {err}"
    except Exception as e:
        return False, f"Exception : {str(e)[:80]}"


def create_company(lead: dict, token: str) -> tuple[bool, str]:
    """Crée une company HubSpot depuis un lead."""
    props = {
        "name":   lead.get("nom", ""),
        "phone":  lead.get("telephone", ""),
        "website": lead.get("site_web", ""),
        "address": lead.get("adresse", ""),
    }
    try:
        r = requests.post(
            f"{BASE}/crm/v3/objects/companies",
            json={"properties": props},
            headers=_headers(token),
            timeout=8,
        )
        if r.status_code in (200, 201):
            return True, f"Company créée (id={r.json().get('id','?')})"
        else:
            err = r.json().get("message", r.text)
            return False, f"Erreur HubSpot : {err}"
    except Exception as e:
        return False, f"Exception : {str(e)[:80]}"


# ─── Batch export ─────────────────────────────────────────────────────────────

def export_leads_to_hubspot(
    leads: list[dict],
    token: str,
    create_companies: bool = True,
) -> dict:
    """
    Exporte une liste de leads vers HubSpot.
    Retourne un rapport : {created, skipped, errors}.
    """
    created = 0
    skipped = 0
    errors  = []

    for lead in leads:
        ok, msg = create_contact(lead, token)
        if ok:
            created += 1
            if create_companies:
                create_company(lead, token)
        elif "déjà existant" in msg:
            skipped += 1
        else:
            errors.append({"lead": lead.get("nom", "?"), "error": msg})

    return {"created": created, "skipped": skipped, "errors": errors}


# ─── Test de connexion ────────────────────────────────────────────────────────

def test_connection(token: str) -> tuple[bool, str]:
    """Vérifie que le token est valide."""
    try:
        r = requests.get(
            f"{BASE}/crm/v3/objects/contacts?limit=1",
            headers=_headers(token),
            timeout=6,
        )
        if r.status_code == 200:
            return True, "✅ Connexion HubSpot réussie !"
        elif r.status_code == 401:
            return False, "❌ Token invalide ou expiré."
        else:
            return False, f"❌ Erreur {r.status_code} : {r.text[:80]}"
    except Exception as e:
        return False, f"❌ Exception : {str(e)[:80]}"