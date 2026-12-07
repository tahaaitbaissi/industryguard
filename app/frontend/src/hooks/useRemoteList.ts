import { useCallback, useEffect, useRef, useState } from 'react';
import { describeError } from '../utils';

export interface RemoteList<T> {
  items: T[];
  loading: boolean;
  error: string;
  reload: () => Promise<void>;
}

/**
 * Loads a list from the gateway, keeping the previous items visible during a refresh.
 * Stale responses from unmounted or superseded requests are ignored.
 */
export function useRemoteList<T>(load: () => Promise<T[]>): RemoteList<T> {
  const [items, setItems] = useState<T[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const requestId = useRef(0);

  const reload = useCallback(async () => {
    const id = requestId.current + 1;
    requestId.current = id;
    setLoading(true);
    setError('');

    try {
      const next = await load();
      if (id === requestId.current) {
        setItems(next);
      }
    } catch (caught) {
      if (id === requestId.current) {
        setError(describeError(caught));
      }
    } finally {
      if (id === requestId.current) {
        setLoading(false);
      }
    }
  }, [load]);

  useEffect(() => {
    void reload();
    return () => {
      requestId.current += 1;
    };
  }, [reload]);

  return { items, loading, error, reload };
}
