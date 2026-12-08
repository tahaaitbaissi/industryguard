import { useMemo, useState } from 'react';
import type { Alert, Asset, Site } from '@/types';
import { Button } from '@/components/ui/button';
import { PageHeader } from '@/components/page';
import { Panel, PanelHeader } from '@/components/ui/panel';
import { AlertTable } from '@/components/tables/AlertTable';
import { EmptyState, ErrorState, LoadingRows } from '@/components/states';

interface AlertsViewProps {
  alerts: Alert[];
  assets: Asset[];
  sites: Site[];
  loading: boolean;
  error: string;
  canOperate: boolean;
  busyId: string | null;
  onOpen: (alert: Alert) => void;
  onAcknowledge: (alert: Alert) => void;
  onClose: (alert: Alert) => void;
  onReload: () => void;
}

type StatusFilter = 'ACTIVE' | 'OPEN' | 'ACKNOWLEDGED' | 'CLOSED' | 'ALL';

const filters: { id: StatusFilter; label: string; query: string }[] = [
  { id: 'ACTIVE', label: 'Active', query: 'status=OPEN,ACKNOWLEDGED' },
  { id: 'OPEN', label: 'Open', query: 'status=OPEN' },
  { id: 'ACKNOWLEDGED', label: 'Acknowledged', query: 'status=ACKNOWLEDGED' },
  { id: 'CLOSED', label: 'Closed', query: 'status=CLOSED' },
  { id: 'ALL', label: 'All', query: 'status=ALL' },
];

export function AlertsView({
  alerts,
  assets,
  sites,
  loading,
  error,
  canOperate,
  busyId,
  onOpen,
  onAcknowledge,
  onClose,
  onReload,
}: AlertsViewProps) {
  const [filter, setFilter] = useState<StatusFilter>('ACTIVE');

  const filtered = useMemo(() => {
    const rows =
      filter === 'ALL'
        ? alerts
        : filter === 'ACTIVE'
          ? alerts.filter((alert) => alert.status === 'OPEN' || alert.status === 'ACKNOWLEDGED')
          : alerts.filter((alert) => alert.status === filter);
    return [...rows].sort((a, b) => b.triggeredAt.localeCompare(a.triggeredAt));
  }, [alerts, filter]);

  const activeFilter = filters.find((item) => item.id === filter) ?? filters[0];

  return (
    <div>
      <PageHeader
        eyebrow="Operations / Alert queue"
        title="Alerts"
        description="Triage incidents across the selected scope. Close requires acknowledgement."
        actions={
          <Button type="button" variant="secondary" size="sm" onClick={onReload}>
            Refresh
          </Button>
        }
      />

      <div className="mb-3 flex flex-wrap items-center gap-2 rounded-lg border border-line-subtle bg-surface px-3 py-2">
        <span className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
          Filter
        </span>
        <div className="flex flex-wrap gap-1">
          {filters.map((item) => (
            <Button
              key={item.id}
              type="button"
              variant={filter === item.id ? 'secondary' : 'ghost'}
              size="sm"
              className={filter === item.id ? 'border-line-strong' : undefined}
              onClick={() => setFilter(item.id)}
            >
              {item.label}
            </Button>
          ))}
        </div>
        <span className="ml-auto font-mono text-code text-content-muted">
          {filtered.length} rows · {activeFilter.query}
        </span>
      </div>

      <Panel>
        <PanelHeader title="Alert triage" count={filtered.length} />
        {error ? (
          <ErrorState message={error} onRetry={onReload} />
        ) : loading && alerts.length === 0 ? (
          <LoadingRows rows={8} />
        ) : filtered.length === 0 ? (
          <EmptyState
            title="No alerts in this filter"
            description="Change the status filter or reset it to see the active queue."
            query={activeFilter.query}
            onReset={() => setFilter('ACTIVE')}
          />
        ) : (
          <AlertTable
            alerts={filtered}
            assets={assets}
            sites={sites}
            canOperate={canOperate}
            busyId={busyId}
            onOpen={onOpen}
            onAcknowledge={onAcknowledge}
            onClose={onClose}
          />
        )}
      </Panel>
    </div>
  );
}
