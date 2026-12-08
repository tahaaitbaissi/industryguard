import { useState, type FormEvent } from 'react';
import { X } from 'lucide-react';
import type { CompleteWorkOrderInput, SparePart, WorkOrder } from '@/types';
import { describeError } from '@/utils';
import { Button } from '@/components/ui/button';
import { Input, Textarea } from '@/components/ui/input';
import {
  Sheet,
  SheetBody,
  SheetContent,
  SheetDescription,
  SheetFooter,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';

const ROOT_CAUSES = [
  'Bearing wear',
  'Lubrication failure',
  'Misalignment',
  'Overheating',
  'Sensor or wiring fault',
  'Operator error',
  'Unknown',
];

interface WorkOrderFeedbackSheetProps {
  workOrder: WorkOrder | null;
  onOpenChange: (open: boolean) => void;
  onSubmit: (workOrder: WorkOrder, feedback: CompleteWorkOrderInput) => Promise<void>;
}

function emptyPart(): SparePart {
  return { sku: '', quantity: 1 };
}

export function WorkOrderFeedbackSheet({
  workOrder,
  onOpenChange,
  onSubmit,
}: WorkOrderFeedbackSheetProps) {
  const [verdict, setVerdict] = useState<'CONFIRMED' | 'FALSE_POSITIVE'>('CONFIRMED');
  const [rootCause, setRootCause] = useState('');
  const [confirmedLabel, setConfirmedLabel] = useState('');
  const [notes, setNotes] = useState('');
  const [parts, setParts] = useState<SparePart[]>([emptyPart()]);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (!workOrder) {
    return null;
  }

  const order = workOrder;

  function updatePart(index: number, patch: Partial<SparePart>) {
    setParts((current) =>
      current.map((part, position) => (position === index ? { ...part, ...patch } : part)),
    );
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!rootCause.trim() || !confirmedLabel.trim()) {
      setError('Root cause and confirmed label are required.');
      return;
    }
    const spareParts = parts
      .filter((part) => part.sku.trim())
      .map((part) => ({ sku: part.sku.trim(), quantity: part.quantity }));

    setSubmitting(true);
    setError('');
    try {
      await onSubmit(order, {
        verdict,
        rootCause: rootCause.trim(),
        confirmedLabel: confirmedLabel.trim(),
        notes: notes.trim() || undefined,
        spareParts,
      });
      onOpenChange(false);
    } catch (caught) {
      setError(describeError(caught));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Sheet open onOpenChange={onOpenChange}>
      <SheetContent>
        <SheetHeader>
          <SheetTitle>Complete work order</SheetTitle>
          <SheetDescription>
            Technician feedback is required before the work order can be closed.
          </SheetDescription>
        </SheetHeader>

        <form onSubmit={handleSubmit} className="flex min-h-0 flex-1 flex-col">
          <SheetBody className="space-y-5">
            {error && (
              <div
                className="rounded-md border border-[var(--color-status-critical-border)] bg-[var(--color-status-critical-surface)] px-3 py-2 text-label text-status-critical"
                role="alert"
              >
                {error}
              </div>
            )}

            <fieldset className="space-y-2">
              <legend className="text-label text-content-secondary">Verdict</legend>
              <div className="grid grid-cols-2 gap-2">
                {(['CONFIRMED', 'FALSE_POSITIVE'] as const).map((value) => (
                  <label
                    key={value}
                    className={`flex cursor-pointer items-center gap-2 rounded-md border px-3 py-2 text-label ${
                      verdict === value
                        ? 'border-accent bg-surface-elevated text-content-primary'
                        : 'border-line-subtle bg-surface-elevated text-content-secondary'
                    }`}
                  >
                    <input
                      type="radio"
                      name="verdict"
                      value={value}
                      checked={verdict === value}
                      onChange={() => setVerdict(value)}
                      className="accent-[var(--color-accent)]"
                    />
                    {value === 'CONFIRMED' ? 'Confirmed fault' : 'False positive'}
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="space-y-1.5">
              <label htmlFor="root-cause" className="block text-label text-content-secondary">
                Root cause
              </label>
              <Input
                id="root-cause"
                list="root-causes"
                value={rootCause}
                placeholder="Search or type a root cause"
                onChange={(event) => setRootCause(event.target.value)}
                disabled={submitting}
              />
              <datalist id="root-causes">
                {ROOT_CAUSES.map((cause) => (
                  <option key={cause} value={cause} />
                ))}
              </datalist>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="confirmed-label" className="block text-label text-content-secondary">
                Confirmed label
              </label>
              <Input
                id="confirmed-label"
                value={confirmedLabel}
                placeholder="CLASS_1"
                onChange={(event) => setConfirmedLabel(event.target.value)}
                disabled={submitting}
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="feedback-notes" className="block text-label text-content-secondary">
                Notes
              </label>
              <Textarea
                id="feedback-notes"
                value={notes}
                placeholder="Work performed, findings, follow-up"
                onChange={(event) => setNotes(event.target.value)}
                disabled={submitting}
              />
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-label text-content-secondary">Spare parts</span>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setParts((current) => [...current, emptyPart()])}
                  disabled={submitting}
                >
                  Add part
                </Button>
              </div>
              {parts.map((part, index) => (
                <div key={index} className="grid grid-cols-[1fr_90px_32px] gap-2">
                  <Input
                    aria-label={`Spare part ${index + 1} SKU`}
                    value={part.sku}
                    placeholder="BRG-6205"
                    onChange={(event) => updatePart(index, { sku: event.target.value })}
                    disabled={submitting}
                  />
                  <Input
                    aria-label={`Spare part ${index + 1} quantity`}
                    type="number"
                    min={1}
                    value={part.quantity}
                    onChange={(event) =>
                      updatePart(index, { quantity: Number(event.target.value) || 1 })
                    }
                    disabled={submitting}
                  />
                  <Button
                    type="button"
                    variant="ghost"
                    size="icon-sm"
                    aria-label="Remove spare part"
                    onClick={() =>
                      setParts((current) =>
                        current.length === 1 ? [emptyPart()] : current.filter((_, i) => i !== index),
                      )
                    }
                    disabled={submitting}
                  >
                    <X size={14} strokeWidth={1.5} aria-hidden="true" />
                  </Button>
                </div>
              ))}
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
              {submitting ? 'Completing…' : 'Complete work order'}
            </Button>
          </SheetFooter>
        </form>
      </SheetContent>
    </Sheet>
  );
}
