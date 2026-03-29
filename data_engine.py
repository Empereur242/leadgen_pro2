"""
data_engine.py — Collecte, traitement de données et génération de tableaux de bord
"""
import json, time, io
from pathlib import Path
import pandas as pd

DATASETS_PATH = Path("datasets.json")

def _load():
    return json.loads(DATASETS_PATH.read_text()) if DATASETS_PATH.exists() else []
def _save(d):
    DATASETS_PATH.write_text(json.dumps(d, indent=2, default=str))

# ─── Collecte ─────────────────────────────────────────────────────────────────
def store_dataset(name, leads, username, objective=""):
    datasets = _load()
    df = pd.DataFrame(leads)
    record = {
        "id": f"{username}_{int(time.time())}",
        "name": name,
        "username": username,
        "objective": objective,
        "created_at": time.strftime("%Y-%m-%d %H:%M"),
        "count": len(leads),
        "leads": leads,
        "stats": compute_stats(df),
    }
    datasets.append(record)
    _save(datasets)
    return record["id"]

def get_datasets(username):
    return [d for d in _load() if d["username"]==username]

def get_dataset(dataset_id):
    return next((d for d in _load() if d["id"]==dataset_id), None)

# ─── Traitement ───────────────────────────────────────────────────────────────
def compute_stats(df):
    if df.empty: return {}
    stats = {
        "total": len(df),
        "with_email": int(df["email"].apply(lambda x: x not in ["—","",None]).sum()) if "email" in df.columns else 0,
        "with_phone": int(df["telephone"].apply(lambda x: x not in ["—","",None]).sum()) if "telephone" in df.columns else 0,
        "with_site":  int(df["site_web"].apply(lambda x: x not in ["—","",None]).sum()) if "site_web" in df.columns else 0,
        "avg_score":  round(df["score"].mean(), 2) if "score" in df.columns else 0,
        "max_score":  int(df["score"].max()) if "score" in df.columns else 0,
        "high_quality": int((df["score"] >= 7).sum()) if "score" in df.columns else 0,
    }
    if "secteur" in df.columns:
        stats["top_sectors"] = df["secteur"].value_counts().head(5).to_dict()
    if "adresse" in df.columns:
        # Extraire les villes
        cities = df["adresse"].str.extract(r',\s*([A-Za-zÀ-ÿ\s\-]+)$')[0].str.strip()
        stats["top_cities"] = cities.value_counts().head(5).to_dict()
    return stats

def generate_dashboard_data(dataset_id, objective=""):
    """Génère les données avant/après pour un tableau de bord par objectif."""
    ds = get_dataset(dataset_id)
    if not ds: return None
    df = pd.DataFrame(ds["leads"])
    stats = ds["stats"]

    # Score distribution
    if "score" in df.columns:
        score_dist = df["score"].value_counts().sort_index().to_dict()
    else:
        score_dist = {}

    # Taux de complétion des données
    completion = {
        "Email": round(stats.get("with_email",0)/stats["total"]*100, 1) if stats["total"] else 0,
        "Téléphone": round(stats.get("with_phone",0)/stats["total"]*100, 1) if stats["total"] else 0,
        "Site web": round(stats.get("with_site",0)/stats["total"]*100, 1) if stats["total"] else 0,
    }

    return {
        "dataset_name": ds["name"],
        "objective": objective or ds.get("objective",""),
        "created_at": ds["created_at"],
        "stats": stats,
        "score_distribution": score_dist,
        "completion_rates": completion,
        "top_sectors": stats.get("top_sectors",{}),
        "top_cities": stats.get("top_cities",{}),
        "leads_count": stats["total"],
        "high_quality_count": stats.get("high_quality",0),
        "high_quality_pct": round(stats.get("high_quality",0)/stats["total"]*100,1) if stats["total"] else 0,
    }

def export_to_csv(leads):
    df = pd.DataFrame(leads)
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")