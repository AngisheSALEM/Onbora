import { STAGE_LABELS } from './coreWorkspaceTypes';

export interface CanonicalAccount {
  schema_version: 'render.g6.v1';
  account_name: string;
  dossier_version: number;
  decision_id: string;
  status: string;
  as_of: string;
  overview?: string;
  claims: { id: string; text: string; status: string; evidence_ids: string[] }[];
  evidence: { id: string; quote: string; captured_at: string; uri: string }[];
  limitations: { label?: string; field?: string }[];
  recommendations: { offer_version_id: string; name: string; can_prepare_proposal: boolean; financials: { mrr: string | null; currency?: string | null } }[];
  decision: { effective_stage: string; qualification_status: string; can_prepare_proposal: boolean };
  research_status: { state: string };
}

const labels: Record<string, string> = {
  confirmed: 'Confirmé', hypothesis: 'Hypothèse à valider', rejected: 'Rejeté',
  supported: 'Étayé', declared: 'Déclaré', unknown: 'À renseigner',
  active: 'À valider', blocked: 'À revoir', waiting: 'Informations à compléter',
  queued: 'Recherche en attente', running: 'Recherche en cours', failed: 'Recherche à relancer',
  succeeded: 'Recherche terminée', completed: 'Recherche terminée', not_requested: 'Recherche non demandée',
};
const label = (value: string) => labels[value] || value;
const date = (value: string) => new Date(value).toLocaleDateString('fr-FR');

/** `shownIds` and `shownFields`: items the summary already lists, left out here so each one is read once. */
export function CanonicalBundleView({ bundle, shownIds = [], shownFields = [] }: {
  bundle: CanonicalAccount; shownIds?: string[]; shownFields?: string[];
}) {
  const claims = bundle.claims.filter(claim => !shownIds.includes(claim.id) && claim.text !== `Entreprise : ${bundle.account_name}`);
  const limitations = bundle.limitations.filter(item => !item.field || !shownFields.includes(item.field));
  return <section aria-label="Dossier de référence" className="select-text rounded-xl bg-white p-6 text-[14px] leading-[23px] text-zinc-900 dark:bg-[#2F2C30] dark:text-zinc-100">
    <h3 className="text-[21px] font-semibold leading-[34px]">Dossier de référence</h3>
    <p className="text-[13px] text-zinc-500">Version {bundle.dossier_version} · Sources au {date(bundle.as_of)}</p>
    <p className="mt-3 font-medium text-[#4F6CE8]">{STAGE_LABELS[bundle.decision.effective_stage] ?? bundle.decision.effective_stage} · {label(bundle.decision.qualification_status)}</p>
    <p>{bundle.decision.can_prepare_proposal ? 'Proposition autorisée pour les offres validées.' : 'Validation humaine requise avant une proposition.'}</p>
    {bundle.status === 'degraded' && <p role="status" className="mt-3">Restitution déterministe. Certains éléments nécessitent une vérification.</p>}
    <p className="mt-3 text-[13px] text-zinc-500">{label(bundle.research_status.state)}</p>
    {claims.length ? <ul className="mt-4 space-y-3">{claims.map(claim => <li key={claim.id}>
      <p>{claim.text}</p><span className="text-[13px] text-zinc-500">{label(claim.status)} · {claim.evidence_ids.length} source(s)</span>
    </li>)}</ul> : <p className="mt-4">{bundle.claims.length
      ? 'Aucun autre fait que ceux de la synthèse.' : 'Informations insuffisantes ; complétez le dossier.'}</p>}
    {limitations.length > 0 && <p className="mt-4">{limitations.length} point(s) à vérifier ou à compléter.</p>}
    {limitations.filter(item => item.label).map((item, index) => <p key={index} className="text-[13px] text-zinc-500">{item.label}</p>)}
    {bundle.recommendations.length > 0 && <div className="mt-4"><h4 className="font-semibold">Offres éligibles</h4>{bundle.recommendations.map(offer => <div className="mt-3" key={offer.offer_version_id}>
      <p>{offer.name}</p><p className="text-[13px] text-zinc-500">{offer.can_prepare_proposal ? 'Préparation de proposition autorisée.' : 'Validation humaine requise.'}</p>
      <p>Revenu mensuel récurrent : {offer.financials.mrr === null || !offer.financials.currency ? 'Non renseigné' : `${offer.financials.mrr} ${offer.financials.currency} / mois`}</p>
    </div>)}</div>}
    <details className="mt-4"><summary className="cursor-pointer font-medium">Sources et références</summary>
      <p className="mt-2 break-all text-[11px] text-zinc-500">Décision : {bundle.decision_id}</p>
      {bundle.evidence.map(source => <blockquote key={source.id} className="mt-4">
        <p>{source.quote}</p><p className="text-[13px] text-zinc-500">{date(source.captured_at)}</p>
        {/^https?:\/\//i.test(source.uri) && <a className="break-all text-[#4F6CE8]" href={source.uri} target="_blank" rel="noopener noreferrer">Consulter la source</a>}
      </blockquote>)}
    </details>
  </section>;
}
