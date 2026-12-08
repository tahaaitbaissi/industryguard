import type { Asset, WorkOrder } from '@/types';
import { formatUtc } from '@/utils';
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

interface WorkOrderTableProps {
  workOrders: WorkOrder[];
  assets: Asset[];
  canOperate: boolean;
  busyId: string | null;
  onStart: (workOrder: WorkOrder) => void;
  onComplete: (workOrder: WorkOrder) => void;
}

function WorkOrderAction({
  workOrder,
  canOperate,
  busy,
  onStart,
  onComplete,
}: {
  workOrder: WorkOrder;
  canOperate: boolean;
  busy: boolean;
  onStart: (workOrder: WorkOrder) => void;
  onComplete: (workOrder: WorkOrder) => void;
}) {
  if (workOrder.status === 'OPEN') {
    return (
      <Button
        type="button"
        variant="secondary"
        size="sm"
        disabled={!canOperate || busy}
        title={!canOperate ? 'Requires OPERATOR role' : 'Start work order'}
        onClick={() => onStart(workOrder)}
      >
        {busy ? 'Working…' : 'Start'}
      </Button>
    );
  }
  if (workOrder.status === 'IN_PROGRESS') {
    return (
      <Button
        type="button"
        variant="primary"
        size="sm"
        disabled={!canOperate || busy}
        title={!canOperate ? 'Requires OPERATOR role' : 'Complete work order'}
        onClick={() => onComplete(workOrder)}
      >
        {busy ? 'Working…' : 'Complete'}
      </Button>
    );
  }
  return <span className="font-mono text-code text-content-muted">—</span>;
}

export function WorkOrderTable({
  workOrders,
  assets,
  canOperate,
  busyId,
  onStart,
  onComplete,
}: WorkOrderTableProps) {
  const assetById = new Map(assets.map((asset) => [asset.id, asset]));

  return (
    <>
      <div className="divide-y divide-line-subtle lg:hidden">
        {workOrders.map((workOrder) => (
          <div key={workOrder.id} className="px-4 py-3">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="truncate text-body text-content-primary">{workOrder.title}</p>
                <p className="mt-0.5 font-mono text-[10px] text-content-muted">
                  {assetById.get(workOrder.assetId)?.code ?? workOrder.assetId.slice(0, 8)}
                </p>
              </div>
              <StatusBadge value={workOrder.status} />
            </div>
            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="font-mono text-[10px] tabular text-content-muted">
                {formatUtc(workOrder.createdAt)}
              </span>
              <StatusBadge value={workOrder.priority} />
            </div>
            {workOrder.verdict && (
              <p className="mt-1 text-label text-content-muted">
                {workOrder.verdict.replace('_', ' ')}
                {workOrder.rootCause ? ` · ${workOrder.rootCause}` : ''}
              </p>
            )}
            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="truncate text-label text-content-secondary">
                {workOrder.assignee?.trim() || 'Unassigned'}
              </span>
              <WorkOrderAction
                workOrder={workOrder}
                canOperate={canOperate}
                busy={busyId === workOrder.id}
                onStart={onStart}
                onComplete={onComplete}
              />
            </div>
          </div>
        ))}
      </div>

      <div className="hidden lg:block">
        <Table className="min-w-[900px]">
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead>Work order</TableHead>
              <TableHead>Asset</TableHead>
              <TableHead>Assignee</TableHead>
              <TableHead>Priority</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Created (UTC)</TableHead>
              <TableHead className="text-right">Action</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {workOrders.map((workOrder) => {
              const asset = assetById.get(workOrder.assetId);
              return (
                <TableRow key={workOrder.id}>
                  <TableCell>
                    <span className="block max-w-[36ch] truncate text-body text-content-primary">
                      {workOrder.title}
                    </span>
                    <span className="mt-0.5 block font-mono text-[10px] text-content-muted">
                      {workOrder.verdict
                        ? `${workOrder.verdict.replace('_', ' ')}${workOrder.rootCause ? ` · ${workOrder.rootCause}` : ''}`
                        : workOrder.id.slice(0, 8)}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className="font-mono text-code text-content-secondary">
                      {asset?.code ?? workOrder.assetId.slice(0, 8)}
                    </span>
                  </TableCell>
                  <TableCell>
                    <span className="text-body text-content-secondary">
                      {workOrder.assignee?.trim() || 'Unassigned'}
                    </span>
                  </TableCell>
                  <TableCell>
                    <StatusBadge value={workOrder.priority} />
                  </TableCell>
                  <TableCell>
                    <StatusBadge value={workOrder.status} />
                  </TableCell>
                  <TableCell>
                    <span className="whitespace-nowrap font-mono text-code tabular text-content-secondary">
                      {formatUtc(workOrder.createdAt)}
                    </span>
                  </TableCell>
                  <TableCell className="text-right">
                    <WorkOrderAction
                      workOrder={workOrder}
                      canOperate={canOperate}
                      busy={busyId === workOrder.id}
                      onStart={onStart}
                      onComplete={onComplete}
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
