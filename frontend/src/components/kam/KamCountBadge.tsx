export default function KamCountBadge({ count, className = '' }: { count: number; className?: string }) {
  if (count < 1) return null;

  return (
    <span aria-hidden="true" className={`inline-flex h-5 min-w-5 shrink-0 items-center justify-center rounded-[4px] bg-kam-alert-pink px-1 text-xs leading-none font-bold text-[#141317] tabular-nums ${className}`}>
      {count > 99 ? '+99' : count}
    </span>
  );
}
