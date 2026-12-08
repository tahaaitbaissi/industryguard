import type { Asset, Site } from '@/types';
import { CopyButton } from '@/components/ui/copy-button';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { StatusBadge } from '@/components/ui/status-badge';

interface AssetTableProps {
  assets: Asset[];
  sites: Site[];
  onOpen: (asset: Asset) => void;
  compact?: boolean;
}

export function AssetTable({ assets, sites, onOpen, compact = false }: AssetTableProps) {
  const siteById = new Map(sites.map((site) => [site.id, site]));

  return (
    <>
      <div className="divide-y divide-line-subtle lg:hidden">
        {assets.map((asset) => (
          <div
            key={asset.id}
            role="button"
            tabIndex={0}
            className="block w-full px-4 py-3 text-left transition-colors hover:bg-surface-hover"
            onClick={() => onOpen(asset)}
            onKeyDown={(event) => {
              if (event.target !== event.currentTarget) {
                return;
              }
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                onOpen(asset);
              }
            }}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="truncate text-body text-content-primary">{asset.name}</p>
                <p className="mt-0.5 flex items-center gap-1">
                  <code className="truncate font-mono text-[10px] text-content-muted">
                    {asset.code}
                  </code>
                  <span onClick={(event) => event.stopPropagation()}>
                    <CopyButton value={asset.code} label="Copy asset code" />
                  </span>
                </p>
              </div>
              <StatusBadge value={asset.criticality} />
            </div>
            <div className="mt-2 flex items-center justify-between gap-2">
              <span className="truncate text-label text-content-muted">
                {siteById.get(asset.siteId)?.name ?? 'Unknown site'}
              </span>
              <StatusBadge value={asset.active ? 'ACTIVE' : 'INACTIVE'} />
            </div>
          </div>
        ))}
      </div>

      <div className="hidden lg:block">
        <Table className={compact ? 'min-w-0' : 'min-w-[760px]'}>
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead>Asset</TableHead>
              {!compact && <TableHead>Code</TableHead>}
              {!compact && <TableHead>Site</TableHead>}
              <TableHead>Criticality</TableHead>
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {assets.map((asset) => (
              <TableRow
                key={asset.id}
                className="cursor-pointer"
                onClick={() => onOpen(asset)}
                tabIndex={0}
                onKeyDown={(event) => {
                  if (event.target !== event.currentTarget) {
                    return;
                  }
                  if (event.key === 'Enter' || event.key === ' ') {
                    event.preventDefault();
                    onOpen(asset);
                  }
                }}
              >
                <TableCell>
                  <span className="block truncate text-body text-content-primary">
                    {asset.name}
                  </span>
                  {compact ? (
                    <span className="mt-0.5 flex items-center gap-1">
                      <code className="truncate font-mono text-[10px] text-content-muted">
                        {asset.code}
                      </code>
                      <span onClick={(event) => event.stopPropagation()}>
                        <CopyButton value={asset.code} label="Copy asset code" />
                      </span>
                    </span>
                  ) : (
                    <span className="mt-0.5 block text-label text-content-muted">
                      {asset.category?.trim() || 'Uncategorised'}
                    </span>
                  )}
                </TableCell>
                {!compact && (
                  <TableCell>
                    <span className="flex items-center gap-1">
                      <code className="whitespace-nowrap font-mono text-code text-content-secondary">
                        {asset.code}
                      </code>
                      <span onClick={(event) => event.stopPropagation()}>
                        <CopyButton value={asset.code} label="Copy asset code" />
                      </span>
                    </span>
                  </TableCell>
                )}
                {!compact && (
                  <TableCell>
                    <span className="block max-w-[180px] truncate text-body text-content-secondary">
                      {siteById.get(asset.siteId)?.name ?? 'Unknown site'}
                    </span>
                  </TableCell>
                )}
                <TableCell>
                  <StatusBadge value={asset.criticality} />
                </TableCell>
                <TableCell>
                  <StatusBadge value={asset.active ? 'ACTIVE' : 'INACTIVE'} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </>
  );
}
