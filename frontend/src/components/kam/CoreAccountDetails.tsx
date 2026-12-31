'use client';
import { useEffect, useState } from 'react';
import { fetchAPI } from '@/lib/api';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { CanonicalBundleView } from './CanonicalBundleView';
import { CoreCard, DecisionCard, ProfileCard, PublicInformationCard, QualificationCard, TrackingCard, surface } from './CoreAccountCards';
import FieldReviewAction from './FieldReviewAction';
import { frenchDate, type CoreAccountDetail } from './coreWorkspaceTypes';

const reviewStates: Record<string, string> = { validated: 'Validé', pending: 'À relire' };

/** `compact` keeps the cards needed for a quick decision (modals); the full dossier adds references and history. */
export default function CoreAccountDetails({ accountId, compact = false }: { accountId: number; compact?: boolean }) {
  const [data, setData] = useState<CoreAccountDetail | null>(null);
  const [error, setError] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const abort = new AbortController();
    fetchAPI(`/api/ai/workspace/${accountId}/`, { signal: abort.signal })
      .then((value: CoreAccountDetail) => { if (!abort.signal.aborted) setData(value); })
      .catch(() => { if (!abort.signal.aborted) setError(true); });
    return () => abort.abort();
  }, [accountId, revision]);

  if (error) return <div role="alert" className={surface}>
    <p className="text-[14px] leading-[23px]">Le dossier ne peut pas être consulté. Vérifiez votre accès au compte, puis réessayez.</p>
    <button className="mt-3 min-h-11 rounded-full bg-[#4F6CE8] px-5 text-[14px] text-white" onClick={() => { setError(false); setRevision(value => value + 1); }}>Réessayer</button>
  </div>;
  if (!data) return <div aria-busy="true" aria-label="Chargement du dossier" className="space-y-4"><SkeletonBox height={220} /><SkeletonBox height={260} /></div>;

  return <div className="space-y-4 select-text">
    <TrackingCard tracking={data.tracking} action={data.next_action} />
    <div className={compact ? 'space-y-4' : 'grid items-start gap-4 2xl:grid-cols-2'}>
      <QualificationCard data={data} />
      <ProfileCard data={data} />
    </div>
    {(!compact || data.public_information.length > 0) && <PublicInformationCard data={data} />}
    {!compact && <>
      <DecisionCard data={data} />
      <CanonicalBundleView bundle={data.account} />
      <CoreCard title="Validation terrain" hint="Les déclarations sont relues avant de modifier la qualification.">
        {!data.reviews.length ? <p className="text-[14px]">Aucun compte rendu à relire. Ajoutez les observations de votre prochaine visite.</p>
          : data.reviews.map(review => <div key={review.id} className="mb-4 last:mb-0">
            <p className="text-[14px]">{frenchDate(review.created_at)} · {reviewStates[review.state] ?? 'Revue terminée'}</p>
            {review.state === 'pending' && <FieldReviewAction reviewId={review.id} />}
          </div>)}
      </CoreCard>
      <CoreCard title="Historique commercial" hint={data.collection.enabled ? 'Suivi des propositions et de leurs issues.' : 'Le suivi dans la durée attend son activation.'}>
        <p className="text-[14px]">{data.collection.observations} observation(s), dont {data.collection.mature_observations} à maturité.</p>
        <p className="mt-2 text-[13px] text-zinc-500 dark:text-zinc-400">Probabilité de conversion : non disponible.</p>
      </CoreCard>
    </>}
  </div>;
}
