import { useState, type FormEvent } from 'react';
import { describeError } from '@/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Sheet,
  SheetBody,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';

interface CreateSiteSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreate: (input: { name: string; country: string }) => Promise<void>;
}

export function CreateSiteSheet({ open, onOpenChange, onCreate }: CreateSiteSheetProps) {
  const [name, setName] = useState('');
  const [country, setCountry] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedName = name.trim();
    if (!trimmedName) {
      setError('A site name is required.');
      return;
    }

    setSubmitting(true);
    setError('');
    try {
      await onCreate({ name: trimmedName, country: country.trim() });
      setName('');
      setCountry('');
      onOpenChange(false);
    } catch (caught) {
      setError(describeError(caught));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent>
        <SheetHeader>
          <SheetTitle>Register site</SheetTitle>
          <SheetDescription>
            Sites scope assets, measurements and alert visibility for this tenant.
          </SheetDescription>
        </SheetHeader>

        <form onSubmit={handleSubmit} className="flex min-h-0 flex-1 flex-col">
          <SheetBody className="space-y-4">
            {error && (
              <div
                className="rounded-md border border-[var(--color-status-critical-border)] bg-[var(--color-status-critical-surface)] px-3 py-2 text-label text-status-critical"
                role="alert"
              >
                {error}
              </div>
            )}

            <div className="space-y-1.5">
              <label htmlFor="site-name" className="block text-label text-content-secondary">
                Site name
              </label>
              <Input
                id="site-name"
                value={name}
                maxLength={160}
                placeholder="Casablanca plant"
                onChange={(event) => {
                  setName(event.target.value);
                  setError('');
                }}
                disabled={submitting}
                autoFocus
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="site-country" className="block text-label text-content-secondary">
                Country
              </label>
              <Input
                id="site-country"
                value={country}
                maxLength={80}
                placeholder="MA"
                onChange={(event) => {
                  setCountry(event.target.value);
                  setError('');
                }}
                disabled={submitting}
              />
            </div>
          </SheetBody>

          <SheetFooter>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => onOpenChange(false)}
              disabled={submitting}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" size="sm" disabled={submitting}>
              {submitting ? 'Creating…' : 'Create site'}
            </Button>
          </SheetFooter>
        </form>
      </SheetContent>
    </Sheet>
  );
}
