import { Plus } from 'lucide-react';
import type { Asset, Site } from '@/types';
import { Button } from '@/components/ui/button';
import { PageHeader } from '@/components/page';
import { Panel, PanelHeader } from '@/components/ui/panel';
import { SiteTable } from '@/components/tables/SiteTable';
import { EmptyState, ErrorState, LoadingRows } from '@/components/states';

interface SitesViewProps {
  sites: Site[];
  assets: Asset[];
  loading: boolean;
  error: string;
  onCreate: () => void;
  onReload: () => void;
}

export function SitesView({ sites, assets, loading, error, onCreate, onReload }: SitesViewProps) {
  return (
    <div>
      <PageHeader
        eyebrow="Asset registry / Sites"
        title="Sites & production lines"
        description="Physical locations scoping the asset registry, telemetry and alert visibility."
        actions={
          <>
            <Button type="button" variant="secondary" size="sm" onClick={onReload}>
              Refresh
            </Button>
            <Button type="button" variant="primary" size="sm" onClick={onCreate}>
              <Plus size={14} strokeWidth={1.5} aria-hidden="true" />
              Register site
            </Button>
          </>
        }
      />

      <Panel>
        <PanelHeader title="Registered sites" count={sites.length} />
        {error ? (
          <ErrorState message={error} onRetry={onReload} />
        ) : loading && sites.length === 0 ? (
          <LoadingRows rows={6} />
        ) : sites.length === 0 ? (
          <EmptyState
            title="No sites registered"
            description="Create the first site to scope assets, sensors and alerts."
          />
        ) : (
          <SiteTable sites={sites} assets={assets} />
        )}
      </Panel>
    </div>
  );
}
