"""Interface Streamlit du banc logiciel. Exécuter : python -m streamlit run app.py"""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import sqlite3

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from controle import LIMITES, controler
from diagnostic import diagnostiquer_sequence, formater_diagnostic
from simulateur import simuler_mesures, simuler_sequence
from stockage import BASE, enregistrer_essai, enregistrer_sequence
from analyse_thermique import analyser_echauffement
from pilotage_ecu import afficher_pilotage
from rapport_ecu import generer_pdf

st.set_page_config(page_title="ECU Studio | Inspection & essais", page_icon="⚙", layout="wide")

import plotly.io as pio

st.markdown("<style>" + (Path(__file__).parent / "interface.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)
pio.templates["ecu_dark"] = go.layout.Template(layout=dict(
    paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
    font=dict(color="#41546b"),
    xaxis=dict(gridcolor="#e5eaf2", zerolinecolor="#c9d4e3"),
    yaxis=dict(gridcolor="#e5eaf2", zerolinecolor="#c9d4e3"),
    colorway=["#2563eb", "#7588aa", "#159a85"]
))

NOMS = {"normal": "Fonctionnement normal", "surconsommation": "Surconsommation", "derive_thermique": "Dérive thermique"}
GRANDEURS = {"tension_V": ("Tension", "V"), "courant_A": ("Courant", "A"), "temperature_C": ("Température", "°C")}


def lire_table(table, numero=None):
    autorisees = {"essais", "essais_sequences", "mesures_sequences"}
    if table not in autorisees:
        raise ValueError("Table non autorisée")
    if not BASE.exists():
        return pd.DataFrame()
    with sqlite3.connect(BASE) as con:
        existe = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()
        if not existe:
            return pd.DataFrame()
        requete = f'SELECT * FROM {table}'
        params = ()
        if numero is not None and table != "mesures_sequences":
            requete += " WHERE numero_serie = ?"
            params = (numero,)
        return pd.read_sql_query(requete, con, params=params)


def exporter_csv(df, nom, cle):
    st.download_button("Télécharger les données CSV", df.to_csv(index=False).encode("utf-8-sig"), nom, "text/csv", key=cle)


def courbes(df, prefixe):
    for colonne, (titre, unite) in GRANDEURS.items():
        fig = go.Figure(go.Scatter(x=df["temps_s"], y=df[colonne], mode="lines", line=dict(color="#168fd3", width=2.8), fill="tozeroy", fillcolor="rgba(56,168,230,0.07)", name=titre))
        for valeur, etiquette in zip(LIMITES[colonne], ["Minimum", "Maximum"]):
            fig.add_hline(y=valeur, line_dash="dash", line_color="#cb5260", annotation_text=etiquette)
        fig.update_layout(title=titre, height=280, margin=dict(l=20,r=40,t=45,b=25), template="ecu_dark", xaxis_title="Temps simulé (s)", yaxis_title=f"{titre} ({unite})")
        st.plotly_chart(fig, width="stretch", key=f"{prefixe}_{colonne}")


def analyse_ia(sequence):
    chemin = Path(__file__).resolve().parent / "modeles" / "isolation_forest.joblib"
    if not chemin.exists():
        return None, "Modèle absent : place isolation_forest.joblib dans le dossier modeles."
    try:
        import joblib
        from preparer_donnees import extraire_caracteristiques
        sauvegarde = joblib.load(chemin)
        df = pd.DataFrame([extraire_caracteristiques(sequence)])[sauvegarde["caracteristiques"]]
        score = float(-sauvegarde["modele"].score_samples(df)[0])
        seuil = float(sauvegarde["seuil"])
        return {"score": score, "seuil": seuil, "alerte": score > seuil, "modele_sha256": hashlib.sha256(chemin.read_bytes()).hexdigest()}, None
    except (ImportError, KeyError, ValueError, OSError) as erreur:
        return None, f"Analyse IA indisponible : {erreur}"


def resultats(sequence, prefixe):
    df = pd.DataFrame(sequence)
    nok = [p for p in sequence if controler(p)[0] == "NOK"]
    thermique = analyser_echauffement(sequence)
    alertes = [p for p in thermique if p["alerte"]]
    ia, erreur = analyse_ia(sequence)
    a,b,c = st.columns(3)
    a.metric("Conformité aux seuils actuels", "NOK" if nok else "OK", f"{len(nok)} points hors limites")
    b.metric("Comportement thermique", "ALERTE" if alertes else "NORMAL")
    c.metric("Analyse IA", "INDISPONIBLE" if ia is None else ("ALERTE" if ia["alerte"] else "NON SIGNALÉ"))
    tab_courbes, tab_diagnostic, tab_ia, tab_mesures = st.tabs(["Courbes", "Diagnostic", "Analyse IA", "Mesures & export"])
    with tab_courbes:
        courbes(df, prefixe)
        st.caption("Les lignes rouges utilisent les limites actuelles. Les seuils historiques ne sont pas encore versionnés dans SQLite.")
    with tab_diagnostic:
        texte = formater_diagnostic(diagnostiquer_sequence(sequence))
        (st.warning if nok else st.success)(texte)
        st.subheader("Vitesse d’échauffement")
        if thermique:
            t = pd.DataFrame(thermique)
            if alertes:
                st.warning(f"Premier échauffement rapide signalé à {alertes[0]['temps_s']:g} s.")
            else:
                st.success("Aucun dépassement du seuil de vitesse d’échauffement.")
            fig = go.Figure(go.Scatter(x=t["temps_s"], y=t["vitesse_C_s"], name="Vitesse", line_color="#087f8c"))
            fig.add_hline(y=.4, line_dash="dash", line_color="#cb5260")
            fig.update_layout(template="ecu_dark", height=300, xaxis_title="Temps simulé (s)", yaxis_title="Vitesse sur 10 s (°C/s)")
            st.plotly_chart(fig, width="stretch", key=f"{prefixe}_thermique")
        st.caption("Règle thermique : 0,4 °C/s sur 10 secondes. Les alertes décrivent un comportement, sans identifier une cause physique.")
    with tab_ia:
        st.subheader("Isolation Forest")
        if ia is None:
            st.info(erreur)
        else:
            x,y = st.columns(2)
            x.metric("Score d’anomalie", f"{ia['score']:.4f}")
            y.metric("Seuil calibré", f"{ia['seuil']:.4f}")
            (st.warning if ia["alerte"] else st.info)("Anomalie signalée par l’IA." if ia["alerte"] else "Aucune anomalie signalée. Cela ne garantit pas un fonctionnement normal.")
            st.caption(f"Empreinte du modèle : {ia['modele_sha256'][:16]}")
        st.info("Premier test synthétique : 48 anomalies détectées sur 200, soit 24 % de rappel ; 0 fausse alerte sur 100 séquences normales. Ces résultats ne constituent pas une validation industrielle.")
        st.caption("Le score n’est pas une probabilité de panne. Après modification du simulateur, le modèle doit être réentraîné et réévalué. L’IA reste séparée du verdict de conformité.")
    with tab_mesures:
        texte_pdf = [
            f"Conformité aux limites actuelles : {'NOK' if nok else 'OK'} ; {len(nok)} points hors limites.",
            formater_diagnostic(diagnostiquer_sequence(sequence)),
            f"Alerte de vitesse d’échauffement : {'OUI' if alertes else 'NON'} ; seuil 0,4 °C/s sur 10 secondes.",
            f"Limites utilisées : {LIMITES}",
        ]
        if ia is not None:
            texte_pdf.append(f"Isolation Forest : score {ia['score']:.4f}, seuil {ia['seuil']:.4f}, alerte : {ia['alerte']}. Ce score n’est pas une probabilité de panne.")
            texte_pdf.append(f"Empreinte modèle : {ia['modele_sha256']}")
        else:
            texte_pdf.append("Analyse IA indisponible : " + str(erreur))
        cle_pdf = f"pdf_{prefixe}"
        empreinte = hashlib.sha256(json.dumps([sequence, texte_pdf], ensure_ascii=False).encode()).hexdigest()
        if st.button("Générer le rapport PDF", key=f"generer_{prefixe}"):
            st.session_state[cle_pdf] = (empreinte, generer_pdf(sequence, f"Analyse de séquence - {prefixe}", texte_pdf))
        pdf_stocke = st.session_state.get(cle_pdf)
        if pdf_stocke and pdf_stocke[0] == empreinte:
            st.download_button("Télécharger le rapport PDF", pdf_stocke[1], f"rapport_{prefixe}.pdf", "application/pdf", key=f"telecharger_{prefixe}")
        st.dataframe(df, width="stretch", hide_index=True)
        exporter_csv(df, f"{prefixe}_mesures.csv", f"{prefixe}_csv")
        rapport = {"date_export_utc": datetime.now(timezone.utc).isoformat(), "origine": "Simulation logicielle", "limites_utilisees_pour_reanalyse": LIMITES, "verdict_recalcule": "NOK" if nok else "OK", "points_nok": len(nok), "alerte_thermique": bool(alertes), "analyse_ia": ia, "mesures": sequence}
        st.download_button("Télécharger le bilan JSON", json.dumps(rapport, ensure_ascii=False, indent=2), f"{prefixe}_bilan.json", "application/json", key=f"{prefixe}_json")


st.markdown('<div class="brandbar"><strong>ECU Studio</strong><span>CONSOLE D’INGÉNIERIE EMBARQUÉE</span></div>', unsafe_allow_html=True)
page = st.radio("Navigation", ["Tableau de bord", "Nouvelle séquence", "Archives des séquences", "Essais simples", "Cycle ECU", "Pilotage ECU", "Paramètres & méthode"], horizontal=True, label_visibility="collapsed")

st.markdown('<div class="hero"><div><div class="eyebrow">EMBEDDED SYSTEMS / ECU TEST WORKSPACE</div><h1>Les signaux parlent.<br><span>Analysez chaque réponse.</span></h1><p>Pilotez vos séquences, observez les comportements électriques et thermiques, puis documentez les résultats dans une console de test unifiée.</p><div class="hero-chips"><span>ACQUISITION</span><span>DIAGNOSTIC</span><span>ANALYSE IA</span><span>TRAÇABILITÉ</span></div></div><div class="circuit"><svg viewBox="0 0 460 220" role="img" aria-label="Schéma illustratif d’un calculateur et de ses signaux"><defs><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M20 0H0V20" fill="none" stroke="#e1e8f3" stroke-width=".5"/></pattern></defs><rect width="460" height="220" fill="url(#grid)"/><g fill="none" stroke="#89a5d0" stroke-width="2"><path d="M0 65H120V88H170M0 145H110V130H170M290 90H350V50H460M290 135H380V170H460M200 0V55M230 0V55M260 0V55M200 165V220M230 165V220M260 165V220"/></g><rect x="170" y="55" width="120" height="110" rx="9" fill="#e7effd" stroke="#2563eb"/><rect x="185" y="70" width="90" height="80" rx="4" fill="#ffffff" stroke="#9cb4d7"/><text x="230" y="108" fill="#2563eb" font-family="monospace" font-size="21" text-anchor="middle">ECU</text><text x="230" y="129" fill="#6b7f9a" font-family="monospace" font-size="8" text-anchor="middle">TEST / ANALYSE</text><path d="M5 184H37L48 169L62 200L78 160L95 184H130" fill="none" stroke="#2563eb" stroke-width="2"/><g fill="#2563eb"><circle cx="120" cy="65" r="3"/><circle cx="350" cy="50" r="3"/><circle cx="380" cy="170" r="3"/></g></svg><div class="circuit-footer"><span>SCHÉMA FONCTIONNEL</span><span>ILLUSTRATION</span></div></div></div>', unsafe_allow_html=True)

if page == "Tableau de bord":
    st.header("Vue d’ensemble")
    st.caption("Activité du banc et résultats enregistrés · Tous les compteurs proviennent de votre base locale.")

    archives = lire_table("essais_sequences")
    simples = lire_table("essais")
    a,b,c,d = st.columns(4)
    a.metric("Séquences enregistrées", len(archives))
    b.metric("Essais simples", len(simples))
    if archives.empty:
        c.metric("Séquences conformes", "—")
        d.metric("Équipements suivis", 0)
        st.info("Commence par créer une séquence dans la navigation à gauche.")
    else:
        c.metric("Séquences conformes", f"{100*archives['verdict'].eq('OK').mean():.1f} %")
        d.metric("Équipements suivis (séquences)", archives["numero_serie"].nunique())
        st.subheader("Derniers passages")
        st.dataframe(archives.sort_values("id", ascending=False).head(10), hide_index=True, width="stretch")
        counts = archives["verdict"].value_counts()
        fig = go.Figure(go.Bar(x=counts.index, y=counts.values, marker_color=["#178577" if x=="OK" else "#cb5260" for x in counts.index]))
        fig.update_layout(title="Verdicts enregistrés des séquences", template="ecu_dark", yaxis_title="Nombre d’essais", height=300)
        st.plotly_chart(fig, width="stretch")
        st.caption("Le taux de conformité décrit les essais enregistrés, pas la précision du modèle IA.")

    st.markdown('''<div class="feature-grid"><div class="feature"><span class="number">01 / EXÉCUTER</span><h3>Des essais reproductibles</h3><p>Préparez une séquence, identifiez l’ECU et maîtrisez les conditions simulées grâce à la graine de génération.</p></div><div class="feature"><span class="number">02 / COMPRENDRE</span><h3>Trois analyses distinctes</h3><p>Consultez la conformité électrique, le comportement thermique et le signalement expérimental de l’IA.</p></div><div class="feature"><span class="number">03 / RETRACER</span><h3>Un historique conservé</h3><p>Retrouvez les essais par numéro de série et exportez leurs mesures pour approfondir votre analyse.</p></div></div>''', unsafe_allow_html=True)

elif page == "Nouvelle séquence":
    st.header("Nouvelle campagne de test")
    st.caption("Identifiez l’ECU, choisissez un scénario, puis lancez une analyse complète. Profil actuel : démonstration à 28 V.")
    with st.form("preparation"):
        a,b,c = st.columns([2,2,1])
        numero = a.text_input("Numéro de série", value="ECU-002")
        scenario = b.selectbox("Scénario", list(NOMS), format_func=NOMS.get)
        graine = c.number_input("Graine", min_value=0, max_value=1000000, value=42, step=1)
        generer = st.form_submit_button("Générer et analyser", type="primary")
    if generer:
        if not numero.strip():
            st.error("Renseigne un numéro de série.")
        else:
            st.session_state["sequence_active"] = {"numero": numero.strip(), "scenario": scenario, "graine": int(graine), "mesures": simuler_sequence(scenario, graine=int(graine)), "id": None}
    actif = st.session_state.get("sequence_active")
    if actif:
        st.subheader(f"{actif['numero']} · {NOMS[actif['scenario']]}")
        st.caption(f"Graine {actif['graine']} · {len(actif['mesures'])} points · génération immédiate, sans acquisition matérielle")
        resultats(actif["mesures"], "actif")
        if actif["id"] is None:
            if st.button("Valider l’enregistrement de cette séquence", type="primary"):
                identifiant, verdict = enregistrer_sequence(actif["numero"], actif["scenario"], actif["mesures"])
                actif["id"] = identifiant
                st.rerun()
        else:
            st.success(f"Séquence enregistrée sous le n° {actif['id']}. Génère une nouvelle séquence pour créer un autre passage.")
    else:
        st.info("Choisis un équipement et un scénario, puis lance l’analyse.")

elif page == "Archives des séquences":
    st.header("Traçabilité des équipements")
    numero = st.text_input("Rechercher le numéro de série exact", value="ECU-002").strip()
    archives = lire_table("essais_sequences", numero)
    if archives.empty:
        st.info("Aucune séquence enregistrée pour cet équipement.")
    else:
        archives = archives.sort_values("id", ascending=False)
        st.dataframe(archives, hide_index=True, width="stretch")
        identifiant = st.selectbox("Séquence à consulter", archives["id"].tolist())
        ligne = archives.loc[archives["id"].eq(identifiant)].iloc[0]
        st.write(f"Verdict enregistré : **{ligne['verdict']}** · Date UTC : {ligne['date_utc']}")
        mesures = lire_table("mesures_sequences")
        if mesures.empty:
            st.warning("Mesures indisponibles.")
        else:
            mesures = mesures.loc[mesures["essai_id"].eq(identifiant)].sort_values("temps_s").drop(columns="essai_id")
            if mesures.empty:
                st.warning("Aucune mesure associée à cet essai.")
            else:
                st.caption("Réanalyse avec les règles et le modèle IA actuels ; le verdict historique reste inchangé.")
                resultats(mesures.to_dict(orient="records"), f"archive_{identifiant}")

elif page == "Essais simples":
    st.header("Contrôle ponctuel")
    with st.form("simple"):
        numero = st.text_input("Numéro de série", value="ECU-001")
        scenario = st.selectbox("Scénario ponctuel", ["normal", "surconsommation"], format_func=NOMS.get)
        lancer = st.form_submit_button("Lancer et enregistrer", type="primary")
    if lancer:
        if not numero.strip():
            st.error("Le numéro de série est obligatoire.")
        else:
            mesures = simuler_mesures(scenario)
            verdict, details = controler(mesures)
            identifiant = enregistrer_essai(numero.strip(), scenario, mesures, verdict)
            st.session_state["resultat_simple"] = (identifiant, numero.strip(), verdict, details)
    if "resultat_simple" in st.session_state:
        identifiant, nom, verdict, details = st.session_state["resultat_simple"]
        (st.success if verdict=="OK" else st.error)(f"Essai {identifiant} · {nom} · {verdict}")
        st.dataframe(pd.DataFrame.from_dict(details, orient="index"), width="stretch")
    st.subheader("Historique des contrôles ponctuels")
    recherche = st.text_input("Rechercher un équipement", value="ECU-001")
    historique = lire_table("essais", recherche.strip())
    if historique.empty:
        st.info("Aucun passage trouvé.")
    else:
        historique = historique.sort_values("id", ascending=False)
        st.dataframe(historique, hide_index=True, width="stretch")
        exporter_csv(historique, "historique_essais.csv", "simples_csv")

elif page == "Pilotage ECU":
    afficher_pilotage()

elif page == "Cycle ECU":
    st.header("Cycle de fonctionnement ECU")

    st.caption(
        "Cycle simulé : démarrage, charge à 20 %, "
        "charge à 80 %, puis arrêt et refroidissement."
    )

    # __file__ désigne le fichier app.py.
    from pathlib import Path

    fichier_cycle = (
        Path(__file__).resolve().parent
        / "donnees"
        / "cycle_ecu_virtuel.csv"
    )

    if not fichier_cycle.exists():
        st.info(
            "Aucun cycle disponible. "
            "Exécute python essai_ecu_virtuel.py dans le terminal."
        )
    else:
        cycle = pd.read_csv(fichier_cycle)

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Durée simulée",
            f"{cycle['temps_s'].iloc[-1]:.0f} s"
        )

        col2.metric(
            "Courant maximal",
            f"{cycle['courant_A'].max():.2f} A"
        )

        col3.metric(
            "Température maximale",
            f"{cycle['temperature_C'].max():.2f} °C"
        )

        phases_cycle = [
            (0, 3, "Démarrage"),
            (3, 33, "Charge 20 %"),
            (33, 93, "Charge 80 %"),
            (93, 153, "Refroidissement"),
        ]

        for colonne, titre, unite in [
            ("tension_V", "Tension d’alimentation", "V"),
            ("courant_A", "Courant consommé", "A"),
            ("temperature_C", "Température", "°C"),
        ]:
            figure_cycle = go.Figure()

            figure_cycle.add_trace(go.Scatter(
                x=cycle["temps_s"],
                y=cycle[colonne],
                mode="lines",
                name=titre,
                line=dict(color="#1598df", width=3)
            ))

            for index, (debut, fin, nom) in enumerate(phases_cycle):
                figure_cycle.add_vrect(
                    x0=debut,
                    x1=fin,
                    fillcolor="#b9e4fc" if index % 2 == 0 else "#e8f5fd",
                    opacity=0.35,
                    line_width=0,
                    layer="below",
                    annotation_text=nom,
                    annotation_position="top left"
                )

            figure_cycle.update_layout(
                title=titre,
                xaxis_title="Temps simulé (s)",
                yaxis_title=f"{titre} ({unite})",
                template="ecu_dark",
                height=320,
                margin=dict(t=70, l=30, r=20, b=30)
            )

            st.plotly_chart(
                figure_cycle,
                width="stretch",
                key=f"cycle_virtuel_{colonne}"
            )

        with st.expander("Consulter les mesures du cycle"):
            st.dataframe(cycle, width="stretch", hide_index=True)

        st.download_button(
            "Télécharger le cycle ECU",
            data=cycle.to_csv(index=False).encode("utf-8-sig"),
            file_name="cycle_ecu_virtuel.csv",
            mime="text/csv",
            key="telecharger_cycle_virtuel"
        )

        st.caption(
            "Aucun verdict automatique n’est appliqué à ce cycle : "
            "les critères devront dépendre de la phase. "
            "Une tension et un courant nuls sont normaux après l’arrêt."
        )
        
else:
    st.header("Paramètres & méthode")
    st.subheader("Limites de conformité actuelles")
    st.dataframe(pd.DataFrame([{"Grandeur": GRANDEURS[k][0], "Minimum": v[0], "Maximum": v[1], "Unité": GRANDEURS[k][1]} for k,v in LIMITES.items()]), hide_index=True, width="stretch")
    st.markdown("**Contrôle :** un point hors limites suffit à rendre la séquence NOK.\n\n**Thermique :** alerte au-delà de 0,4 °C/s sur une fenêtre de 10 secondes.\n\n**IA :** Isolation Forest, entraîné sur des séquences normales ; score comparé à un seuil calibré séparément.")
    st.info("Les mesures et les seuils sont fictifs. Les limites actuelles décrivent un profil de démonstration à 28 V : elles doivent être adaptées et validées pour chaque famille d’ECU. Cette application ne certifie pas la conformité d’un équipement.")
    st.caption("Les verdicts et les mesures sont conservés dans SQLite. Les alertes thermiques et IA sont recalculées à l’affichage. Le versionnage des règles et des paramètres de simulation en base reste à ajouter.")

st.divider()
st.markdown('<div class="footer"><span>ECU STUDIO · Plateforme de test et de traçabilité</span><span>Simulation logicielle · Analyse à vérifier</span></div>', unsafe_allow_html=True)
