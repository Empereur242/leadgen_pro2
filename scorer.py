"""
scorer.py — Calcule un score de qualité pour chaque lead.

Critères :
  • Email présent      → +4 pts
  • Téléphone présent  → +3 pts
  • Site web présent   → +3 pts
Score total sur 10.
"""


def _has(value: str) -> bool:
    return bool(value) and value.strip() != "—"


def score_lead(lead: dict) -> int:
    score = 0
    if _has(lead.get("email",     "")):  score += 4
    if _has(lead.get("telephone", "")):  score += 3
    if _has(lead.get("site_web",  "")):  score += 3
    return score


def score_leads(leads: list[dict]) -> list[dict]:
    """Ajoute un champ 'score' (0-10) à chaque lead et les trie par score décroissant."""
    for lead in leads:
        lead["score"] = score_lead(lead)
    return sorted(leads, key=lambda x: x["score"], reverse=True)