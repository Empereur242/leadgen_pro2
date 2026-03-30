"""
app.py — LeadGen Pro AI v2 — Point d'entrée principal
"""
import streamlit as st
st.set_page_config(page_title="LeadGen Pro AI", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

from design import GLOBAL_CSS, SIDEBAR_LOGO, badge, tip_box
from auth import register, login, get_user, get_leads_limit
from analytics import get_daily_progress, get_daily_tips

st.markdown(GLOBAL_CSS, unsafe_allow_html=True)

# ─── Auth ─────────────────────────────────────────────────────────────────────
if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.user:
    st.markdown("""
    <div style="max-width:480px;margin:4rem auto 0;padding:0 1rem">
      <div style="text-align:center;margin-bottom:2.5rem">
        <div style="font-family:Syne,sans-serif;font-weight:800;font-size:2.5rem;
          background:linear-gradient(135deg,#00E5A0,#00B4D8);
          -webkit-background-clip:text;-webkit-text-fill-color:transparent">
          ⚡ LeadGen Pro AI
        </div>
        <div style="color:#4B5675;font-size:0.9rem;margin-top:0.3rem;letter-spacing:0.05em">
          AI SALES PLATFORM v2
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    col = st.columns([1,2,1])[1]
    with col:
        tab1, tab2 = st.tabs(["🔐 Connexion", "📝 Inscription"])
        with tab1:
            u = st.text_input("Nom d'utilisateur", key="l_u")
            p = st.text_input("Mot de passe", type="password", key="l_p")
            if st.button("Se connecter", type="primary", use_container_width=True):
                ok, msg, data = login(u, p)
                if ok: st.session_state.user = data; st.rerun()
                else: st.error(msg)
        with tab2:
            u2 = st.text_input("Nom d'utilisateur", key="r_u")
            p2 = st.text_input("Mot de passe", type="password", key="r_p")
            plan = st.radio("Plan", ["free","pro","agency"], horizontal=True,
                            captions=["20 leads","500 leads","Illimité"])
            if st.button("Créer mon compte", type="primary", use_container_width=True):
                ok, msg = register(u2, p2, plan)
                if ok: st.success(msg + " Connectez-vous.")
                else:  st.error(msg)
    st.stop()

# ─── User context ─────────────────────────────────────────────────────────────
user     = st.session_state.user
username = user["username"]
plan     = user.get("plan","free")
limit    = get_leads_limit(plan)
daily_goal = user.get("daily_goal", 50)
prog     = get_daily_progress(username, daily_goal)

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(SIDEBAR_LOGO, unsafe_allow_html=True)

    plan_colors = {"free":"amber","pro":"blue","agency":"green"}
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:0.5rem;margin-bottom:1rem">
      <div style="font-size:0.9rem;color:#8A94B0">👤 <b style="color:#E8EAF0">{username}</b></div>
      {badge(plan.upper(), plan_colors.get(plan,'blue'))}
    </div>""", unsafe_allow_html=True)

    # Objectif du jour
    pct = prog["pct"]
    color = "#00E5A0" if pct>=100 else "#00B4D8" if pct>=50 else "#FFBE0B"
    st.markdown(f"""
    <div style="margin-bottom:1rem">
      <div style="font-size:0.7rem;color:#4B5675;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:0.4rem">OBJECTIF DU JOUR</div>
      <div style="display:flex;justify-content:space-between;margin-bottom:0.3rem">
        <span style="font-size:0.85rem;color:#8A94B0">{prog['leads']} / {daily_goal} leads</span>
        <span style="font-size:0.85rem;font-weight:700;color:{color}">{pct}%</span>
      </div>
      <div style="background:#1E2A45;border-radius:4px;height:6px">
        <div style="background:linear-gradient(90deg,#00E5A0,#00B4D8);width:{pct}%;height:6px;border-radius:4px;transition:width 0.5s"></div>
      </div>
    </div>""", unsafe_allow_html=True)

    # Keys config
    st.markdown('<div class="sidebar-section">⚙️ Configuration API</div>', unsafe_allow_html=True)
    st.session_state["api_key"]      = st.text_input("Anthropic", type="password", placeholder="sk-ant-...", value=st.session_state.get("api_key",""))
    st.session_state["sirene_token"] = st.text_input("SIRENE INSEE", type="password", placeholder="Token INSEE", value=st.session_state.get("sirene_token",""))
    st.session_state["apollo_key"]   = st.text_input("Apollo.io", type="password", placeholder="API Key", value=st.session_state.get("apollo_key",""))
    st.session_state["hs_token"]     = st.text_input("HubSpot", type="password", placeholder="pat-...", value=st.session_state.get("hs_token",""))

    st.markdown('<div class="sidebar-section">📧 SMTP Email</div>', unsafe_allow_html=True)
    st.session_state["smtp_host"]    = st.text_input("Host", placeholder="smtp.gmail.com", value=st.session_state.get("smtp_host",""))
    st.session_state["smtp_user"]    = st.text_input("Email", placeholder="vous@gmail.com", value=st.session_state.get("smtp_user",""))
    st.session_state["smtp_pass"]    = st.text_input("Mot de passe", type="password", value=st.session_state.get("smtp_pass",""))

    st.markdown("---")
    if st.button("🚪 Déconnexion", use_container_width=True):
        st.session_state.user = None; st.rerun()

# ─── Navigation principale ────────────────────────────────────────────────────
pages = {
    "🏠 Dashboard":      "dashboard",
    "🔍 Lead Generation":"leadgen",
    "📧 Automatisation": "automation",
    "📊 Data Studio":    "datastudio",
    "🎯 Objectifs":      "objectives",
    "💰 Revenus & IA":   "revenue",
}

st.markdown("""
<div style="display:flex;gap:0.5rem;flex-wrap:wrap;margin-bottom:1.5rem">
""", unsafe_allow_html=True)

if "page" not in st.session_state:
    st.session_state.page = "dashboard"

cols = st.columns(len(pages))
for i, (label, key) in enumerate(pages.items()):
    with cols[i]:
        active = st.session_state.page == key
        if st.button(label, key=f"nav_{key}", type="primary" if active else "secondary", use_container_width=True):
            st.session_state.page = key; st.rerun()

st.markdown("<hr>", unsafe_allow_html=True)

# ─── Page routing ─────────────────────────────────────────────────────────────
page = st.session_state.page

if page == "dashboard":
    from pages import pg_dashboard; pg_dashboard.show(user, prog)
elif page == "leadgen":
    from pages import pg_leadgen; pg_leadgen.show(user)
elif page == "automation":
    from pages import pg_automation; pg_automation.show(user)
elif page == "datastudio":
    from pages import pg_datastudio; pg_datastudio.show(user)
elif page == "objectives":
    from pages import pg_objectives; pg_objectives.show(user)
elif page == "revenue":
    from pages import pg_revenue; pg_revenue.show(user)