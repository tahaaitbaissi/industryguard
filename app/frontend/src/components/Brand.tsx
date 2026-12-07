interface BrandProps {
  compact?: boolean;
}

export function Brand({ compact = false }: BrandProps) {
  return (
    <div className="brand">
      <span className="brand-mark" aria-hidden="true">
        IG
      </span>
      <span className="brand-copy">
        <strong>IndustryGuard</strong>
        {!compact && <span>Operations console</span>}
      </span>
    </div>
  );
}
