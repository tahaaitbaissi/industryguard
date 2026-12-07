import { useState } from 'react';
import { API_BASE_URL, listAssets, listOpenAlerts, listSites } from '../api';
import { useRemoteList } from '../hooks/useRemoteList';
import type { UserProfile } from '../types';
import { initials, shortId, titleCase } from '../utils';
import { AlertsPanel } from './AlertsPanel';
import { AssetsPanel } from './AssetsPanel';
import { Brand } from './Brand';
import { SitesPanel } from './SitesPanel';

interface DashboardProps {
  user: UserProfile;
  onLogout: () => void;
}

function summaryValue(loading: boolean, error: string, count: number): string {
  if (count > 0) {
    return String(count);
  }
  if (loading || error) {
    return '—';
  }
  return '0';
}

function RefreshIcon() {
  return (
    <svg className="icon" viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <path
        d="M16.2 8.4A6.5 6.5 0 1 0 16 12.4M16.5 4.5v4.1h-4.1"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function Dashboard({ user, onLogout }: DashboardProps) {
  const sites = useRemoteList(listSites);
  const assets = useRemoteList(listAssets);
  const alerts = useRemoteList(listOpenAlerts);
  const [refreshing, setRefreshing] = useState(false);

  async function refreshAll() {
    setRefreshing(true);
    try {
      await Promise.all([sites.reload(), assets.reload(), alerts.reload()]);
    } finally {
      setRefreshing(false);
    }
  }

  const displayName = user.fullName.trim() || user.email;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <Brand compact />
          <span className="topbar-divider" aria-hidden="true" />
          <span className="topbar-section">Operations</span>

          <div className="topbar-right">
            <div className="user-chip">
              <span className="avatar" aria-hidden="true">
                {initials(displayName)}
              </span>
              <span className="user-copy">
                <strong>{displayName}</strong>
                <span>{user.email}</span>
              </span>
              <span className="role-badge" title={`Role: ${user.role}`}>
                {titleCase(user.role) || user.role}
              </span>
            </div>
            <button type="button" className="btn btn-topbar" onClick={onLogout}>
              Sign out
            </button>
          </div>
        </div>
      </header>

      <main className="app-main">
        <div className="page-heading">
          <div>
            <p className="eyebrow">Tenant {shortId(user.tenantId)}</p>
            <h1>Operations overview</h1>
            <p>
              Sites, equipment and the open alert queue for your tenant, read directly from
              the IndustryGuard gateway.
            </p>
            <p className="page-user-mobile">
              Signed in as <strong>{displayName}</strong> · {titleCase(user.role) || user.role}
            </p>
          </div>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => void refreshAll()}
            disabled={refreshing}
          >
            {refreshing ? (
              <>
                <span className="spinner spinner-dark" aria-hidden="true" />
                Refreshing…
              </>
            ) : (
              <>
                <RefreshIcon />
                Refresh data
              </>
            )}
          </button>
        </div>

        <div className="summary-grid" aria-label="Tenant summary">
          <article className="summary-card">
            <div>
              <p className="summary-label">Sites</p>
              <p className="summary-value">
                {summaryValue(sites.loading, sites.error, sites.items.length)}
              </p>
            </div>
            <span className="summary-icon" aria-hidden="true">
              <svg viewBox="0 0 20 20" fill="none">
                <path
                  d="M3 9.5 10 4l7 5.5V17H3V9.5Z"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinejoin="round"
                />
                <path d="M8 17v-4h4v4" stroke="currentColor" strokeWidth="1.5" />
              </svg>
            </span>
          </article>

          <article className="summary-card">
            <div>
              <p className="summary-label">Assets</p>
              <p className="summary-value">
                {summaryValue(assets.loading, assets.error, assets.items.length)}
              </p>
            </div>
            <span className="summary-icon" aria-hidden="true">
              <svg viewBox="0 0 20 20" fill="none">
                <path
                  d="m10 2 7 4v8l-7 4-7-4V6l7-4Z"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinejoin="round"
                />
                <path
                  d="m3 6 7 4 7-4M10 10v8"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinejoin="round"
                />
              </svg>
            </span>
          </article>

          <article className="summary-card summary-card-alert">
            <div>
              <p className="summary-label">Open alerts</p>
              <p className="summary-value">
                {summaryValue(alerts.loading, alerts.error, alerts.items.length)}
              </p>
            </div>
            <span className="summary-icon" aria-hidden="true">
              <svg viewBox="0 0 20 20" fill="none">
                <path
                  d="M5 14h10l-1.4-2V8a3.6 3.6 0 0 0-7.2 0v4L5 14Z"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinejoin="round"
                />
                <path
                  d="M8.5 16.5a1.6 1.6 0 0 0 3 0"
                  stroke="currentColor"
                  strokeWidth="1.5"
                  strokeLinecap="round"
                />
              </svg>
            </span>
          </article>
        </div>

        <div className="dashboard-grid">
          <AlertsPanel alerts={alerts} assets={assets.items} />
          <SitesPanel sites={sites} />
          <AssetsPanel assets={assets} sites={sites.items} />
        </div>
      </main>

      <footer className="app-footer">
        <span>IndustryGuard operator console</span>
        <span>
          Gateway <code>{API_BASE_URL}</code>
        </span>
      </footer>
    </div>
  );
}
