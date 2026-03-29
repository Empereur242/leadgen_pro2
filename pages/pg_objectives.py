"""pages/pg_objectives.py — Objectifs quotidiens et suivi performance"""
import streamlit as st, time
from design import section_title, metric_card, tip_box, badge
from analytics import get_daily_progress, get_user_history
from auth import update_user
import pandas as pd

def show(user):
    username = user["username"]
    df = get_user_history(username)

    st.markdown(section_title("🎯","Objectifs & Performance"), unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["🎯 Objectifs du jour","📅 Historique","🏆 Performance globale"])

    with tab1:
        st.markdown(section_title("🎯","Configurer mes objectifs"), unsafe_allow_html=True)

        col_cfg, col_prog = st.columns([1,2])
        with col_cfg:
            current_goal = user.get("daily_goal", 50)
            new_goal = st.number_input("Objectif leads / jour", min_value=10, max_value=1000, value=current_goal, step=10)
            msg_goal = st.number_input("Objectif messages / jour", min_value=5, max_value=500, value=user.get("msg_goal",20), step=5)
            email_goal = st.number_input("Objectif emails trouvés / jour", min_value=5, max_value=500, value=user.get("email_goal",15), step=5)

            if st.button("💾 Sauvegarder les objectifs", type="primary", use_container_width=True):
                update_user(username, {"daily_goal": new_goal, "msg_goal": msg_goal, "email_goal": email_goal})
                st.session_state.user["daily_goal"] = new_goal
                st.success("✅ Objectifs mis à jour !")

        with col_prog:
            prog = get_daily_progress(username, new_goal)
            today = time.strftime("%A %d %B %Y")

            st.markdown(f"<div style='color:#6B7A99;font-size:0.85rem;margin-bottom:1rem'>📅 {today}</div>", unsafe_allow_html=True)

            def progress_bar(label, value, goal, color="#00E5A0"):
                pct = min(100, round(value/goal*100)) if goal else 0
                status = "✅" if pct>=100 else "🔄"
                st.markdown(f"""
                <div style="margin-bottom:1rem">
                  <div style="display:flex;justify-content:space-between;margin-bottom:0.4rem">
                    <span style="color:#8A94B0;font-size:0.85rem">{status} {label}</span>
                    <span style="color:{color};font-weight:700;font-size:0.85rem">{value} / {goal} ({pct}%)</span>
                  </div>
                  <div style="background:#1E2A45;border-radius:6px;height:8px">
                    <div style="background:{color};width:{pct}%;height:8px;border-radius:6px;transition:width 0.5s"></div>
                  </div>
                </div>""", unsafe_allow_html=True)

            progress_bar("Leads générés", prog["leads"], new_goal, "#00E5A0")
            progress_bar("Emails trouvés", prog["emails_found"], email_goal, "#00B4D8")
            progress_bar("Messages envoyés", prog["messages_sent"], msg_goal, "#FFBE0B")
            progress_bar("Sessions de recherche", prog["sessions"], max(1, new_goal//20), "#5E60CE")

            # Score global du jour
            total = 4
            achieved = sum([
                prog["leads"] >= new_goal,
                prog["emails_found"] >= email_goal,
                prog["messages_sent"] >= msg_goal,
                prog["sessions"] >= 1,
            ])
            overall_pct = round(achieved/total*100)
            level = "🏆 Excellent" if overall_pct==100 else "🔥 En bonne voie" if overall_pct>=75 else "💪 Continuez" if overall_pct>=50 else "🚀 Démarrez !"

            st.markdown(f"""
            <div class="card" style="text-align:center;margin-top:1rem">
              <div style="font-size:2rem;margin-bottom:0.3rem">{level}</div>
              <div style="font-family:Syne,sans-serif;font-size:1.5rem;font-weight:800;
                background:linear-gradient(135deg,#00E5A0,#00B4D8);
                -webkit-background-clip:text;-webkit-text-fill-color:transparent">
                {overall_pct}% accompli
              </div>
              <div style="color:#6B7A99;font-size:0.82rem;margin-top:0.3rem">{achieved}/{total} objectifs atteints aujourd'hui</div>
            </div>""", unsafe_allow_html=True)

    with tab2:
        st.markdown(section_title("📅","Historique des sessions"), unsafe_allow_html=True)
        if df.empty:
            st.markdown(tip_box("Aucune session pour l'instant."), unsafe_allow_html=True)
        else:
            df_show = df[["datetime","query","total","with_email","avg_score"]].tail(20).copy()
            df_show.columns = ["Date/heure","Requête","Leads","Emails","Score moy."]
            st.dataframe(df_show.sort_values("Date/heure",ascending=False), use_container_width=True, height=400)

    with tab3:
        st.markdown(section_title("🏆","Performance globale"), unsafe_allow_html=True)
        if df.empty:
            st.markdown(tip_box("Pas encore de données."), unsafe_allow_html=True)
            return

        total_leads = int(df["total"].sum())
        total_emails = int(df["with_email"].sum())
        avg_score = round(df["avg_score"].mean(),1)
        best_session = df.loc[df["total"].idxmax()]
        streak = _compute_streak(df)

        c1,c2,c3,c4 = st.columns(4)
        with c1: st.markdown(metric_card("Total leads all-time",f"{total_leads:,}","cumulé",True), unsafe_allow_html=True)
        with c2: st.markdown(metric_card("Emails trouvés",f"{total_emails:,}",f"{round(total_emails/total_leads*100) if total_leads else 0}% taux",True,"linear-gradient(135deg,#00B4D8,#5E60CE)"), unsafe_allow_html=True)
        with c3: st.markdown(metric_card("Score moyen",f"{avg_score}/10","toutes sessions",True,"linear-gradient(135deg,#FFBE0B,#FF9F1C)"), unsafe_allow_html=True)
        with c4: st.markdown(metric_card("Streak actuel",f"{streak} jours","consécutifs",True,"linear-gradient(135deg,#FF6B6B,#FF4757)"), unsafe_allow_html=True)

        st.markdown(f"""
        <div class="card" style="margin-top:1rem">
          <div style="font-family:Syne,sans-serif;font-weight:600;margin-bottom:0.5rem;color:#F0F2FF">🏅 Meilleure session</div>
          <div style="color:#8A94B0;font-size:0.88rem">{best_session['datetime']} · <strong style='color:#00E5A0'>{best_session['total']} leads</strong> · Requête : <em>"{best_session['query']}"</em></div>
        </div>""", unsafe_allow_html=True)

def _compute_streak(df):
    if df.empty: return 0
    from datetime import datetime, timedelta
    dates = sorted(set(df["date"].tolist()), reverse=True)
    streak = 0
    today = datetime.now().strftime("%Y-%m-%d")
    for i, d in enumerate(dates):
        expected = (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d")
        if d == expected: streak += 1
        else: break
    return streak