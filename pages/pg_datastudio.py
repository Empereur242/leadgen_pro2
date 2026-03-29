"""pages/pg_datastudio.py — Data Studio : collecte, traitement, dashboards"""
import streamlit as st
import pandas as pd
from design import section_title, metric_card, tip_box, badge
from data_engine import get_datasets, get_dataset, generate_dashboard_data, export_to_csv

def show(user):
    username = user["username"]
    st.markdown(section_title("📊","Data Studio"), unsafe_allow_html=True)

    datasets = get_datasets(username)

    if not datasets:
        st.markdown(tip_box("Aucun dataset encore. Générez des leads dans <strong>🔍 Lead Generation</strong> — ils seront automatiquement sauvegardés ici."), unsafe_allow_html=True)
        return

    tab1, tab2, tab3 = st.tabs(["📁 Mes datasets","📊 Dashboard auto","🔬 Analyse avancée"])

    # ── Tab 1 : Datasets ──────────────────────────────────────────────────────
    with tab1:
        st.markdown(section_title("📁","Datasets sauvegardés"), unsafe_allow_html=True)
        for ds in reversed(datasets[-10:]):
            s = ds.get("stats",{})
            col_info, col_stats, col_act = st.columns([3,4,1])
            with col_info:
                st.markdown(f"""
                <div class="card" style="padding:1rem">
                  <div style="font-family:Syne,sans-serif;font-weight:700;color:#F0F2FF;margin-bottom:0.3rem">{ds['name']}</div>
                  <div style="color:#6B7A99;font-size:0.8rem">{ds['created_at']}</div>
                  <div style="color:#8A94B0;font-size:0.78rem;margin-top:0.3rem">{ds.get('objective','—')[:80] or '—'}</div>
                </div>""", unsafe_allow_html=True)
            with col_stats:
                c1,c2,c3,c4 = st.columns(4)
                with c1: st.markdown(metric_card("Leads",str(s.get("total",0)),"","",), unsafe_allow_html=True)
                with c2: st.markdown(metric_card("Emails",str(s.get("with_email",0)),"","","linear-gradient(135deg,#00B4D8,#5E60CE)"), unsafe_allow_html=True)
                with c3: st.markdown(metric_card("Score",str(s.get("avg_score",0)),"","","linear-gradient(135deg,#FFBE0B,#FF9F1C)"), unsafe_allow_html=True)
                with c4: st.markdown(metric_card("Premium",str(s.get("high_quality",0)),"","","linear-gradient(135deg,#00E5A0,#00B4D8)"), unsafe_allow_html=True)
            with col_act:
                if st.button("📊", key=f"dash_{ds['id']}", help="Voir le dashboard"):
                    st.session_state["view_ds_id"] = ds["id"]; st.rerun()
                csv = export_to_csv(ds["leads"])
                st.download_button("⬇️", csv, file_name=f"{ds['name']}.csv", mime="text/csv", key=f"dl_{ds['id']}")
            st.markdown("<hr style='margin:0.5rem 0;border-color:#1E2A45'>", unsafe_allow_html=True)

    # ── Tab 2 : Dashboard auto ────────────────────────────────────────────────
    with tab2:
        ds_names = {ds["id"]: ds["name"] for ds in datasets}
        selected_id = st.selectbox("Choisir un dataset", options=list(ds_names.keys()),
                                   format_func=lambda x: ds_names[x],
                                   index=len(datasets)-1 if datasets else 0)

        if selected_id:
            dbd = generate_dashboard_data(selected_id)
            if not dbd:
                st.error("Dataset introuvable."); return

            st.markdown(f"### {dbd['dataset_name']}")
            if dbd['objective']:
                st.markdown(f"<div style='color:#6B7A99;margin-bottom:1rem'>🎯 {dbd['objective']}</div>", unsafe_allow_html=True)

            # KPIs avant
            st.markdown(section_title("📊","Résultats de la collecte"), unsafe_allow_html=True)
            c1,c2,c3,c4 = st.columns(4)
            with c1: st.markdown(metric_card("Total leads",str(dbd["leads_count"]),dbd["created_at"],True), unsafe_allow_html=True)
            with c2: st.markdown(metric_card("Leads premium",str(dbd["high_quality_count"]),f"{dbd['high_quality_pct']}% du total",True,"linear-gradient(135deg,#00E5A0,#00B4D8)"), unsafe_allow_html=True)
            with c3: st.markdown(metric_card("Score moyen",str(dbd["stats"].get("avg_score","—")),"qualité globale",True,"linear-gradient(135deg,#FFBE0B,#FF9F1C)"), unsafe_allow_html=True)
            with c4: st.markdown(metric_card("Score max",str(dbd["stats"].get("max_score","—")),"/10",True,"linear-gradient(135deg,#5E60CE,#48CAE4)"), unsafe_allow_html=True)

            st.markdown("<br>", unsafe_allow_html=True)
            col_left, col_right = st.columns(2)

            with col_left:
                # Taux de complétion
                st.markdown(section_title("✅","Complétion des données"), unsafe_allow_html=True)
                try:
                    import plotly.graph_objects as go
                    comp = dbd["completion_rates"]
                    fig = go.Figure(go.Bar(
                        x=list(comp.values()), y=list(comp.keys()),
                        orientation="h",
                        marker=dict(
                            color=["#00E5A0","#00B4D8","#5E60CE"],
                            line_color=["#00E5A0","#00B4D8","#5E60CE"], line_width=0,
                        ),
                        text=[f"{v}%" for v in comp.values()],
                        textposition="inside", textfont_color="#080C14",
                    ))
                    fig.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                        font_color="#8A94B0", height=180,
                        margin=dict(l=0,r=0,t=10,b=0),
                        xaxis=dict(range=[0,100], showgrid=False, color="#4B5675"),
                        yaxis=dict(showgrid=False),
                    )
                    st.plotly_chart(fig, use_container_width=True)
                except ImportError:
                    for k,v in dbd["completion_rates"].items():
                        st.metric(k, f"{v}%")

            with col_right:
                # Distribution des scores
                st.markdown(section_title("🎯","Distribution des scores"), unsafe_allow_html=True)
                if dbd["score_distribution"]:
                    try:
                        scores = dbd["score_distribution"]
                        colors = ["#FF4757" if k<4 else "#FFBE0B" if k<7 else "#00E5A0" for k in scores.keys()]
                        fig2 = go.Figure(go.Bar(
                            x=[str(k) for k in scores.keys()], y=list(scores.values()),
                            marker_color=colors,
                        ))
                        fig2.update_layout(
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                            font_color="#8A94B0", height=180,
                            margin=dict(l=0,r=0,t=10,b=0),
                            xaxis=dict(showgrid=False,title="Score",color="#4B5675"),
                            yaxis=dict(gridcolor="#1E2A45",color="#4B5675"),
                        )
                        st.plotly_chart(fig2, use_container_width=True)
                    except: pass

            # Secteurs et villes
            col_s, col_v = st.columns(2)
            with col_s:
                if dbd["top_sectors"]:
                    st.markdown(section_title("🏭","Top secteurs"), unsafe_allow_html=True)
                    for sector, count in list(dbd["top_sectors"].items())[:5]:
                        pct = round(count/dbd["leads_count"]*100)
                        st.markdown(f"""
                        <div style="display:flex;justify-content:space-between;align-items:center;padding:0.4rem 0;border-bottom:1px solid #1E2A45">
                          <span style="color:#8A94B0;font-size:0.85rem">{sector}</span>
                          <div style="display:flex;align-items:center;gap:0.5rem">
                            <div style="background:#1E2A45;border-radius:2px;height:4px;width:80px">
                              <div style="background:#00E5A0;width:{pct}%;height:4px;border-radius:2px"></div>
                            </div>
                            <span style="color:#00E5A0;font-size:0.8rem;font-weight:600">{count}</span>
                          </div>
                        </div>""", unsafe_allow_html=True)
            with col_v:
                if dbd["top_cities"]:
                    st.markdown(section_title("🏙️","Top villes"), unsafe_allow_html=True)
                    for city, count in list(dbd["top_cities"].items())[:5]:
                        pct = round(count/dbd["leads_count"]*100)
                        st.markdown(f"""
                        <div style="display:flex;justify-content:space-between;align-items:center;padding:0.4rem 0;border-bottom:1px solid #1E2A45">
                          <span style="color:#8A94B0;font-size:0.85rem">{city}</span>
                          <div style="display:flex;align-items:center;gap:0.5rem">
                            <div style="background:#1E2A45;border-radius:2px;height:4px;width:80px">
                              <div style="background:#00B4D8;width:{pct}%;height:4px;border-radius:2px"></div>
                            </div>
                            <span style="color:#00B4D8;font-size:0.8rem;font-weight:600">{count}</span>
                          </div>
                        </div>""", unsafe_allow_html=True)

    # ── Tab 3 : Analyse avancée ───────────────────────────────────────────────
    with tab3:
        st.markdown(section_title("🔬","Analyse comparative multi-datasets"), unsafe_allow_html=True)
        if len(datasets) < 2:
            st.markdown(tip_box("Créez au moins 2 datasets pour comparer les résultats avant/après."), unsafe_allow_html=True)
        else:
            import plotly.graph_objects as go
            all_stats = []
            for ds in datasets[-8:]:
                s = ds.get("stats",{})
                all_stats.append({
                    "Dataset": ds["name"][:20],
                    "Total":   s.get("total",0),
                    "Emails":  s.get("with_email",0),
                    "Score":   s.get("avg_score",0),
                    "Premium": s.get("high_quality",0),
                    "Date":    ds["created_at"],
                })
            df_cmp = pd.DataFrame(all_stats)
            st.dataframe(df_cmp, use_container_width=True)

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df_cmp["Dataset"], y=df_cmp["Total"], name="Total leads", line=dict(color="#00E5A0",width=2), mode="lines+markers"))
            fig.add_trace(go.Scatter(x=df_cmp["Dataset"], y=df_cmp["Emails"], name="Emails trouvés", line=dict(color="#00B4D8",width=2), mode="lines+markers"))
            fig.add_trace(go.Scatter(x=df_cmp["Dataset"], y=df_cmp["Premium"], name="Leads premium", line=dict(color="#FFBE0B",width=2), mode="lines+markers"))
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#8A94B0", height=300,
                legend=dict(orientation="h",y=1.1),
                margin=dict(l=0,r=0,t=20,b=0),
                xaxis=dict(showgrid=False,color="#4B5675"),
                yaxis=dict(gridcolor="#1E2A45",color="#4B5675"),
            )
            st.plotly_chart(fig, use_container_width=True)