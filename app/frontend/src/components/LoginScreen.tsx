import { useState, type FormEvent } from 'react';
import { API_BASE_URL } from '../api';
import { describeError } from '../utils';
import { Brand } from './Brand';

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
    <div className="login-page">
      <aside className="login-hero">
        <Brand />

        <div className="login-hero-content">
          <p className="eyebrow">Operations, one pane of glass</p>
          <h1>
            Every asset.
            <br />
            Every alert.
            <br />
            <span>Under control.</span>
          </h1>
          <p className="login-lead">
            Monitor plant sites and critical equipment, then act on incidents before they
            become downtime.
          </p>
          <ul className="hero-points">
            <li>Tenant-scoped sites and asset inventory</li>
            <li>Open alerts with one-click acknowledgement</li>
            <li>Direct access through the IndustryGuard gateway</li>
          </ul>
        </div>

        <p className="login-hero-footer">
          Predictive maintenance for industrial operations.
        </p>
      </aside>

      <main className="login-panel">
        <div className="login-card">
          <div className="login-card-heading">
            <p className="eyebrow">Secure access</p>
            <h2>Sign in</h2>
            <p>Use your IndustryGuard account to open the operator console.</p>
          </div>

          {notice && (
            <div className="banner banner-info" role="status">
              {notice}
            </div>
          )}

          {error && (
            <div className="banner banner-error" role="alert">
              {error}
            </div>
          )}

          <form className="login-form" onSubmit={handleSubmit} noValidate>
            <div className="field">
              <label htmlFor="login-email">Email</label>
              <input
                id="login-email"
                className="input"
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

            <div className="field">
              <label htmlFor="login-password">Password</label>
              <input
                id="login-password"
                className="input"
                type="password"
                name="password"
                autoComplete="current-password"
                placeholder="Your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                disabled={submitting}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary btn-block"
              disabled={submitting}
            >
              {submitting ? (
                <>
                  <span className="spinner" aria-hidden="true" />
                  Signing in…
                </>
              ) : (
                'Sign in'
              )}
            </button>
          </form>

          <div className="demo-note">
            <div className="demo-copy">
              <span className="demo-label">Demo tenant</span>
              <code>{DEMO_EMAIL}</code>
              <code>{DEMO_PASSWORD}</code>
            </div>
            <button type="button" className="link-button" onClick={useDemoAccount}>
              Use demo
            </button>
          </div>

          <p className="login-gateway">
            Gateway <code>{API_BASE_URL}</code>
          </p>
        </div>
      </main>
    </div>
  );
}
