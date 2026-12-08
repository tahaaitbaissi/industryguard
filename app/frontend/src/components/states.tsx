import { AlertTriangle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { SkeletonRows } from '@/components/ui/skeleton';

export function LoadingRows({ rows = 5 }: { rows?: number }) {
  return <SkeletonRows rows={rows} />;
}

interface EmptyStateProps {
  title: string;
  description: string;
  query?: string;
  onReset?: () => void;
}

export function EmptyState({ title, description, query, onReset }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-start gap-3 p-6">
      <div>
        <p className="text-h3 text-content-primary">{title}</p>
        <p className="mt-1 max-w-[60ch] text-body text-content-secondary">{description}</p>
        {query && (
          <p className="mt-2 font-mono text-code text-content-muted">
            Filter: <span className="text-content-secondary">{query}</span>
          </p>
        )}
      </div>
      {onReset && (
        <Button type="button" variant="outline" size="sm" onClick={onReset}>
          Reset filters
        </Button>
      )}
    </div>
  );
}

interface ErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div
      className="flex flex-wrap items-start gap-3 border-l-2 border-status-critical bg-[var(--color-status-critical-surface)] p-4"
      role="alert"
    >
      <AlertTriangle
        size={16}
        strokeWidth={1.5}
        className="mt-0.5 shrink-0 text-status-critical"
        aria-hidden="true"
      />
      <div className="min-w-0 flex-1">
        <p className="text-h3 text-status-critical">Could not load this view</p>
        <p className="mt-1 text-label text-content-secondary">{message}</p>
      </div>
      <Button type="button" variant="outline" size="sm" onClick={onRetry}>
        Try again
      </Button>
    </div>
  );
}
