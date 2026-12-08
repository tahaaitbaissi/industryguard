import { cn } from '@/lib/utils';

export function SkeletonRows({ rows = 5, className }: { rows?: number; className?: string }) {
  return (
    <div className={cn('divide-y divide-line-subtle', className)} aria-hidden="true">
      {Array.from({ length: rows }).map((_, index) => (
        <div key={index} className="flex h-row items-center gap-4 px-3">
          <span className="h-2 w-16 rounded-sm bg-surface-elevated" />
          <span className="h-2 flex-1 rounded-sm bg-surface-elevated" />
          <span className="h-2 w-24 rounded-sm bg-surface-elevated" />
          <span className="h-2 w-16 rounded-sm bg-surface-elevated" />
        </div>
      ))}
    </div>
  );
}
