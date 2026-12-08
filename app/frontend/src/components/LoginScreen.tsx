import { useState, type FormEvent } from 'react';
import { API_BASE_URL } from '@/api';
import { describeError } from '@/utils';
import { Brand } from '@/components/Brand';
import { Button } from '@/components/ui/button';
import { CopyButton } from '@/components/ui/copy-button';
import { Input } from '@/components/ui/input';

interface LoginScreenProps {
  onLogin: (email: string, password: string) => Promise<void>;
  notice?: string | null;
}

const DEMO_EMAIL = 'admin@industryguard.ma';
const DEMO_PASSWORD = 'Password123!';

export function LoginScreen({ onLogin, notice }: LoginScreenProps) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedEmail = email.trim();

    if (!trimmedEmail || !password) {
      setError('Enter both your email and password.');
      return;
    }

    setSubmitting(true);
    setError('');
    try {
      await onLogin(trimmedEmail, password);
    } catch (caught) {
      setError(describeError(caught));
      setSubmitting(false);
    }
  }

  function useDemoAccount() {
    setEmail(DEMO_EMAIL);
    setPassword(DEMO_PASSWORD);
    setError('');
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-canvas p-4">
      <main className="w-full max-w-[400px] rounded-lg border border-line-subtle bg-surface p-6">
        <Brand />

        <div className="mt-8">
          <p className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
            Tenant access
          </p>
          <h1 className="mt-2 text-h1 text-content-primary">Sign in</h1>
          <p className="mt-1 text-body text-content-secondary">
            Open the control plane with your IndustryGuard account.
          </p>
        </div>

        {notice && (
          <div
            className="mt-4 rounded-md border border-line-subtle bg-surface-elevated px-3 py-2 text-label text-content-secondary"
            role="status"
          >
            {notice}
          </div>
        )}

        {error && (
          <div
            className="mt-4 rounded-md border border-[var(--color-status-critical-border)] bg-[var(--color-status-critical-surface)] px-3 py-2 text-label text-status-critical"
            role="alert"
          >
            {error}
          </div>
        )}

        <form className="mt-5 space-y-4" onSubmit={handleSubmit} noValidate>
          <div className="space-y-1.5">
            <label htmlFor="login-email" className="block text-label text-content-secondary">
              Email
            </label>
            <Input
              id="login-email"
              type="email"
              name="email"
              autoComplete="username"
              placeholder="you@company.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={submitting}
              autoFocus
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="login-password" className="block text-label text-content-secondary">
              Password
            </label>
            <Input
              id="login-password"
              type="password"
              name="password"
              autoComplete="current-password"
              placeholder="Your password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              disabled={submitting}
            />
          </div>

          <Button type="submit" variant="primary" className="h-10 w-full" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Sign in'}
          </Button>
        </form>

        <div className="mt-6 flex items-start justify-between gap-3 border-t border-line-subtle pt-4">
          <div className="min-w-0">
            <p className="font-mono text-[10px] uppercase tracking-[0.08em] text-content-muted">
              Demo account
            </p>
            <div className="mt-1 flex items-center gap-1">
              <code className="truncate font-mono text-code text-content-secondary">
                {DEMO_EMAIL}
              </code>
              <CopyButton value={DEMO_EMAIL} label="Copy demo email" />
            </div>
            <code className="mt-0.5 block font-mono text-code text-content-muted">
              {DEMO_PASSWORD}
            </code>
          </div>
          <Button type="button" variant="secondary" size="sm" onClick={useDemoAccount}>
            Fill demo
          </Button>
        </div>

        <p className="mt-4 font-mono text-[10px] text-content-muted">
          Gateway {API_BASE_URL}
        </p>
      </main>
    </div>
  );
}
