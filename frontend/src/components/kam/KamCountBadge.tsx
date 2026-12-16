export default function KamCountBadge({ count, circular = false, className = '' }: { count: number; circular?: boolean; className?: string }) {
  if (count < 1) return null;

  return (
    <span aria-hidden="true" className={`inline-flex shrink-0 items-center justify-center bg-kam-alert-pink leading-none font-bold text-[#141317] tabular-nums ${circular ? 'size-6 rounded-full text-[10px]' : 'h-5 min-w-5 rounded-[4px] px-1 text-xs dark:bg-kam-alert-pink-deep dark:text-white'} ${className}`}>
      {count > 99 ? '+99' : count}
    </span>
  );
}
