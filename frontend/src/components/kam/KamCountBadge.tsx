export default function KamCountBadge({ count, circular = false, className = '' }: { count: number; circular?: boolean; className?: string }) {
  if (count < 1) return null;

  return (
    <span aria-hidden="true" className={`inline-flex shrink-0 items-center justify-center bg-kam-alert-pink text-xs leading-none font-bold text-[#141317] tabular-nums ${circular ? 'size-7 rounded-full' : 'h-5 min-w-5 rounded-[4px] px-1'} ${className}`}>
      {count > 99 ? '+99' : count}
    </span>
  );
}
