# IndustryGuard frontend

The operator console is the next application milestone; the folder is reserved here so
the application layout is complete.

Planned scope:

- React + TypeScript + Vite.
- Login against `POST /api/v1/auth/login` on the gateway.
- Tenant-scoped views for sites, assets, sensors, measurements and alerts.
- Alert acknowledgement from the console.

The API contract is already stable in `../backend/README.md`; the gateway is the only
entry point. Until this milestone starts, use the curl examples in the backend README or
the end-to-end smoke script.
