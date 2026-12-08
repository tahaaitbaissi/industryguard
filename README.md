# IndustryGuard

Two independent areas in one repository:

| Folder | Contents |
|---|---|
| `ml/` | Python/ML: datasets, training, notebooks, paper, exported model service |
| `app/` | Java backend, frontend, Docker stack, architecture docs, CI |

## Quick start

```powershell
# backend tests
cd app/backend
.\mvnw.cmd verify

# local PostgreSQL
cd ../..
docker compose -f app/docker/docker-compose.yml up -d

# end-to-end demo (starts the stub model if 8123 is free)
powershell -File app/backend/scripts/smoke.ps1 -StopAfter
```

The application gateway runs on <http://localhost:9080>. The backend is documented in
`app/backend/README.md`, the application rules in ``, and the ML work in
`ml/README.md`.

## Design system

UI work starts at [`DESIGN.md`](DESIGN.md) and [`docs/design-system/`](docs/design-system/).
The frontend uses semantic tokens only; `npm run lint:design` fails on raw colors,
gradients, emoji or placeholder copy. CI runs it with the production build.

## Results and deliverables

- `ml/paper2/IndustryGuard_Classical_vs_Deep.pdf` — final paper
- `ml/notebooks/` — executed notebooks
- `app/docs/architecture/` — Sprint 1 and Sprint 2 architecture dossiers
