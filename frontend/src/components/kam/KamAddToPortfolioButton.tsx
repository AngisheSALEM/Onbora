"use client";

import type { MouseEventHandler } from 'react';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';

export default function KamAddToPortfolioButton({ pending, onClick }: {
  pending: boolean;
  onClick: MouseEventHandler<HTMLButtonElement>;
}) {
  const label = pending ? 'Ajout en cours' : 'Ajouter au portefeuille';

  return (
    <button
      type="button"
      onClick={onClick}
      disabled={pending}
      aria-label={label}
      aria-busy={pending}
      title={label}
      className="inline-flex size-11 shrink-0 cursor-pointer items-center justify-center rounded-full bg-black text-white hover:bg-zinc-800 dark:hover:bg-zinc-900 disabled:cursor-wait disabled:opacity-75 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#4F6CE8]"
    >
      {pending ? <SkeletonBox width={16} height={16} rounded="rounded-full" /> : <Icons.UserPlus size={20} aria-hidden="true" />}
    </button>
  );
}
