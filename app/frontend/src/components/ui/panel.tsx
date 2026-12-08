import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';

interface PanelProps {
  children: ReactNode;
  className?: string;
}

export function Panel({ children, className }: PanelProps) {
  return (
    <section
      className={cn('overflow-hidden rounded-lg border border-line-subtle bg-surface', className)}
    >
      {children}
    </section>
  );
}

interface PanelHeaderProps {
  title: string;
  description?: string;
  count?: number;
  actions?: ReactNode;
}

export function PanelHeader({ title, description, count, actions }: PanelHeaderProps) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-line-subtle px-4 py-3">
      <div className="min-w-0">
        <div className="flex items-baseline gap-2">
          <h2 className="text-h3 text-content-primary">{title}</h2>
          {typeof count === 'number' && (
            <span className="font-mono text-code tabular text-content-muted">{count}</span>
          )}
        </div>
        {description && (
          <p className="mt-0.5 text-label text-content-secondary">{description}</p>
        )}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </header>
  );
}

export function PanelBody({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return <div className={cn('p-4', className)}>{children}</div>;
}
