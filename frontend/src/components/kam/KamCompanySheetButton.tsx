'use client';

import { useState } from 'react';
import { Icons } from '@/components/shared/Icons';
import { downloadBlobAPI } from '@/lib/api';

export default function KamCompanySheetButton({ id, name }: { id: string; name: string }) {
  const [pending, setPending] = useState(false);
  const [failed, setFailed] = useState(false);

  async function download() {
    setPending(true);
    setFailed(false);
    const slug = name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
      .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 90);
    try {
      await downloadBlobAPI(`/api/kam/feed/${encodeURIComponent(id)}/company-sheet/`, `fiche-${slug || 'entreprise'}.pdf`);
    } catch {
      setFailed(true);
    } finally {
      setPending(false);
    }
  }

  return (
    <div>
      <button type="button" onClick={download} disabled={pending}
        className="inline-flex min-h-11 items-center gap-2 rounded-lg px-3 text-sm font-semibold text-[#405CCE] hover:bg-[#4F6CE8]/10 focus-visible:outline-2 dark:text-[#aebcff] disabled:opacity-60">
        <Icons.Download size={16} aria-hidden="true" />
        {pending ? 'Préparation du PDF…' : 'Télécharger la fiche d’entreprise'}
      </button>
      {failed && <p role="alert" className="text-sm text-red-700 dark:text-red-300">Téléchargement indisponible. Réessayez.</p>}
    </div>
  );
}
