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
 * Plain text state label. No dot, pill, border, background or icon: the word
 * itself carries the state and a muted tone is used for emphasis only.
 */
export function StatusBadge({ value, label, className }: StatusBadgeProps) {
  const tone = toneFor(value);
  const text = titleCase(label ?? value ?? 'UNKNOWN');

  return <span className={cn('text-label', toneTextClasses[tone], className)}>{text}</span>;
}
