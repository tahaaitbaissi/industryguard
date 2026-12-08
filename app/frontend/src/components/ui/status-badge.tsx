import {
  AlertTriangle,
  CheckCircle2,
  CircleDashed,
  CircleMinus,
  CircleX,
} from 'lucide-react';
import { cn } from '@/lib/utils';

type Tone = 'healthy' | 'warning' | 'critical' | 'degraded' | 'neutral';

const toneClasses: Record<Tone, string> = {
  healthy:
    'border-[var(--color-status-healthy-border)] bg-[var(--color-status-healthy-surface)] text-status-healthy',
  warning:
    'border-[var(--color-status-warning-border)] bg-[var(--color-status-warning-surface)] text-status-warning',
  critical:
    'border-[var(--color-status-critical-border)] bg-[var(--color-status-critical-surface)] text-status-critical',
  degraded:
    'border-[var(--color-status-degraded-border)] bg-[var(--color-status-degraded-surface)] text-status-degraded',
  neutral:
    'border-[var(--color-status-neutral-border)] bg-[var(--color-status-neutral-surface)] text-content-secondary',
};

const toneIcons: Record<Tone, typeof CheckCircle2> = {
  healthy: CheckCircle2,
  warning: AlertTriangle,
  critical: CircleX,
  degraded: CircleDashed,
  neutral: CircleMinus,
};

export function toneFor(value: string | null | undefined): Tone {
  const normalized = (value ?? '').toUpperCase();
  if (
    ['HEALTHY', 'ACTIVE', 'PRODUCTION', 'CONFIRMED', 'DONE', 'SENT'].includes(normalized)
  ) {
    return 'healthy';
  }
  if (
    ['WARNING', 'ACKNOWLEDGED', 'STAGING', 'PENDING', 'IN_PROGRESS', 'MEDIUM', 'HIGH'].includes(
      normalized,
    )
  ) {
    return 'warning';
  }
  if (
    ['CRITICAL', 'OPEN', 'DRIFT_DETECTED', 'FAILED', 'FALSE_POSITIVE'].includes(normalized)
  ) {
    return 'critical';
  }
  if (['PENDING_ANALYSIS', 'DEGRADED'].includes(normalized)) {
    return 'degraded';
  }
  return 'neutral';
}

interface StatusBadgeProps {
  value: string | null | undefined;
  label?: string;
  className?: string;
}

export function StatusBadge({ value, label, className }: StatusBadgeProps) {
  const tone = toneFor(value);
  const Icon = toneIcons[tone];
  const text = (label ?? value ?? 'UNKNOWN').toUpperCase();

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-sm border px-1.5 py-0.5 font-mono text-[10px] font-medium leading-4 tracking-[0.04em]',
        toneClasses[tone],
        className,
      )}
    >
      <Icon size={11} strokeWidth={1.5} aria-hidden="true" />
      {text}
    </span>
  );
}
