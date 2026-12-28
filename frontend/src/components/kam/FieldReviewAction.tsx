"use client";
import { useState } from 'react';
import { fetchAPI } from '@/lib/api';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import FieldReviewEditor, { type FieldReview, type ReviewSelection } from './FieldReviewEditor';

export default function FieldReviewAction({ reviewId }: { reviewId: string }) {
  const [review, setReview] = useState<FieldReview | null>(null);
  const [selection, setSelection] = useState<ReviewSelection | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const load = async () => {
    setBusy(true); setError('');
    try {
      const data: FieldReview = await fetchAPI(`/api/ai/field-reviews/${reviewId}/`);
      setReview(data); setDone(data.state !== 'pending');
      setSelection({ revision: data.revision, expected_version: data.base_version, proposed: data.changes, reviewed_events: [], authorize_exchange: false });
    } catch { setError('La revue est indisponible. Vérifiez votre accès ou actualisez les sources, puis réessayez.'); }
    finally { setBusy(false); }
  };
  const validate = async () => {
    if (!selection) return;
    setBusy(true); setError('');
    try { await fetchAPI(`/api/ai/field-reviews/${reviewId}/validate/`, { method: 'POST', body: JSON.stringify(selection) }); setDone(true); }
    catch (error: unknown) { setError(error instanceof Error ? error.message + ' Vos corrections sont conservées.' : 'Validation impossible. Actualisez le diff et réessayez.'); }
    finally { setBusy(false); }
  };
  return <div className="my-4 space-y-4">
    {error && <p role="alert" className="text-[14px]">{error}</p>}
    {busy ? <SkeletonBox className="h-24 w-full" /> : done ? <p role="status" className="text-[14px]">Revue enregistrée. Le dossier de référence indique les informations publiées et la décision courante.</p> : review && selection ? <>
      <FieldReviewEditor review={review} selection={selection} onReview={setReview} onChange={setSelection} />
      <button className="min-h-11 rounded-full bg-[#4F6CE8] px-6 py-3 text-[14px] text-white" onClick={validate}>Valider les modifications conservées</button>
    </> : <button className="min-h-11 rounded-full bg-[#4F6CE8] px-6 py-3 text-[14px] text-white" onClick={load}>Relire les informations du dossier</button>}
  </div>;
}
