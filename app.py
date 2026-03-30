"""
app.py — LeadGen Pro AI v2 — Point d'entrée principal
"""
import streamlit as st

st.set_page_config(
    page_title="LeadGen Pro AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Imports core ──────────────────────────────────────────────────────────────
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from design import GLOBAL_CSS, SIDEBAR_LOGO, badge, tip_box
from auth import register, login, get_user, get_leads_limit
from analytics import get_daily_progress, get_daily_tips

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

# ── Session state defaults ────────────────────────────────────────────────────
for key, default in [
    ("user", None), ("page", "dashboard"),
    ("api_key",""), ("sirene_token",""), ("apollo_key",""),
    ("hs_token",""), ("smtp_host",""), ("smtp_user",""), ("smtp_pass",""),
    ("last_leads",[]), ("last_ds_id",""), ("last_campaign",""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ── Auth wall ─────────────────────────────────────────────────────────────────
if not st.session_state.user:
    st.markdown("""
    <div style="text-align:center;padding:4rem 0 2rem">
      <div style="font-family:'Syne',sans-serif;font-weight:800;font-size:2.8rem;
        background:linear-gradient(135deg,#00E5A0,#00B4D8);
        -webkit-background-clip:text;-webkit-text-fill-color:transparent">
        ⚡ LeadGen Pro AI
      </div>
      <div style="color:#4B5675;font-size:0.9rem;margin-top:0.5rem;letter-spacing:0.08em">
        AI SALES PLATFORM v2.0
      </div>
    </div>
    """, unsafe_allow_html=True)

    _, col, _ = st.columns([1, 1, 1])
    with col:
        tab_login, tab_register = st.tabs(["🔐 Connexion", "📝 Inscription"])

        with tab_login:
            u = st.text_input("Nom d'utilisateur", key="l_u")
            p = st.text_input("Mot de passe", type="password", key="l_p")
            if st.button("Se connecter", type="primary", use_container_width=True, key="btn_login"):
                ok, msg, data = login(u, p)
                if ok:
                    st.session_state.user = data
                    st.rerun()
                else:
                    st.error(msg)

        with tab_register:
            u2 = st.text_input("Nom d'utilisateur", key="r_u")
            p2 = st.text_input("Mot de passe", type="password", key="r_p")
            plan = st.radio("Plan", ["free", "pro", "agency"], horizontal=True,
                            captions=["20 leads/session", "500 leads/session", "Illimité"])
            if st.button("Créer mon compte", type="primary", use_container_width=True, key="btn_register"):
                ok, msg = register(u2, p2, plan)
                if ok:
                    st.success(msg + " Connectez-vous maintenant.")
                else:
                    st.error(msg)
    st.stop()

# ── User context ──────────────────────────────────────────────────────────────
user       = st.session_state.user
username   = user["username"]
plan       = user.get("plan", "free")
limit      = get_leads_limit(plan)
daily_goal = user.get("daily_goal", 50)
prog       = get_daily_progress(username, daily_goal)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(SIDEBAR_LOGO, unsafe_allow_html=True)

    plan_colors = {"free": "amber", "pro": "blue", "agency": "green"}
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:1rem">
      <span style="font-size:0.9rem;color:#8A94B0">👤 <b style="color:#E8EAF0">{username}</b></span>
      {badge(plan.upper(), plan_colors.get(plan,'blue'))}
    </div>""", unsafe_allow_html=True)

    # Objectif du jour
    pct   = prog["pct"]
    color = "#00E5A0" if pct >= 100 else "#00B4D8" if pct >= 50 else "#FFBE0B"
    st.markdown(f"""
    <div style="margin-bottom:1.2rem">
      <div style="font-size:0.7rem;color:#4B5675;text-transform:uppercase;
                  letter-spacing:0.08em;margin-bottom:0.4rem">OBJECTIF DU JOUR</div>
      <div style="display:flex;justify-content:space-between;margin-bottom:0.4rem">
        <span style="font-size:0.82rem;color:#8A94B0">{prog['leads']} / {daily_goal} leads</span>
        <span style="font-size:0.82rem;font-weight:700;color:{color}">{pct}%</span>
      </div>
      <div style="background:#1E2A45;border-radius:4px;height:6px">
        <div style="background:linear-gradient(90deg,#00E5A0,#00B4D8);
                    width:{pct}%;height:6px;border-radius:4px"></div>
      </div>
    </div>""", unsafe_allow_html=True)

    # API Keys
    st.markdown('<div class="sidebar-section">⚙️ API Keys</div>', unsafe_allow_html=True)
    st.session_state.api_key      = st.text_input("🔑 Anthropic",    type="password", placeholder="sk-ant-...",    value=st.session_state.api_key,      key="sb_api")
    st.session_state.sirene_token = st.text_input("🏛️ SIRENE INSEE",  type="password", placeholder="Token INSEE",  value=st.session_state.sirene_token,  key="sb_sirene")
    st.session_state.apollo_key   = st.text_input("🔍 Apollo.io",     type="password", placeholder="API Key",      value=st.session_state.apollo_key,    key="sb_apollo")
    st.session_state.hs_token     = st.text_input("🟠 HubSpot",       type="password", placeholder="pat-...",      value=st.session_state.hs_token,      key="sb_hs")

    st.markdown('<div class="sidebar-section">📧 SMTP Email</div>', unsafe_allow_html=True)
    st.session_state.smtp_host = st.text_input("Host",     placeholder="smtp.gmail.com",   value=st.session_state.smtp_host, key="sb_smtp_h")
    st.session_state.smtp_user = st.text_input("Email",    placeholder="vous@gmail.com",   value=st.session_state.smtp_user, key="sb_smtp_u")
    st.session_state.smtp_pass = st.text_input("Password", type="password",                value=st.session_state.smtp_pass, key="sb_smtp_p")

    st.markdown("---")
    if st.button("🚪 Déconnexion", use_container_width=True, key="btn_logout"):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

# ── Navigation ────────────────────────────────────────────────────────────────
PAGES = {
    "🏠 Dashboard":       "dashboard",
    "🔍 Lead Generation": "leadgen",
    "📧 Automatisation":  "automation",
    "📊 Data Studio":     "datastudio",
    "🎯 Objectifs":       "objectives",
    "💰 Revenus & IA":    "revenue",
}

labels  = list(PAGES.keys())
keys    = list(PAGES.values())
current = keys.index(st.session_state.page) if st.session_state.page in keys else 0

selected = st.radio(
    "",
    labels,
    index=current,
    horizontal=True,
    label_visibility="collapsed",
    key="nav_radio",
)

new_page = PAGES[selected]
if new_page != st.session_state.page:
    st.session_state.page = new_page
    st.rerun()

st.markdown("<hr style='border-color:#1E2A45;margin:0.5rem 0 1.5rem'>", unsafe_allow_html=True)

# ── Page routing ──────────────────────────────────────────────────────────────
page = st.session_state.page

try:
    if page == "dashboard":
        from pages.pg_dashboard  import show; show(user, prog)
    elif page == "leadgen":
        from pages.pg_leadgen    import show; show(user)
    elif page == "automation":
        from pages.pg_automation import show; show(user)
    elif page == "datastudio":
        from pages.pg_datastudio import show; show(user)
    elif page == "objectives":
        from pages.pg_objectives import show; show(user)
    elif page == "revenue":
        from pages.pg_revenue    import show; show(user)
except Exception as e:
    st.error(f"Erreur lors du chargement de la page **{page}** : `{e}`")
    import traceback
    with st.expander("🔍 Détail de l'erreur"):
        st.code(traceback.format_exc())