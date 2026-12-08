import type { Alert, Asset, Site, WorkOrder } from '@/types';
import { Button } from '@/components/ui/button';
import { Metric } from '@/components/page';
import { Panel, PanelHeader } from '@/components/ui/panel';
import { AlertTable } from '@/components/tables/AlertTable';
import { SiteTable } from '@/components/tables/SiteTable';
import { AssetTable } from '@/components/tables/AssetTable';
import { EmptyState, ErrorState, LoadingRows } from '@/components/states';

interface OverviewViewProps {
  sites: Site[];
  assets: Asset[];
  alerts: Alert[];
  workOrders: WorkOrder[];
  loading: boolean;
  error: string;
  canOperate: boolean;
  busyId: string | null;
  onNavigate: (view: 'alerts' | 'sites' | 'assets' | 'work-orders') => void;
  onOpenAlert: (alert: Alert) => void;
  onAcknowledge: (alert: Alert) => void;
  onClose: (alert: Alert) => void;
  onOpenAsset: (asset: Asset) => void;
  onReload: () => void;
}

export function OverviewView({
  sites,
  assets,
  alerts,
  workOrders,
  loading,
  error,
  canOperate,
  busyId,
  onNavigate,
  onOpenAlert,
  onAcknowledge,
  onClose,
  onOpenAsset,
  onReload,
}: OverviewViewProps) {
  const active = alerts
    .filter((alert) => alert.status === 'OPEN' || alert.status === 'ACKNOWLEDGED')
    .sort((a, b) => b.triggeredAt.localeCompare(a.triggeredAt))
    .slice(0, 6);
  const openCount = alerts.filter((alert) => alert.status === 'OPEN').length;
  const acknowledgedCount = alerts.filter((alert) => alert.status === 'ACKNOWLEDGED').length;

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
            Operations / Live fleet
          </p>
          <h1 className="mt-1 text-h1 text-content-primary">Fleet overview</h1>
          <p className="mt-1 text-body text-content-secondary">
            Active incidents and registry context for the selected scope.
          </p>
        </div>
        <Button type="button" variant="secondary" size="sm" onClick={onReload}>
          Refresh data
        </Button>
      </div>

      <div className="mb-4 grid grid-cols-2 divide-x divide-y divide-line-subtle overflow-hidden rounded-lg border border-line-subtle bg-surface sm:grid-cols-4 sm:divide-y-0">
        <Metric label="Open alerts" value={loading && alerts.length === 0 ? '—' : openCount} />
        <Metric
          label="Acknowledged"
          value={loading && alerts.length === 0 ? '—' : acknowledgedCount}
        />
        <Metric label="Assets" value={loading && assets.length === 0 ? '—' : assets.length} />
        <Metric
          label="Work orders"
          value={loading && workOrders.length === 0 ? '—' : workOrders.length}
          hint={`${sites.length} sites`}
        />
      </div>

      <div className="space-y-4">
        <Panel>
          <PanelHeader
            title="Alert queue"
            description="OPEN and ACKNOWLEDGED incidents, newest first"
            count={active.length}
            actions={
              <Button type="button" variant="outline" size="sm" onClick={() => onNavigate('alerts')}>
                View queue
              </Button>
            }
          />
          {error ? (
            <ErrorState message={error} onRetry={onReload} />
          ) : loading && alerts.length === 0 ? (
            <LoadingRows rows={5} />
          ) : active.length === 0 ? (
            <EmptyState
              title="No active alerts"
              description="The alert queue is clear for this scope. New incidents appear here after inference."
            />
          ) : (
            <AlertTable
              alerts={active}
              assets={assets}
              sites={sites}
              canOperate={canOperate}
              busyId={busyId}
              onOpen={onOpenAlert}
              onAcknowledge={onAcknowledge}
              onClose={onClose}
            />
          )}
        </Panel>

        <div className="grid gap-4 xl:grid-cols-2">
          <Panel>
            <PanelHeader
              title="Sites"
              description="Registered locations in scope"
              count={sites.length}
              actions={
                <Button type="button" variant="ghost" size="sm" onClick={() => onNavigate('sites')}>
                  View all
                </Button>
              }
            />
            {sites.length === 0 ? (
              <EmptyState
                title="No sites registered"
                description="Create a site before onboarding assets and sensors."
              />
            ) : (
              <SiteTable sites={sites.slice(0, 5)} assets={assets} />
            )}
          </Panel>

          <Panel>
            <PanelHeader
              title="Assets"
              description="Machines in the selected scope"
              count={assets.length}
              actions={
                <Button type="button" variant="ghost" size="sm" onClick={() => onNavigate('assets')}>
                  View all
                </Button>
              }
            />
            {assets.length === 0 ? (
              <EmptyState
                title="No assets registered"
                description="Assets appear after they are registered against a site."
              />
            ) : (
              <AssetTable
                assets={assets.slice(0, 5)}
                sites={sites}
                onOpen={onOpenAsset}
                compact
              />
            )}
          </Panel>
        </div>
      </div>
    </div>
  );
}
