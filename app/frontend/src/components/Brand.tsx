interface BrandProps {
  compact?: boolean;
}

export function Brand(_props: BrandProps) {
  return (
    <span className="min-w-0 truncate text-[15px] font-semibold tracking-tight text-content-primary">
      IndustryGuard
    </span>
  );
}
