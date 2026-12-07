interface BrandProps {
  compact?: boolean;
}

export function Brand({ compact = false }: BrandProps) {
  return (
    <div className="brand">
      <span className="brand-mark" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none">
          <path
            d="M2.5 13h4l2.3-6.2 4.3 11.4 2.8-7.4 1.6 2.2h4"
            stroke="currentColor"
            strokeWidth="1.9"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
      <span className="brand-copy">
        <strong>IndustryGuard</strong>
        {!compact && <span>Operator console</span>}
      </span>
    </div>
  );
}
