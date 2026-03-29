"""
automation.py — Moteur d'automatisation : messages, emails, promotions
"""
import os, json, time, smtplib
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

QUEUE_PATH  = Path("automation_queue.json")
SENT_PATH   = Path("automation_sent.json")

# ─── Queue ────────────────────────────────────────────────────────────────────
def _load_queue():
    return json.loads(QUEUE_PATH.read_text()) if QUEUE_PATH.exists() else []
def _save_queue(q):
    QUEUE_PATH.write_text(json.dumps(q, indent=2))
def _load_sent():
    return json.loads(SENT_PATH.read_text()) if SENT_PATH.exists() else []
def _save_sent(s):
    SENT_PATH.write_text(json.dumps(s, indent=2))

def queue_messages(leads, campaign_name="Campagne", delay_days=[0,3,7]):
    """Enfile des messages pour envoi automatique (J0, J3, J7)."""
    queue = _load_queue()
    now = time.time()
    added = 0
    for lead in leads:
        if lead.get("email","—") == "—":
            continue
        for day in delay_days:
            queue.append({
                "id": f"{lead.get('siret','?')}_{day}",
                "lead_email": lead.get("email"),
                "lead_nom": lead.get("nom",""),
                "message": lead.get("message_ia",""),
                "campaign": campaign_name,
                "send_at": now + day*86400,
                "status": "pending",
                "type": "prospection" if day==0 else f"relance_j{day}",
            })
            added += 1
    _save_queue(queue)
    return added

def queue_promo(leads, promo_text, campaign_name="Promo"):
    """Enfile un email promotionnel pour une liste de leads."""
    queue = _load_queue()
    added = 0
    for lead in leads:
        if lead.get("email","—") == "—":
            continue
        queue.append({
            "id": f"promo_{lead.get('email','')}_{int(time.time())}",
            "lead_email": lead.get("email"),
            "lead_nom": lead.get("nom",""),
            "message": promo_text,
            "campaign": campaign_name,
            "send_at": time.time(),
            "status": "pending",
            "type": "promotion",
        })
        added += 1
    _save_queue(queue)
    return added

def get_queue_stats():
    q = _load_queue()
    s = _load_sent()
    return {
        "pending":   sum(1 for x in q if x["status"]=="pending"),
        "scheduled": sum(1 for x in q if x["status"]=="scheduled"),
        "sent":      len(s),
        "errors":    sum(1 for x in q if x["status"]=="error"),
        "total":     len(q)+len(s),
    }

def get_pending_now():
    """Retourne les messages prêts à envoyer (send_at <= maintenant)."""
    now = time.time()
    return [x for x in _load_queue() if x["status"]=="pending" and x["send_at"]<=now]

def mark_sent(msg_id, success=True):
    queue = _load_queue()
    sent  = _load_sent()
    item  = next((x for x in queue if x["id"]==msg_id), None)
    if item:
        item["status"] = "sent" if success else "error"
        item["sent_at"] = time.strftime("%Y-%m-%d %H:%M")
        queue = [x for x in queue if x["id"]!=msg_id]
        if success: sent.append(item)
        _save_queue(queue); _save_sent(sent)

# ─── Envoi email SMTP ─────────────────────────────────────────────────────────
def send_email_smtp(to_email, subject, body_html, smtp_cfg):
    """
    Envoie un email via SMTP.
    smtp_cfg = {"host","port","user","password","from_name","from_email"}
    """
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"]    = f"{smtp_cfg.get('from_name','LeadGen Pro')} <{smtp_cfg.get('from_email',smtp_cfg['user'])}>"
    msg["To"]      = to_email
    msg.attach(MIMEText(body_html, "html", "utf-8"))
    try:
        with smtplib.SMTP_SSL(smtp_cfg["host"], int(smtp_cfg.get("port",465))) as srv:
            srv.login(smtp_cfg["user"], smtp_cfg["password"])
            srv.sendmail(smtp_cfg["from_email"] or smtp_cfg["user"], to_email, msg.as_string())
        return True, "Envoyé"
    except Exception as e:
        return False, str(e)[:80]

def build_promo_email(lead_nom, promo_text, from_name="LeadGen Pro AI"):
    return f"""
<!DOCTYPE html><html><body style="font-family:sans-serif;background:#f8f9fa;padding:2rem;">
<div style="max-width:580px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.08)">
  <div style="background:linear-gradient(135deg,#00E5A0,#00B4D8);padding:2rem;text-align:center">
    <h1 style="color:#080C14;margin:0;font-size:1.5rem">⚡ {from_name}</h1>
  </div>
  <div style="padding:2rem">
    <p style="color:#333;font-size:1rem">Bonjour <strong>{lead_nom}</strong>,</p>
    <div style="background:#f0fdf4;border-left:4px solid #00E5A0;padding:1rem 1.2rem;border-radius:0 8px 8px 0;margin:1.2rem 0">
      <p style="margin:0;color:#166534;font-size:0.95rem">{promo_text}</p>
    </div>
    <p style="color:#666;font-size:0.9rem">À très bientôt,<br><strong>{from_name}</strong></p>
  </div>
  <div style="background:#f8f9fa;padding:1rem;text-align:center">
    <p style="color:#999;font-size:0.75rem;margin:0">Vous recevez cet email suite à votre inscription. <a href="#" style="color:#00B4D8">Se désinscrire</a></p>
  </div>
</div>
</body></html>"""

def build_prospection_email(lead_nom, lead_secteur, message_ia, from_name="LeadGen Pro AI"):
    return f"""
<!DOCTYPE html><html><body style="font-family:sans-serif;background:#f8f9fa;padding:2rem;">
<div style="max-width:580px;margin:0 auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.08)">
  <div style="background:#080C14;padding:1.5rem 2rem">
    <span style="color:#00E5A0;font-weight:700;font-size:1.1rem">⚡ LeadGen Pro AI</span>
    <span style="color:#4B5675;font-size:0.8rem;margin-left:1rem">{lead_secteur}</span>
  </div>
  <div style="padding:2rem">
    <p style="color:#333;font-size:1rem;line-height:1.7">{message_ia}</p>
    <div style="margin-top:1.5rem">
      <a href="#" style="background:linear-gradient(135deg,#00E5A0,#00B4D8);color:#080C14;padding:0.7rem 1.5rem;border-radius:8px;text-decoration:none;font-weight:700;font-size:0.9rem">Répondre à ce message</a>
    </div>
  </div>
</div>
</body></html>"""