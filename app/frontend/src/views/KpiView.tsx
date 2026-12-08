import { useCallback, useEffect, useState } from 'react';
import { fetchReportSummary } from '@/api';
import type { ReportSummary } from '@/types';
import { describeError, formatUtc } from '@/utils';
import { PageHeader, Metric } from '@/components/page';
import { Button } from '@/components/ui/button';
import { Panel, PanelBody, PanelHeader } from '@/components/ui/panel';
import { StatusBadge } from '@/components/ui/status-badge';
import { ErrorState, LoadingRows } from '@/components/states';

function percent(value: number | null): string {
  return value === null ? '—' : `${value.toFixed(1)}%`;
}

function hours(value: number | null): string {
  return value === null ? '—' : `${value.toFixed(2)} h`;
}

export function KpiView() {
  const [summary, setSummary] = useState<ReportSummary | null>(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const reload = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      setSummary(await fetchReportSummary());
    } catch (caught) {
      setError(describeError(caught));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  return (
    <div>
      <PageHeader
        eyebrow="Reporting & Admin / KPIs"
        title="Executive KPIs"
        description="Tenant-wide operational health from alerts, maintenance and telemetry. Values are computed from live service data."
        actions={
          <Button type="button" variant="secondary" size="sm" onClick={() => void reload()}>
            Refresh
          </Button>
        }
      />

      {error ? (
        <Panel>
          <ErrorState message={error} onRetry={() => void reload()} />
        </Panel>
      ) : loading && !summary ? (
        <Panel>
          <PanelHeader title="Operational summary" />
          <LoadingRows rows={6} />
        </Panel>
      ) : summary ? (
        <>
          <div className="mb-4 grid grid-cols-2 divide-x divide-y divide-line-subtle overflow-hidden rounded-lg border border-line-subtle bg-surface sm:grid-cols-4 sm:divide-y-0">
            <Metric
              label="Open alerts"
              value={summary.openAlerts}
              hint={`${summary.slaBreachedAlerts} SLA breached`}
            />
            <Metric
              label="Acknowledgement"
              value={percent(summary.acknowledgementRate)}
              hint={`${summary.acknowledgedAlerts} acknowledged`}
            />
            <Metric
              label="Mean time to repair"
              value={hours(summary.meanTimeToRepairHours)}
              hint={`${summary.completedWorkOrders} completed orders`}
            />
            <Metric
              label="Telemetry"
              value={summary.measurements}
              hint={`${summary.assets} assets`}
            />
          </div>

          <div className="grid gap-4 xl:grid-cols-[1.15fr_0.85fr]">
            <Panel>
              <PanelHeader
                title="Operational health"
                description="Alert and maintenance outcomes"
                actions={
                  <StatusBadge
                    value={summary.slaBreachedAlerts > 0 ? 'CRITICAL' : 'HEALTHY'}
                    label={
                      summary.slaBreachedAlerts > 0
                        ? `${summary.slaBreachedAlerts} SLA BREACHED`
                        : 'SLA HEALTHY'
                    }
                  />
                }
              />
              <PanelBody>
                <dl className="divide-y divide-line-subtle">
                  {[
                    ['Open alerts', summary.openAlerts],
                    ['Acknowledged alerts', summary.acknowledgedAlerts],
                    ['Closed alerts', summary.closedAlerts],
                    ['SLA-breached alerts', summary.slaBreachedAlerts],
                    ['Work orders', summary.workOrders],
                    ['Completed work orders', summary.completedWorkOrders],
                    ['Acknowledgement rate', percent(summary.acknowledgementRate)],
                    ['Mean time to repair', hours(summary.meanTimeToRepairHours)],
                    ['Measurements ingested', summary.measurements],
                    ['Registered assets', summary.assets],
                  ].map(([label, value]) => (
                    <div key={String(label)} className="flex items-center justify-between gap-4 py-2.5">
                      <dt className="text-label text-content-muted">{label}</dt>
                      <dd className="font-mono text-code tabular text-content-primary">{value}</dd>
                    </div>
                  ))}
                </dl>
              </PanelBody>
            </Panel>

            <Panel>
              <PanelHeader title="Source freshness" description="Last aggregation" />
              <PanelBody className="space-y-4">
                <div>
                  <p className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
                    Generated at
                  </p>
                  <p className="mt-1 font-mono text-code tabular text-content-primary">
                    {formatUtc(summary.generatedAt)}
                  </p>
                </div>
                <div className="border-l-2 border-line-strong pl-3">
                  <p className="text-label text-content-secondary">
                    MTTR uses work-order started/completed timestamps. Acknowledgement rate
                    counts acknowledged and closed alerts over all alerts. No synthetic values
                    are inserted when a service has no data.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <StatusBadge value={summary.workOrders > 0 ? 'ACTIVE' : 'NEUTRAL'} label={`${summary.workOrders} work orders`} />
                  <StatusBadge value={summary.assets > 0 ? 'ACTIVE' : 'NEUTRAL'} label={`${summary.assets} assets`} />
                </div>
              </PanelBody>
            </Panel>
          </div>
        </>
      ) : null}
    </div>
  );
}
