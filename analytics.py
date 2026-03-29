"""
analytics.py — Moteur analytics, prédictions revenus, objectifs quotidiens
"""
import json, time, random
from pathlib import Path
from datetime import datetime, timedelta
import pandas as pd

HISTORY_PATH = Path("search_history.json")

# ─── Persistance ─────────────────────────────────────────────────────────────
def _load():
    return json.loads(HISTORY_PATH.read_text()) if HISTORY_PATH.exists() else []
def _save(data):
    HISTORY_PATH.write_text(json.dumps(data, indent=2))

def save_session(username, query, leads):
    history = _load()
    total = len(leads)
    history.append({
        "username": username, "query": query,
        "date": time.strftime("%Y-%m-%d"), "datetime": time.strftime("%Y-%m-%d %H:%M"),
        "total": total,
        "with_email": sum(1 for l in leads if l.get("email","—")!="—"),
        "with_phone": sum(1 for l in leads if l.get("telephone","—")!="—"),
        "avg_score": round(sum(l.get("score",0) for l in leads)/total,1) if total else 0,
        "messages_sent": sum(1 for l in leads if l.get("message_ia","—") not in ["—",""]),
        "exported_hubspot": 0,
    })
    _save(history)

def get_user_history(username):
    rows = [h for h in _load() if h["username"]==username]
    return pd.DataFrame(rows) if rows else pd.DataFrame()

# ─── Objectifs quotidiens ─────────────────────────────────────────────────────
def get_daily_progress(username, goal=50):
    today = time.strftime("%Y-%m-%d")
    history = _load()
    today_rows = [h for h in history if h["username"]==username and h["date"]==today]
    leads_today = sum(h["total"] for h in today_rows)
    sessions_today = len(today_rows)
    emails_found = sum(h["with_email"] for h in today_rows)
    messages_sent = sum(h.get("messages_sent",0) for h in today_rows)
    return {
        "leads": leads_today, "goal": goal,
        "pct": min(100, round(leads_today/goal*100)) if goal else 0,
        "sessions": sessions_today,
        "emails_found": emails_found,
        "messages_sent": messages_sent,
    }

# ─── Prédictions revenus ──────────────────────────────────────────────────────
def predict_revenue(username, plan="pro", subscribers=10, price_per_sub=29,
                    agency_missions=1, mission_avg=2000):
    df = get_user_history(username)
    # Tendance sur 7 derniers jours
    if not df.empty and len(df) >= 3:
        df["date"] = pd.to_datetime(df["date"])
        last7 = df[df["date"] >= (datetime.now()-timedelta(days=7))]
        growth_rate = len(last7) / 7  # sessions/jour
    else:
        growth_rate = 0.5

    # Projection mensuelle
    mrr_subs   = subscribers * price_per_sub
    mrr_agency = agency_missions * mission_avg
    mrr_total  = mrr_subs + mrr_agency
    arr        = mrr_total * 12

    # Projection 12 mois avec croissance estimée
    monthly = []
    current_subs = subscribers
    for i in range(12):
        growth = max(0, round(current_subs * 0.12 * (1 + growth_rate*0.1)))
        churn  = max(0, round(current_subs * 0.05))
        current_subs = current_subs + growth - churn
        month_rev = current_subs * price_per_sub + agency_missions * mission_avg
        monthly.append({
            "mois": f"M{i+1}",
            "abonnés": current_subs,
            "MRR": month_rev,
            "net": round(month_rev * 0.82),  # ~18% de charges
        })

    return {
        "mrr": mrr_total, "arr": arr,
        "daily": round(mrr_total/30, 1),
        "net_monthly": round(mrr_total*0.82),
        "projection_12m": monthly,
        "break_even_days": max(1, round(23/(mrr_total/30))) if mrr_total>0 else 999,
    }

# ─── Conseils IA ──────────────────────────────────────────────────────────────
TIPS = [
    {"titre": "Prospectez tôt le matin", "texte": "Les emails envoyés entre 7h et 9h ont un taux d'ouverture 22% supérieur. Lancez votre campagne LeadGen dès le réveil.", "impact": "Haut", "source": "HubSpot Research 2025"},
    {"titre": "Personnalisez avec le secteur NAF", "texte": "Mentionnez le secteur d'activité exact dans votre message IA. Les emails avec contexte métier convertissent 3× mieux.", "impact": "Très haut", "source": "Salesforce State of Sales"},
    {"titre": "Suivez les leads score ≥ 8 en priorité", "texte": "Concentrez 80% de votre énergie sur les leads les mieux scorés. Le principe de Pareto s'applique parfaitement en prospection.", "impact": "Haut", "source": "Pareto Principle"},
    {"titre": "Relancez J+3, pas J+1", "texte": "Une relance à J+3 génère 40% de réponses supplémentaires. Trop tôt = agression. Trop tard = oubli.", "impact": "Moyen", "source": "Outreach.io Data"},
    {"titre": "Exportez vers HubSpot chaque matin", "texte": "Maintenez votre CRM à jour quotidiennement. Les commerciaux qui synchro quotidiennement closent 31% plus vite.", "impact": "Haut", "source": "LinkedIn Sales Insights"},
    {"titre": "Testez 2 versions de messages IA", "texte": "Générez 2 variantes de messages pour chaque campagne et mesurez les taux de réponse. L'A/B testing améliore les résultats de 49%.", "impact": "Très haut", "source": "Mailchimp 2025"},
    {"titre": "Ciblez les entreprises de 5-50 employés", "texte": "Ces PME ont le budget ET la réactivité. Les grands comptes prennent 6-12 mois de cycle de vente.", "impact": "Haut", "source": "Gartner SMB Report"},
    {"titre": "Ajoutez un PS dans vos emails", "texte": "Le PS est lu en premier par 79% des lecteurs qui skippent le corps. Mettez-y votre appel à l'action le plus fort.", "impact": "Moyen", "source": "Copyhackers"},
]

def get_daily_tips(n=3):
    day_seed = int(time.strftime("%j"))
    random.seed(day_seed)
    return random.sample(TIPS, min(n, len(TIPS)))