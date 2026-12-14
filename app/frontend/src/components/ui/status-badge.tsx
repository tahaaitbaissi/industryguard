import { cn } from '@/lib/utils';
import { titleCase } from '@/utils';

type Tone = 'healthy' | 'warning' | 'critical' | 'degraded' | 'neutral';

const toneTextClasses: Record<Tone, string> = {
  healthy: 'text-status-healthy',
  warning: 'text-status-warning',
  critical: 'text-status-critical',
  degraded: 'text-status-degraded',
  neutral: 'text-content-secondary',
};

const toneDotClasses: Record<Tone, string> = {
  healthy: 'bg-status-healthy',
  warning: 'bg-status-warning',
  critical: 'bg-status-critical',
  degraded: 'bg-status-degraded',
  neutral: 'bg-content-muted',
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

/**
 * Domain state, rendered plainly: a small colored dot plus a sentence-case
 * label in the status tone. No pill, border, background or icon — states
 * stay scannable without visual noise.
 */
export function StatusBadge({ value, label, className }: StatusBadgeProps) {
  const tone = toneFor(value);
  const text = titleCase(label ?? value ?? 'UNKNOWN');

  return (
    <span className={cn('inline-flex items-center gap-1.5 text-label leading-4', className)}>
      <span
        className={cn('h-1.5 w-1.5 shrink-0 rounded-full', toneDotClasses[tone])}
        aria-hidden="true"
      />
      <span className={toneTextClasses[tone]}>{text}</span>
    </span>
  );
}
