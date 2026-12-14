interface BrandProps {
  compact?: boolean;
}

export function Brand({ compact = false }: BrandProps) {
  return (
    <div className="flex min-w-0 items-center gap-2.5">
      <span
        className="grid h-7 w-7 shrink-0 place-items-center rounded-md border border-line-strong bg-surface-elevated text-[11px] font-semibold text-content-primary"
        aria-hidden="true"
      >
        IG
      </span>
      {!compact && (
        <span className="min-w-0 leading-tight">
          <span className="block truncate text-body font-semibold text-content-primary">
            IndustryGuard
          </span>
          <span className="block text-[11px] font-medium text-content-muted">
            Control Plane
          </span>
        </span>
      )}
    </div>
  );
}
