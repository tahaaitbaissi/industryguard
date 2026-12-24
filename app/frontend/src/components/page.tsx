import type { ReactNode } from 'react';

interface PageHeaderProps {
  eyebrow?: string;
  title: string;
  description: string;
  actions?: ReactNode;
}

export function PageHeader({ title, description, actions }: PageHeaderProps) {
  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-3 border-b border-line-subtle pb-3">
      <div className="min-w-0">
        <h1 className="text-h1 text-content-primary">{title}</h1>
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
    <div className="px-3 py-2.5">
      <p className="text-[11px] text-content-muted">{label}</p>
      <p className="mt-0.5 text-metric tabular text-content-primary">{value}</p>
      {hint && <p className="mt-0.5 text-[11px] text-content-muted">{hint}</p>}
    </div>
  );
}
