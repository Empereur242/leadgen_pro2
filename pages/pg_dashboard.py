"""pages/pg_dashboard.py — Dashboard principal"""
import streamlit as st
from design import metric_card, section_title, tip_box, badge
from analytics import get_user_history, get_daily_tips, predict_revenue
from automation import get_queue_stats

def show(user, prog):
    username = user["username"]
    plan     = user.get("plan","free")
    df       = get_user_history(username)
    queue    = get_queue_stats()
    tips     = get_daily_tips(3)

    # ── KPIs ──────────────────────────────────────────────────────────────────
    st.markdown(section_title("📊","Vue d'ensemble"), unsafe_allow_html=True)

    total_leads  = int(df["total"].sum()) if not df.empty else 0
    total_emails = int(df["with_email"].sum()) if not df.empty else 0
    avg_score    = round(df["avg_score"].mean(),1) if not df.empty else 0
    sessions     = len(df)

    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: st.markdown(metric_card("Leads générés", f"{total_leads:,}", "+12% vs hier", True), unsafe_allow_html=True)
    with c2: st.markdown(metric_card("Emails trouvés", f"{total_emails:,}", f"{round(total_emails/total_leads*100) if total_leads else 0}% taux", True, "linear-gradient(135deg,#00B4D8,#5E60CE)"), unsafe_allow_html=True)
    with c3: st.markdown(metric_card("Score moyen", f"{avg_score}/10", "Qualité leads", True, "linear-gradient(135deg,#FFBE0B,#FF9F1C)"), unsafe_allow_html=True)
    with c4: st.markdown(metric_card("Messages en file", str(queue["pending"]), f"{queue['sent']} envoyés", True, "linear-gradient(135deg,#FF6B6B,#FF4757)"), unsafe_allow_html=True)
    with c5: st.markdown(metric_card("Sessions totales", str(sessions), "recherches", True, "linear-gradient(135deg,#5E60CE,#48CAE4)"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    col_left, col_right = st.columns([3,2])

    with col_left:
        st.markdown(section_title("📈","Activité récente"), unsafe_allow_html=True)
        if not df.empty:
            import plotly.graph_objects as go
            fig = go.Figure()
            df_sorted = df.sort_values("datetime").tail(14)
            fig.add_trace(go.Bar(
                x=df_sorted["datetime"], y=df_sorted["total"],
                name="Leads", marker_color="rgba(0,229,160,0.7)",
                marker_line_color="#00E5A0", marker_line_width=1,
            ))
            fig.add_trace(go.Scatter(
                x=df_sorted["datetime"], y=df_sorted["with_email"],
                name="Emails", line=dict(color="#00B4D8",width=2),
                mode="lines+markers", marker_size=5,
            ))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#8A94B0", legend=dict(orientation="h",y=1.1),
                margin=dict(l=0,r=0,t=10,b=0), height=240,
                xaxis=dict(showgrid=False, color="#4B5675"),
                yaxis=dict(gridcolor="#1E2A45", color="#4B5675"),
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.markdown(tip_box("Aucune donnée encore. Lancez votre première recherche dans <strong>Lead Generation</strong> !"), unsafe_allow_html=True)

    with col_right:
        st.markdown(section_title("💡","Conseils IA du jour"), unsafe_allow_html=True)
        impact_colors = {"Très haut":"green","Haut":"blue","Moyen":"amber"}
        for t in tips:
            color = impact_colors.get(t["impact"],"blue")
            st.markdown(f"""
            <div class="card" style="margin-bottom:0.8rem;padding:1rem 1.2rem">
              <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:0.4rem">
                <div style="font-family:Syne,sans-serif;font-weight:600;font-size:0.88rem;color:#F0F2FF">{t['titre']}</div>
                {badge(t['impact'],color)}
              </div>
              <div style="font-size:0.8rem;color:#6B7A99;line-height:1.5">{t['texte']}</div>
              <div style="font-size:0.7rem;color:#4B5675;margin-top:0.4rem">📚 {t['source']}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Prédiction rapide ──────────────────────────────────────────────────────
    st.markdown(section_title("💰","Prédiction revenus rapide"), unsafe_allow_html=True)
    pred = predict_revenue(username, plan=plan, subscribers=20, price_per_sub=29, agency_missions=2, mission_avg=2000)
    c1,c2,c3,c4 = st.columns(4)
    with c1: st.markdown(metric_card("Revenu/jour estimé", f"{pred['daily']} €", "basé sur config actuelle", True, "linear-gradient(135deg,#00E5A0,#00B4D8)"), unsafe_allow_html=True)
    with c2: st.markdown(metric_card("MRR estimé", f"{pred['mrr']:,} €", "mensuel récurrent", True, "linear-gradient(135deg,#00B4D8,#5E60CE)"), unsafe_allow_html=True)
    with c3: st.markdown(metric_card("ARR estimé", f"{pred['arr']:,} €", "annuel récurrent", True, "linear-gradient(135deg,#FFBE0B,#FF9F1C)"), unsafe_allow_html=True)
    with c4: st.markdown(metric_card("Seuil rentabilité", f"J+{pred['break_even_days']}", "jours avant breakeven", True, "linear-gradient(135deg,#FF6B6B,#FF4757)"), unsafe_allow_html=True)

    st.markdown(f"""
    <div style="margin-top:1rem">
      {tip_box(f"<strong>Conseil :</strong> Avec 20 abonnés Pro à 29€/mois + 2 missions agence à 2 000€, vous générez <strong>{pred['mrr']:,} €/mois</strong>. Ajustez dans l'onglet <strong>💰 Revenus & IA</strong> pour simuler votre scénario exact.")}
    </div>""", unsafe_allow_html=True)