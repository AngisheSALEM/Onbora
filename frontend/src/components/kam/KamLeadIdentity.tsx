"use client";

import { useState, type ReactNode } from 'react';
import Image from 'next/image';
import { Icons } from '@/components/shared/Icons';
import type { KamLeadContact } from './kamTypes';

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
  contacts?: KamLeadContact[];
  address?: string;
  detail?: boolean;
  qualificationBadge?: ReactNode;
}

export default function KamLeadIdentity({ name, location, website, sector, photo, contacts = [], address, detail, qualificationBadge }: KamLeadIdentityProps) {
  const [failedPhoto, setFailedPhoto] = useState<string | null>(null);
  const site = publicWebsite(website);
  const term = 'text-golden-eyebrow font-medium text-zinc-600 dark:text-zinc-400';
  const description = 'break-words text-golden-body-sm text-zinc-800 dark:text-zinc-200';

  return (
    <div className="grid grid-cols-1 items-start gap-5 sm:grid-cols-[192px_minmax(0,1fr)] sm:gap-8">
      <div className="relative aspect-square w-full max-w-48 overflow-hidden rounded-lg bg-[#E4E1DB] dark:bg-[#363336]">
        {photo && failedPhoto !== photo ? (
          <Image src={photo} alt={`Visuel de ${name}`} fill sizes="192px" unoptimized className="object-cover" onError={() => setFailedPhoto(photo)} />
        ) : (
          <div className="flex h-full flex-col items-center justify-center gap-2 bg-background p-3 text-[color:var(--kam-muted,var(--foreground))]">
            <Image
              src="/illustrations/kam/lead-placeholder.webp"
              alt=""
              width={384}
              height={384}
              className="h-auto w-full max-w-32 rounded-md saturate-75"
              unoptimized
            />
            <span className="text-center text-golden-subhead">Photo non disponible</span>
          </div>
        )}
      </div>
      <div className="min-w-0 space-y-3">
        {detail ? (
          <h1 className="break-words text-golden-title font-semibold tracking-tight text-foreground sm:text-golden-large-title">{name}</h1>
        ) : (
          <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
            <dl className="min-w-0">
              <dt className={term}>Nom de l’entreprise</dt>
              <dd className="break-words text-golden-headline font-semibold text-foreground">{name}</dd>
            </dl>
            {qualificationBadge}
          </div>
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
              {contacts.length ? (
                <ul className="space-y-1">
                  {contacts.map(({ kind, value, source_url }) => {
                    const source = publicWebsite(source_url);
                    const href = kind === 'email' ? `mailto:${encodeURIComponent(value).replace('%40', '@')}`
                      : `tel:${value.replace(/[^+0-9]/g, '')}`;
                    return (
                      <li key={kind} className="flex flex-wrap items-center gap-x-2">
                        <a href={href} className="underline underline-offset-4 focus-visible:outline-2">
                          {value}
                        </a>
                        {source && (
                          <a href={source.href} target="_blank" rel="noopener noreferrer" aria-label={`Source · ${value}`} className="inline-flex items-center gap-1 text-golden-subhead underline underline-offset-4 focus-visible:outline-2">
                            Source <Icons.ExternalLink size={12} aria-hidden="true" />
                          </a>
                        )}
                      </li>
                    );
                  })}
                </ul>
              ) : 'Contact professionnel à rechercher'}
            </dd>
          </div>
          {(site || detail) && (
            <div>
              <dt className={term}>Site web</dt>
              <dd className={description}>
                {site ? <a href={site.href} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 underline underline-offset-4 focus-visible:outline-2">
                  {site.hostname.replace(/^www\./, '')}<Icons.ExternalLink size={13} aria-hidden="true" />
                </a> : 'Site officiel à vérifier'}
              </dd>
            </div>
          )}
          <div>
            <dt className={term}>Secteur d’activité</dt>
            <dd className={description}>{sector || 'Non renseigné'}</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}
