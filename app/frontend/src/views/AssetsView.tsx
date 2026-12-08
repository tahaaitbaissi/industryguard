import type { Asset, Site } from '@/types';
import { Button } from '@/components/ui/button';
import { PageHeader } from '@/components/page';
import { Panel, PanelHeader } from '@/components/ui/panel';
import { AssetTable } from '@/components/tables/AssetTable';
import { EmptyState, ErrorState, LoadingRows } from '@/components/states';

interface AssetsViewProps {
  assets: Asset[];
  sites: Site[];
  loading: boolean;
  error: string;
  onOpen: (asset: Asset) => void;
  onReload: () => void;
}

export function AssetsView({
  assets,
  sites,
  loading,
  error,
  onOpen,
  onReload,
}: AssetsViewProps) {
  return (
    <div>
      <PageHeader
        eyebrow="Asset registry / Assets"
        title="Assets"
        description="Monitored machines with their site, criticality and registry status."
        actions={
          <Button type="button" variant="secondary" size="sm" onClick={onReload}>
            Refresh
          </Button>
        }
      />

      <Panel>
        <PanelHeader title="Registered assets" count={assets.length} />
        {error ? (
          <ErrorState message={error} onRetry={onReload} />
        ) : loading && assets.length === 0 ? (
          <LoadingRows rows={8} />
        ) : assets.length === 0 ? (
          <EmptyState
            title="No assets in this scope"
            description="Register assets against a site or clear the scope filter."
          />
        ) : (
          <AssetTable assets={assets} sites={sites} onOpen={onOpen} />
        )}
      </Panel>
    </div>
  );
}
