import { Icons } from '@/components/shared/Icons';
import type { KamLeadQualification } from './kamTypes';

export const qualificationBadges = {
  qualified: {
    label: 'Besoin qualifié',
    icon: Icons.CheckCircle,
    colors: 'bg-[#DDF4E8] text-[#14533C] dark:bg-[#244739] dark:text-[#BBF0D6]',
  },
  incomplete: {
    label: 'Infos à compléter',
    icon: Icons.FileText,
    colors: 'bg-[#E9EEFF] text-[#2D46B5] dark:bg-[#252F56] dark:text-[#D4DFFF]',
  },
  to_qualify: {
    label: 'À qualifier',
    icon: Icons.Search,
    colors: 'bg-[#F0E7FA] text-[#613684] dark:bg-[#452C58] dark:text-[#EBD3FE]',
  },
} satisfies Record<KamLeadQualification, { label: string; icon: typeof Icons.CheckCircle; colors: string }>;

export default function KamLeadQualificationBadge({ status, decorative = false }: {
  status: KamLeadQualification;
  decorative?: boolean;
}) {
  const { colors, label, icon: Icon } = qualificationBadges[status];

  return (
    <span
      title={decorative ? undefined : label}
      aria-hidden={decorative || undefined}
      className={`inline-flex size-8 shrink-0 items-center justify-center rounded-full ${colors}`}
    >
      <Icon size={16} aria-hidden="true" />
      {!decorative && <span className="sr-only">{label}</span>}
    </span>
  );
}
