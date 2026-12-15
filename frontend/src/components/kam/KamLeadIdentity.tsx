"use client";

import { useState } from 'react';
import Image from 'next/image';
import { Icons } from '@/components/shared/Icons';

export function publicWebsite(value: string) {
  if (!value.trim()) return null;
  try {
    const url = new URL(/^https?:\/\//i.test(value) ? value : `https://${value}`);
    return ['http:', 'https:'].includes(url.protocol) && !url.username && !url.password ? url : null;
  } catch {
    return null;
  }
}

interface KamLeadIdentityProps {
  name: string;
  location: string;
  website: string;
  sector: string;
  photo?: string;
  address?: string;
  detail?: boolean;
}

export default function KamLeadIdentity({ name, location, website, sector, photo, address, detail }: KamLeadIdentityProps) {
  const [failedPhoto, setFailedPhoto] = useState<string | null>(null);
  const contact = publicWebsite(website);
  const term = 'text-golden-eyebrow font-medium text-zinc-600 dark:text-zinc-400';
  const description = 'break-words text-golden-body-sm text-zinc-800 dark:text-zinc-200';

  return (
    <div className="grid grid-cols-1 items-start gap-5 sm:grid-cols-[192px_minmax(0,1fr)] sm:gap-8">
      <div className="relative aspect-square w-full max-w-48 overflow-hidden rounded-lg bg-[#E4E1DB] dark:bg-[#363336]">
        {photo && failedPhoto !== photo ? (
          <Image src={photo} alt={`Visuel de ${name}`} fill sizes="192px" unoptimized className="object-cover" onError={() => setFailedPhoto(photo)} />
        ) : (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-zinc-600 dark:text-zinc-400">
            <Icons.Building size={36} aria-hidden="true" />
            <span className="text-golden-subhead">Photo non disponible</span>
          </div>
        )}
      </div>
      <div className="min-w-0 space-y-3">
        {detail ? (
          <h1 className="break-words text-golden-title font-semibold tracking-tight text-foreground sm:text-golden-large-title">{name}</h1>
        ) : (
          <dl>
            <dt className={term}>Nom de l’entreprise</dt>
            <dd className="break-words text-golden-headline font-semibold text-foreground">{name}</dd>
          </dl>
        )}
        <dl className="space-y-3">
          <div>
            <dt className={term}>Localisation</dt>
            <dd className={description}>{location || 'Non renseignée'}</dd>
          </div>
          {address && address !== location && (
            <div>
              <dt className={term}>Adresse</dt>
              <dd className={description}>{address}</dd>
            </div>
          )}
          <div>
            <dt className={term}>Contact</dt>
            <dd className={description}>
              {contact ? (
                <a href={contact.href} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 underline underline-offset-4 focus-visible:outline-2">
                  {contact.hostname.replace(/^www\./, '')}<Icons.ExternalLink size={13} aria-hidden="true" />
                </a>
              ) : 'Non renseigné'}
            </dd>
          </div>
          <div>
            <dt className={term}>Secteur d’activité</dt>
            <dd className={description}>{sector || 'Non renseigné'}</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
