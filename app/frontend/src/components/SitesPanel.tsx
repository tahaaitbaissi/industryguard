import { useState, type FormEvent } from 'react';
import { createSite } from '../api';
import type { RemoteList } from '../hooks/useRemoteList';
import type { Site } from '../types';
import { describeError } from '../utils';
import { EmptyState, ErrorState, LoadingState } from './StateViews';

interface SitesPanelProps {
  sites: RemoteList<Site>;
}

export function SitesPanel({ sites }: SitesPanelProps) {
  const { items, loading, error, reload } = sites;

  const [name, setName] = useState('');
  const [country, setCountry] = useState('');
  const [creating, setCreating] = useState(false);
  const [formError, setFormError] = useState('');
  const [success, setSuccess] = useState('');

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();
    const trimmedCountry = country.trim();

    if (!trimmedName) {
      setFormError('A site name is required.');
      return;
    }

    setCreating(true);
    setFormError('');
    setSuccess('');

    try {
      const created = await createSite({ name: trimmedName, country: trimmedCountry });
      setName('');
      setCountry('');
      setSuccess(`Site “${created.name}” created.`);
      await reload();
    } catch (caught) {
      setFormError(describeError(caught));
    } finally {
      setCreating(false);
    }
  }

  return (
    <section className="panel panel-sites" id="sites" aria-labelledby="sites-heading">
      <header className="panel-header">
        <div>
          <h2 id="sites-heading">Sites</h2>
          <p>Physical locations in your tenant.</p>
        </div>
        <span className="count-badge" aria-label={`${items.length} sites`}>
          {loading && items.length === 0 ? '…' : items.length}
        </span>
      </header>

      <div className="panel-body">
        <form className="create-form" onSubmit={handleCreate} noValidate>
          <div className="create-form-heading">
            <h3>Add a site</h3>
            <span>Name is required</span>
          </div>

          <div className="form-grid">
            <div className="field">
              <label htmlFor="site-name">Site name</label>
              <input
                id="site-name"
                className="input"
                type="text"
                value={name}
                maxLength={160}
                placeholder="Casablanca plant"
                onChange={(event) => {
                  setName(event.target.value);
                  setFormError('');
                }}
                disabled={creating}
              />
            </div>
            <div className="field">
              <label htmlFor="site-country">Country</label>
              <input
                id="site-country"
                className="input"
                type="text"
                value={country}
                maxLength={80}
                placeholder="MA"
                onChange={(event) => {
                  setCountry(event.target.value);
                  setFormError('');
                }}
                disabled={creating}
              />
            </div>
          </div>

          {formError && (
            <p className="form-message form-error" role="alert">
              {formError}
            </p>
          )}
          {success && (
            <p className="form-message form-success" role="status">
              {success}
            </p>
          )}

          <button type="submit" className="btn btn-primary btn-block" disabled={creating}>
            {creating ? (
              <>
                <span className="spinner" aria-hidden="true" />
                Creating…
              </>
            ) : (
              'Create site'
            )}
          </button>
        </form>

        {error && <ErrorState message={error} onRetry={() => void reload()} />}
        {loading && items.length === 0 && <LoadingState label="Loading sites…" />}

        {!loading && !error && items.length === 0 && (
          <EmptyState
            title="No sites yet"
            hint="Create the first site to start building the asset inventory."
          />
        )}

        {items.length > 0 && (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Site</th>
                  <th scope="col">Country</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((site) => (
                  <tr key={site.id}>
                    <td data-label="Site">
                      <span className="cell-strong">{site.name}</span>
                      <span className="cell-sub">ID {site.id.slice(0, 8)}</span>
                    </td>
                    <td data-label="Country">{site.country?.trim() || '—'}</td>
                    <td data-label="Status">
                      <span className={`status-pill ${site.active ? 'is-active' : 'is-inactive'}`}>
                        {site.active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
