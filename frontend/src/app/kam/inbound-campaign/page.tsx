'use client';

import Link from 'next/link';
import { FormEvent, useEffect, useState } from 'react';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { fetchAPI } from '@/lib/api';

type Lead = {
  id: string; company: string; person: string; email: string;
  answers: Record<string, string>; requested_at: string; qualified: boolean;
};
type Draft = { title: string; intro: string };
type Campaign = Draft & {
  id: string; published: boolean; leads: Lead[]; questions: Record<string, string>;
  stats: { diagnostics: number; requests: number; qualified: number; portfolio: number };
};
type Brief = {
  sector: string; city: string; company_count: number;
  signals: { company: string; title: string; url: string; date: string; date_kind: string }[];
};
const endpoint = '/api/kam/inbound/';
const labels: Record<string, string> = { yes: 'Oui', no: 'Non', unknown: 'À vérifier' };
const panel = 'rounded-[26px] bg-[#F6F5F2] p-6 dark:bg-[#2D2A2D] md:p-8';
const action = 'inline-flex min-h-11 items-center justify-center gap-2 rounded-xl bg-[#405CCE] px-4 py-2 text-sm font-semibold text-white focus-visible:outline-2 focus-visible:outline-[#405CCE] disabled:opacity-50';
const field = 'rounded-xl bg-white px-4 py-3 text-[16px] dark:bg-[#242124] focus-visible:outline-2 focus-visible:outline-[#405CCE]';

export default function SectorAnalysisPage() {
  const [days, setDays] = useState('90');
  const [brief, setBrief] = useState<Brief>();
  const [campaign, setCampaign] = useState<Campaign | null>(null);
  const [draft, setDraft] = useState<Draft>({ title: '', intro: '' });
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    const controller = new AbortController();
    fetchAPI(endpoint + '?days=' + days, { signal: controller.signal }).then(data => {
      setBrief(data.brief);
    }).catch(() => {
      if (!controller.signal.aborted) setError('Impossible de charger le brief sectoriel.');
    });
    return () => controller.abort();
  }, [days]);

  useEffect(() => {
    const controller = new AbortController();
    fetchAPI(endpoint, { signal: controller.signal }).then(data => {
      setCampaign(data.campaign);
      setDraft(data.campaign || data.draft);
    }).catch(() => {
      if (!controller.signal.aborted) setError('Impossible de charger la campagne.');
    }).finally(() => {
      if (!controller.signal.aborted) setReady(true);
    });
    return () => controller.abort();
  }, []);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const button = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
    const intent = button?.value;
    const published = intent === 'publish' ? true : intent === 'pause' ? false : Boolean(campaign?.published);
    setBusy(true);
    setError('');
    setNotice('');
    try {
      const updated = await fetchAPI(endpoint, {
        method: 'PUT', body: JSON.stringify({ title: draft.title, intro: draft.intro, published }),
      });
      setCampaign(updated);
      setDraft({ title: updated.title, intro: updated.intro });
      setNotice(intent === 'publish' ? 'Diagnostic publié.' : intent === 'pause' ? 'Publication suspendue.' : 'Modifications enregistrées.');
    } catch {
      setError('La campagne n’a pas pu être enregistrée.');
    } finally {
      setBusy(false);
    }
  }

  async function qualify(id: string) {
    setBusy(true);
    setError('');
    try {
      await fetchAPI(endpoint + 'leads/' + id + '/', { method: 'PATCH' });
      const data = await fetchAPI(endpoint);
      setCampaign(data.campaign);
      setNotice('Demande qualifiée.');
    } catch {
      setError('Impossible de qualifier cette demande.');
    } finally {
      setBusy(false);
    }
  }

  const publicPath = campaign?.published ? '/diagnostic/' + campaign.id : null;
  async function copyLink() {
    if (!publicPath) return;
    try {
      await navigator.clipboard.writeText(new URL(publicPath, window.location.origin).href);
      setNotice('Lien copié.');
    } catch {
      setError('Ouvrez le diagnostic pour copier son adresse.');
    }
  }

  return (
    <div className="min-w-0 flex-1 overflow-y-auto px-5 py-6 md:px-9">
      <div className="mx-auto max-w-[1280px] space-y-6 pb-8">
        <header>
          <p className="text-sm font-semibold text-[#405CCE] dark:text-[#aebcff]">Hôtellerie · Kinshasa</p>
          <h1 className="mt-2 text-[34px] font-bold leading-tight">Analyse sectorielle</h1>
        </header>
        {error && <p role="alert" className="text-sm text-red-700 dark:text-red-300">{error}</p>}
        {notice && <p role="status" className="text-sm text-[#405CCE] dark:text-[#aebcff]">{notice}</p>}
        <div className="grid gap-6 xl:grid-cols-[1.05fr_1fr]">
          <section className={panel}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-[21px] font-semibold">Brief sectoriel</h2>
              <label className="flex items-center gap-2 text-sm">
                Période
                <select className={field} value={days} onChange={event => setDays(event.target.value)}>
                  {[30, 90, 180].map(day => <option key={day} value={day}>{day} jours</option>)}
                </select>
              </label>
            </div>
            {brief ? <>
              <p className="my-5 text-sm"><strong className="mr-2 text-[26px] text-[#405CCE] dark:text-[#aebcff]">{brief.company_count}</strong> entreprises dans Onbora</p>
              <h3 className="text-base font-semibold">Signaux sourcés</h3>
              {brief.signals.length ? <ul className="mt-3 space-y-4">
                {brief.signals.map(signal => <li key={signal.url + signal.title + signal.company}>
                  <a className="font-medium text-[#405CCE] underline dark:text-[#aebcff]" href={signal.url} target="_blank" rel="noreferrer">{signal.title}</a>
                  <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-300">{signal.company} · {signal.date_kind} le {new Intl.DateTimeFormat('fr', { timeZone: 'UTC' }).format(new Date(signal.date))}</p>
                </li>)}
              </ul> : <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-300">Aucun signal sourcé sur cette période.</p>}
              <h3 className="mt-6 text-base font-semibold">Besoins à confirmer</h3>
              <ul className="mt-2 list-inside list-disc space-y-1 text-sm">
                <li>Continuité des réservations et encaissements</li>
                <li>Couverture Wi-Fi des chambres et espaces communs</li>
                <li>Séparation du réseau clients et du réseau interne</li>
              </ul>
            </> : !error && <div className="mt-5"><SkeletonBox height={160} /></div>}
          </section>
          <section className={panel}>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <h2 className="text-[21px] font-semibold">Campagne inbound</h2>
              {ready && <span className="rounded-full bg-white px-3 py-1 text-sm dark:bg-[#242124]">{campaign?.published ? 'Publiée' : 'Brouillon'}</span>}
            </div>
            {!ready ? <div className="mt-5"><SkeletonBox height={160} /></div> : (
              <form className="mt-5 grid gap-4" onSubmit={save}>
                <label className="grid gap-2 text-sm">Titre public
                  <input className={field} required maxLength={120} value={draft.title} onChange={event => setDraft({ ...draft, title: event.target.value })} />
                </label>
                <label className="grid gap-2 text-sm">Introduction du diagnostic
                  <textarea className={field} rows={4} required maxLength={600} value={draft.intro} onChange={event => setDraft({ ...draft, intro: event.target.value })} />
                </label>
                <div className="flex flex-wrap gap-2">
                  <button className={action} name="intent" value={campaign?.published ? 'save' : 'publish'} disabled={busy}>{campaign?.published ? 'Enregistrer' : 'Publier le diagnostic'}</button>
                  <button className="min-h-11 rounded-xl px-3 text-sm font-semibold hover:bg-black/5 dark:hover:bg-white/5" name="intent" value={campaign?.published ? 'pause' : 'save'} disabled={busy}>{campaign?.published ? 'Suspendre' : 'Enregistrer le brouillon'}</button>
                </div>
                {publicPath && <div className="flex flex-wrap gap-4 text-sm font-semibold text-[#405CCE] dark:text-[#aebcff]">
                  <Link href={publicPath} target="_blank">Ouvrir le diagnostic</Link>
                  <button type="button" onClick={copyLink} className="inline-flex items-center gap-1"><Icons.Copy size={16} /> Copier le lien</button>
                </div>}
              </form>
            )}
          </section>
        </div>
        <section className={panel} id="demandes">
          <h2 className="text-[21px] font-semibold">Demandes de visite</h2>
          {campaign && <dl className="my-5 grid grid-cols-2 gap-3 md:grid-cols-4">
            {([['Diagnostics complétés', campaign.stats.diagnostics], ['Demandes reçues', campaign.stats.requests], ['Demandes qualifiées', campaign.stats.qualified], ['Ajouts au portefeuille', campaign.stats.portfolio]] as const).map(([label, count]) =>
              <div key={label} className="rounded-2xl bg-white p-4 dark:bg-[#242124]">
                <dt className="text-sm">{label}</dt>
                <dd className="mt-1 text-[26px] font-bold text-[#405CCE] dark:text-[#aebcff]">{count}</dd>
              </div>
            )}
          </dl>}
          {!campaign?.leads.length ? <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-300">Aucune demande reçue.</p> : (
            <ul className="mt-4 space-y-3">
              {campaign.leads.map(lead => <li key={lead.id} className="rounded-2xl bg-white p-4 dark:bg-[#242124]">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="text-base font-semibold">{lead.company}</h3>
                    <p className="mt-1 break-all text-sm">{lead.person} · <a href={'mailto:' + lead.email} className="underline">{lead.email}</a></p>
                    <time dateTime={lead.requested_at} className="mt-1 block text-sm text-zinc-600 dark:text-zinc-300">{new Intl.DateTimeFormat('fr', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(lead.requested_at))}</time>
                  </div>
                  {lead.qualified ? <span className="text-sm font-semibold">Qualifiée</span> :
                    <button className={action} type="button" disabled={busy} onClick={() => void qualify(lead.id)}>Marquer comme qualifiée</button>}
                </div>
                <details className="mt-4 text-sm">
                  <summary className="cursor-pointer font-medium">Voir les réponses</summary>
                  <dl className="mt-2 space-y-2">{Object.entries(campaign.questions).map(([key, question]) =>
                    <div key={key}><dt>{question}</dt><dd className="font-semibold">{labels[lead.answers[key]]}</dd></div>
                  )}</dl>
                </details>
              </li>)}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
