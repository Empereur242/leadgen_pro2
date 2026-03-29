"""pages/pg_automation.py — Automatisation messages, emails, promotions"""
import streamlit as st, time
from design import section_title, metric_card, tip_box, badge
from automation import (get_queue_stats, get_pending_now, mark_sent,
                        send_email_smtp, build_promo_email, build_prospection_email,
                        queue_promo, _load_sent, _load_queue)

def show(user):
    username = user["username"]
    smtp_cfg = {
        "host": st.session_state.get("smtp_host",""),
        "port": 465,
        "user": st.session_state.get("smtp_user",""),
        "password": st.session_state.get("smtp_pass",""),
        "from_name": "LeadGen Pro AI",
        "from_email": st.session_state.get("smtp_user",""),
    }
    smtp_ok = bool(smtp_cfg["host"] and smtp_cfg["user"] and smtp_cfg["password"])

    st.markdown(section_title("📧","Centre d'automatisation"), unsafe_allow_html=True)

    if not smtp_ok:
        st.markdown(tip_box("<strong>Configuration SMTP requise</strong> — Ajoutez vos identifiants SMTP dans la sidebar pour activer l'envoi réel d'emails. En attendant, vous pouvez simuler les envois."), unsafe_allow_html=True)

    # ── KPIs file d'attente ───────────────────────────────────────────────────
    stats = get_queue_stats()
    c1,c2,c3,c4 = st.columns(4)
    with c1: st.markdown(metric_card("En attente",str(stats["pending"]),"prêts à envoyer",True), unsafe_allow_html=True)
    with c2: st.markdown(metric_card("Envoyés",str(stats["sent"]),"total",True,"linear-gradient(135deg,#00E5A0,#10AC84)"), unsafe_allow_html=True)
    with c3: st.markdown(metric_card("Erreurs",str(stats["errors"]),"à vérifier",stats["errors"]==0,"linear-gradient(135deg,#FF4757,#FF6B6B)"), unsafe_allow_html=True)
    with c4: st.markdown(metric_card("Total",str(stats["total"]),"tous canaux",True,"linear-gradient(135deg,#5E60CE,#48CAE4)"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    tab1, tab2, tab3, tab4 = st.tabs(["📤 File d'envoi","📢 Promotions","📊 Historique","⚙️ Séquences"])

    # ── Tab 1 : File d'envoi ──────────────────────────────────────────────────
    with tab1:
        st.markdown(section_title("📤","Messages en attente"), unsafe_allow_html=True)
        pending = get_pending_now()

        if not pending:
            st.markdown(tip_box("Aucun message prêt à envoyer. Générez des leads et cliquez sur <strong>📧 Automatiser messages</strong>."), unsafe_allow_html=True)
        else:
            st.markdown(f"**{len(pending)} messages prêts à envoyer maintenant**")
            for msg in pending[:10]:
                with st.container():
                    col_info, col_type, col_act = st.columns([4,1,1])
                    with col_info:
                        st.markdown(f"""
                        <div class="card" style="padding:0.8rem 1rem;margin-bottom:0.5rem">
                          <div style="font-weight:600;color:#F0F2FF;font-size:0.9rem">{msg['lead_nom']}</div>
                          <div style="color:#6B7A99;font-size:0.8rem">{msg['lead_email']} · {msg['campaign']}</div>
                          <div style="color:#8A94B0;font-size:0.78rem;margin-top:0.3rem">{msg['message'][:120]}...</div>
                        </div>""", unsafe_allow_html=True)
                    with col_type:
                        color = "green" if msg["type"]=="prospection" else "amber"
                        st.markdown(f"<br>{badge(msg['type'].replace('_',' '),color)}", unsafe_allow_html=True)
                    with col_act:
                        st.markdown("<br>", unsafe_allow_html=True)
                        if st.button("Envoyer", key=f"send_{msg['id']}", type="primary"):
                            if smtp_ok:
                                html = build_prospection_email(msg["lead_nom"], "PME", msg["message"])
                                ok, err = send_email_smtp(msg["lead_email"], f"Message de {msg['campaign']}", html, smtp_cfg)
                                mark_sent(msg["id"], ok)
                                if ok: st.success("✅ Envoyé !")
                                else: st.error(f"❌ {err}")
                            else:
                                mark_sent(msg["id"], True)
                                st.info("✅ Simulé (SMTP non configuré)")
                            st.rerun()

            if st.button(f"⚡ Envoyer tous ({len(pending)}) maintenant", type="primary"):
                sent_count = 0
                for msg in pending:
                    if smtp_ok:
                        html = build_prospection_email(msg["lead_nom"], "PME", msg["message"])
                        ok, _ = send_email_smtp(msg["lead_email"], f"Message de {msg['campaign']}", html, smtp_cfg)
                        mark_sent(msg["id"], ok)
                        if ok: sent_count += 1
                    else:
                        mark_sent(msg["id"], True); sent_count += 1
                st.success(f"✅ {sent_count}/{len(pending)} messages envoyés !")
                st.rerun()

    # ── Tab 2 : Promotions ────────────────────────────────────────────────────
    with tab2:
        st.markdown(section_title("📢","Créer une campagne promotionnelle"), unsafe_allow_html=True)

        promo_name = st.text_input("Nom de la campagne", placeholder="Ex: Offre Printemps 2026")
        promo_text = st.text_area("Message promotionnel", height=120,
                                   placeholder="Ex: Découvrez notre offre exclusive -30%...\n\nVous recevez cet email car vous êtes dans notre secteur.")

        col_sub, col_btn = st.columns([3,1])
        with col_sub:
            if "last_leads" in st.session_state:
                leads = st.session_state["last_leads"]
                emails_dispo = [l for l in leads if l.get("email","—")!="—"]
                st.markdown(f"<small style='color:#6B7A99'>{len(emails_dispo)} destinataires disponibles depuis la dernière recherche</small>", unsafe_allow_html=True)
            else:
                emails_dispo = []
                st.markdown("<small style='color:#6B7A99'>Générez des leads d'abord pour avoir des destinataires.</small>", unsafe_allow_html=True)
        with col_btn:
            if st.button("📢 Envoyer la promo", type="primary", use_container_width=True):
                if not promo_text:
                    st.warning("Rédigez votre message.")
                elif not emails_dispo:
                    st.warning("Aucun destinataire disponible.")
                else:
                    n = queue_promo(emails_dispo, promo_text, promo_name)
                    st.success(f"✅ {n} emails promotionnels mis en file !")

        if promo_text:
            st.markdown("**Aperçu de l'email :**")
            preview = build_promo_email("Jean Dupont", promo_text)
            st.components.v1.html(preview, height=400, scrolling=True)

    # ── Tab 3 : Historique ────────────────────────────────────────────────────
    with tab3:
        st.markdown(section_title("📊","Historique des envois"), unsafe_allow_html=True)
        sent = _load_sent()
        if not sent:
            st.markdown(tip_box("Aucun email envoyé pour l'instant."), unsafe_allow_html=True)
        else:
            import pandas as pd
            df_sent = pd.DataFrame(sent)[["lead_nom","lead_email","campaign","type","sent_at"]].tail(50)
            df_sent.columns = ["Destinataire","Email","Campagne","Type","Envoyé le"]
            st.dataframe(df_sent, use_container_width=True, height=350)

    # ── Tab 4 : Séquences ─────────────────────────────────────────────────────
    with tab4:
        st.markdown(section_title("⚙️","Séquences automatiques"), unsafe_allow_html=True)
        st.markdown(tip_box("""<strong>Séquence recommandée :</strong><br>
        • <strong>J+0</strong> — Message de prospection IA personnalisé<br>
        • <strong>J+3</strong> — Relance douce ("Avez-vous pu lire mon message ?")<br>
        • <strong>J+7</strong> — Dernière tentative + lien de désinscription<br><br>
        Configurez votre SMTP dans la sidebar pour activer l'envoi automatique.
        """), unsafe_allow_html=True)

        st.markdown("**Modèles de relance :**")
        col_r1, col_r2 = st.columns(2)
        with col_r1:
            st.markdown("""
            <div class="card">
              <div style="font-family:Syne,sans-serif;font-weight:600;margin-bottom:0.5rem;color:#00B4D8">Relance J+3</div>
              <div style="font-size:0.85rem;color:#8A94B0;line-height:1.6">
                Bonjour [Prénom],<br><br>
                Je me permets de revenir vers vous suite à mon précédent message.<br><br>
                Avez-vous eu l'occasion d'y jeter un œil ? Je suis convaincu que [valeur] pourrait vraiment vous aider.<br><br>
                Seriez-vous disponible 15 minutes cette semaine ?
              </div>
            </div>""", unsafe_allow_html=True)
        with col_r2:
            st.markdown("""
            <div class="card">
              <div style="font-family:Syne,sans-serif;font-weight:600;margin-bottom:0.5rem;color:#FFBE0B">Dernière tentative J+7</div>
              <div style="font-size:0.85rem;color:#8A94B0;line-height:1.6">
                Bonjour [Prénom],<br><br>
                Je comprends que vous êtes occupé(e). Je ne veux pas vous déranger davantage.<br><br>
                Si le sujet vous intéresse à l'avenir, n'hésitez pas à me recontacter directement.<br><br>
                Bonne continuation !<br>
                <a href="#" style="color:#00B4D8;font-size:0.8rem">Se désinscrire</a>
              </div>
            </div>""", unsafe_allow_html=True)