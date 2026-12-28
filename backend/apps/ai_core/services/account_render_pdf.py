from io import BytesIO
from xml.sax.saxutils import escape
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from .account_render import render_account


def pdf_bytes(bundle):
    stream=BytesIO()
    document=SimpleDocTemplate(stream,pagesize=A4,leftMargin=45,rightMargin=45,topMargin=45,bottomMargin=45)
    body=ParagraphStyle('body',fontName='Helvetica',fontSize=11,leading=18,textColor=colors.HexColor('#242124'))
    title=ParagraphStyle('title',parent=body,fontSize=21,leading=34,spaceAfter=16)
    heading=ParagraphStyle('heading',parent=body,fontSize=14,leading=23,spaceBefore=12,spaceAfter=6)
    story=[Paragraph(escape(bundle['account_name']),title),Paragraph('Dossier commercial',heading)]
    def add(value,style=body): story.append(Paragraph(escape(str(value)).replace('\n','<br/>'),style))
    labels={'declared':'Déclaré','supported':'Étayé','confirmed':'Confirmé','hypothesis':'Hypothèse à valider',
            'rejected':'Rejeté','active':'À valider','waiting':'Informations à compléter','blocked':'À revoir'}
    refs={source['id']:str(index+1) for index,source in enumerate(bundle['evidence']) if 'id' in source}
    add(f"Version du dossier : {bundle['dossier_version']} · Décision : {bundle['decision_id']}")
    add(f"Sources au {bundle['as_of'][:10]}")
    add('Faits et besoins',heading)
    if not bundle['claims']: add('Informations insuffisantes ; complétez le dossier.')
    for claim in bundle['claims']:
        add(claim['text'])
        add('Statut : '+labels.get(claim['status'],claim['status']))
        if claim.get('evidence_ids'): add('Sources : '+', '.join(refs[key] for key in claim['evidence_ids'] if key in refs))
    add('Qualification',heading)
    add('Stade : '+bundle['decision']['effective_stage'])
    add('État : '+labels.get(bundle['decision']['qualification_status'],bundle['decision']['qualification_status']))
    add('Validation humaine requise. Aucune action externe déclenchée.')
    if bundle.get('recommendations'):
        add('Offres éligibles',heading)
        for offer in bundle['recommendations']:
            add(offer['name'])
            add('Préparation de proposition autorisée.' if offer['can_prepare_proposal'] else 'Validation humaine requise.')
            money=offer.get('financials',{})
            add('Revenu mensuel récurrent : '+(str(money['mrr'])+' '+money['currency']+' / mois'
                if money.get('mrr') is not None and money.get('currency') else 'Non renseigné'))
    if bundle['limitations']:
        add('Informations à vérifier',heading)
        for item in bundle['limitations']:
            add(item.get('label') or 'Assertion ou source à vérifier avant une proposition.')
    add('Sources',heading)
    for index,source in enumerate(bundle['evidence']):
        add(f"{index+1}. {source['captured_at'][:10]} — {source['quote']}")
        if source['uri']: add(source['uri'])
        story.append(Spacer(1,8))
    document.build(story)
    return stream.getvalue()


def account_pdf(enterprise_id,principal):
    bundle=render_account(enterprise_id,principal,purpose='pdf')
    response=HttpResponse(pdf_bytes(bundle),content_type='application/pdf')
    response['Content-Disposition']=f'attachment; filename="dossier-{enterprise_id}-v{bundle["dossier_version"]}.pdf"'
    response['Cache-Control']='private, no-store'
    response['X-Dossier-Version']=str(bundle['dossier_version'])
    response['X-Decision-ID']=bundle['decision_id']
    return response
