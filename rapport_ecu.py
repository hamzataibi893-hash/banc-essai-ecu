from io import BytesIO
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.charts.lineplots import LinePlot


def generer_pdf(mesures, titre, analyses, journal=None):
    df = pd.DataFrame(mesures).sort_values('temps_s')
    if df.empty:
        raise ValueError('Aucune mesure à exporter.')
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    elements = []

    def texte(value, style='BodyText'):
        elements.extend([Paragraph(escape(str(value)), styles[style]), Spacer(1, 8)])

    def tableau(rows, widths=None):
        rows = [[Paragraph(escape(str(c)), styles['BodyText']) for c in row] for row in rows]
        t = Table(rows, colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e5f5ff')),
            ('GRID', (0, 0), (-1, -1), .3, colors.HexColor('#dce8ef')),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.extend([t, Spacer(1, 14)])

    texte('ECU Studio', 'Title')
    texte(titre, 'Heading1')
    texte('Date UTC : ' + datetime.now(timezone.utc).isoformat(timespec='seconds'))
    texte(f"Mesures : {len(df)} | Intervalle : {df['temps_s'].min():g} à {df['temps_s'].max():g} secondes")
    texte('Synthèse des mesures', 'Heading2')
    colonnes = [('tension_V', 'Tension', 'V'), ('courant_A', 'Courant', 'A'), ('temperature_C', 'Température', '°C')]
    tableau([['Grandeur', 'Minimum', 'Maximum', 'Moyenne']] + [
        [f'{nom} ({unite})', f'{df[k].min():.2f}', f'{df[k].max():.2f}', f'{df[k].mean():.2f}']
        for k, nom, unite in colonnes
    ], [6*cm, 3.5*cm, 3.5*cm, 3.5*cm])
    texte('Analyses', 'Heading2')
    for ligne in analyses:
        texte(ligne)
    texte('Méthode : mesures simulées, paramètres de démonstration. Les analyses ne constituent pas une certification de l’équipement.')
    elements.append(PageBreak())
    texte('Courbes de mesure', 'Heading1')
    for k, nom, unite in colonnes:
        d = Drawing(480, 190)
        d.add(String(40, 175, f'{nom} ({unite})', fontName='Helvetica-Bold', fontSize=11))
        plot = LinePlot()
        plot.x, plot.y, plot.width, plot.height = 45, 30, 420, 125
        plot.data = [list(zip(df['temps_s'].astype(float), df[k].astype(float)))]
        plot.lines[0].strokeColor = colors.HexColor('#1598df')
        plot.lines[0].strokeWidth = 1.5
        plot.xValueAxis.valueMin = float(df['temps_s'].min())
        plot.xValueAxis.valueMax = max(float(df['temps_s'].max()), plot.xValueAxis.valueMin + 1)
        low, high = float(df[k].min()), float(df[k].max())
        marge = max((high-low)*.1, .2)
        plot.yValueAxis.valueMin, plot.yValueAxis.valueMax = low-marge, high+marge
        plot.xValueAxis.labels.fontSize = 8
        plot.yValueAxis.labels.fontSize = 8
        d.add(plot)
        d.add(String(210, 7, 'Temps simulé (s)', fontSize=9))
        elements.append(d)
    if journal:
        elements.append(PageBreak())
        texte('Journal des commandes', 'Heading1')
        tableau([['Temps (s)', 'Action', 'Réponse']] + [[e['temps_s'], e['action'], e['reponse']] for e in journal], [2*cm, 5*cm, 9.5*cm])
    elements.append(PageBreak())
    texte('Mesures détaillées', 'Heading1')
    tableau([['Temps (s)', 'Tension (V)', 'Courant (A)', 'Température (°C)']] + [
        [f'{r.temps_s:g}', f'{r.tension_V:.2f}', f'{r.courant_A:.2f}', f'{r.temperature_C:.2f}']
        for r in df.itertuples()
    ], [3.5*cm, 4*cm, 4*cm, 5*cm])

    def footer(canvas, doc):
        canvas.setFont('Helvetica', 8)
        canvas.setFillColor(colors.HexColor('#63849a'))
        canvas.drawString(2*cm, 1*cm, 'ECU Studio | Rapport de mesures')
        canvas.drawRightString(19*cm, 1*cm, f'Page {doc.page}')

    SimpleDocTemplate(buffer, leftMargin=2*cm, rightMargin=2*cm, topMargin=1.7*cm, bottomMargin=1.7*cm).build(elements, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
