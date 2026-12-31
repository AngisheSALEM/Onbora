"use client";

import { useState } from 'react';
import { fetchAPI } from '@/lib/api';

export interface FieldChange {
  key: string; kind: 'need' | 'observation'; field: string; value: string | number | boolean | null;
  statement: string; taxonomy: string; status: string; unit: string; quote: string;
  start: number; end: number; speaker: string; start_ms: number | null; end_ms: number | null; expected_revision: number;
}
export interface FieldEvent {
  event_type: string; quote: string; start: number; end: number; speaker: string; compensates: string | null;
  root_incident_id?: string | null; severity?: 'normal' | 'critical' | null;
}
export interface FieldReview {
  id: string; base_version: number; current_version: number; revision: number; is_current: boolean;
  changes: FieldChange[]; source: string; state: string; suggested_events: FieldEvent[];
  diff: { key: string; before: { statement?: string; value?: unknown; status?: string } | null }[];
}
export interface ReviewSelection {
  revision: number; expected_version: number; proposed: FieldChange[];
  reviewed_events: FieldEvent[]; authorize_exchange: boolean;
}
const fieldLabels: Record<string, string> = { budget_confirmed: 'Budget', decision_maker_verified: 'Décideur',
  timeline_confirmed: 'Échéance', sales_accepted: 'Acceptation commerciale', opportunity_opened: 'Ouverture d’opportunité', contract_signed: 'Signature', commercial_outcome: 'Issue déclarée', contract_signature_date: 'Date de signature' };
/** Fields kept as normalised values, so they can be compared from one account to another. */
const structured: Record<string, { label: string; type: 'text' | 'date' | 'number' | 'choice'; unit?: string }> = {
  current_provider: { label: 'Fournisseur actuel', type: 'text' },
  contract_end_date: { label: 'Fin du contrat en cours', type: 'date' },
  site_count: { label: 'Nombre de sites', type: 'number' },
  required_bandwidth: { label: 'Débit nécessaire', type: 'number', unit: 'Mbps' },
  telecom_budget_monthly: { label: 'Budget mensuel', type: 'number', unit: 'USD par mois' },
  loss_reason: { label: 'Motif de refus', type: 'choice' },
};
const lossReasons: Record<string, string> = { prix: 'Prix', couverture: 'Couverture ou raccordement', qualite_service: 'Qualité de service',
  delai: 'Délai', concurrent: 'Engagé avec un concurrent', budget: 'Budget indisponible', pas_de_besoin: 'Pas de besoin', autre: 'Autre motif' };
const eventLabels: Record<string, string> = { proposal: 'Proposition', refusal: 'Refus client', no_response: 'Absence de réponse', renewal: 'Renouvellement', termination: 'Résiliation', incident_opened: 'Incident ouvert', incident_resolved: 'Incident résolu' };
const statusLabels: Record<string,string> = { declared: 'Déclaré', supported: 'Étayé', confirmed: 'Confirmé',
  unknown: 'Non renseigné', hypothesis: 'Hypothèse', rejected: 'Contredit', legacy_reviewed: 'À revoir' };
const input = 'w-full min-h-11 rounded-2xl bg-transparent px-3 py-2 text-[14px] leading-[23px] outline-none focus-visible:outline-2 focus-visible:outline-[#4F6CE8]';

function StructuredValue({ row, onChange }: { row: FieldChange; onChange: (value: FieldChange['value']) => void }) {
  const field = structured[row.field];
  const name = field.unit ? `Valeur retenue, en ${field.unit}` : 'Valeur retenue';
  return <label className="block text-[13px]">{name}{field.type === 'choice'
    ? <select className={input} value={String(row.value)} onChange={event => onChange(event.target.value)}>
      {Object.entries(lossReasons).map(([code, text]) => <option key={code} value={code}>{text}</option>)}</select>
    : <input required className={input} type={field.type} min={field.type === 'number' ? 1 : undefined} step={row.field === 'site_count' ? 1 : 'any'} value={String(row.value ?? '')}
      onChange={event => onChange(field.type !== 'number' ? event.target.value : event.target.value === '' ? null : Number(event.target.value))} />}</label>;
}

export default function FieldReviewEditor({ review, selection, onReview, onChange }: {
  review: FieldReview; selection: ReviewSelection; onReview: (review: FieldReview) => void; onChange: (value: ReviewSelection) => void;
}) {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const update = (key: string, patch: Partial<FieldChange>) => onChange({ ...selection, proposed: selection.proposed.map(row => row.key === key ? { ...row, ...patch } : row) });
  const reload = async () => {
    setBusy(true); setError('');
    try {
      const result: FieldReview = await fetchAPI(`/api/ai/field-reviews/${review.id}/rebase/`, { method: 'POST', body: JSON.stringify(selection) });
      onReview(result); onChange({ ...selection, revision: result.revision, expected_version: result.base_version, proposed: result.changes });
    } catch { setError('La revue ne peut pas être actualisée. Vos corrections sont conservées ; vérifiez votre accès et réessayez.'); }
    finally { setBusy(false); }
  };
  const absent = Object.entries(structured).filter(([field]) => field !== 'loss_reason' && !review.changes.some(row => row.field === field)).map(([, item]) => item.label.toLowerCase());
  return <section aria-label="Modifications du dossier" className="space-y-4 rounded-3xl bg-[#F6F5F2] p-5 dark:bg-[#242124]">
    <h3 className="text-[21px] leading-[34px] font-semibold">Modifications du dossier</h3>
    <p className="text-[13px] leading-[21px]">Version relue : {review.base_version}. Attribuez chaque extrait avant de confirmer un besoin ou une information.</p>
    {error && <p role="alert">{error}</p>}
    <button type="button" disabled={busy} onClick={reload} className="min-h-11 rounded-full bg-white px-4 text-[14px] dark:bg-[#2F2C30]">Actualiser le diff et conserver mes corrections</button>
    {!review.is_current && <p role="alert">Le dossier a changé. Actualisez le diff, relisez-le puis validez de nouveau.</p>}
    {!selection.proposed.length && <p>Aucune modification sélectionnée. L’interaction pourra être enregistrée sans confirmer de besoin.</p>}
    {absent.length > 0 && <p className="text-[13px] leading-[21px]">Non relevé dans vos notes : {absent.join(', ')}.</p>}
    {selection.proposed.map(row => {
      const before = review.diff.find(item => item.key === row.key)?.before;
      const attribution = <label className="block text-[13px]">Attribution<select aria-label="Attribution de l’extrait" className={input} value={row.speaker} onChange={event => update(row.key, { speaker: event.target.value, status: 'declared' })}>
        <option value="unknown">Locuteur non confirmé</option><option value="customer">Déclaration client</option><option value="seller">Propos du vendeur</option><option value="interpretation">Interprétation</option>
      </select></label>;
      const status = <label className="block text-[13px]">Statut<select aria-label="Statut retenu" className={input} value={row.status} onChange={event => update(row.key, { status: event.target.value })}>
        <option value="declared">Déclaré, à qualifier</option>
        {row.kind === 'need' ? <><option value="hypothesis">Hypothèse</option><option value="confirmed" disabled={row.speaker !== 'customer'}>Confirmé par le client</option><option value="rejected">Contredit</option></> : <option value="supported" disabled={row.speaker !== 'customer' && !(row.speaker === 'seller' && ['sales_accepted', 'opportunity_opened'].includes(row.field))}>Étayé par la source</option>}
      </select></label>;
      return <div key={row.key} className="space-y-2 py-4">
        <h4 className="text-[16px] font-medium">{row.kind === 'need' ? 'Besoin' : structured[row.field]?.label || fieldLabels[row.field] || 'Information'}</h4>
        {before && <p className="text-[13px] text-zinc-500">Avant : {typeof before.value === 'boolean' ? (before.value ? 'Oui' : 'Non') : String(before.statement ?? before.value ?? 'Non renseigné')} · {statusLabels[before.status || 'unknown'] || 'À revoir'}</p>}
        <blockquote className="text-[14px] leading-[23px]">{row.quote}</blockquote>
        {row.kind === 'observation' && typeof row.value === 'boolean' && <label className="block text-[13px]">Valeur retenue<select aria-label="Valeur retenue" className={input} value={String(row.value)} onChange={event => update(row.key, { value: event.target.value === 'true' })}><option value="true">Oui</option><option value="false">Non</option></select></label>}
        {row.kind === 'observation' && structured[row.field] ? <StructuredValue row={row} onChange={value => update(row.key, { value })} />
          : row.kind === 'observation' && row.field === 'commercial_outcome' ? <label className="block text-[13px]">Issue retenue<select className={input} value={String(row.value)} onChange={event => update(row.key, { value: event.target.value })}><option value="won">Gagné</option><option value="lost">Perdu</option></select></label> : row.kind === 'observation' && typeof row.value === 'string' && <label className="block text-[13px]">Valeur retenue<input className={input} value={row.value} onChange={event => update(row.key, { value: event.target.value })} /></label>}
        {row.kind === 'need' && <><label className="block text-[13px]">Extrait retenu<textarea className={input} value={row.statement} onChange={event => update(row.key, { statement: event.target.value })} /></label>
          <label className="block text-[13px]">Domaine<select className={input} value={row.taxonomy} onChange={event => update(row.key, { taxonomy: event.target.value })}>
            <option value="other">À préciser</option><option value="connectivity">Connectivité</option><option value="cloud">Cloud</option><option value="security">Sécurité</option><option value="collaboration">Collaboration</option><option value="payment">Paiement</option>
          </select></label></>}
        {row.kind === 'observation' && structured[row.field]
          ? <details><summary className="min-h-11 cursor-pointer py-3 text-[13px]">Préciser qui l’a dit</summary>{attribution}{status}</details>
          : <>{attribution}{status}</>}
        <button type="button" className="min-h-11 text-[13px] text-zinc-500" onClick={() => onChange({ ...selection, proposed: selection.proposed.filter(item => item.key !== row.key) })}>Écarter cette modification</button>
      </div>;
    })}
    {review.suggested_events.map((event, index) => {
      const selected = selection.reviewed_events.find(item => item.start === event.start && item.event_type === event.event_type);
      return <div key={index} className="space-y-2"><label className="flex min-h-11 items-center gap-3"><input type="checkbox" checked={!!selected} onChange={e => onChange({ ...selection, reviewed_events: e.target.checked ? [...selection.reviewed_events, event] : selection.reviewed_events.filter(item => item !== selected) })} />Consigner : {eventLabels[event.event_type]}</label>
        {selected && <><p className="text-[13px]">{event.quote}</p><select aria-label="Attribution de l’événement" className={input} value={selected.speaker} onChange={e => onChange({ ...selection, reviewed_events: selection.reviewed_events.map(item => item === selected ? { ...item, speaker: e.target.value } : item) })}>
          <option value="unknown">Locuteur non confirmé</option><option value="customer">Client</option><option value="seller">Vendeur / suivi de relance</option></select>
          {selected.event_type.startsWith('incident_') && <>
            <label className="block text-[13px]">Identifiant racine cité dans l’extrait<input required maxLength={128} className={input} value={selected.root_incident_id ?? ''}
              onChange={e => onChange({ ...selection, reviewed_events: selection.reviewed_events.map(item => item === selected ? { ...item, root_incident_id: e.target.value || null } : item) })} /></label>
            <label className="block text-[13px]">Criticité déclarée<select className={input} value={selected.severity ?? ''}
              onChange={e => onChange({ ...selection, reviewed_events: selection.reviewed_events.map(item => item === selected ? { ...item, severity: (e.target.value || null) as FieldEvent['severity'] } : item) })}>
              <option value="">Non établie</option><option value="normal">Normale</option><option value="critical">Critique, explicitement citée</option>
            </select></label>
          </>}
        </>}
      </div>;
    })}
    <details><summary className="min-h-11 cursor-pointer text-[13px]">Relire la source complète</summary><p className="whitespace-pre-wrap text-[14px] leading-[23px]">{review.source}</p></details>
    <label className="flex min-h-11 items-center gap-3 text-[14px]"><input type="checkbox" checked={selection.authorize_exchange} onChange={event => onChange({ ...selection, authorize_exchange: event.target.checked })} />Autoriser l’échange de ces informations validées avec le CRM</label>
    <p className="text-[13px] text-zinc-500">L’enregistrement du compte rendu validera uniquement les modifications conservées ici. Aucun e-mail n’est envoyé.</p>
  </section>;
}
