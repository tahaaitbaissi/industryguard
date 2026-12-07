export function describeError(error: unknown): string {
  if (error instanceof Error) {
    const message = error.message.trim();
    if (message) {
      return message;
    }
  }
  return 'Something went wrong. Please try again.';
}

const timestampFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
});

export function formatTimestamp(value: string | null | undefined): string {
  if (!value) {
    return '—';
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return '—';
  }
  return timestampFormatter.format(date);
}

export function shortId(value: string | null | undefined): string {
  if (!value) {
    return '—';
  }
  return value.length > 10 ? `${value.slice(0, 8)}…` : value;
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
  return value.charAt(0).toUpperCase() + value.slice(1).toLowerCase();
}

/** Maps a severity or criticality label to a CSS tone class. */
export function toneClass(prefix: string, value: string | null | undefined): string {
  const key = (value ?? '').toLowerCase().replace(/[^a-z0-9-]/g, '');
  return `${prefix}-${key || 'unknown'}`;
}

export function initialsForRole(role: string): string {
  const first = role.trim().charAt(0);
  return (first || '?').toUpperCase();
}
