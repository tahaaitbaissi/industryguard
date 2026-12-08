import { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  Bell,
  Boxes,
  Building2,
  ChartNoAxesColumn,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Shield,
  Wrench,
} from 'lucide-react';
import {
  acknowledgeAlert,
  closeAlert,
  completeWorkOrder,
  createSite,
  fetchInferenceHealth,
  listAlerts,
  listAssets,
  listSites,
  listWorkOrders,
  startWorkOrder,
} from '@/api';
import { useRemoteList } from '@/hooks/useRemoteList';
import type { Alert, Asset, UserProfile, WorkOrder, CompleteWorkOrderInput } from '@/types';
import { describeError, initials, shortId, titleCase } from '@/utils';
import { cn } from '@/lib/utils';
import { Brand } from '@/components/Brand';
import { Button } from '@/components/ui/button';
import { StatusBadge } from '@/components/ui/status-badge';
import { AlertSheet } from '@/components/sheets/AlertSheet';
import { AssetSheet } from '@/components/sheets/AssetSheet';
import { CreateSiteSheet } from '@/components/sheets/CreateSiteSheet';
import { WorkOrderFeedbackSheet } from '@/components/sheets/WorkOrderFeedbackSheet';
import { OverviewView } from '@/views/OverviewView';
import { AlertsView } from '@/views/AlertsView';
import { SitesView } from '@/views/SitesView';
import { AssetsView } from '@/views/AssetsView';
import { WorkOrdersView } from '@/views/WorkOrdersView';
import { ModelRegistryView } from '@/views/ModelRegistryView';
import { KpiView } from '@/views/KpiView';

type ViewId = 'overview' | 'alerts' | 'work-orders' | 'sites' | 'assets' | 'models' | 'kpis';

interface NavItem {
  id?: ViewId;
  label: string;
  icon: typeof LayoutDashboard;
  disabled?: boolean;
}

interface NavGroup {
  label: string;
  items: NavItem[];
}

const navGroups: NavGroup[] = [
  {
    label: 'Operations',
    items: [
      { id: 'overview', label: 'Fleet overview', icon: LayoutDashboard },
      { id: 'alerts', label: 'Alerts queue', icon: Bell },
      { id: 'work-orders', label: 'Work orders', icon: Wrench },
    ],
  },
  {
    label: 'Asset registry',
    items: [
      { id: 'sites', label: 'Sites & lines', icon: Building2 },
      { id: 'assets', label: 'Assets', icon: Boxes },
    ],
  },
  {
    label: 'Analytics & MLOps',
    items: [
      { id: 'models', label: 'Model registry', icon: Activity },
      { label: 'Drift reports', icon: ChartNoAxesColumn, disabled: true },
    ],
  },
  {
    label: 'Reporting & Admin',
    items: [
      { id: 'kpis', label: 'KPI reports', icon: ChartNoAxesColumn },
      { label: 'Tenants & RBAC', icon: Shield, disabled: true },
    ],
  },
];

interface DashboardProps {
  user: UserProfile;
  onLogout: () => void;
}

function clockUtc(date: Date): string {
  const pad = (value: number) => String(value).padStart(2, '0');
  return (
    `${date.getUTCFullYear()}-${pad(date.getUTCMonth() + 1)}-${pad(date.getUTCDate())} ` +
    `${pad(date.getUTCHours())}:${pad(date.getUTCMinutes())}:${pad(date.getUTCSeconds())} UTC`
  );
}

export function Dashboard({ user, onLogout }: DashboardProps) {
  const sites = useRemoteList(listSites);
  const assets = useRemoteList(listAssets);
  const alerts = useRemoteList(listAlerts);
  const workOrders = useRemoteList(listWorkOrders);

  const [view, setView] = useState<ViewId>('overview');
  const [collapsed, setCollapsed] = useState(false);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [selectedSiteId, setSelectedSiteId] = useState('all');
  const [clock, setClock] = useState(() => clockUtc(new Date()));
  const [inferenceStatus, setInferenceStatus] = useState<'CHECKING' | 'UP' | 'DOWN'>('CHECKING');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [selectedAsset, setSelectedAsset] = useState<Asset | null>(null);
  const [feedbackWorkOrder, setFeedbackWorkOrder] = useState<WorkOrder | null>(null);
  const [createSiteOpen, setCreateSiteOpen] = useState(false);

  const role = user.role.toUpperCase();
  const canOperate = role === 'ADMIN' || role === 'OPERATOR' || role === 'ENGINEER';
  const isAdmin = role === 'ADMIN';

  useEffect(() => {
    const timer = window.setInterval(() => setClock(clockUtc(new Date())), 1000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    let cancelled = false;

    async function check() {
      try {
        const health = await fetchInferenceHealth();
        if (!cancelled) {
          setInferenceStatus(health.status.toUpperCase() === 'UP' ? 'UP' : 'DOWN');
        }
      } catch {
        if (!cancelled) {
          setInferenceStatus('DOWN');
        }
      }
    }

    void check();
    const timer = window.setInterval(() => void check(), 30_000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, []);

  const scopedAssets = useMemo(
    () =>
      selectedSiteId === 'all'
        ? assets.items
        : assets.items.filter((asset) => asset.siteId === selectedSiteId),
    [assets.items, selectedSiteId],
  );

  const scopedAssetIds = useMemo(
    () => new Set(scopedAssets.map((asset) => asset.id)),
    [scopedAssets],
  );

  const scopedAlerts = useMemo(
    () =>
      selectedSiteId === 'all'
        ? alerts.items
        : alerts.items.filter((alert) => scopedAssetIds.has(alert.assetId)),
    [alerts.items, scopedAssetIds, selectedSiteId],
  );

  const scopedWorkOrders = useMemo(
    () =>
      selectedSiteId === 'all'
        ? workOrders.items
        : workOrders.items.filter((order) => scopedAssetIds.has(order.assetId)),
    [scopedAssetIds, selectedSiteId, workOrders.items],
  );

  const scopedSites = selectedSiteId === 'all'
    ? sites.items
    : sites.items.filter((site) => site.id === selectedSiteId);

  const openAlertCount = scopedAlerts.filter((alert) => alert.status === 'OPEN').length;
  const displayName = user.fullName.trim() || user.email;
  const tenantLabel = shortId(user.tenantId);
  const scopeLabel =
    selectedSiteId === 'all'
      ? 'All sites'
      : (sites.items.find((site) => site.id === selectedSiteId)?.name ?? 'Selected site');

  function navigate(next: ViewId) {
    setView(next);
    setMobileNavOpen(false);
  }

  function setActionNotice(tone: 'success' | 'error', text: string) {
    setNotice({ tone, text });
  }

  async function refreshAll() {
    await Promise.all([sites.reload(), assets.reload(), alerts.reload(), workOrders.reload()]);
  }

  async function handleAcknowledge(alert: Alert) {
    setBusyId(alert.id);
    try {
      await acknowledgeAlert(alert.id);
      await alerts.reload();
      setSelectedAlert(null);
      setActionNotice('success', `Alert ${shortId(alert.id)} acknowledged.`);
    } catch (caught) {
      setActionNotice('error', describeError(caught));
    } finally {
      setBusyId(null);
    }
  }

  async function handleCloseAlert(alert: Alert) {
    setBusyId(alert.id);
    try {
      await closeAlert(alert.id);
      await alerts.reload();
      setSelectedAlert(null);
      setActionNotice('success', `Alert ${shortId(alert.id)} closed.`);
    } catch (caught) {
      setActionNotice('error', describeError(caught));
    } finally {
      setBusyId(null);
    }
  }

  async function handleCreateSite(input: { name: string; country: string }) {
    await createSite(input);
    await Promise.all([sites.reload(), assets.reload()]);
    setActionNotice('success', `Site “${input.name}” registered.`);
  }

  async function handleStartWorkOrder(workOrder: WorkOrder) {
    setBusyId(workOrder.id);
    try {
      await startWorkOrder(workOrder.id);
      await workOrders.reload();
      setActionNotice('success', `Work order ${shortId(workOrder.id)} started.`);
    } catch (caught) {
      setActionNotice('error', describeError(caught));
    } finally {
      setBusyId(null);
    }
  }

  async function handleCompleteWorkOrder(
    workOrder: WorkOrder,
    feedback: CompleteWorkOrderInput,
  ) {
    setBusyId(workOrder.id);
    try {
      await completeWorkOrder(workOrder.id, feedback);
      await workOrders.reload();
      setFeedbackWorkOrder(null);
      setActionNotice('success', `Work order ${shortId(workOrder.id)} completed.`);
    } finally {
      setBusyId(null);
    }
  }

  const selectedAlertAsset = selectedAlert
    ? assets.items.find((asset) => asset.id === selectedAlert.assetId)
    : undefined;
  const selectedAlertSite = selectedAlertAsset
    ? sites.items.find((site) => site.id === selectedAlertAsset.siteId)
    : undefined;
  const selectedAssetSite = selectedAsset
    ? sites.items.find((site) => site.id === selectedAsset.siteId)
    : undefined;

  return (
    <div className="flex min-h-screen bg-canvas text-content-primary">
      {mobileNavOpen && (
        <button
          type="button"
          className="fixed inset-0 z-30 bg-[var(--color-overlay)] md:hidden"
          aria-label="Close navigation"
          onClick={() => setMobileNavOpen(false)}
        />
      )}

      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-40 flex flex-col border-r border-line-subtle bg-surface md:static md:z-auto md:translate-x-0',
          collapsed ? 'w-14' : 'w-[220px]',
          mobileNavOpen ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex h-12 shrink-0 items-center justify-between border-b border-line-subtle px-3">
          {collapsed ? <Brand compact /> : <Brand />}
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            className="hidden md:inline-flex"
            aria-label={collapsed ? 'Expand navigation' : 'Collapse navigation'}
            title={collapsed ? 'Expand navigation' : 'Collapse navigation'}
            onClick={() => setCollapsed((value) => !value)}
          >
            {collapsed ? (
              <PanelLeftOpen size={15} strokeWidth={1.5} aria-hidden="true" />
            ) : (
              <PanelLeftClose size={15} strokeWidth={1.5} aria-hidden="true" />
            )}
          </Button>
        </div>

        <nav className="scrollbar-thin flex-1 overflow-y-auto px-2 py-3" aria-label="Primary">
          {navGroups.map((group) => (
            <div key={group.label} className="mb-4 last:mb-0">
              <p
                className={cn(
                  'px-2 pb-1 font-mono text-[9px] uppercase tracking-[0.08em] text-content-muted',
                  collapsed && 'sr-only',
                )}
              >
                {group.label}
              </p>
              <div className="space-y-0.5">
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = item.id === view;
                  return (
                    <button
                      key={item.label}
                      type="button"
                      disabled={item.disabled}
                      title={collapsed || item.disabled ? item.label : undefined}
                      onClick={() => item.id && navigate(item.id)}
                      className={cn(
                        'flex w-full items-center gap-2 rounded-sm px-2 py-1.5 text-left text-label transition-colors',
                        active
                          ? 'bg-surface-elevated text-content-primary'
                          : 'text-content-secondary hover:bg-surface-hover hover:text-content-primary',
                        item.disabled && 'cursor-not-allowed opacity-40 hover:bg-transparent',
                        collapsed && 'justify-center px-0',
                      )}
                    >
                      <Icon size={15} strokeWidth={1.5} aria-hidden="true" />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                      {!collapsed && item.id === 'alerts' && openAlertCount > 0 && (
                        <span className="ml-auto rounded-sm border border-line-subtle px-1 font-mono text-[9px] tabular text-content-muted">
                          {openAlertCount}
                        </span>
                      )}
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </nav>

        <div className="shrink-0 border-t border-line-subtle p-2">
          <div
            className={cn(
              'flex items-center gap-2 rounded-sm px-1 py-1.5',
              collapsed && 'justify-center',
            )}
            title={collapsed ? `${displayName} · ${titleCase(user.role)}` : undefined}
          >
            <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full border border-line-subtle bg-surface-elevated font-mono text-[9px] text-content-secondary">
              {initials(displayName)}
            </span>
            {!collapsed && (
              <span className="min-w-0 leading-tight">
                <span className="block truncate text-label text-content-primary">{displayName}</span>
                <span className="block font-mono text-[9px] uppercase tracking-[0.06em] text-content-muted">
                  {titleCase(user.role)}
                </span>
              </span>
            )}
          </div>
          <Button
            type="button"
            variant="ghost"
            size={collapsed ? 'icon-sm' : 'sm'}
            className={cn('mt-1', collapsed ? 'mx-auto' : 'w-full justify-start')}
            title="Sign out"
            onClick={onLogout}
          >
            <LogOut size={14} strokeWidth={1.5} aria-hidden="true" />
            {!collapsed && 'Sign out'}
          </Button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-12 items-center gap-3 border-b border-line-subtle bg-surface px-3 lg:px-4">
          <Button
            type="button"
            variant="ghost"
            size="icon-sm"
            className="md:hidden"
            aria-label="Open navigation"
            onClick={() => setMobileNavOpen(true)}
          >
            <Menu size={16} strokeWidth={1.5} aria-hidden="true" />
          </Button>

          <div className="flex min-w-0 items-center gap-2">
            <span className="font-mono text-[9px] uppercase tracking-[0.08em] text-content-muted">
              Tenant
            </span>
            <span className="rounded-sm border border-line-subtle bg-surface-elevated px-1.5 py-0.5 font-mono text-code text-content-secondary">
              {tenantLabel}
            </span>
          </div>

          <div className="ml-auto flex min-w-0 items-center gap-2 sm:gap-3">
            <label className="hidden items-center gap-2 sm:flex">
              <span className="font-mono text-[9px] uppercase tracking-[0.08em] text-content-muted">
                Scope
              </span>
              <select
                value={selectedSiteId}
                onChange={(event) => setSelectedSiteId(event.target.value)}
                className="h-8 max-w-[180px] rounded-md border border-line-strong bg-surface-elevated px-2 font-mono text-code text-content-secondary focus-visible:border-accent focus-visible:outline-none"
                aria-label="Site scope"
                title={scopeLabel}
              >
                <option value="all">All sites</option>
                {sites.items.map((site) => (
                  <option key={site.id} value={site.id}>
                    {site.name}
                  </option>
                ))}
              </select>
            </label>

            <span className="hidden font-mono text-code tabular text-content-muted lg:block">
              {clock}
            </span>

            <StatusBadge
              value={
                inferenceStatus === 'UP'
                  ? 'HEALTHY'
                  : inferenceStatus === 'DOWN'
                    ? 'DEGRADED'
                    : 'NEUTRAL'
              }
              label={
                inferenceStatus === 'CHECKING'
                  ? 'INFERENCE CHECK'
                  : inferenceStatus === 'UP'
                    ? 'INFERENCE NOMINAL'
                    : 'INFERENCE DEGRADED'
              }
              className="whitespace-nowrap"
            />
          </div>
        </header>

        {inferenceStatus === 'DOWN' && (
          <div
            className="flex items-start gap-2 border-b border-[var(--color-status-degraded-border)] bg-[var(--color-status-degraded-surface)] px-4 py-2 text-label text-content-secondary"
            role="status"
          >
            <Activity
              size={15}
              strokeWidth={1.5}
              className="mt-0.5 shrink-0 text-status-degraded"
              aria-hidden="true"
            />
            <span>
              Telemetry ingestion active. ML inference delayed — predictions queued for
              automatic replay.
            </span>
          </div>
        )}

        {notice && (
          <div
            className={cn(
              'flex items-start justify-between gap-3 border-b px-4 py-2 text-label',
              notice.tone === 'success'
                ? 'border-[var(--color-status-healthy-border)] bg-[var(--color-status-healthy-surface)] text-status-healthy'
                : 'border-[var(--color-status-critical-border)] bg-[var(--color-status-critical-surface)] text-status-critical',
            )}
            role="status"
          >
            <span>{notice.text}</span>
            <button
              type="button"
              className="font-mono text-[10px] uppercase tracking-[0.06em] opacity-70 hover:opacity-100"
              onClick={() => setNotice(null)}
            >
              Dismiss
            </button>
          </div>
        )}

        <main className="min-w-0 flex-1 p-4 lg:p-5">
          <div className="mx-auto max-w-[1600px]">
            <div className="mb-3 flex items-center gap-2 sm:hidden">
              <span className="font-mono text-[9px] uppercase tracking-[0.08em] text-content-muted">
                Scope
              </span>
              <select
                value={selectedSiteId}
                onChange={(event) => setSelectedSiteId(event.target.value)}
                className="h-8 min-w-0 flex-1 rounded-md border border-line-strong bg-surface-elevated px-2 font-mono text-code text-content-secondary focus-visible:border-accent focus-visible:outline-none"
                aria-label="Site scope"
              >
                <option value="all">All sites</option>
                {sites.items.map((site) => (
                  <option key={site.id} value={site.id}>
                    {site.name}
                  </option>
                ))}
              </select>
            </div>

            {view === 'overview' && (
              <OverviewView
                sites={sites.items}
                assets={scopedAssets}
                alerts={scopedAlerts}
                workOrders={scopedWorkOrders}
                loading={
                  sites.loading || assets.loading || alerts.loading || workOrders.loading
                }
                error={sites.error || assets.error || alerts.error}
                canOperate={canOperate}
                busyId={busyId}
                onNavigate={navigate}
                onOpenAlert={setSelectedAlert}
                onAcknowledge={(alert) => void handleAcknowledge(alert)}
                onClose={(alert) => void handleCloseAlert(alert)}
                onOpenAsset={setSelectedAsset}
                onReload={() => void refreshAll()}
              />
            )}

            {view === 'alerts' && (
              <AlertsView
                alerts={scopedAlerts}
                assets={assets.items}
                sites={sites.items}
                loading={alerts.loading}
                error={alerts.error}
                canOperate={canOperate}
                busyId={busyId}
                onOpen={setSelectedAlert}
                onAcknowledge={(alert) => void handleAcknowledge(alert)}
                onClose={(alert) => void handleCloseAlert(alert)}
                onReload={() => void alerts.reload()}
              />
            )}

            {view === 'sites' && (
              <SitesView
                sites={scopedSites}
                assets={assets.items}
                loading={sites.loading}
                error={sites.error}
                onCreate={() => setCreateSiteOpen(true)}
                onReload={() => void sites.reload()}
              />
            )}

            {view === 'assets' && (
              <AssetsView
                assets={scopedAssets}
                sites={sites.items}
                loading={assets.loading}
                error={assets.error}
                onOpen={setSelectedAsset}
                onReload={() => void assets.reload()}
              />
            )}

            {view === 'work-orders' && (
              <WorkOrdersView
                workOrders={scopedWorkOrders}
                assets={assets.items}
                loading={workOrders.loading}
                error={workOrders.error}
                canOperate={canOperate}
                busyId={busyId}
                onStart={(order) => void handleStartWorkOrder(order)}
                onComplete={setFeedbackWorkOrder}
                onReload={() => void workOrders.reload()}
              />
            )}

            {view === 'models' && <ModelRegistryView isAdmin={isAdmin} />}

            {view === 'kpis' && <KpiView />}
          </div>
        </main>
      </div>

      <AlertSheet
        alert={selectedAlert}
        asset={selectedAlertAsset}
        site={selectedAlertSite}
        canOperate={canOperate}
        busy={busyId === selectedAlert?.id}
        onOpenChange={(open) => {
          if (!open) setSelectedAlert(null);
        }}
        onAcknowledge={(alert) => void handleAcknowledge(alert)}
        onClose={(alert) => void handleCloseAlert(alert)}
      />
      <AssetSheet
        asset={selectedAsset}
        site={selectedAssetSite}
        onOpenChange={(open) => {
          if (!open) setSelectedAsset(null);
        }}
      />
      <CreateSiteSheet
        open={createSiteOpen}
        onOpenChange={setCreateSiteOpen}
        onCreate={handleCreateSite}
      />
      <WorkOrderFeedbackSheet
        workOrder={feedbackWorkOrder}
        onOpenChange={(open) => {
          if (!open) setFeedbackWorkOrder(null);
        }}
        onSubmit={handleCompleteWorkOrder}
      />
    </div>
  );
}
