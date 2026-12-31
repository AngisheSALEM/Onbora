'use client';
import { useEffect, useState } from 'react';
import { fetchAPI } from '@/lib/api';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { CanonicalBundleView } from './CanonicalBundleView';
import { CoreCard, DecisionCard, ServicesCard, SignalsCard, InformationCard, TrackingCard, surface } from './CoreAccountCards';
import FieldReviewAction from './FieldReviewAction';
import { frenchDate, type CoreAccountDetail } from './coreWorkspaceTypes';

const reviewStates: Record<string, string> = { validated: 'Validé', pending: 'À relire' };

/** `summary`: cards for a quick decision. `evidence`: references, offers and field reviews. The account page shows one per tab. */
export default function CoreAccountDetails({ accountId, section = 'all' }: { accountId: number; section?: 'summary' | 'evidence' | 'all' }) {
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
    {section !== 'evidence' && <>
    <TrackingCard tracking={data.tracking} action={data.next_action} />
    {data.public_information.length > 0 && <SignalsCard data={data} />}
    <InformationCard data={data} />
    <ServicesCard data={data} />
    </>}
    {section !== 'summary' && <>
      <DecisionCard data={data} />
      <CanonicalBundleView bundle={data.account} shownFields={data.information.map(item => item.field)}
        shownIds={[...data.information.flatMap(item => item.record_id ?? []), ...data.installed_services.map(service => service.id)]} />
      <CoreCard title="Validation terrain" hint="Les déclarations sont relues avant de modifier la qualification.">
        {!data.reviews.length ? <p className="text-[14px]">Aucun compte rendu à relire. Ajoutez les observations de votre prochaine visite.</p>
          : data.reviews.map(review => <div key={review.id} className="mb-4 last:mb-0">
            <p className="text-[14px]">{frenchDate(review.created_at)} · {reviewStates[review.state] ?? 'Revue terminée'}</p>
            {review.state === 'pending' && <FieldReviewAction reviewId={review.id} />}
          </div>)}
      </CoreCard>
    </>}
  </div>;
}
