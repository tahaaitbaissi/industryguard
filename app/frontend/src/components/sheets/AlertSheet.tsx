import type { Alert, Asset, Site } from '@/types';
import { formatPercent, formatUtc, shortId, slaText } from '@/utils';
import type { ReactNode } from 'react';
import { Button } from '@/components/ui/button';
import { CopyButton } from '@/components/ui/copy-button';
import {
  Sheet,
  SheetBody,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { StatusBadge } from '@/components/ui/status-badge';

interface AlertSheetProps {
  alert: Alert | null;
  asset?: Asset;
  site?: Site;
  canOperate: boolean;
  busy: boolean;
  onOpenChange: (open: boolean) => void;
  onAcknowledge: (alert: Alert) => void;
  onClose: (alert: Alert) => void;
}

function DetailRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-1 border-b border-line-subtle py-2.5 last:border-b-0">
      <span className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
        {label}
      </span>
      <span className="text-body text-content-secondary">{children}</span>
    </div>
  );
}

export function AlertSheet({
  alert,
  asset,
  site,
  canOperate,
  busy,
  onOpenChange,
  onAcknowledge,
  onClose,
}: AlertSheetProps) {
  if (!alert) {
    return null;
  }

  const closeDisabled = alert.status !== 'ACKNOWLEDGED' || !canOperate || busy;
  const closeTitle =
    alert.status !== 'ACKNOWLEDGED'
      ? 'Must be acknowledged before closing'
      : !canOperate
        ? 'Requires OPERATOR role'
        : 'Close this alert';

  return (
    <Sheet open onOpenChange={onOpenChange}>
      <SheetContent>
        <SheetHeader>
          <div className="flex flex-wrap items-center gap-1.5">
            <StatusBadge value={alert.severity} />
            <StatusBadge value={alert.status} />
          </div>
          <SheetTitle className="mt-2">Alert triage</SheetTitle>
          <SheetDescription>
            <span className="font-mono">{alert.id}</span>
          </SheetDescription>
        </SheetHeader>

        <SheetBody>
          <p className="border-l-2 border-line-strong pl-3 text-body text-content-primary">
            {alert.message}
          </p>

          <div className="mt-4 grid grid-cols-2 gap-x-4">
            <DetailRow label="Fault class">{alert.faultClass ?? '—'}</DetailRow>
            <DetailRow label="Confidence">{formatPercent(alert.confidence)}</DetailRow>
            <DetailRow label="Confirmations">{alert.confirmations}</DetailRow>
            <DetailRow label="SLA">{slaText(alert.slaDueAt, alert.status === 'CLOSED')}</DetailRow>
            <DetailRow label="Triggered (UTC)">{formatUtc(alert.triggeredAt)}</DetailRow>
            <DetailRow label="Acknowledged (UTC)">
              {formatUtc(alert.acknowledgedAt)}
            </DetailRow>
            <DetailRow label="Closed (UTC)">{formatUtc(alert.closedAt)}</DetailRow>
            <DetailRow label="Rule">{shortId(alert.ruleId)}</DetailRow>
          </div>

          <div className="mt-4 rounded-md border border-line-subtle bg-surface-elevated p-3">
            <p className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
              Asset
            </p>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <span className="font-mono text-code text-content-primary">
                {asset?.code ?? alert.assetId.slice(0, 8)}
              </span>
              <CopyButton value={asset?.code ?? alert.assetId} label="Copy asset code" />
            </div>
            <p className="mt-1 text-body text-content-secondary">
              {asset?.name ?? 'Unknown asset'}
              {site ? ` · ${site.name}` : ''}
            </p>
          </div>

          <div className="mt-4 flex items-center gap-2">
            <span className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
              Prediction
            </span>
            <code className="font-mono text-code text-content-secondary">
              {alert.lastPredictionId ?? '—'}
            </code>
            {alert.lastPredictionId && (
              <CopyButton value={alert.lastPredictionId} label="Copy prediction id" />
            )}
          </div>
        </SheetBody>

        <SheetFooter>
          <Button type="button" variant="outline" size="sm" onClick={() => onOpenChange(false)}>
            Dismiss
          </Button>
          {alert.status === 'OPEN' && (
            <Button
              type="button"
              variant="primary"
              size="sm"
              disabled={!canOperate || busy}
              title={!canOperate ? 'Requires OPERATOR role' : 'Acknowledge this alert'}
              onClick={() => onAcknowledge(alert)}
            >
              {busy ? 'Working…' : 'Acknowledge'}
            </Button>
          )}
          {alert.status !== 'CLOSED' && (
            <Button
              type="button"
              variant="secondary"
              size="sm"
              disabled={closeDisabled}
              title={closeTitle}
              onClick={() => onClose(alert)}
            >
              {busy ? 'Working…' : 'Close alert'}
            </Button>
          )}
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
