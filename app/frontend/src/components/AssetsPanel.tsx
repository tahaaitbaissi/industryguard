import { useMemo } from 'react';
import type { RemoteList } from '../hooks/useRemoteList';
import type { Asset, Site } from '../types';
import { shortId, toneClass } from '../utils';
import { EmptyState, ErrorState, LoadingState } from './StateViews';

interface AssetsPanelProps {
  assets: RemoteList<Asset>;
  sites: Site[];
}

export function AssetsPanel({ assets, sites }: AssetsPanelProps) {
  const { items, loading, error, reload } = assets;
  const siteNames = useMemo(
    () => new Map(sites.map((site) => [site.id, site.name])),
    [sites],
  );

  return (
    <section className="panel panel-assets" id="assets" aria-labelledby="assets-heading">
      <header className="panel-header">
        <div>
          <h2 id="assets-heading">Assets</h2>
          <p>Monitored machines across every site.</p>
        </div>
        <span className="count-badge" aria-label={`${items.length} assets`}>
          {loading && items.length === 0 ? '…' : items.length}
        </span>
      </header>

      <div className="panel-body">
        {error && <ErrorState message={error} onRetry={() => void reload()} />}
        {loading && items.length === 0 && <LoadingState label="Loading assets…" />}

        {!loading && !error && items.length === 0 && (
          <EmptyState
            title="No assets yet"
            hint="Assets appear here when they are registered against a site."
          />
        )}

        {items.length > 0 && (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Asset</th>
                  <th scope="col">Site</th>
                  <th scope="col">Criticality</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((asset) => (
                  <tr key={asset.id}>
                    <td data-label="Asset">
                      <span className="cell-strong">{asset.name}</span>
                      <span className="cell-sub">
                        <code className="inline-code">{asset.code}</code>{' '}
                        {asset.category?.trim() || 'Uncategorised'}
                      </span>
                    </td>
                    <td data-label="Site">
                      {siteNames.get(asset.siteId) ?? (
                        <span title={asset.siteId}>Site {shortId(asset.siteId)}</span>
                      )}
                    </td>
                    <td data-label="Criticality">
                      <span className={`badge ${toneClass('severity', asset.criticality)}`}>
                        {asset.criticality?.trim() || 'Unset'}
                      </span>
                    </td>
                    <td data-label="Status">
                      <span
                        className={`status-pill ${asset.active ? 'is-active' : 'is-inactive'}`}
                      >
                        {asset.active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
