"use client";

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Icons } from './Icons';

export default function CoreNavigationEntry({ space, collapsed = false }: { space: string; collapsed?: boolean }) {
  const href = `/${space}/core`;
  const active = usePathname() === href;
  return <Link href={href} aria-current={active ? 'page' : undefined} aria-label="Intelligence commerciale" title={collapsed ? 'Intelligence commerciale' : undefined}
    className={`flex min-h-11 items-center gap-3.5 rounded-2xl p-3.5 text-xs font-semibold transition-colors ${collapsed ? 'justify-center' : ''} ${active
      ? 'bg-primary-blue text-white' : 'text-zinc-600 hover:bg-[#E4E1DB]/60 hover:text-zinc-900 dark:text-[#A1A1AA] dark:hover:bg-[#363336]/60 dark:hover:text-white'}`}>
    <Icons.FileText size={18} className="shrink-0" />{!collapsed && <span>Intelligence commerciale</span>}
  </Link>;
}
