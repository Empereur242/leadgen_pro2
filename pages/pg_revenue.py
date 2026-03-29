"""pages/pg_revenue.py — Prédictions revenus + conseils IA meilleurs modèles"""
import streamlit as st
from design import section_title, metric_card, tip_box, badge
from analytics import predict_revenue, get_daily_tips, TIPS
import time

AI_MODELS_ADVICE = [
    {
        "model": "Claude Opus 4",
        "provider": "Anthropic",
        "badge": "green",
        "specialty": "Stratégie & rédaction long",
        "tip": "Utilisez Claude Opus pour rédiger vos séquences email complètes, vos scripts LinkedIn, et vos propositions commerciales. Sa capacité de raisonnement long permet des messages ultra-personnalisés.",
        "prompt_example": "\"Rédige une séquence de 3 emails pour prospecter des restaurants parisiens avec notre outil de réservation IA. Ton expert, chaud mais professionnel.\""
    },
    {
        "model": "GPT-4o",
        "provider": "OpenAI",
        "badge": "blue",
        "specialty": "Analyse de données",
        "tip": "GPT-4o excelle pour analyser vos fichiers CSV de leads, identifier des patterns, segmenter vos prospects par comportement et générer des insights actionnables.",
        "prompt_example": "\"Analyse ce fichier CSV de 200 leads SIRENE et identifie les 20% qui ont le plus fort potentiel de conversion pour notre outil SaaS.\""
    },
    {
        "model": "Gemini 2.0",
        "provider": "Google",
        "badge": "amber",
        "specialty": "Recherche & veille",
        "tip": "Gemini 2.0 avec ses capacités de recherche web en temps réel est idéal pour la veille concurrentielle, trouver des actualités sur vos prospects et enrichir vos messages avec du contexte.",
        "prompt_example": "\"Recherche les actualités récentes sur [Nom entreprise] et propose un angle de prospection basé sur leurs dernières décisions stratégiques.\""
    },
    {
        "model": "Mistral Large",
        "provider": "Mistral AI",
        "badge": "blue",
        "specialty": "Français natif",
        "tip": "Mistral Large est le meilleur modèle pour le français. Pour vos messages de prospection en français, il produit un style plus naturel, moins 'traduit'. Parfait pour les PME françaises.",
        "prompt_example": "\"Écris un message de prospection en français pour une boulangerie artisanale de Lyon. Chaleureux, local, sans jargon marketing.\""
    },
    {
        "model": "Perplexity Pro",
        "provider": "Perplexity AI",
        "badge": "green",
        "specialty": "Recherche leads",
        "tip": "Perplexity Pro avec la recherche en temps réel vous permet de trouver des informations sur chaque lead avant de l'appeler : actualités, levées de fonds, recrutements en cours.",
        "prompt_example": "\"Trouve tout ce que tu peux sur [Nom société] : actualités, avis clients, dirigeants, croissance récente. Je veux les prospecter.\""
    },
    {
        "model": "Claude Sonnet (actuel)",
        "provider": "Anthropic",
        "badge": "pro",
        "specialty": "Équilibre coût/perf",
        "tip": "Claude Sonnet est votre modèle quotidien dans LeadGen Pro AI. Il génère vos messages à 0,05€/session. Pour un volume élevé (100+ leads/jour), il est 10× moins cher qu'Opus.",
        "prompt_example": "Déjà intégré dans votre app — clé API dans la sidebar !"
    },
]

def show(user):
    username = user["username"]
    plan     = user.get("plan","free")

    st.markdown(section_title("💰","Prédictions revenus & Conseils IA"), unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["💰 Simulateur revenus","🤖 Conseils IA top modèles","📈 Projection 12 mois"])

    # ── Tab 1 : Simulateur ────────────────────────────────────────────────────
    with tab1:
        st.markdown(section_title("⚙️","Paramètres de simulation"), unsafe_allow_html=True)

        col_l, col_r = st.columns([1,2])
        with col_l:
            st.markdown("**Abonnements SaaS**")
            subs_free = st.number_input("Abonnés Free", 0, 10000, 50, 10)
            subs_pro  = st.number_input("Abonnés Pro (29€)", 0, 5000, 20, 5)
            subs_biz  = st.number_input("Abonnés Business (79€)", 0, 2000, 5, 1)
            subs_ag   = st.number_input("Abonnés Agency (199€)", 0, 500, 1, 1)

            st.markdown("**Missions agence**")
            n_missions = st.number_input("Missions/mois", 0, 50, 2, 1)
            avg_mission = st.number_input("Prix moyen mission (€)", 500, 20000, 2500, 500)

            churn = st.slider("Taux de churn mensuel (%)", 1, 20, 5)
            growth = st.slider("Croissance mensuelle (%)", 1, 50, 12)

        with col_r:
            mrr_subs = subs_pro*29 + subs_biz*79 + subs_ag*199
            mrr_missions = n_missions * avg_mission
            mrr_total = mrr_subs + mrr_missions
            costs = 23 + (mrr_total * 0.05)  # infra + API
            net   = mrr_total - costs

            c1,c2 = st.columns(2)
            with c1:
                st.markdown(metric_card("MRR brut",f"{mrr_total:,.0f} €","mensuel",True), unsafe_allow_html=True)
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown(metric_card("MRR net",f"{net:,.0f} €",f"après {costs:.0f}€ charges",True,"linear-gradient(135deg,#00E5A0,#10AC84)"), unsafe_allow_html=True)
            with c2:
                st.markdown(metric_card("€ / jour",f"{mrr_total/30:.0f} €","estimation",True,"linear-gradient(135deg,#FFBE0B,#FF9F1C)"), unsafe_allow_html=True)
                st.markdown("<br>", unsafe_allow_html=True)
                st.markdown(metric_card("ARR estimé",f"{mrr_total*12:,.0f} €","annuel",True,"linear-gradient(135deg,#5E60CE,#48CAE4)"), unsafe_allow_html=True)

            # Répartition
            if mrr_total > 0:
                try:
                    import plotly.graph_objects as go
                    fig = go.Figure(go.Pie(
                        labels=["Abonnés Pro","Abonnés Business","Abonnés Agency","Missions agence"],
                        values=[subs_pro*29, subs_biz*79, subs_ag*199, mrr_missions],
                        marker_colors=["#00E5A0","#00B4D8","#5E60CE","#FFBE0B"],
                        hole=0.55,
                        textinfo="label+percent",
                        textfont_size=11,
                    ))
                    fig.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#8A94B0", height=220,
                        margin=dict(l=0,r=0,t=0,b=0),
                        showlegend=False,
                    )
                    st.plotly_chart(fig, use_container_width=True)
                except ImportError: pass

            # Seuil 100€/jour
            target_day = 100
            leads_needed = max(0, round((target_day*30 - mrr_total) / 29))
            if mrr_total/30 >= target_day:
                st.markdown(tip_box(f"<strong>✅ Objectif 100€/jour atteint !</strong> Votre simulation génère <strong>{mrr_total/30:.0f}€/jour</strong>. Cap suivant : 500€/jour."), unsafe_allow_html=True)
            else:
                st.markdown(tip_box(f"Pour atteindre <strong>100€/jour</strong>, il vous manque <strong>{leads_needed} abonnés Pro supplémentaires</strong> ou <strong>{round((target_day*30-mrr_total)/avg_mission,1)} mission(s) agence</strong> de plus."), unsafe_allow_html=True)

    # ── Tab 2 : Conseils IA ───────────────────────────────────────────────────
    with tab2:
        st.markdown(section_title("🤖","Les meilleurs modèles IA pour votre productivité"), unsafe_allow_html=True)
        st.markdown("<div style='color:#6B7A99;margin-bottom:1.5rem;font-size:0.9rem'>Conseil d'utilisation de chaque modèle pour maximiser vos revenus avec LeadGen Pro AI.</div>", unsafe_allow_html=True)

        for m in AI_MODELS_ADVICE:
            st.markdown(f"""
            <div class="card" style="margin-bottom:1rem">
              <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.6rem">
                <div>
                  <span style="font-family:Syne,sans-serif;font-weight:700;font-size:1rem;color:#F0F2FF">{m['model']}</span>
                  <span style="color:#4B5675;font-size:0.8rem;margin-left:0.5rem">— {m['provider']}</span>
                </div>
                <div>{badge(m['specialty'],m['badge'])}</div>
              </div>
              <div style="color:#8A94B0;font-size:0.88rem;line-height:1.6;margin-bottom:0.8rem">{m['tip']}</div>
              <div style="background:#0D1120;border-radius:8px;padding:0.7rem 1rem;border:1px solid #1E2A45">
                <div style="font-size:0.7rem;color:#4B5675;margin-bottom:0.3rem">💬 Prompt exemple</div>
                <div style="font-size:0.82rem;color:#6B7A99;font-style:italic">{m['prompt_example']}</div>
              </div>
            </div>""", unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown(section_title("💡","Conseils productivité du jour"), unsafe_allow_html=True)
        tips = get_daily_tips(3)
        impact_colors = {"Très haut":"green","Haut":"blue","Moyen":"amber"}
        for t in tips:
            col_badge, col_text = st.columns([1,5])
            with col_badge:
                st.markdown(f"<br>{badge(t['impact'],impact_colors.get(t['impact'],'blue'))}", unsafe_allow_html=True)
            with col_text:
                st.markdown(f"""
                <div style="padding:0.5rem 0">
                  <div style="font-weight:600;color:#F0F2FF;font-size:0.9rem">{t['titre']}</div>
                  <div style="color:#6B7A99;font-size:0.82rem;margin-top:0.2rem">{t['texte']}</div>
                  <div style="color:#4B5675;font-size:0.72rem;margin-top:0.2rem">📚 {t['source']}</div>
                </div>""", unsafe_allow_html=True)

    # ── Tab 3 : Projection 12 mois ────────────────────────────────────────────
    with tab3:
        st.markdown(section_title("📈","Projection sur 12 mois"), unsafe_allow_html=True)
        pred = predict_revenue(username, plan=plan,
                               subscribers=subs_pro+subs_biz+subs_ag,
                               price_per_sub=29,
                               agency_missions=n_missions,
                               mission_avg=avg_mission)

        monthly = pred["projection_12m"]
        import pandas as pd
        df_proj = pd.DataFrame(monthly)

        try:
            import plotly.graph_objects as go
            fig = go.Figure()
            fig.add_trace(go.Bar(x=df_proj["mois"], y=df_proj["MRR"],
                                  name="MRR brut", marker_color="rgba(0,180,216,0.6)"))
            fig.add_trace(go.Scatter(x=df_proj["mois"], y=df_proj["net"],
                                      name="Net (après charges)", line=dict(color="#00E5A0",width=2.5),
                                      mode="lines+markers", marker_size=6))
            fig.add_hline(y=3000, line_dash="dash", line_color="#FFBE0B", annotation_text="100€/jour")
            fig.add_hline(y=15000, line_dash="dash", line_color="#FF4757", annotation_text="500€/jour")
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#8A94B0", height=320,
                legend=dict(orientation="h",y=1.1),
                margin=dict(l=0,r=0,t=20,b=0),
                xaxis=dict(showgrid=False,color="#4B5675"),
                yaxis=dict(gridcolor="#1E2A45",color="#4B5675",ticksuffix=" €"),
            )
            st.plotly_chart(fig, use_container_width=True)
        except ImportError:
            st.dataframe(df_proj, use_container_width=True)

        # Tableau détaillé
        df_proj["€/jour"] = (df_proj["net"]/30).round(0)
        df_proj.columns = ["Mois","Abonnés","MRR (€)","Net (€)","€/jour"]
        st.dataframe(df_proj, use_container_width=True)