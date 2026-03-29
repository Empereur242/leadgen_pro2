"""
ai_generator.py — Génération de messages de prospection personnalisés
via l'API Anthropic (Claude).
"""

import anthropic


def generate_message(lead: dict, api_key: str) -> str:
    """
    Génère un message de prospection court et personnalisé pour un lead.

    Args:
        lead    : dict contenant nom, email, telephone, site_web, adresse
        api_key : clé API Anthropic

    Returns:
        str : message de prospection (2-3 phrases)
    """
    has_email    = lead.get("email",     "—") != "—"
    has_phone    = lead.get("telephone", "—") != "—"
    has_site     = lead.get("site_web",  "—") != "—"
    canal        = "email" if has_email else ("téléphone" if has_phone else "courrier")

    prompt = f"""Tu es un expert en prospection commerciale B2B.

Génère un message de prospection court (2-3 phrases maximum) pour l'entreprise suivante :
- Nom : {lead['nom']}
- Adresse : {lead.get('adresse','NC')}
- Site web : {lead.get('site_web','NC')}
- Canal de contact : {canal}

Le message doit :
- Être professionnel et personnalisé
- Mentionner le nom de l'entreprise
- Proposer de la valeur clairement
- Être direct et accrocheur
- Être en français

Réponds uniquement avec le message, sans introduction ni explication."""

    try:
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text.strip()
    except anthropic.AuthenticationError:
        return "❌ Clé API invalide"
    except anthropic.RateLimitError:
        return "⏳ Limite API atteinte"
    except Exception as e:
        return f"⚠️ Erreur : {str(e)[:60]}"