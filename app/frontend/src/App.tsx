import { useCallback, useEffect, useState } from 'react';
import {
  API_BASE_URL,
  AUTH_EXPIRED_EVENT,
  getCurrentUser,
  hasStoredSession,
  login,
  logout,
} from './api';
import { Brand } from './components/Brand';
import { Dashboard } from './components/Dashboard';
import { LoginScreen } from './components/LoginScreen';
import type { UserProfile } from './types';
import { describeError } from './utils';

interface SessionRecoveryProps {
  message: string;
  onRetry: () => void;
  onSignOut: () => void;
}

function SessionRecovery({ message, onRetry, onSignOut }: SessionRecoveryProps) {
  return (
    <div className="boot-page">
      <div className="recovery-card">
        <Brand />
        <h1>Session check failed</h1>
        <p>Your saved session could not be validated against the gateway.</p>
        <div className="banner banner-error" role="alert">
          {message}
        </div>
        <div className="recovery-actions">
          <button type="button" className="btn btn-primary" onClick={onRetry}>
            Try again
          </button>
          <button type="button" className="btn btn-secondary" onClick={onSignOut}>
            Sign out
          </button>
        </div>
        <p className="login-gateway">
          Gateway <code>{API_BASE_URL}</code>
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
      <div className="boot-page" role="status">
        <div className="boot-content">
          <span className="spinner spinner-dark spinner-lg" aria-hidden="true" />
          <p>Restoring secure session…</p>
        </div>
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
