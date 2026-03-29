"""
design.py — Système de design premium pour LeadGen Pro AI v2
Thème : Dark luxury — noir profond, or, vert électrique
"""

GLOBAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap');

/* ── Reset & base ─────────────────────────────────────────────── */
*, *::before, *::after { box-sizing: border-box; }
html, body, [class*="css"] {
  font-family: 'DM Sans', sans-serif;
  background: #080C14;
  color: #E8EAF0;
}
.block-container { padding: 1.5rem 2rem 3rem !important; max-width: 1400px; }
section[data-testid="stSidebar"] { background: #0D1120 !important; border-right: 1px solid #1E2540; }
section[data-testid="stSidebar"] > div { padding-top: 1rem; }

/* ── Typography ──────────────────────────────────────────────── */
h1,h2,h3 { font-family: 'Syne', sans-serif; letter-spacing: -0.02em; }

/* ── Metric cards ────────────────────────────────────────────── */
.metric-card {
  background: linear-gradient(135deg, #0F1629 0%, #111827 100%);
  border: 1px solid #1E2A45;
  border-radius: 16px;
  padding: 1.4rem 1.6rem;
  position: relative;
  overflow: hidden;
  transition: transform 0.2s, border-color 0.2s;
}
.metric-card:hover { transform: translateY(-2px); border-color: #2E4080; }
.metric-card::before {
  content: '';
  position: absolute; top: 0; left: 0; right: 0; height: 2px;
  background: var(--accent, linear-gradient(90deg,#00E5A0,#00B4D8));
}
.metric-value {
  font-family: 'Syne', sans-serif;
  font-size: 2rem; font-weight: 800;
  background: var(--accent, linear-gradient(135deg,#00E5A0,#00B4D8));
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  margin: 0.3rem 0 0.1rem;
}
.metric-label { font-size: 0.78rem; color: #6B7A99; text-transform: uppercase; letter-spacing: 0.08em; }
.metric-delta { font-size: 0.82rem; margin-top: 0.3rem; }
.delta-up   { color: #00E5A0; }
.delta-down { color: #FF4757; }

/* ── Section title ───────────────────────────────────────────── */
.section-title {
  font-family: 'Syne', sans-serif;
  font-size: 1.5rem; font-weight: 700;
  color: #F0F2FF;
  margin: 0 0 1.2rem;
  display: flex; align-items: center; gap: 0.6rem;
}
.section-title::after {
  content: ''; flex: 1; height: 1px;
  background: linear-gradient(90deg,#1E2A45,transparent);
}

/* ── Primary button ──────────────────────────────────────────── */
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #00E5A0 0%, #00B4D8 100%) !important;
  color: #080C14 !important;
  border: none !important;
  border-radius: 10px !important;
  font-family: 'Syne', sans-serif !important;
  font-weight: 700 !important;
  font-size: 0.9rem !important;
  padding: 0.6rem 1.4rem !important;
  transition: opacity 0.2s, transform 0.1s !important;
  box-shadow: 0 4px 20px rgba(0,229,160,0.25) !important;
}
.stButton > button[kind="primary"]:hover { opacity: 0.88 !important; transform: translateY(-1px) !important; }

/* ── Secondary button ────────────────────────────────────────── */
.stButton > button[kind="secondary"] {
  background: transparent !important;
  color: #00E5A0 !important;
  border: 1px solid #00E5A0 !important;
  border-radius: 10px !important;
  font-family: 'Syne', sans-serif !important;
  font-weight: 600 !important;
}
.stButton > button[kind="secondary"]:hover { background: rgba(0,229,160,0.08) !important; }

/* ── Input fields ────────────────────────────────────────────── */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div {
  background: #0D1120 !important;
  border: 1px solid #1E2A45 !important;
  border-radius: 10px !important;
  color: #E8EAF0 !important;
}
.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
  border-color: #00E5A0 !important;
  box-shadow: 0 0 0 3px rgba(0,229,160,0.12) !important;
}

/* ── Slider ──────────────────────────────────────────────────── */
.stSlider > div > div > div { background: #1E2A45 !important; }
.stSlider > div > div > div > div { background: linear-gradient(90deg,#00E5A0,#00B4D8) !important; }

/* ── Toggle ──────────────────────────────────────────────────── */
.stToggle > label { color: #8A94B0 !important; }

/* ── Tabs ────────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
  background: #0D1120; border-radius: 12px; padding: 4px; gap: 4px;
  border: 1px solid #1E2A45;
}
.stTabs [data-baseweb="tab"] {
  background: transparent; color: #6B7A99;
  border-radius: 8px; font-family: 'Syne', sans-serif; font-weight: 600;
  padding: 0.5rem 1.2rem;
}
.stTabs [aria-selected="true"] {
  background: linear-gradient(135deg,#00E5A0,#00B4D8) !important;
  color: #080C14 !important;
}

/* ── Dataframe ───────────────────────────────────────────────── */
.stDataFrame { border-radius: 12px; overflow: hidden; border: 1px solid #1E2A45; }
iframe[title="st.dataframe"] { background: #0D1120; }

/* ── Alert boxes ─────────────────────────────────────────────── */
.stAlert { border-radius: 12px !important; border-left-width: 4px !important; }

/* ── Progress bar ────────────────────────────────────────────── */
.stProgress > div > div > div { background: linear-gradient(90deg,#00E5A0,#00B4D8) !important; border-radius: 4px !important; }

/* ── Sidebar labels ──────────────────────────────────────────── */
.sidebar-section {
  font-family: 'Syne', sans-serif;
  font-size: 0.7rem; font-weight: 700;
  color: #4B5675; text-transform: uppercase; letter-spacing: 0.12em;
  margin: 1.2rem 0 0.5rem; padding-bottom: 0.3rem;
  border-bottom: 1px solid #1E2A45;
}

/* ── Status badge ────────────────────────────────────────────── */
.badge {
  display: inline-block; font-size: 0.7rem; font-weight: 700;
  padding: 2px 10px; border-radius: 20px; font-family: 'Syne', sans-serif;
  text-transform: uppercase; letter-spacing: 0.05em;
}
.badge-green { background: rgba(0,229,160,0.15); color: #00E5A0; }
.badge-blue  { background: rgba(0,180,216,0.15); color: #00B4D8; }
.badge-amber { background: rgba(255,190,11,0.15); color: #FFBE0B; }
.badge-red   { background: rgba(255,71,87,0.15);  color: #FF4757; }
.badge-pro   { background: linear-gradient(135deg,rgba(0,229,160,0.2),rgba(0,180,216,0.2)); color: #00E5A0; }

/* ── Card container ──────────────────────────────────────────── */
.card {
  background: #0F1629;
  border: 1px solid #1E2A45;
  border-radius: 16px;
  padding: 1.4rem 1.6rem;
  margin-bottom: 1rem;
}

/* ── Logo / brand ────────────────────────────────────────────── */
.brand {
  font-family: 'Syne', sans-serif; font-weight: 800; font-size: 1.4rem;
  background: linear-gradient(135deg,#00E5A0,#00B4D8);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  letter-spacing: -0.03em;
}
.brand-sub { font-size: 0.7rem; color: #4B5675; letter-spacing: 0.1em; text-transform: uppercase; }

/* ── Tip box ─────────────────────────────────────────────────── */
.tip-box {
  background: linear-gradient(135deg, rgba(0,229,160,0.06), rgba(0,180,216,0.06));
  border: 1px solid rgba(0,229,160,0.2);
  border-radius: 12px; padding: 1rem 1.2rem; margin: 0.8rem 0;
  font-size: 0.88rem; color: #A0AACC; line-height: 1.6;
}
.tip-box strong { color: #00E5A0; }

/* ── Divider ─────────────────────────────────────────────────── */
hr { border: none; border-top: 1px solid #1E2A45; margin: 1.5rem 0; }

/* ── Animations ──────────────────────────────────────────────── */
@keyframes fadeInUp {
  from { opacity:0; transform:translateY(12px); }
  to   { opacity:1; transform:translateY(0); }
}
.fade-in { animation: fadeInUp 0.4s ease forwards; }
</style>
"""

def metric_card(label, value, delta=None, delta_positive=True, accent="linear-gradient(135deg,#00E5A0,#00B4D8)"):
    delta_html = ""
    if delta:
        cls = "delta-up" if delta_positive else "delta-down"
        arrow = "↑" if delta_positive else "↓"
        delta_html = f'<div class="metric-delta {cls}">{arrow} {delta}</div>'
    return f"""
    <div class="metric-card fade-in" style="--accent:{accent}">
      <div class="metric-label">{label}</div>
      <div class="metric-value">{value}</div>
      {delta_html}
    </div>"""

def section_title(icon, title):
    return f'<div class="section-title">{icon} {title}</div>'

def badge(text, color="green"):
    return f'<span class="badge badge-{color}">{text}</span>'

def tip_box(text):
    return f'<div class="tip-box">{text}</div>'

SIDEBAR_LOGO = """
<div style="padding:1rem 0.5rem 1.5rem;">
  <div class="brand">⚡ LeadGen Pro</div>
  <div class="brand-sub">AI Sales Platform v2</div>
</div>
"""