import { useCallback, useEffect, useState } from 'react';
import {
  API_BASE_URL,
  AUTH_EXPIRED_EVENT,
  getCurrentUser,
  hasStoredSession,
  login,
  logout,
} from '@/api';
import { Brand } from '@/components/Brand';
import { Dashboard } from '@/components/Dashboard';
import { LoginScreen } from '@/components/LoginScreen';
import { Button } from '@/components/ui/button';
import type { UserProfile } from '@/types';
import { describeError } from '@/utils';

interface SessionRecoveryProps {
  message: string;
  onRetry: () => void;
  onSignOut: () => void;
}

function SessionRecovery({ message, onRetry, onSignOut }: SessionRecoveryProps) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas p-4">
      <div className="w-full max-w-[420px] rounded-lg border border-line-subtle bg-surface p-6">
        <Brand />
        <h1 className="mt-6 text-h2 text-content-primary">Session check failed</h1>
        <p className="mt-1 text-body text-content-secondary">
          Your saved session could not be validated against the gateway.
        </p>
        <div
          className="mt-4 rounded-md border border-[var(--color-status-critical-border)] bg-[var(--color-status-critical-surface)] px-3 py-2 text-label text-status-critical"
          role="alert"
        >
          {message}
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Button type="button" variant="primary" size="sm" onClick={onRetry}>
            Try again
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={onSignOut}>
            Sign out
          </Button>
        </div>
        <p className="mt-4 font-mono text-[10px] text-content-muted">
          Gateway {API_BASE_URL}
        </p>
      </div>
    </div>
  );
}

export default function App() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [booting, setBooting] = useState(() => hasStoredSession());
  const [restoreError, setRestoreError] = useState('');
  const [notice, setNotice] = useState<string | null>(null);

  const restoreSession = useCallback(async () => {
    if (!hasStoredSession()) {
      setBooting(false);
      setRestoreError('');
      return;
    }

    setBooting(true);
    setRestoreError('');
    try {
      const profile = await getCurrentUser();
      setUser(profile);
      setNotice(null);
    } catch (caught) {
      setRestoreError(describeError(caught));
    } finally {
      setBooting(false);
    }
  }, []);

  useEffect(() => {
    void restoreSession();
  }, [restoreSession]);

  useEffect(() => {
    function handleExpiredSession() {
      setUser(null);
      setRestoreError('');
      setNotice('Your session has expired. Sign in again to continue.');
    }

    window.addEventListener(AUTH_EXPIRED_EVENT, handleExpiredSession);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, handleExpiredSession);
  }, []);

  async function handleLogin(email: string, password: string) {
    await login(email, password);
    try {
      const profile = await getCurrentUser();
      setUser(profile);
      setRestoreError('');
      setNotice(null);
    } catch (caught) {
      logout();
      throw caught;
    }
  }

  function handleLogout() {
    logout();
    setUser(null);
    setRestoreError('');
    setNotice(null);
    setBooting(false);
  }

  if (booting) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-canvas" role="status">
        <p className="font-mono text-code text-content-secondary">Restoring secure session…</p>
      </div>
    );
  }

  if (!user) {
    if (restoreError && hasStoredSession()) {
      return (
        <SessionRecovery
          message={restoreError}
          onRetry={() => void restoreSession()}
          onSignOut={handleLogout}
        />
      );
    }

    return <LoginScreen onLogin={handleLogin} notice={notice} />;
  }

  return <Dashboard user={user} onLogout={handleLogout} />;
}
