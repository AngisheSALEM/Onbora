'use client';

import { useState, type FormEvent } from 'react';
import { fetchAPI } from '@/lib/api';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';

export default function PilotFeedbackForm({ accounts }: { accounts: { id: number; name: string }[] }) {
  const [busy, setBusy] = useState(false);
  const [disposition, setDisposition] = useState('accepted');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const field = 'min-h-11 w-full rounded-2xl bg-[#F6F5F2] px-4 text-[14px] outline-none focus-visible:outline-2 focus-visible:outline-[#4F6CE8] dark:bg-[#242124]';
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true); setMessage(''); setError('');
    try {
      await fetchAPI('/api/kam/intelligence/feedback/', { method: 'POST', body: JSON.stringify({
        enterprise_id: Number(form.get('enterprise')), usefulness: Number(form.get('usefulness')), disposition,
        preparation_seconds: form.get('duration') ? Number(form.get('duration')) : null,
        ...(disposition !== 'accepted' ? { reason_code: form.get('reason') } : {}),
      }) });
      setMessage('Votre avis est enregistré.');
    } catch { setError('L’avis n’a pas été enregistré. Vérifiez les champs et réessayez.'); }
    finally { setBusy(false); }
  };
  return <form onSubmit={submit} className="space-y-4 rounded-[26px] bg-white p-5 dark:bg-[#2F2C30]" aria-busy={busy}>
    <h2 className="text-[21px] font-semibold">Votre retour sur ce suivi</h2>
    <div className="grid gap-4 md:grid-cols-2">
      <label className="grid gap-2 text-[13px]">Compte<select name="enterprise" required className={field}>
        {accounts.map(account => <option key={account.id} value={account.id}>{account.name}</option>)}
      </select></label>
      <label className="grid gap-2 text-[13px]">Utilité du suivi<select name="usefulness" required defaultValue="" className={field}>
        <option value="" disabled>Choisir une appréciation</option>
        {[1, 2, 3, 4, 5].map(value => <option key={value} value={value}>{value} / 5</option>)}
      </select></label>
      <label className="grid gap-2 text-[13px]">Temps de préparation, en secondes (facultatif)
        <input name="duration" type="number" min={0} max={86400} step={1} className={field} />
      </label>
      <label className="grid gap-2 text-[13px]">Décision après lecture<select value={disposition} onChange={event => setDisposition(event.target.value)} className={field}>
        <option value="accepted">Informations utilisables</option><option value="corrected">Informations corrigées</option><option value="rejected">Informations écartées</option>
      </select></label>
      {disposition !== 'accepted' && <label className="grid gap-2 text-[13px]">Motif<select name="reason" required defaultValue="" className={field}>
        <option value="" disabled>Choisir un motif</option><option value="missing_evidence">Preuve manquante</option>
        <option value="wrong_attribution">Mauvaise attribution</option><option value="obsolete">Information dépassée</option>
        <option value="irrelevant">Information non pertinente</option><option value="other">Autre motif</option>
      </select></label>}
    </div>
    {busy && <SkeletonBox height={21} />}
    {message && <p role="status" className="text-[14px]">{message}</p>}
    {error && <p role="alert" className="text-[14px]">{error}</p>}
    <button type="submit" disabled={busy} className="min-h-11 rounded-full bg-[#4F6CE8] px-5 text-[14px] text-white disabled:opacity-50">Enregistrer mon avis</button>
  </form>;
}
