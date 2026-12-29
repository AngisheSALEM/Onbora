"""Private independent-review worksheets; counts are not certified annotations."""
import hashlib
import json
from collections import Counter
from pathlib import Path


def inspect_pack(source,manifest):
    content=Path(source).read_bytes()
    fingerprint=hashlib.sha256(content).hexdigest()
    if fingerprint!=manifest['pack_hash']: raise ValueError('review_pack_hash_mismatch')
    rows=[json.loads(line) for line in content.decode('utf-8').splitlines() if line.strip()]
    if len(rows)!=manifest['cases'] or not rows: raise ValueError('review_case_count_mismatch')
    ids=set(); groups={}
    for row in rows:
        if not row.get('case_id') or row['case_id'] in ids: raise ValueError('duplicate_or_missing_review_case')
        ids.add(row['case_id'])
        if row['split'] not in ('development','test'): raise ValueError('unknown_review_split')
        previous=groups.setdefault(row['group_id'],row['split'])
        if previous!=row['split']: raise ValueError('review_group_leaks_across_splits')
        facts=row['result'].get('facts',[])
        fact_ids=[fact['id'] for fact in facts]
        if len(set(fact_ids))!=len(fact_ids): raise ValueError('duplicate_review_fact')
    declared={field:sum(row.get(field) is not None for row in rows)
        for field in ('annotation_a','annotation_b','adjudication')}
    report={'schema_version':'review.readiness.g9.v1','cases':len(rows),'pack_hash':fingerprint,
        'pack_integrity_verified':True,'splits':dict(Counter(row['split'] for row in rows)),
        'facts_to_check':sum(len(row['result'].get('facts',[])) for row in rows),
        'declared_annotations':declared,'independent_review_completed':False,'production_gate_passed':False,
        'reasons':['independent_review_and_adjudication_required','current_release_evaluation_required']}
    return rows,report


def prepare_worksheets(rows,report,target,private_root):
    target,private_root=Path(target).resolve(),Path(private_root).resolve()
    if not target.is_relative_to(private_root) or target==private_root or target.exists():
        raise ValueError('new_private_review_directory_required')
    if any(report['declared_annotations'].values()):
        raise ValueError('annotated_source_cannot_be_used_as_blind_reference')
    target.mkdir(parents=True,exist_ok=False)
    hashes={}
    for slot in ('a','b'):
        file=target/('annotation_'+slot+'.template.jsonl')
        with file.open('x',encoding='utf-8') as handle:
            for row in rows:
                entry={'case_id':row['case_id'],'source_pack_hash':report['pack_hash'],
                    'reviewer_id':None,'reviewed_at':None,'identity_verdict':None,'identity_evidence_ids':None,
                    'facts':[{'fact_id':fact['id'],'verdict':None,'critical':None,'evidence_ids':None,
                        'exact_passage_verified':None,'reason':None} for fact in row['result'].get('facts',[])],
                    'missed_facts':None,'need_confirmation_verdict':None,'abstention_verdict':None,
                    'source_unavailable_reason':None,'limitations':None}
                handle.write(json.dumps(entry,ensure_ascii=False)+'\n')
        hashes[file.name]=hashlib.sha256(file.read_bytes()).hexdigest()
    (target/'README.txt').write_text(
        'Conserver le corpus source immuable et vérifier son empreinte avant lecture.\n'
        'A et B doivent être remplis séparément par deux personnes distinctes, sans voir les réponses de l’autre.\n'
        'Ces fichiers ne contiennent aucun extrait ; consulter le corpus privé source sous les droits autorisés.\n'
        'Vérifier les sources originales, attribution et passages exacts ; une source absente reste invérifiable.\n'
        'Ne pas copier des données retirées ou expirées ; arrêter la revue du cas concerné.\n'
        'Documenter les faits manqués, les besoins et l’abstention ; null signifie non évalué.\n'
        'Arbitrer ensuite les désaccords. Ne pas ajuster les règles sur le split test.\n'
        'Le corpus historique ne valide pas la version courante : une évaluation G9 liée au déploiement reste requise.\n'
        'Ne pas publier ces fichiers ni envoyer les deux réponses à une même personne comme double revue.\n',encoding='utf-8')
    return {'worksheet_hashes':hashes,'worksheets_per_reviewer':len(rows),'reviewers_assigned':False,
        'annotations_created':0,'source_text_copied':False,'independent_review_completed':False}
