export function describeError(error: unknown): string {
  if (error instanceof Error) {
    const message = error.message.trim();
    if (message) {
      return message;
    }
  }
  return 'Something went wrong. Please try again.';
}

function pad(value: number): string {
  return String(value).padStart(2, '0');
}

/** Telemetry timestamps are always UTC in `YYYY-MM-DD HH:mm:ss UTC` form. */
export function formatUtc(value: string | null | undefined): string {
  if (!value) {
    return '—';
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return '—';
  }
  return (
    `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())} ` +
    `${pad(date.getUTCHours())}:${pad(date.getUTCMinutes())}:${pad(date.getUTCSeconds())} UTC`
  );
}

export function shortId(value: string | null | undefined): string {
  if (!value) {
    return '—';
  }
  return value.length > 10 ? `${value.slice(0, 8)}…` : value;
}

function durationText(milliseconds: number): string {
  const minutes = Math.max(0, Math.floor(milliseconds / 60_000));
  if (minutes >= 1440) {
    return `${Math.floor(minutes / 1440)}d ${Math.floor((minutes % 1440) / 60)}h`;
  }
  if (minutes >= 60) {
    return `${Math.floor(minutes / 60)}h ${minutes % 60}m`;
  }
  return `${minutes}m`;
}

/** SLA label for an alert; no fabricated target when the API does not provide one. */
export function slaText(
  dueAt: string | null | undefined,
  closed: boolean,
  now = Date.now(),
): string {
  if (!dueAt) {
    return '—';
  }
  const due = new Date(dueAt).getTime();
  if (Number.isNaN(due)) {
    return '—';
  }
  if (closed) {
    return 'Met';
  }
  const delta = due - now;
  return delta < 0 ? `Overdue ${durationText(Math.abs(delta))}` : `${durationText(delta)} left`;
}

export function formatPercent(value: number | null | undefined): string {
  return value === null || value === undefined ? '—' : `${(value * 100).toFixed(1)}%`;
}

export function initials(fullName: string): string {
  const parts = fullName.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) {
    return 'IG';
  }
  const first = parts[0]?.charAt(0) ?? '';
  const last = parts.length > 1 ? (parts[parts.length - 1]?.charAt(0) ?? '') : '';
  return `${first}${last}`.toUpperCase() || 'IG';
}

export function titleCase(value: string): string {
  if (!value) {
    return '';
  }
  return value
    .toLowerCase()
    .split('_')
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(' ');
}
