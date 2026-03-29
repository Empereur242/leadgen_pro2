"""
auth.py — Auth multi-user avec plans Free/Pro/Agency
"""
import json, hashlib, time
from pathlib import Path

DB_PATH = Path("users_db.json")

def _hash(p): return hashlib.sha256(p.encode()).hexdigest()
def _load():
    return json.loads(DB_PATH.read_text()) if DB_PATH.exists() else {}
def _save(db):
    DB_PATH.write_text(json.dumps(db, indent=2))

def register(username, password, plan="free"):
    db = _load()
    if username in db: return False, "Nom d'utilisateur déjà pris."
    db[username] = {"password_hash": _hash(password), "plan": plan,
                    "leads_used": 0, "created_at": time.strftime("%Y-%m-%d"),
                    "daily_goal": 50, "monthly_goal": 1000}
    _save(db); return True, "Compte créé !"

def login(username, password):
    db = _load(); user = db.get(username)
    if not user: return False, "Utilisateur introuvable.", {}
    if user["password_hash"] != _hash(password): return False, "Mot de passe incorrect.", {}
    return True, "Connexion réussie !", {**user, "username": username}

def get_user(username):
    return _load().get(username, {})

def update_user(username, fields):
    db = _load()
    if username in db:
        db[username].update(fields); _save(db)

def increment_leads(username, count):
    db = _load()
    if username in db:
        db[username]["leads_used"] = db[username].get("leads_used", 0) + count
        _save(db)

def get_leads_limit(plan):
    return {"free": 20, "pro": 500, "agency": 999999}.get(plan, 20)