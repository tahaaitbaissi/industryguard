import { useState, type FormEvent } from 'react';
import type { CreateModelInput } from '@/types';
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

interface CreateModelSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onCreate: (input: CreateModelInput) => Promise<void>;
}

export function CreateModelSheet({ open, onOpenChange, onCreate }: CreateModelSheetProps) {
  const [name, setName] = useState('');
  const [version, setVersion] = useState('');
  const [checksum, setChecksum] = useState('');
  const [macroF1, setMacroF1] = useState('');
  const [latency, setLatency] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!name.trim() || !version.trim() || !checksum.trim()) {
      setError('Name, version and artifact checksum are required.');
      return;
    }
    if (!/^[a-fA-F0-9]{64}$/.test(checksum.trim())) {
      setError('Artifact checksum must be a 64-character SHA-256 digest.');
      return;
    }

    const metrics: Record<string, number> = {};
    if (macroF1.trim()) metrics.macroF1 = Number(macroF1);
    if (latency.trim()) metrics.latencyP99Ms = Number(latency);

    setSubmitting(true);
    setError('');
    try {
      await onCreate({
        name: name.trim(),
        version: version.trim(),
        artifactChecksum: checksum.trim().toLowerCase(),
        metrics,
      });
      setName('');
      setVersion('');
      setChecksum('');
      setMacroF1('');
      setLatency('');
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
          <SheetTitle>Register model version</SheetTitle>
          <SheetDescription>
            New versions start in STAGING. Promotion to PRODUCTION is an ADMIN action.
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

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label htmlFor="model-name" className="block text-label text-content-secondary">
                  Model name
                </label>
                <Input
                  id="model-name"
                  value={name}
                  placeholder="forda-cnn"
                  onChange={(event) => setName(event.target.value)}
                  disabled={submitting}
                  autoFocus
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="model-version" className="block text-label text-content-secondary">
                  Version
                </label>
                <Input
                  id="model-version"
                  value={version}
                  placeholder="1.0.0"
                  onChange={(event) => setVersion(event.target.value)}
                  disabled={submitting}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="model-checksum" className="block text-label text-content-secondary">
                SHA-256 artifact checksum
              </label>
              <Input
                id="model-checksum"
                value={checksum}
                maxLength={64}
                placeholder="64 hex characters"
                className="font-mono text-code"
                onChange={(event) => setChecksum(event.target.value)}
                disabled={submitting}
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label htmlFor="model-f1" className="block text-label text-content-secondary">
                  Macro-F1
                </label>
                <Input
                  id="model-f1"
                  type="number"
                  step="0.001"
                  min={0}
                  max={1}
                  value={macroF1}
                  placeholder="0.938"
                  onChange={(event) => setMacroF1(event.target.value)}
                  disabled={submitting}
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="model-latency" className="block text-label text-content-secondary">
                  p99 latency (ms)
                </label>
                <Input
                  id="model-latency"
                  type="number"
                  step="0.1"
                  min={0}
                  value={latency}
                  placeholder="142"
                  onChange={(event) => setLatency(event.target.value)}
                  disabled={submitting}
                />
              </div>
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
              {submitting ? 'Registering…' : 'Register version'}
            </Button>
          </SheetFooter>
        </form>
      </SheetContent>
    </Sheet>
  );
}
