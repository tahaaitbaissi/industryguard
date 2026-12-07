interface LoadingStateProps {
  label: string;
}

export function LoadingState({ label }: LoadingStateProps) {
  return (
    <div className="state state-loading" role="status">
      <span className="spinner spinner-dark" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

interface ErrorStateProps {
  message: string;
  onRetry: () => void;
}

export function ErrorState({ message, onRetry }: ErrorStateProps) {
  return (
    <div className="state state-error" role="alert">
      <div className="state-copy">
        <strong>Could not load this section</strong>
        <p>{message}</p>
      </div>
      <button type="button" className="btn btn-secondary btn-small" onClick={onRetry}>
        Try again
      </button>
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  hint: string;
  positive?: boolean;
}

export function EmptyState({ title, hint, positive = false }: EmptyStateProps) {
  return (
    <div className={`state state-empty${positive ? ' state-positive' : ''}`}>
      <div className="state-copy">
        <strong>{title}</strong>
        <p>{hint}</p>
      </div>
    </div>
  );
}
