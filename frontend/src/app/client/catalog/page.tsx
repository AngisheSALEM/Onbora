'use client';

import Link from 'next/link';
import { useEffect, useState } from 'react';
import ProtectedRoute from '@/components/shared/ProtectedRoute';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import { fetchAPI } from '@/lib/api';

type Offer = { id: number; name: string; category: string; description: string; benefits: string };
const endpoint = '/api/catalog/services/';

function Catalog() {
  const [offers, setOffers] = useState<Offer[]>();
  const [selectedId, setSelectedId] = useState<number>();
  const [detail, setDetail] = useState<Offer>();
  const [error, setError] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    fetchAPI(endpoint, { signal: controller.signal }).then(setOffers).catch(() => {
      if (!controller.signal.aborted) setError('Le catalogue est indisponible.');
    });
    return () => controller.abort();
  }, []);
  useEffect(() => {
    if (!selectedId) return;
    const controller = new AbortController();
    fetchAPI(endpoint + selectedId + '/', { signal: controller.signal }).then(setDetail).catch(() => {
      if (!controller.signal.aborted) setError('Impossible de charger cette offre.');
    });
    return () => controller.abort();
  }, [selectedId]);

  return (
    <main className="min-h-screen bg-[#ECEAE5] px-5 py-8 text-zinc-900 dark:bg-[#242124] dark:text-white">
      <div className="mx-auto max-w-5xl">
        <Link href="/client" className="text-sm font-semibold text-[#405CCE] dark:text-[#aebcff]">Retour à mon espace</Link>
        <h1 className="my-5 text-[34px] font-bold">Catalogue des offres</h1>
        {error && <p role="alert" className="mb-4 text-red-700 dark:text-red-300">{error}</p>}
        {!offers && !error && <SkeletonBox height={180} />}
        {offers && <ul className="grid gap-3 sm:grid-cols-2">
          {offers.map(offer => <li key={offer.id} className="rounded-2xl bg-white p-5 dark:bg-[#2D2A2D]">
            <button type="button" aria-expanded={selectedId === offer.id} onClick={() => {
              setError('');
              setDetail(undefined);
              setSelectedId(selectedId === offer.id ? undefined : offer.id);
            }} className="w-full text-left font-semibold text-[#405CCE] dark:text-[#aebcff]">{offer.name}</button>
            {selectedId === offer.id && (detail?.id === offer.id ? <div className="mt-3 space-y-2 text-sm">
              <p>{detail.description}</p>{detail.benefits && <p>{detail.benefits}</p>}
            </div> : !error && <div className="mt-3"><SkeletonBox height={42} /></div>)}
          </li>)}
        </ul>}
      </div>
    </main>
  );
}

export default function ClientCatalogPage() {
  return <ProtectedRoute allowedRoles={['CLIENT_B2B']}><Catalog /></ProtectedRoute>;
}
