import { useState, type FormEvent } from 'react';
import { describeError } from '@/utils';
import { Button } from '@/components/ui/button';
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
      <main className="w-full max-w-[360px] border border-line-subtle bg-surface p-6">
        <p className="text-[15px] font-semibold text-content-primary">IndustryGuard</p>
        <h1 className="mt-5 text-h1 text-content-primary">Sign in</h1>

        {notice && (
          <p className="mt-3 border-l-2 border-line-strong py-0.5 pl-2 text-label text-content-secondary" role="status">
            {notice}
          </p>
        )}

        {error && (
          <p className="mt-3 border-l-2 border-status-critical py-0.5 pl-2 text-label text-status-critical" role="alert">
            {error}
          </p>
        )}

        <form className="mt-4 space-y-3" onSubmit={handleSubmit} noValidate>
          <div className="space-y-1">
            <label htmlFor="login-email" className="block text-label text-content-secondary">
              Email
            </label>
            <Input
              id="login-email"
              type="email"
              name="email"
              autoComplete="username"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              disabled={submitting}
              autoFocus
            />
          </div>

          <div className="space-y-1">
            <label htmlFor="login-password" className="block text-label text-content-secondary">
              Password
            </label>
            <Input
              id="login-password"
              type="password"
              name="password"
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              disabled={submitting}
            />
          </div>

          <Button type="submit" variant="primary" className="h-9 w-full" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Sign in'}
          </Button>
        </form>

        <div className="mt-5 border-t border-line-subtle pt-3 text-label text-content-secondary">
          <p>
            Demo account: <code className="text-code">{DEMO_EMAIL}</code> /{' '}
            <code className="text-code">{DEMO_PASSWORD}</code>
          </p>
          <button
            type="button"
            className="mt-1 text-label text-accent underline underline-offset-2 hover:text-accent-hover"
            onClick={useDemoAccount}
          >
            Use demo account
          </button>
        </div>
      </main>
    </div>
  );
}
