from functools import lru_cache
from html import escape
from io import BytesIO
import os
from pathlib import Path
from urllib.parse import urlsplit

from django.http import FileResponse
from django.utils.text import slugify
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, String
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer

from apps.ai_core.company_analysis.adapter import supported_facts
from apps.ai_core.services.lead_conversation import analyze_signals, qualify_lead
from kam.services.lead_contacts import source_link


@lru_cache(maxsize=1)
def sheet_fonts():
    directory = Path(os.environ.get('ONBORA_PDF_FONTS_DIR') or str(Path(os.environ.get('WINDIR', '/usr/share')) / 'Fonts'))
    body, bold, title = 'Helvetica', 'Helvetica-Bold', 'Times-Bold'
    if (directory / 'calibri.ttf').is_file() and (directory / 'calibrib.ttf').is_file():
        body, bold = 'OnboraCalibri', 'OnboraCalibriBold'
        pdfmetrics.registerFont(TTFont(body, str(directory / 'calibri.ttf')))
        pdfmetrics.registerFont(TTFont(bold, str(directory / 'calibrib.ttf')))
        pdfmetrics.registerFontFamily(body, normal=body, bold=bold, italic=body, boldItalic=bold)
    if (directory / 'timesbd.ttf').is_file():
        title = 'OnboraTimesNewRomanBold'
        pdfmetrics.registerFont(TTFont(title, str(directory / 'timesbd.ttf')))
    return body, bold, title


def indicator_chart(rows, maximum, width):
    drawing = Drawing(width, 26 * len(rows) + 8)
    font, bold, _ = sheet_fonts()
    start = 215
    track = width - start - 44
    for index, (label, value) in enumerate(rows):
        baseline = drawing.height - 22 - index * 26
        drawing.add(String(0, baseline + 2, label, fontName=font, fontSize=9))
        drawing.add(Rect(start, baseline, track, 9, fillColor=colors.HexColor('#E7E9F2'), strokeColor=None))
        if value:
            drawing.add(Rect(start, baseline, track * value / maximum, 9,
                             fillColor=colors.HexColor('#405CCE'), strokeColor=None))
        drawing.add(String(start + track + 8, baseline + 2, str(value), fontName=bold, fontSize=9))
    return drawing


def company_sheet(data, item, user):
    if item.enterprise_id:
        from apps.ai_core.access import require_visible_enterprise
        require_visible_enterprise(user, item.enterprise_id)
    name = data['company_name'] or 'Entreprise'
    profile = data['profile']
    enterprise = item.enterprise
    dossier = qualify_lead(analyze_signals(item, enterprise), item, enterprise, user)
    imported = getattr(enterprise, 'seed_import', None)
    registry = imported.payload if imported else {}
    research = enterprise.scraped_data if enterprise and isinstance(enterprise.scraped_data, dict) else {}
    latest_job = (enterprise.research_jobs.filter(state='completed').first() if enterprise else None)
    latest_result = (latest_job.response_data.get('result') or {}) if latest_job else {}
    identifiers = registry.get('identifiers') or {}
    rccm = getattr(enterprise, 'rccm', None) or identifiers.get('rccm')
    nif = getattr(enterprise, 'nif', None) or identifiers.get('tax_number')
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=A4, title=f'Fiche entreprise — {name}',
                                 author='Onbora', leftMargin=46, rightMargin=46, topMargin=45, bottomMargin=44)
    ink = colors.HexColor('#19181A')
    cobalt = colors.HexColor('#405CCE')
    body_font, _, title_font = sheet_fonts()
    body = ParagraphStyle('body', fontName=body_font, fontSize=11, leading=15, textColor=ink, spaceAfter=6)
    heading = ParagraphStyle('heading', parent=body, fontName=title_font, fontSize=14,
                             textColor=cobalt, spaceBefore=13, keepWithNext=True)
    title = ParagraphStyle('title', parent=body, fontName=title_font, fontSize=25,
                           leading=30, spaceAfter=16, keepWithNext=True)
    brand = ParagraphStyle('brand', parent=heading, fontName='Helvetica-Bold', fontSize=10)
    story = [Paragraph('ONBORA', brand), Paragraph('Fiche entreprise', heading), Paragraph(escape(name), title)]

    def add(value, label=''):
        value = (value or '').strip()
        if value:
            prefix = f'<b>{escape(label)}</b> · ' if label else ''
            story.append(Paragraph(prefix + escape(value).replace('\n', '<br/>'), body))

    def section(label, values):
        values = [(value, caption) for value, caption in values if value and value.strip()]
        if values:
            story.append(Paragraph(escape(label), heading))
            for value, caption in values:
                add(value, caption)

    location = ', '.join(dict.fromkeys(part.strip() for part in (profile.get('location') or '').split(',') if part.strip()))
    alias = registry.get('alias') or ''
    section('Identité', [(alias if alias.casefold() != name.casefold() else '', 'Sigle ou autre nom'),
                         (profile.get('sector'), 'Secteur'), (registry.get('subsector'), 'Spécialité'),
                         (location, 'Localisation'), (registry.get('country_code'), 'Pays'),
                         (profile.get('address'), 'Adresse'), (profile.get('website'), 'Site web'),
                         (rccm, 'RCCM'), (nif, 'NIF'),
                         (getattr(enterprise, 'contact_name', ''), 'Interlocuteur'),
                         (getattr(enterprise, 'contact_role', ''), 'Fonction'),
                         *[(item['value'], 'E-mail' if item['kind'] == 'email' else 'Téléphone')
                           for item in profile.get('contacts', [])]])
    activity, summary = profile.get('title', ''), profile.get('summary', '')
    if activity and summary.casefold().startswith(activity.casefold()):
        activity = ''
    section(profile.get('activity_label') or 'Activité', [(activity, ''), (summary, '')])
    labels = {'description': 'Présentation', 'activities': 'Activité', 'locations': 'Implantation',
              'products_services': 'Produits et services', 'projects_partnerships': 'Projet ou partenariat',
              'news': 'Actualité'}
    captures = {row['id']: row['source_id'] for row in research.get('evidence', [])}
    source_rows = {row['id']: row['url'] for row in research.get('sources', [])}
    facts, fact_links = [], []
    seen_facts = {value.strip().casefold() for value in (activity, summary, registry.get('activity') or '') if value}
    for fact in supported_facts(research):
        label = labels.get(fact['field'])
        statement = (fact.get('statement') or '').strip()
        if not label or not statement or statement.casefold() in seen_facts:
            continue
        seen_facts.add(statement.casefold())
        observed = fact.get('observed_at')
        facts.append((statement, f'{label} · {observed[:10]}' if observed else label))
        fact_links.append(source_link(fact['evidence_ids'], captures, source_rows))
        if len(facts) == 10:
            break
    section('Faits sourcés', facts)
    review = latest_result.get('commercial_review') or research.get('commercial_review') or {}
    signals = (review.get('signals') or [])[:4]
    section('Signaux commerciaux documentés', [
        (' · '.join(filter(None, [signal.get('excerpt'), *(signal.get('dates') or [])])), signal.get('title') or '')
        for signal in signals])
    references = (review.get('leads') or [])[:5]
    section('Pistes documentaires à vérifier', [
        (' · '.join(filter(None, [reference.get('title'), reference.get('reason')])), '')
        for reference in references])
    section('Angle commercial', [(data.get('interest_reason'), '')])
    section('Parc installé', [(value, '') for value in dossier['installed']])
    section('Besoins confirmés en rendez-vous', [(value, '') for value in dossier['confirmed_needs']])
    offers = dossier['offers']
    chart_width = document.width - 12
    if offers:
        explicit = sum(offer.get('match_basis') == 'explicit_term' for offer in offers)
        story.append(KeepTogether([
            Paragraph('Origine des pistes de besoin', heading),
            indicator_chart([('Terme technique relevé', explicit),
                             ('Besoin déduit de l’activité', len(offers) - explicit)], len(offers), chart_width),
            Paragraph('Nombre d’offres par type d’indice. Besoins à confirmer avec le prospect.', body),
        ]))
    section('Offres à explorer', [(data.get('recorded_offer'), 'Offre recommandée')])
    for offer in offers:
        excerpt = (offer.get('evidence') or '').strip()
        if len(excerpt) > 220:
            excerpt = excerpt[:217].rsplit(' ', 1)[0] + '…'
        section(offer['name'], [(excerpt, 'Indice relevé'), (offer.get('reason'), 'Bénéfice potentiel'),
                                ('Vérifier les usages et les limites du service actuel.' if offer['already_installed'] else '', 'Déjà installée'),
                                (offer.get('question'), 'À confirmer')])

    inbound = getattr(item, 'inbound_diagnostic', None)
    visit_requested = bool(inbound and inbound.requested_at)
    qualified = bool(inbound and inbound.qualified_at)
    contact_known = bool(profile.get('contacts') or (visit_requested and inbound.email))
    story.append(KeepTogether([
        Paragraph('Qualification avant signature', heading),
        indicator_chart([
            ('Contact professionnel disponible', int(contact_known)),
            ('Visite demandée par le prospect', int(visit_requested)),
            ('Demande qualifiée par le KAM', int(qualified)),
        ], 1, chart_width),
        Paragraph('1 = documenté dans Onbora · 0 = non renseigné.', body),
    ]))
    rationale = []
    if offers:
        rationale.append('Le premier échange peut porter sur les usages auxquels répondent ' +
                         ', '.join(offer['name'] for offer in offers) + '.')
    if visit_requested:
        rationale.append('La demande de visite confirme que le prospect souhaite échanger.')
    elif signals:
        rationale.append('Les signaux documentés donnent un motif de prise de contact.')
    section('Ce qui peut faire avancer la vente', [
        (' '.join(rationale) or 'Qualifier les usages lors d’un premier échange.', ''),
        ('Valider la priorité du besoin, le décideur, le budget, l’échéance et les critères de choix avant d’estimer les chances de signature.', 'À valider'),
    ])
    section('Prochaine action', [(data.get('next_action'), '')])
    questions = [offer.get('question') for offer in data.get('offer_opportunities', [])[:3] if offer.get('question')]
    if not profile.get('contacts'):
        questions.insert(0, 'Qui pilote ce sujet et quel est le meilleur contact professionnel ?')
    questions.append('Quelles solutions sont déjà en place et quels critères guideraient un changement ?')
    section('Questions pour le rendez-vous', [(question, str(index))
                                             for index, question in enumerate(dict.fromkeys(questions), 1)])
    missing = [label for value, label in [
        (profile.get('address'), 'adresse complète'), (profile.get('contacts'), 'téléphone ou e-mail professionnel'),
        (rccm, 'immatriculation'), (facts or signals, 'projets ou actualités attribués à l’entreprise'),
    ] if not value]
    if missing:
        section('Informations à compléter', [(', '.join(missing).capitalize() + '.', '')])

    links = [profile.get('source_url'), *(item.get('source_url') for item in profile.get('contacts', [])),
             *(item.get('evidence_url') or item.get('source_url') for item in data.get('offer_opportunities', [])[:3]),
             *fact_links, *(signal.get('url') for signal in signals),
             *(reference.get('url') for reference in references),
             *(source.get('url') for source in registry.get('sources', []) if isinstance(source, dict))]
    safe_links = []
    for link in dict.fromkeys(links):
        try:
            url = urlsplit(link or '')
        except ValueError:
            continue
        if url.scheme in ('http', 'https') and url.hostname and not url.username and not url.password:
            safe_links.append(link)
    if safe_links:
        story.append(Paragraph('Sources', heading))
        for index, link in enumerate(safe_links, 1):
            story.append(Paragraph(f'<link href="{escape(link, quote=True)}" color="#405CCE">'
                                   f'{index}. {escape(urlsplit(link).hostname)}</link>', body))
    story.append(Spacer(1, 4))

    def footer(canvas, doc):
        canvas.setFont(body_font, 8)
        canvas.setFillColor(colors.HexColor('#57545A'))
        canvas.drawRightString(A4[0] - 46, 24, str(doc.page))

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    buffer.seek(0)
    response = FileResponse(buffer, as_attachment=True, content_type='application/pdf',
                            filename=f'fiche-{slugify(name)[:90] or "entreprise"}.pdf')
    response['Cache-Control'] = 'private, no-store'
    return response
