import type { ReactNode } from 'react';
import { Icons } from '@/components/shared/Icons';
import {
  LEVEL_LABELS, frenchDate, renewalLabel,
  type Completeness, type CoreAccountDetail, type Tracking, type TrackingLevel,
} from './coreWorkspaceTypes';

export const surface = 'rounded-[26px] bg-white p-6 text-zinc-900 dark:bg-[#2F2C30] dark:text-zinc-100';
const muted = 'text-zinc-500 dark:text-zinc-400';

export function CoreCard({ title, hint, children }: { title: string; hint?: string; children: ReactNode }) {
  return <section aria-label={title} className={surface}>
    <h2 className="text-[21px] font-semibold leading-[34px]">{title}</h2>
    {hint && <p className={`text-[13px] leading-[21px] ${muted}`}>{hint}</p>}
    <div className="mt-4">{children}</div>
  </section>;
}

export function LevelBadge({ level }: { level: TrackingLevel }) {
  const strong = level === 'CRITICAL' || level === 'HIGH';
  return <span className={`inline-flex shrink-0 rounded-full px-3 py-1 text-[11px] font-semibold ${strong
    ? 'bg-zinc-900 text-white dark:bg-white dark:text-zinc-900' : 'bg-zinc-500/10 text-zinc-700 dark:text-zinc-300'}`}>
    {LEVEL_LABELS[level]}</span>;
}

export function CompletenessBar({ value }: { value: Completeness }) {
  return <div role="img" aria-label={`${value.known} informations renseignées sur ${value.total}`} className="flex gap-1">
    {Array.from({ length: value.total }, (_, index) => <span key={index} className={`h-2 flex-1 rounded-full ${index < value.known
      ? 'bg-[#4F6CE8]' : 'bg-zinc-500/15'}`} />)}
  </div>;
}

export function TrackingCard({ tracking, action }: { tracking: Tracking; action: string }) {
  const facts = [
    ['Échéance du contrat', renewalLabel(tracking.renewal_days)],
    ['Dernier échange', tracking.days_without_action === null ? 'Non renseigné' : tracking.days_without_action === 0
      ? 'Aujourd’hui' : `Il y a ${tracking.days_without_action} j`],
    ['Prochain rendez-vous', tracking.next_action_at ? frenchDate(tracking.next_action_at) : 'À planifier'],
  ];
  return <section aria-label="Prochaine action" className={surface}>
    <div className="flex flex-wrap items-center justify-between gap-3">
      <p className={`text-[13px] ${muted}`}>Prochaine action</p>
      <LevelBadge level={tracking.level} />
    </div>
    <h2 className="mt-2 text-[21px] font-semibold leading-[34px]">{action}</h2>
    <dl className="mt-4 grid gap-4 sm:grid-cols-3">{facts.map(([label, value]) => <div key={label}>
      <dt className={`text-[13px] ${muted}`}>{label}</dt><dd className="mt-1 text-[16px] font-semibold tabular-nums">{value}</dd>
    </div>)}</dl>
    <h3 className="mt-6 text-[14px] font-semibold">Signaux relevés</h3>
    {tracking.signals.length ? <ul className="mt-3 space-y-3">{tracking.signals.map(signal => <li key={`${signal.basis}-${signal.code}`} className="flex gap-3">
      <Icons.AlertCircle size={16} className={`mt-1 shrink-0 ${signal.major ? '' : 'text-zinc-400'}`} />
      <div><p className="text-[14px] leading-[23px]">{signal.label}</p>
        <p className={`text-[13px] ${muted}`}>{signal.source} · {signal.basis === 'validated' ? 'Validé' : 'Déclaré'}</p></div>
    </li>)}</ul> : <p className={`mt-3 text-[14px] ${muted}`}>{tracking.level === 'UNKNOWN'
      ? 'Aucun contrat, échange ou incident n’est encore renseigné pour ce compte.' : 'Aucun signal à traiter dans les données du compte.'}</p>}
  </section>;
}

export function QualificationCard({ data }: { data: CoreAccountDetail }) {
  const open = data.qualification.filter(item => !item.documented);
  return <CoreCard title="Points à compléter" hint={`${data.completeness.known} informations renseignées sur ${data.completeness.total}`}>
    <CompletenessBar value={data.completeness} />
    {open.length ? <><h3 className="mt-6 text-[14px] font-semibold">Questions pour le prochain échange</h3>
      <ul className="mt-3 space-y-4">{open.map(item => <li key={item.field}>
        <p className={`text-[13px] ${muted}`}>{item.label}</p><p className="text-[14px] leading-[23px]">{item.question}</p>
      </li>)}</ul></> : <p className="mt-4 text-[14px]">Besoin, budget, décideur et calendrier sont documentés.</p>}
  </CoreCard>;
}

export function ProfileCard({ data }: { data: CoreAccountDetail }) {
  return <CoreCard title="Profil du compte" hint="Informations de la fiche, à confirmer avec le client">
    {data.profile.length ? <dl className="grid gap-4 sm:grid-cols-2">{data.profile.map(item => <div key={item.field}>
      <dt className={`text-[13px] ${muted}`}>{item.label}</dt>
      <dd className="mt-1 text-[16px] font-semibold">{typeof item.value === 'number' ? item.value.toLocaleString('fr-FR') : item.value}</dd>
      <dd className={`text-[13px] ${muted}`}>{item.status === 'supported' ? 'Étayé par une source' : 'Déclaré'}</dd>
    </div>)}</dl> : <p className="text-[14px]">Aucune information de profil. Complétez la fiche du compte.</p>}
    <h3 className="mt-6 text-[14px] font-semibold">Services installés</h3>
    {data.installed_services.length ? <ul className="mt-3 space-y-3">{data.installed_services.map(service => <li key={service.id}>
      <p className="text-[14px] font-medium">{service.name}</p>
      <p className={`text-[13px] ${muted}`}>{[service.provider, service.contract_status === 'ACTIVE' ? 'Contrat actif' : null].filter(Boolean).join(' · ') || 'Contrat à préciser'}</p>
    </li>)}</ul> : <p className={`mt-3 text-[14px] ${muted}`}>Aucun service vérifié. Relevez les équipements lors de la prochaine visite.</p>}
  </CoreCard>;
}

export function PublicInformationCard({ data }: { data: CoreAccountDetail }) {
  return <CoreCard title="Informations publiques à valider" hint="Issues de recherches publiques, exclues de la qualification tant qu’elles ne sont pas confirmées">
    {data.public_information.length ? <ul className="space-y-5">{data.public_information.map(item => <li key={item.id}>
      <p className="text-[14px] leading-[23px]">{item.text}</p>
      <p className={`text-[13px] ${muted}`}>{item.identity_confirmed ? 'À valider' : 'À valider, identité de l’entreprise à vérifier'}</p>
      {item.sources.length ? item.sources.map(source => <a key={source.url} href={source.url} target="_blank" rel="noopener noreferrer"
        className="mt-1 inline-flex min-h-11 items-center gap-2 text-[13px] text-[#4F6CE8] focus-visible:outline-2 focus-visible:outline-[#4F6CE8]">
        <Icons.ExternalLink size={14} /><span className="break-words">{source.title}{source.collected_at ? ` · ${frenchDate(source.collected_at)}` : ''}</span></a>)
        : <p className={`text-[13px] ${muted}`}>Source non disponible</p>}
    </li>)}</ul> : <p className="text-[14px]">Aucune information publique en attente pour ce compte.</p>}
  </CoreCard>;
}

export function DecisionCard({ data }: { data: CoreAccountDetail }) {
  return <CoreCard title="Compréhension de la décision" hint={`${data.meddpicc.filter(item => item.documented).length} critère(s) documenté(s) sur ${data.meddpicc.length}`}>
    <ul className="grid gap-3 sm:grid-cols-2">{data.meddpicc.map(item => <li key={item.field} className="flex items-center gap-3 text-[14px]">
      {item.documented ? <Icons.CheckCircle size={16} className="text-[#4F6CE8]" /> : <Icons.MinusCircle size={16} className="text-zinc-400" />}
      <span>{item.label}<span className="sr-only">{item.documented ? ' : documenté' : ' : à documenter'}</span></span>
    </li>)}</ul>
  </CoreCard>;
}
