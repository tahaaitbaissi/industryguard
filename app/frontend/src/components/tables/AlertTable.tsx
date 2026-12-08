import type { Alert, Asset, Site } from '@/types';
import { formatUtc, shortId } from '@/utils';
import { Button } from '@/components/ui/button';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { StatusBadge } from '@/components/ui/status-badge';

interface AlertTableProps {
  alerts: Alert[];
  assets: Asset[];
  sites: Site[];
  canOperate: boolean;
  busyId: string | null;
  onOpen: (alert: Alert) => void;
  onAcknowledge: (alert: Alert) => void;
  onClose: (alert: Alert) => void;
}

function AlertAction({
  alert,
  canOperate,
  busy,
  onAcknowledge,
  onClose,
}: {
  alert: Alert;
  canOperate: boolean;
  busy: boolean;
  onAcknowledge: (alert: Alert) => void;
  onClose: (alert: Alert) => void;
}) {
  if (alert.status === 'OPEN') {
    return (
      <Button
        type="button"
        variant="primary"
        size="sm"
        disabled={!canOperate || busy}
        title={!canOperate ? 'Requires OPERATOR role' : 'Acknowledge this alert'}
        onClick={(event) => {
          event.stopPropagation();
          onAcknowledge(alert);
        }}
      >
        {busy ? 'Working…' : 'Acknowledge'}
      </Button>
    );
  }

  if (alert.status === 'ACKNOWLEDGED') {
    return (
      <Button
        type="button"
        variant="secondary"
        size="sm"
        disabled={!canOperate || busy}
        title={!canOperate ? 'Requires OPERATOR role' : 'Close this alert'}
        onClick={(event) => {
          event.stopPropagation();
          onClose(alert);
        }}
      >
        {busy ? 'Working…' : 'Close'}
      </Button>
    );
  }

  return <span className="font-mono text-code text-content-muted">—</span>;
}

export function AlertTable({
  alerts,
  assets,
  sites,
  canOperate,
  busyId,
  onOpen,
  onAcknowledge,
  onClose,
}: AlertTableProps) {
  const assetById = new Map(assets.map((asset) => [asset.id, asset]));
  const siteById = new Map(sites.map((site) => [site.id, site]));

  return (
    <>
      <div className="divide-y divide-line-subtle lg:hidden">
        {alerts.map((alert) => {
          const asset = assetById.get(alert.assetId);
          const site = asset ? siteById.get(asset.siteId) : undefined;
          return (
            <div
              key={alert.id}
              role="button"
              tabIndex={0}
              className="block w-full cursor-pointer px-4 py-3 text-left transition-colors hover:bg-surface-hover"
              onClick={() => onOpen(alert)}
              onKeyDown={(event) => {
                if (event.target !== event.currentTarget) {
                  return;
                }
                if (event.key === 'Enter' || event.key === ' ') {
                  event.preventDefault();
                  onOpen(alert);
                }
              }}
            >
              <div className="flex items-center justify-between gap-2">
                <StatusBadge value={alert.severity} />
                <StatusBadge value={alert.status} />
              </div>
              <div className="mt-2 flex min-w-0 items-center gap-2">
                <span className="truncate font-mono text-code text-content-primary">
                  {asset?.code ?? `ASSET ${shortId(alert.assetId)}`}
                </span>
                <span className="truncate text-label text-content-muted">
                  {site?.name ?? 'Unknown site'}
                </span>
              </div>
              <p className="mt-1 line-clamp-2 text-label text-content-secondary">{alert.message}</p>
              <div className="mt-2 flex items-center justify-between gap-2">
                <span className="font-mono text-[10px] tabular text-content-muted">
                  {formatUtc(alert.triggeredAt)}
                </span>
                <AlertAction
                  alert={alert}
                  canOperate={canOperate}
                  busy={busyId === alert.id}
                  onAcknowledge={onAcknowledge}
                  onClose={onClose}
                />
              </div>
            </div>
          );
        })}
      </div>

      <div className="hidden lg:block">
        <Table className="min-w-[760px] xl:min-w-[980px]">
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead className="w-[92px]">Severity</TableHead>
              <TableHead className="w-[220px]">Asset</TableHead>
              <TableHead className="hidden w-[240px] xl:table-cell">Diagnosis</TableHead>
              <TableHead className="w-[180px]">Triggered (UTC)</TableHead>
              <TableHead className="w-[128px]">Status</TableHead>
              <TableHead className="w-[112px] text-right">Action</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {alerts.map((alert) => {
              const asset = assetById.get(alert.assetId);
              const site = asset ? siteById.get(asset.siteId) : undefined;
              const busy = busyId === alert.id;

              return (
                <TableRow
                  key={alert.id}
                  className="cursor-pointer"
                  onClick={() => onOpen(alert)}
                  tabIndex={0}
                  onKeyDown={(event) => {
                    if (event.target !== event.currentTarget) {
                      return;
                    }
                    if (event.key === 'Enter' || event.key === ' ') {
                      event.preventDefault();
                      onOpen(alert);
                    }
                  }}
                >
                  <TableCell>
                    <StatusBadge value={alert.severity} />
                  </TableCell>
                  <TableCell>
                    <div className="flex min-w-0 items-center gap-2">
                      <span className="truncate font-mono text-code text-content-primary">
                        {asset?.code ?? `ASSET ${shortId(alert.assetId)}`}
                      </span>
                      <span className="truncate text-label text-content-muted">
                        {site?.name ?? 'Unknown site'}
                      </span>
                    </div>
                  </TableCell>
                  <TableCell className="hidden xl:table-cell">
                    <span
                      className="block max-w-[230px] truncate text-body text-content-secondary"
                      title={alert.message}
                    >
                      {alert.message}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className="whitespace-nowrap font-mono text-code tabular text-content-secondary">
                      {formatUtc(alert.triggeredAt)}
                    </span>
                  </TableCell>
                  <TableCell>
                    <StatusBadge value={alert.status} />
                  </TableCell>
                  <TableCell className="text-right">
                    <AlertAction
                      alert={alert}
                      canOperate={canOperate}
                      busy={busy}
                      onAcknowledge={onAcknowledge}
                      onClose={onClose}
                    />
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </div>
    </>
  );
}
