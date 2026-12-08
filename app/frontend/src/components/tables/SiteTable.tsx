import type { Asset, Site } from '@/types';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { StatusBadge } from '@/components/ui/status-badge';

interface SiteTableProps {
  sites: Site[];
  assets: Asset[];
}

export function SiteTable({ sites, assets }: SiteTableProps) {
  const assetCount = new Map<string, number>();
  for (const asset of assets) {
    assetCount.set(asset.siteId, (assetCount.get(asset.siteId) ?? 0) + 1);
  }

  return (
    <>
      <div className="divide-y divide-line-subtle lg:hidden">
        {sites.map((site) => (
          <div key={site.id} className="px-4 py-3">
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="truncate text-body text-content-primary">{site.name}</p>
                <p className="mt-0.5 font-mono text-[10px] text-content-muted">
                  {site.id.slice(0, 8)}
                </p>
              </div>
              <StatusBadge value={site.active ? 'ACTIVE' : 'INACTIVE'} />
            </div>
            <div className="mt-2 flex items-center gap-4 font-mono text-code text-content-secondary">
              <span>{site.country?.trim() || '—'}</span>
              <span className="tabular">{assetCount.get(site.id) ?? 0} assets</span>
            </div>
          </div>
        ))}
      </div>

      <div className="hidden lg:block">
        <Table>
          <TableHeader>
            <TableRow className="hover:bg-transparent">
              <TableHead>Site</TableHead>
              <TableHead>Country</TableHead>
              <TableHead>Assets</TableHead>
              <TableHead>Status</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {sites.map((site) => (
              <TableRow key={site.id}>
                <TableCell>
                  <span className="block text-body text-content-primary">{site.name}</span>
                  <span className="mt-0.5 block font-mono text-[10px] text-content-muted">
                    {site.id.slice(0, 8)}
                  </span>
                </TableCell>
                <TableCell>
                  <span className="font-mono text-code text-content-secondary">
                    {site.country?.trim() || '—'}
                  </span>
                </TableCell>
                <TableCell>
                  <span className="font-mono text-code tabular text-content-secondary">
                    {assetCount.get(site.id) ?? 0}
                  </span>
                </TableCell>
                <TableCell>
                  <StatusBadge value={site.active ? 'ACTIVE' : 'INACTIVE'} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </>
  );
}
