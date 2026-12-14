import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from ecu_virtuel import ECUVirtuel, EtatECU
from rapport_ecu import generer_pdf


def afficher_pilotage():
    st.header('Pilotage ECU')
    st.caption('Commandes interactives et évolution du temps simulé. Les clics ne commandent aucun équipement physique.')
    with st.form('initialiser_pilotage'):
        numero = st.text_input('Numéro de série du calculateur', value='ECU-001')
        nouveau = st.form_submit_button('Créer une nouvelle session')
    if nouveau:
        if not numero.strip():
            st.error('Renseigne un numéro de série.')
        else:
            st.session_state['ecu_pilote'] = ECUVirtuel(numero.strip())
            st.session_state['historique_pilotage'] = [st.session_state['ecu_pilote'].statut()]
            st.session_state['journal_pilotage'] = []
            st.session_state.pop('pdf_pilotage', None)
    if 'ecu_pilote' not in st.session_state:
        st.info('Crée une session pour accéder aux commandes.')
        return
    ecu = st.session_state['ecu_pilote']

    def noter(action, reponse):
        st.session_state['journal_pilotage'].append({'temps_s': ecu.temps_simule, 'action': action, 'reponse': reponse})
        st.session_state['historique_pilotage'].append(ecu.statut())
        st.session_state.pop('pdf_pilotage', None)
        st.session_state['message_pilotage'] = reponse

    a, b = st.columns(2)
    if a.button('Démarrer', disabled=ecu.etat != EtatECU.ARRET, type='primary'):
        noter('Mise sous tension', ecu.mettre_sous_tension())
        st.rerun()
    if b.button('Arrêter', disabled=ecu.etat == EtatECU.ARRET):
        noter('Coupure alimentation', ecu.couper_alimentation())
        st.rerun()
    with st.form('consigne_charge'):
        charge = st.slider('Consigne de charge (%)', 0, 100, 50)
        appliquer = st.form_submit_button('Appliquer la charge', disabled=ecu.etat != EtatECU.PRET)
    if appliquer:
        noter(f'Charge {charge} %', ecu.regler_charge(charge))
        st.rerun()
    with st.form('avancer_temps'):
        duree = st.number_input('Durée à simuler (s)', min_value=1, max_value=300, value=10, step=1)
        avancer = st.form_submit_button('Avancer et acquérir les mesures')
    if avancer:
        for _ in range(int(duree)):
            ecu.avancer(1)
            st.session_state['historique_pilotage'].append(ecu.statut())
        noter(f'Avancement {duree} s', 'Mesures acquises.')
        st.rerun()
    if st.session_state.get('message_pilotage'):
        st.info(st.session_state['message_pilotage'])
    st.subheader(f'{ecu.numero_serie} · {ecu.etat.value}')
    colonnes = st.columns(4)
    for col, (nom, valeur) in zip(colonnes, [('Temps', f'{ecu.temps_simule:g} s'), ('Courant', f'{ecu.courant():.2f} A'), ('Température', f'{ecu.temperature:.2f} °C'), ('Charge', f'{ecu.charge:g} %')]):
        col.metric(nom, valeur)
    mesures = st.session_state['historique_pilotage']
    df = pd.DataFrame(mesures)
    for k, nom in [('tension_V', 'Tension (V)'), ('courant_A', 'Courant (A)'), ('temperature_C', 'Température (°C)')]:
        fig = go.Figure(go.Scatter(x=df['temps_s'], y=df[k], mode='lines', line_color='#1598df'))
        fig.update_layout(title=nom, template='ecu_dark', height=260, xaxis_title='Temps simulé (s)')
        st.plotly_chart(fig, width='stretch', key=f'pilotage_{k}')
    st.caption('Aucun contrôle par phase n’est appliqué. La session reste en mémoire jusqu’à sa réinitialisation ou la fermeture du serveur ; télécharge ses résultats pour les conserver.')
    with st.expander('Journal des commandes'):
        st.dataframe(pd.DataFrame(st.session_state['journal_pilotage']), width='stretch')
    st.download_button('Exporter les mesures CSV', df.to_csv(index=False).encode('utf-8-sig'), 'pilotage_ecu.csv', 'text/csv')
    if st.button('Générer le rapport PDF du pilotage', type='primary'):
        st.session_state['pdf_pilotage'] = generer_pdf(mesures, f'Pilotage ECU - {ecu.numero_serie}', [f'État final : {ecu.etat.value}. Charge finale : {ecu.charge:g} %.', 'Aucun verdict de conformité automatique ni modèle IA appliqué à ce cycle de pilotage.', 'Modèle électrique et thermique simplifié ; profil nominal de démonstration à 28 V.'], st.session_state['journal_pilotage'])
    if 'pdf_pilotage' in st.session_state:
        st.download_button('Télécharger le rapport PDF', st.session_state['pdf_pilotage'], 'rapport_pilotage_ecu.pdf', 'application/pdf')
