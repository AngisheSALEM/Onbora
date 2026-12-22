'use client';

import { FormEvent, useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Logo from '@/components/shared/Logo';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { fetchAPI } from '@/lib/api';

type PublicCampaign = {
  title: string; intro: string; options: Record<string, string>;
  questions: { key: string; label: string }[];
};
type Diagnostic = { diagnostic_id: string; recommendations: string[] };
const control = 'rounded-xl bg-[#ECEAE5] px-4 py-3 dark:bg-[#242124] focus-visible:outline-2 focus-visible:outline-[#405CCE]';
const action = 'min-h-11 rounded-xl bg-[#405CCE] px-5 py-2 font-semibold text-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#405CCE] disabled:opacity-50';

export default function PublicDiagnosticPage() {
  const { campaignId } = useParams<{ campaignId: string }>();
  const endpoint = '/api/kam/inbound/public/' + encodeURIComponent(campaignId) + '/';
  const [campaign, setCampaign] = useState<PublicCampaign>();
  const [result, setResult] = useState<Diagnostic>();
  const [error, setError] = useState('');
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetchAPI(endpoint, { signal: controller.signal }).then(setCampaign).catch(() => {
      if (!controller.signal.aborted) setError('Ce diagnostic est indisponible.');
    });
    return () => controller.abort();
  }, [endpoint]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setError('');
    setBusy(true);
    try {
      if (result) {
        await fetchAPI(endpoint + 'visit/', { method: 'POST', body: JSON.stringify({
          diagnostic_id: result.diagnostic_id, company: form.get('company'),
          person: form.get('person'), email: form.get('email'), consent: form.has('consent'),
        }) });
        setSent(true);
      } else {
        const answers = Object.fromEntries(form);
        setResult(await fetchAPI(endpoint, { method: 'POST', body: JSON.stringify({ answers }) }));
      }
    } catch {
      setError('L’envoi a échoué. Vérifiez les informations et réessayez.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#ECEAE5] px-5 py-10 text-zinc-900 dark:bg-[#242124] dark:text-white">
      <div className="mx-auto max-w-3xl">
        <Logo />
        <article className="mt-7 rounded-[26px] bg-[#F6F5F2] p-6 dark:bg-[#2D2A2D] md:p-10">
          {error && <p className="mb-4 text-red-700 dark:text-red-300" role="alert">{error}</p>}
          {!campaign ? !error && <SkeletonBox height={220} /> : <>
            <p className="mb-2 text-sm font-semibold text-[#405CCE] dark:text-[#aebcff]">Hôtellerie · Kinshasa</p>
            <h1 className="text-[34px] font-bold leading-tight">{campaign.title}</h1>
            <p className="mt-3 leading-relaxed text-zinc-700 dark:text-zinc-200">{campaign.intro}</p>
            {result ? <>
              <section className="mt-7 rounded-2xl bg-white p-5 dark:bg-[#242124]" aria-live="polite">
                <h2 className="text-[21px] font-semibold">Vos priorités</h2>
                <ul className="mt-3 list-outside list-disc space-y-2 pl-5">{result.recommendations.map(tip => <li key={tip}>{tip}</li>)}</ul>
              </section>
              {sent ? <p className="mt-6 font-semibold" role="status">Votre demande de visite a été envoyée. Un conseiller vous contactera pour convenir d’une date.</p> : (
                <form key="visit" onSubmit={submit} className="mt-7 grid gap-4">
                  <h2 className="text-[21px] font-semibold">Demander une visite sur site</h2>
                  <label className="grid gap-2">Établissement<input className={control} name="company" autoComplete="organization" maxLength={100} required /></label>
                  <label className="grid gap-2">Votre nom<input className={control} name="person" autoComplete="name" maxLength={120} required /></label>
                  <label className="grid gap-2">E-mail professionnel<input className={control} type="email" name="email" autoComplete="email" maxLength={254} required /></label>
                  <label className="flex items-start gap-3 text-sm"><input className="mt-1 size-4 accent-[#405CCE]" type="checkbox" name="consent" required /> J’accepte d’être recontacté par Onbora au sujet de cette visite et de transmettre mes réponses au conseiller.</label>
                  <button className={action + ' justify-self-start'} type="submit" disabled={busy}>Envoyer la demande</button>
                </form>
              )}
            </> : (
              <form key="diagnostic" className="mt-7 space-y-5" onSubmit={submit}>
                {campaign.questions.map(question => (
                  <fieldset key={question.key} className="min-w-0">
                    <legend className="mb-2 font-medium">{question.label}</legend>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(campaign.options).map(([value, label]) => (
                        <label className={control + ' flex items-center gap-2 text-sm'} key={value}>
                          <input type="radio" name={question.key} value={value} required className="accent-[#405CCE]" /> {label}
                        </label>
                      ))}
                    </div>
                  </fieldset>
                ))}
                <button className={action} type="submit" disabled={busy}>Voir mes priorités</button>
              </form>
            )}
          </>}
        </article>
      </div>
    </main>
  );
}
