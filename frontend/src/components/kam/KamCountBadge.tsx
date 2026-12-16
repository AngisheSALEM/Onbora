export default function KamCountBadge({ count, circular = false, className = '' }: { count: number; circular?: boolean; className?: string }) {
  if (count < 1) return null;

  return (
    <span aria-hidden="true" className={`inline-flex shrink-0 items-center justify-center bg-kam-alert-pink leading-none font-bold text-[#141317] dark:bg-kam-alert-pink-deep dark:text-white tabular-nums ${circular ? 'size-6 rounded-full text-[10px]' : 'h-5 min-w-5 rounded-[4px] px-1 text-xs'} ${className}`}>
      {count > 99 ? '+99' : count}
    </span>
  );
}
