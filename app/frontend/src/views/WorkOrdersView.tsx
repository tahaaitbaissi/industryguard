import type { Asset, WorkOrder } from '@/types';
import { Button } from '@/components/ui/button';
import { PageHeader } from '@/components/page';
import { Panel, PanelHeader } from '@/components/ui/panel';
import { WorkOrderTable } from '@/components/tables/WorkOrderTable';
import { EmptyState, ErrorState, LoadingRows } from '@/components/states';

interface WorkOrdersViewProps {
  workOrders: WorkOrder[];
  assets: Asset[];
  loading: boolean;
  error: string;
  canOperate: boolean;
  busyId: string | null;
  onStart: (workOrder: WorkOrder) => void;
  onComplete: (workOrder: WorkOrder) => void;
  onReload: () => void;
}

export function WorkOrdersView({
  workOrders,
  assets,
  loading,
  error,
  canOperate,
  busyId,
  onStart,
  onComplete,
  onReload,
}: WorkOrdersViewProps) {
  return (
    <div>
      <PageHeader
        eyebrow="Operations / Work orders"
        title="Work orders"
        description="Maintenance follow-up created from acknowledged incidents."
        actions={
          <Button type="button" variant="secondary" size="sm" onClick={onReload}>
            Refresh
          </Button>
        }
      />

      <Panel>
        <PanelHeader title="Maintenance queue" count={workOrders.length} />
        {error ? (
          <ErrorState message={error} onRetry={onReload} />
        ) : loading && workOrders.length === 0 ? (
          <LoadingRows rows={7} />
        ) : workOrders.length === 0 ? (
          <EmptyState
            title="No work orders"
            description="Work orders created from alerts appear here for assignment and execution."
          />
        ) : (
          <WorkOrderTable
            workOrders={workOrders}
            assets={assets}
            canOperate={canOperate}
            busyId={busyId}
            onStart={onStart}
            onComplete={onComplete}
          />
        )}
      </Panel>
    </div>
  );
}
