import type { Asset, Site } from '@/types';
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
import { Button } from '@/components/ui/button';

interface AssetSheetProps {
  asset: Asset | null;
  site?: Site;
  onOpenChange: (open: boolean) => void;
}

export function AssetSheet({ asset, site, onOpenChange }: AssetSheetProps) {
  if (!asset) {
    return null;
  }

  return (
    <Sheet open onOpenChange={onOpenChange}>
      <SheetContent>
        <SheetHeader>
          <div className="flex flex-wrap items-center gap-1.5">
            <StatusBadge value={asset.criticality} />
            <StatusBadge value={asset.active ? 'ACTIVE' : 'INACTIVE'} />
          </div>
          <SheetTitle className="mt-2">{asset.name}</SheetTitle>
          <SheetDescription>
            <span className="font-mono">{asset.code}</span>
          </SheetDescription>
        </SheetHeader>

        <SheetBody>
          <div className="rounded-md border border-line-subtle bg-surface-elevated p-3">
            <div className="flex items-center gap-2">
              <code className="font-mono text-code text-content-primary">{asset.code}</code>
              <CopyButton value={asset.code} label="Copy asset code" />
            </div>
            <p className="mt-1 text-body text-content-secondary">
              {asset.category?.trim() || 'Uncategorised'}
            </p>
          </div>

          <dl className="mt-4 divide-y divide-line-subtle">
            <div className="flex items-center justify-between gap-4 py-2.5">
              <dt className="text-label text-content-muted">Site</dt>
              <dd className="text-right text-body text-content-secondary">
                {site?.name ?? 'Unknown site'}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4 py-2.5">
              <dt className="text-label text-content-muted">Criticality</dt>
              <dd>
                <StatusBadge value={asset.criticality} />
              </dd>
            </div>
            <div className="flex items-center justify-between gap-4 py-2.5">
              <dt className="text-label text-content-muted">Asset ID</dt>
              <dd className="flex items-center gap-1 font-mono text-code text-content-secondary">
                {asset.id}
                <CopyButton value={asset.id} label="Copy asset id" />
              </dd>
            </div>
          </dl>
        </SheetBody>

        <SheetFooter>
          <Button type="button" variant="outline" size="sm" onClick={() => onOpenChange(false)}>
            Close
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
