"use client";

import React from 'react';
import Link from 'next/link';
import { Icons } from '@/components/shared/Icons';
import { SkeletonBox } from '@/components/shared/SkeletonLoader';
import type { B2BNewsItem } from './kamTypes';
import KamLeadIdentity from './KamLeadIdentity';
import KamAddToPortfolioButton from './KamAddToPortfolioButton';

interface KamNewLeadCardProps {
  item: B2BNewsItem;
  publishedLabel: string;
  converting: boolean;
  onOpen: () => void;
  onSave: (event: React.MouseEvent) => void;
  onConvert: (event: React.MouseEvent) => void;
}

const qualificationBadges = {
  qualified: {
    label: 'Besoin qualifié',
    icon: Icons.CheckCircle,
    colors: 'bg-[#E9EEFF] text-[#2D46B5] dark:bg-[#252F56] dark:text-[#D4DFFF]',
  },
  incomplete: {
    label: 'Infos à compléter',
    icon: Icons.FileText,
    colors: 'bg-[#EAE7E1] text-[#494643] dark:bg-[#464149] dark:text-[#E4DFE6]',
  },
  to_qualify: {
    label: 'À qualifier',
    icon: Icons.Search,
    colors: 'bg-background text-zinc-600 dark:text-zinc-300',
  },
};

export default function KamNewLeadCard({ item, publishedLabel, converting, onOpen, onSave, onConvert }: KamNewLeadCardProps) {
  const badge = qualificationBadges[item.lead_qualification_status ?? 'to_qualify'];
  const name = item.discovered_company_name || item.enterprise_name || 'Entreprise';
  const headline = (item.title || '').replace(/^\[.*?\]\s*/, '').trim();

  return (
    <article className="rounded-xl bg-[#F6F5F2] dark:bg-[#2D2A2D] p-5 sm:p-6 space-y-6">
      <KamLeadIdentity
        name={name}
        location={item.discovered_location || item.enterprise_location || ''}
        website={item.discovered_website || ''}
        sector={item.discovered_sector || item.enterprise_sector || ''}
        photo={item.company_photo_url}
        contacts={item.contacts}
        qualificationBadge={(
          <span className={`inline-flex w-fit shrink-0 items-center gap-1.5 rounded-full px-3 py-1 text-golden-subhead font-semibold ${badge.colors}`}>
            <badge.icon size={14} aria-hidden="true" />
            {badge.label}
          </span>
        )}
      />

      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 text-[13px] leading-[21px] text-zinc-500 dark:text-zinc-400">
          <span>{item.lead_basis || (item.is_profile_entry ? 'Activité à qualifier' : 'Signal repéré')}</span>
          {!item.is_profile_entry && <time dateTime={item.published_at}>{publishedLabel}</time>}
        </div>
        <h2 className="text-[21px] leading-[27px] font-semibold text-zinc-900 dark:text-white break-words">
          <button type="button" onClick={onOpen} className="text-left cursor-pointer hover:text-[#4F6CE8] focus-visible:outline-2 focus-visible:outline-[#4F6CE8]">{headline}</button>
        </h2>
        {item.summary !== headline && <p className="text-[16px] leading-[26px] text-zinc-600 dark:text-zinc-300 break-words">{item.summary}</p>}
        {Boolean(item.lead_offer_names?.length) && (
          <p className="text-golden-body-sm text-zinc-700 dark:text-zinc-200">
            <strong>Offres à explorer</strong> · {item.lead_offer_names?.join(' · ')}
          </p>
        )}

      </div>

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            onClick={onOpen}
            className="inline-flex min-h-11 cursor-pointer items-center gap-2 rounded-lg bg-[#4F6CE8] px-4 text-golden-body-sm font-semibold text-white hover:bg-[#3E5AC8] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#4F6CE8]"
          >
            Détail <Icons.ArrowRight size={16} aria-hidden="true" />
          </button>
          {item.is_converted_to_portfolio ? (
            <>
              <span className="inline-flex items-center gap-2 text-golden-subhead text-zinc-600 dark:text-zinc-300"><Icons.CheckCircle size={16} aria-hidden="true" />Ajouté au portefeuille</span>
              {item.enterprise && <Link href={`/kam/briefing?id=account-${item.enterprise}&tab=compare`} className="text-golden-body-sm font-semibold text-[#4F6CE8]">Comparer</Link>}
            </>
          ) : (
            <KamAddToPortfolioButton pending={converting} onClick={onConvert} />
          )}
        </div>
        <div className="flex items-center gap-3">
          {item.source_url && <a href={item.source_url} target="_blank" rel="noopener noreferrer" className="inline-flex min-h-11 items-center gap-1 text-[13px] leading-[21px] text-zinc-500 dark:text-zinc-400 hover:text-[#4F6CE8]">Source<Icons.ExternalLink size={13} /></a>}
          <button type="button" onClick={onSave} aria-pressed={item.is_saved} aria-label={item.is_saved ? `Retirer ${name} des favoris` : `Enregistrer ${name} en favori`} className="flex size-11 items-center justify-center rounded-lg text-zinc-500 hover:bg-black/5 dark:hover:bg-white/5 cursor-pointer focus-visible:outline-2 focus-visible:outline-[#4F6CE8]">
            <Icons.Bookmark size={18} className={item.is_saved ? 'fill-[#4F6CE8] text-[#4F6CE8]' : ''} />
          </button>
        </div>
      </div>
    </article>
  );
}

export function KamNewLeadCardSkeleton() {
  return (
    <div role="status" aria-label="Chargement des nouveaux leads" className="space-y-4">
      {[0, 1, 2].map((index) => (
        <div key={index} className="rounded-xl bg-[#F6F5F2] dark:bg-[#2D2A2D] p-5 sm:p-6 space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-[192px_minmax(0,1fr)] gap-6 sm:gap-8">
            <SkeletonBox className="aspect-square w-full max-w-48" rounded="rounded-lg" />
            <div className="space-y-4">{[80, 55, 65, 45].map((width) => <SkeletonBox key={width} width={`${width}%`} height={32} />)}</div>
          </div>
          <SkeletonBox width="75%" height={24} />
          <SkeletonBox height={64} />
          <div className="flex items-center gap-3">
            <SkeletonBox width={92} height={44} rounded="rounded-lg" />
            <SkeletonBox width={44} height={44} rounded="rounded-full" />
          </div>
        </div>
      ))}
    </div>
  );
}
