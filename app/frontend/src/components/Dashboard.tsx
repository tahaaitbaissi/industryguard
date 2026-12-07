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
        strokeWidth="1.5"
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
  const [activeSection, setActiveSection] = useState('overview');

  async function refreshAll() {
    setRefreshing(true);
    try {
      await Promise.all([sites.reload(), assets.reload(), alerts.reload()]);
    } finally {
      setRefreshing(false);
    }
  }

  const displayName = user.fullName.trim() || user.email;
  const role = titleCase(user.role) || user.role;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-brand">
          <Brand />
        </div>

        <nav className="sidebar-nav" aria-label="Sections">
          <a
            className={`nav-link${activeSection === 'overview' ? ' is-active' : ''}`}
            href="#overview"
            onClick={() => setActiveSection('overview')}
          >
            Overview
          </a>
          <a
            className={`nav-link${activeSection === 'alerts' ? ' is-active' : ''}`}
            href="#alerts"
            onClick={() => setActiveSection('alerts')}
          >
            Open alerts
            {alerts.items.length > 0 && <span className="nav-count">{alerts.items.length}</span>}
          </a>
          <a
            className={`nav-link${activeSection === 'sites' ? ' is-active' : ''}`}
            href="#sites"
            onClick={() => setActiveSection('sites')}
          >
            Sites
          </a>
          <a
            className={`nav-link${activeSection === 'assets' ? ' is-active' : ''}`}
            href="#assets"
            onClick={() => setActiveSection('assets')}
          >
            Assets
          </a>
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-user">
            <span className="avatar" aria-hidden="true">
              {initials(displayName)}
            </span>
            <div className="user-copy">
              <strong>{displayName}</strong>
              <span>{role}</span>
            </div>
          </div>
          <button type="button" className="btn btn-ghost btn-block" onClick={onLogout}>
            Sign out
          </button>
        </div>
      </aside>

      <div className="app-body">
        <header className="topbar">
          <div className="topbar-mobile-brand">
            <Brand compact />
          </div>
          <div className="topbar-context">
            <span className="topbar-title">Operations</span>
            <span className="topbar-separator" aria-hidden="true">
              /
            </span>
            <span className="topbar-tenant">Tenant {shortId(user.tenantId)}</span>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-small topbar-signout"
            onClick={onLogout}
          >
            Sign out
          </button>
        </header>

        <main className="app-main" id="overview">
          <div className="page-heading">
            <div>
              <h1>Overview</h1>
              <p>
                Sites, equipment and open incidents for your tenant. Signed in as{' '}
                <strong>{displayName}</strong>.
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
                  <span className="spinner" aria-hidden="true" />
                  Refreshing
                </>
              ) : (
                <>
                  <RefreshIcon />
                  Refresh
                </>
              )}
            </button>
          </div>

          <section className="metrics" aria-label="Tenant summary">
            <article className="metric">
              <span className="metric-label">Open alerts</span>
              <strong className="metric-value">
                {summaryValue(alerts.loading, alerts.error, alerts.items.length)}
              </strong>
            </article>
            <article className="metric">
              <span className="metric-label">Assets</span>
              <strong className="metric-value">
                {summaryValue(assets.loading, assets.error, assets.items.length)}
              </strong>
            </article>
            <article className="metric">
              <span className="metric-label">Sites</span>
              <strong className="metric-value">
                {summaryValue(sites.loading, sites.error, sites.items.length)}
              </strong>
            </article>
          </section>

          <div className="dashboard-grid">
            <AlertsPanel alerts={alerts} assets={assets.items} />
            <SitesPanel sites={sites} />
            <AssetsPanel assets={assets} sites={sites.items} />
          </div>
        </main>

        <footer className="app-footer">
          <span>IndustryGuard</span>
          <span>
            Gateway <code>{API_BASE_URL}</code>
          </span>
        </footer>
      </div>
    </div>
  );
}
