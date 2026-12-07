import { useMemo, useState } from 'react';
import { acknowledgeAlert } from '../api';
import type { RemoteList } from '../hooks/useRemoteList';
import type { Alert, Asset } from '../types';
import { describeError, formatTimestamp, shortId, toneClass } from '../utils';
import { EmptyState, ErrorState, LoadingState } from './StateViews';

interface AlertsPanelProps {
  alerts: RemoteList<Alert>;
  assets: Asset[];
}

export function AlertsPanel({ alerts, assets }: AlertsPanelProps) {
  const { items, loading, error, reload } = alerts;
  const [acknowledgingId, setAcknowledgingId] = useState<string | null>(null);
  const [actionError, setActionError] = useState('');
  const [success, setSuccess] = useState('');

  const assetNames = useMemo(
    () => new Map(assets.map((asset) => [asset.id, asset.name])),
    [assets],
  );

  async function handleAcknowledge(alert: Alert) {
    setAcknowledgingId(alert.id);
    setActionError('');
    setSuccess('');

    try {
      await acknowledgeAlert(alert.id);
      await reload();
      setSuccess(`Alert ${shortId(alert.id)} acknowledged and removed from the open queue.`);
    } catch (caught) {
      setActionError(describeError(caught));
    } finally {
      setAcknowledgingId(null);
    }
  }

  return (
    <section className="panel panel-alerts" id="alerts" aria-labelledby="alerts-heading">
      <header className="panel-header">
        <div>
          <h2 id="alerts-heading">Open alerts</h2>
          <p>Unacknowledged incidents, newest first.</p>
        </div>
        <span className="count-badge" aria-label={`${items.length} open alerts`}>
          {loading && items.length === 0 ? '…' : items.length}
        </span>
      </header>

      <div className="panel-body">
        {actionError && (
          <div className="banner banner-error" role="alert">
            {actionError}
          </div>
        )}
        {success && (
          <div className="banner banner-success" role="status">
            {success}
          </div>
        )}

        {error && <ErrorState message={error} onRetry={() => void reload()} />}
        {loading && items.length === 0 && <LoadingState label="Loading open alerts…" />}

        {!loading && !error && items.length === 0 && (
          <EmptyState
            title="No open alerts"
            hint="All clear. New incidents will appear here for acknowledgement."
            positive
          />
        )}

        {items.length > 0 && (
          <div className="alert-list">
            {items.map((alert) => {
              const acknowledging = acknowledgingId === alert.id;
              const busy = acknowledgingId !== null;

              return (
                <article
                  key={alert.id}
                  className={`alert-card ${toneClass('severity', alert.severity)}`}
                >
                  <div className="alert-content">
                    <div className="alert-topline">
                      <span className={`badge ${toneClass('severity', alert.severity)}`}>
                        {alert.severity}
                      </span>
                      <span className="alert-time" title={alert.triggeredAt}>
                        {formatTimestamp(alert.triggeredAt)}
                      </span>
                    </div>

                    <p className="alert-message">{alert.message}</p>

                    <div className="alert-meta">
                      <span>
                        Asset{' '}
                        <strong>
                          {assetNames.get(alert.assetId) ?? `Asset ${shortId(alert.assetId)}`}
                        </strong>
                      </span>
                      <span>
                        Alert <code>{shortId(alert.id)}</code>
                      </span>
                    </div>
                  </div>

                  <div className="alert-action">
                    <button
                      type="button"
                      className="btn btn-secondary btn-small"
                      onClick={() => void handleAcknowledge(alert)}
                      disabled={busy}
                      aria-label={`Acknowledge alert ${shortId(alert.id)}`}
                    >
                      {acknowledging ? (
                        <>
                          <span className="spinner spinner-dark" aria-hidden="true" />
                          Acknowledging…
                        </>
                      ) : (
                        'Acknowledge'
                      )}
                    </button>
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </div>
    </section>
  );
}
