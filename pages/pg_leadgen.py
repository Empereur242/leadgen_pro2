"""pages/pg_leadgen.py — Lead Generation avec pipeline complet"""
import streamlit as st, time
from design import section_title, metric_card, tip_box, badge
from scraper import scrape_leads
from scorer import score_leads
from ai_generator import generate_message
from email_enricher import enrich_leads_batch
from hubspot_crm import export_leads_to_hubspot
from automation import queue_messages, queue_promo
from analytics import save_session
from auth import increment_leads, get_leads_limit
from data_engine import store_dataset, export_to_csv
import pandas as pd

def show(user):
    username = user["username"]
    plan     = user.get("plan","free")
    limit    = get_leads_limit(plan)
    api_key  = st.session_state.get("api_key","")
    sirene   = st.session_state.get("sirene_token","")
    apollo   = st.session_state.get("apollo_key","")
    hs_token = st.session_state.get("hs_token","")

    st.markdown(section_title("🔍","Lead Generation"), unsafe_allow_html=True)

    # ── Barre de recherche ────────────────────────────────────────────────────
    col_q, col_n, col_btn = st.columns([4,1,1])
    with col_q:
        query = st.text_input("", placeholder='Ex: "restaurant Paris", "agence marketing Lyon", "plombier Bordeaux"',
                              label_visibility="collapsed")
    with col_n:
        n_leads = st.number_input("", min_value=5, max_value=limit, value=min(20,limit),
                                  label_visibility="collapsed")
    with col_btn:
        run = st.button("⚡ Lancer", type="primary", use_container_width=True)

    # ── Options ───────────────────────────────────────────────────────────────
    with st.expander("⚙️ Options avancées"):
        o1,o2,o3,o4 = st.columns(4)
        with o1: use_sirene = st.toggle("🏛️ SIRENE INSEE", value=bool(sirene))
        with o2: use_enrich = st.toggle("📧 Enrichissement email", value=True)
        with o3: use_ai     = st.toggle("🤖 Messages IA", value=bool(api_key))
        with o4: auto_hs    = st.toggle("🟠 Export HubSpot auto", value=False)
        campaign_name = st.text_input("Nom de campagne", value=f"Campagne {query or 'générale'}")
        dataset_name  = st.text_input("Nom du dataset", value=f"Dataset {time.strftime('%d/%m %H:%M')}")
        objective     = st.text_area("Objectif de la campagne", placeholder="Ex: Trouver 50 restaurants parisiens pour proposer notre logiciel de réservation...", height=80)

    if not run:
        st.markdown(tip_box("Saisissez une recherche et cliquez sur <strong>⚡ Lancer</strong>. Utilisez des termes précis : secteur + ville pour de meilleurs résultats SIRENE."), unsafe_allow_html=True)
        return

    if not query.strip():
        st.warning("Veuillez saisir une recherche."); return

    # ── Pipeline ──────────────────────────────────────────────────────────────
    leads = []
    with st.status("⚡ Pipeline en cours...", expanded=True) as status:

        st.write("🏛️ Collecte SIRENE INSEE...")
        if sirene:
            import os; os.environ["SIRENE_TOKEN"] = sirene
        leads = scrape_leads(query, max_results=n_leads, use_real=use_sirene and bool(sirene))
        st.write(f"   → {len(leads)} établissements trouvés")

        st.write("📊 Scoring des leads...")
        leads = score_leads(leads)

        if use_enrich:
            st.write("📧 Enrichissement email multi-sources...")
            if apollo:
                import os; os.environ["APOLLO_API_KEY"] = apollo
            prog_bar = st.progress(0)
            def _cb(i,t): prog_bar.progress(int(i/t*100))
            leads = enrich_leads_batch(leads, use_website=True,
                                       use_apollo=bool(apollo), use_snov=False,
                                       progress_callback=_cb)
            prog_bar.empty()
            found = sum(1 for l in leads if l.get("email","—")!="—")
            st.write(f"   → {found} emails trouvés ({round(found/len(leads)*100) if leads else 0}%)")

        if use_ai and api_key:
            st.write("🤖 Génération messages IA personnalisés...")
            for i, lead in enumerate(leads):
                leads[i]["message_ia"] = generate_message(lead, api_key)
        else:
            for i in range(len(leads)):
                leads[i]["message_ia"] = "—"

        # Sauvegarde session & dataset
        save_session(username, query, leads)
        increment_leads(username, len(leads))
        ds_id = store_dataset(dataset_name, leads, username, objective)
        st.session_state["last_leads"]   = leads
        st.session_state["last_ds_id"]   = ds_id
        st.session_state["last_campaign"] = campaign_name

        if auto_hs and hs_token:
            st.write("🟠 Export HubSpot...")
            rap = export_leads_to_hubspot(leads, hs_token)
            st.write(f"   → {rap['created']} contacts créés, {rap['skipped']} existants")

        status.update(label="✅ Pipeline terminé !", state="complete")

    # ── KPIs ──────────────────────────────────────────────────────────────────
    df = pd.DataFrame(leads)
    total     = len(df)
    w_email   = int(df["email"].apply(lambda x: x not in ["—",""]).sum())
    w_phone   = int(df["telephone"].apply(lambda x: x not in ["—",""]).sum())
    avg_score = round(df["score"].mean(),1) if "score" in df.columns else 0
    high_q    = int((df["score"]>=7).sum()) if "score" in df.columns else 0

    st.markdown("<br>", unsafe_allow_html=True)
    c1,c2,c3,c4,c5 = st.columns(5)
    with c1: st.markdown(metric_card("Leads trouvés",str(total),"SIRENE réel",True), unsafe_allow_html=True)
    with c2: st.markdown(metric_card("Emails trouvés",str(w_email),f"{round(w_email/total*100) if total else 0}%",True,"linear-gradient(135deg,#00B4D8,#5E60CE)"), unsafe_allow_html=True)
    with c3: st.markdown(metric_card("Téléphones",str(w_phone),"contacts directs",True,"linear-gradient(135deg,#FFBE0B,#FF9F1C)"), unsafe_allow_html=True)
    with c4: st.markdown(metric_card("Score moyen",f"{avg_score}/10","qualité globale",True,"linear-gradient(135deg,#5E60CE,#48CAE4)"), unsafe_allow_html=True)
    with c5: st.markdown(metric_card("Leads premium",str(high_q),"score ≥ 7",True,"linear-gradient(135deg,#00E5A0,#00B4D8)"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(section_title("📋","Résultats"), unsafe_allow_html=True)

    # ── Tableau avec style ────────────────────────────────────────────────────
    cols_show = [c for c in ["nom","siret","secteur","email","telephone","site_web","adresse","score","message_ia"] if c in df.columns]

    def color_score(v):
        if v >= 7: return "background-color:#0a2e1a;color:#00E5A0"
        if v >= 4: return "background-color:#2a1e00;color:#FFBE0B"
        return "background-color:#2a0a0a;color:#FF4757"

    styled = df[cols_show].style.applymap(color_score, subset=["score"])
    st.dataframe(styled, use_container_width=True, height=400)

    # ── Actions ───────────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown(section_title("⚡","Actions rapides"), unsafe_allow_html=True)

    a1,a2,a3,a4,a5 = st.columns(5)

    with a1:
        csv = export_to_csv(leads)
        st.download_button("⬇️ Export CSV", csv,
                           file_name=f"leads_{query.replace(' ','_')}.csv",
                           mime="text/csv", type="primary", use_container_width=True)

    with a2:
        if st.button("📧 Automatiser messages", use_container_width=True):
            n = queue_messages(leads, campaign_name=campaign_name)
            st.success(f"✅ {n} messages mis en file (J0, J3, J7) !")

    with a3:
        if st.button("🟠 Exporter HubSpot", use_container_width=True):
            if not hs_token:
                st.warning("Ajoutez votre token HubSpot dans la sidebar.")
            else:
                with st.spinner("Envoi HubSpot..."):
                    rap = export_leads_to_hubspot(leads, hs_token)
                st.success(f"✅ {rap['created']} créés · {rap['skipped']} existants · {len(rap['errors'])} erreurs")

    with a4:
        if st.button("📊 Voir le dashboard", use_container_width=True):
            st.session_state.page = "datastudio"; st.rerun()

    with a5:
        if st.button("🎯 Ajouter aux objectifs", use_container_width=True):
            st.session_state.page = "objectives"; st.rerun()

    # ── Promo rapide ──────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("📢 Envoyer une promotion à ces leads"):
        promo_text = st.text_area("Texte de la promotion", placeholder="Ex: Offre exclusive : -30% sur notre service jusqu'au 31 mars. Répondez à cet email pour en profiter !", height=100)
        promo_name = st.text_input("Nom de la promo", value="Promo " + time.strftime("%B %Y"))
        if st.button("📢 Mettre en file la promo", type="primary"):
            n = queue_promo(leads, promo_text, promo_name)
            st.success(f"✅ {n} emails promotionnels mis en file !")