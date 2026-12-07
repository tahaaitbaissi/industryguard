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
      <span className="state-icon state-icon-error" aria-hidden="true">
        !
      </span>
      <div className="state-copy">
        <h3>Could not load this section</h3>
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
      <span className="state-icon" aria-hidden="true">
        {positive ? '✓' : '·'}
      </span>
      <div className="state-copy">
        <h3>{title}</h3>
        <p>{hint}</p>
      </div>
    </div>
  );
}
