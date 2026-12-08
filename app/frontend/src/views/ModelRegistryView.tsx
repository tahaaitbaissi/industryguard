import { useState } from 'react';
import { Plus } from 'lucide-react';
import { createModel, listModels, promoteModel } from '@/api';
import type { ModelVersion } from '@/types';
import { describeError, formatUtc, shortId } from '@/utils';
import { useRemoteList } from '@/hooks/useRemoteList';
import { PageHeader } from '@/components/page';
import { Button } from '@/components/ui/button';
import { CopyButton } from '@/components/ui/copy-button';
import { Panel, PanelHeader } from '@/components/ui/panel';
import { StatusBadge } from '@/components/ui/status-badge';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { EmptyState, ErrorState, LoadingRows } from '@/components/states';
import { CreateModelSheet } from '@/components/sheets/CreateModelSheet';

interface ModelRegistryViewProps {
  isAdmin: boolean;
}

function metricsLabel(model: ModelVersion): string {
  const parts: string[] = [];
  if (typeof model.metrics.macroF1 === 'number') {
    parts.push(`F1 ${model.metrics.macroF1.toFixed(3)}`);
  }
  if (typeof model.metrics.latencyP99Ms === 'number') {
    parts.push(`p99 ${model.metrics.latencyP99Ms.toFixed(0)} ms`);
  }
  return parts.length > 0 ? parts.join(' · ') : '—';
}

export function ModelRegistryView({ isAdmin }: ModelRegistryViewProps) {
  const models = useRemoteList(listModels);
  const [createOpen, setCreateOpen] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [notice, setNotice] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);

  async function handleCreate(input: Parameters<typeof createModel>[0]) {
    await createModel(input);
    await models.reload();
    setNotice({ tone: 'success', text: `Model ${input.name} ${input.version} registered in STAGING.` });
  }

  async function handlePromote(model: ModelVersion) {
    setBusyId(model.id);
    setNotice(null);
    try {
      await promoteModel(model.id);
      await models.reload();
      setNotice({
        tone: 'success',
        text: `${model.name} ${model.version} promoted to PRODUCTION; previous production archived.`,
      });
    } catch (caught) {
      setNotice({ tone: 'error', text: describeError(caught) });
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="Analytics & MLOps / Model registry"
        title="Model registry"
        description="Versioned artifacts, evaluation metrics and production promotion control."
        actions={
          <>
            <Button type="button" variant="secondary" size="sm" onClick={() => void models.reload()}>
              Refresh
            </Button>
            <Button type="button" variant="primary" size="sm" onClick={() => setCreateOpen(true)}>
              <Plus size={14} strokeWidth={1.5} aria-hidden="true" />
              Register model
            </Button>
          </>
        }
      />

      {notice && (
        <div
          className={`mb-3 rounded-md border px-3 py-2 text-label ${
            notice.tone === 'success'
              ? 'border-[var(--color-status-healthy-border)] bg-[var(--color-status-healthy-surface)] text-status-healthy'
              : 'border-[var(--color-status-critical-border)] bg-[var(--color-status-critical-surface)] text-status-critical'
          }`}
          role="status"
        >
          {notice.text}
        </div>
      )}

      <Panel>
        <PanelHeader
          title="Registered versions"
          description="One production version per model name"
          count={models.items.length}
        />
        {models.error ? (
          <ErrorState message={models.error} onRetry={() => void models.reload()} />
        ) : models.loading && models.items.length === 0 ? (
          <LoadingRows rows={6} />
        ) : models.items.length === 0 ? (
          <EmptyState
            title="No model versions registered"
            description="Register a trained artifact with its SHA-256 checksum to begin staging and promotion."
          />
        ) : (
          <>
            <div className="divide-y divide-line-subtle lg:hidden">
              {models.items.map((model) => (
                <div key={model.id} className="px-4 py-3">
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <p className="truncate text-body text-content-primary">{model.name}</p>
                      <p className="mt-0.5 font-mono text-code text-content-muted">
                        {model.version}
                      </p>
                    </div>
                    <StatusBadge value={model.stage} />
                  </div>
                  <p className="mt-2 flex items-center gap-1 font-mono text-[10px] text-content-muted">
                    sha {shortId(model.artifactChecksum)}
                    <CopyButton value={model.artifactChecksum} label="Copy checksum" />
                  </p>
                  <p className="mt-1 font-mono text-[10px] text-content-secondary">
                    {metricsLabel(model)}
                  </p>
                  <div className="mt-2 flex items-center justify-between gap-2">
                    <span className="font-mono text-[10px] text-content-muted">
                      {formatUtc(model.createdAt)}
                    </span>
                    {model.stage === 'STAGING' && (
                      <Button
                        type="button"
                        variant="secondary"
                        size="sm"
                        disabled={!isAdmin || busyId === model.id}
                        title={!isAdmin ? 'Requires ADMIN role' : 'Promote to production'}
                        onClick={() => void handlePromote(model)}
                      >
                        {busyId === model.id ? 'Promoting…' : 'Promote'}
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>

            <div className="hidden lg:block">
              <Table className="min-w-[900px]">
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead>Model</TableHead>
                    <TableHead>Version</TableHead>
                    <TableHead>Stage</TableHead>
                    <TableHead>Checksum</TableHead>
                    <TableHead>Metrics</TableHead>
                    <TableHead>Registered (UTC)</TableHead>
                    <TableHead className="text-right">Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {models.items.map((model) => (
                    <TableRow key={model.id}>
                      <TableCell>
                        <span className="text-body text-content-primary">{model.name}</span>
                      </TableCell>
                      <TableCell>
                        <span className="font-mono text-code text-content-secondary">
                          {model.version}
                        </span>
                      </TableCell>
                      <TableCell>
                        <StatusBadge value={model.stage} />
                      </TableCell>
                      <TableCell>
                        <span className="flex items-center gap-1">
                          <code className="font-mono text-code text-content-muted">
                            {shortId(model.artifactChecksum)}
                          </code>
                          <CopyButton
                            value={model.artifactChecksum}
                            label="Copy checksum"
                          />
                        </span>
                      </TableCell>
                      <TableCell>
                        <span className="font-mono text-code text-content-secondary">
                          {metricsLabel(model)}
                        </span>
                      </TableCell>
                      <TableCell>
                        <span className="whitespace-nowrap font-mono text-code tabular text-content-secondary">
                          {formatUtc(model.createdAt)}
                        </span>
                      </TableCell>
                      <TableCell className="text-right">
                        {model.stage === 'STAGING' ? (
                          <Button
                            type="button"
                            variant="secondary"
                            size="sm"
                            disabled={!isAdmin || busyId === model.id}
                            title={!isAdmin ? 'Requires ADMIN role' : 'Promote to production'}
                            onClick={() => void handlePromote(model)}
                          >
                            {busyId === model.id ? 'Promoting…' : 'Promote'}
                          </Button>
                        ) : (
                          <span className="font-mono text-code text-content-muted">—</span>
                        )}
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </>
        )}
      </Panel>

      <CreateModelSheet open={createOpen} onOpenChange={setCreateOpen} onCreate={handleCreate} />
    </div>
  );
}
