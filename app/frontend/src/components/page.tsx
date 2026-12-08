import type { ReactNode } from 'react';

interface PageHeaderProps {
  eyebrow: string;
  title: string;
  description: string;
  actions?: ReactNode;
}

export function PageHeader({ eyebrow, title, description, actions }: PageHeaderProps) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
      <div className="min-w-0">
        <p className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
          {eyebrow}
        </p>
        <h1 className="mt-1 text-h1 text-content-primary">{title}</h1>
        <p className="mt-1 max-w-[80ch] text-body text-content-secondary">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

interface MetricProps {
  label: string;
  value: string | number;
  hint?: string;
}

export function Metric({ label, value, hint }: MetricProps) {
  return (
    <div className="px-4 py-3">
      <p className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
        {label}
      </p>
      <p className="mt-1 font-mono text-metric tabular text-content-primary">{value}</p>
      {hint && <p className="mt-0.5 text-label text-content-muted">{hint}</p>}
    </div>
  );
}
