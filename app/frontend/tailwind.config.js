/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    colors: {
      transparent: 'transparent',
      current: 'currentColor',
      canvas: 'var(--color-canvas)',
      surface: {
        DEFAULT: 'var(--color-surface)',
        elevated: 'var(--color-surface-elevated)',
        hover: 'var(--color-surface-hover)',
      },
      line: {
        subtle: 'var(--color-border-subtle)',
        strong: 'var(--color-border-strong)',
      },
      content: {
        primary: 'var(--color-text-primary)',
        secondary: 'var(--color-text-secondary)',
        muted: 'var(--color-text-muted)',
      },
      accent: {
        DEFAULT: 'var(--color-accent)',
        hover: 'var(--color-accent-hover)',
        foreground: 'var(--color-on-accent)',
      },
      status: {
        healthy: 'var(--color-status-healthy)',
        warning: 'var(--color-status-warning)',
        critical: 'var(--color-status-critical)',
        degraded: 'var(--color-status-degraded)',
        neutral: 'var(--color-status-neutral)',
      },
    },
    fontFamily: {
      sans: ['var(--font-body)'],
      mono: ['var(--font-code)'],
    },
    fontSize: {
      h1: ['var(--text-h1)', { lineHeight: '32px', letterSpacing: '-0.02em', fontWeight: '600' }],
      h2: ['var(--text-h2)', { lineHeight: '26px', letterSpacing: '-0.01em', fontWeight: '600' }],
      h3: ['var(--text-h3)', { lineHeight: '20px', fontWeight: '600' }],
      body: ['var(--text-body)', { lineHeight: '20px' }],
      label: ['var(--text-label)', { lineHeight: '16px', letterSpacing: '0.02em', fontWeight: '500' }],
      metric: [
        'var(--text-metric)',
        { lineHeight: '28px', fontWeight: '600', fontVariantNumeric: 'tabular-nums' },
      ],
      code: [
        'var(--text-code)',
        { lineHeight: '18px', fontVariantNumeric: 'tabular-nums' },
      ],
    },
    borderRadius: {
      none: 'var(--radius-none)',
      sm: 'var(--radius-sm)',
      md: 'var(--radius-md)',
      lg: 'var(--radius-lg)',
      full: '9999px',
    },
    boxShadow: {
      none: 'var(--elevation-flat)',
      popover: 'var(--elevation-popover)',
    },
    extend: {
      height: {
        row: 'var(--table-row-height)',
      },
      minHeight: {
        row: 'var(--table-row-height)',
      },
    },
  },
  plugins: [],
};
