# IndustryGuard — draw.io source diagrams

Editable draw.io / diagrams.net sources for the figures of the microservices article
(`rapport-ms/`) and of the architecture overview reused in the Sprint 1 / Sprint 2 dossiers.
The same four sources are committed in `rapport-ms/diagrams/drawio/`, and the original
archive is `rapport-ms/industryguard_architecture.zip`.

| File | Figure | Used in |
|---|---|---|
| `fig1_architecture.drawio` | Microservice architecture (clients, API gateway, one row per service with its database, Kafka event bus, numbered interactions 1–4) | Article Fig. 1 · Sprint 1 `arch_global` · Sprint 2 §9.1 · README |
| `fig2_event_pipeline.drawio` | Transactional outbox → Kafka → idempotent alert consumer → dead-letter topic | Article Fig. 2 · README |
| `fig3_deployment.drawio` | Docker Compose stack vs Docker Desktop Kubernetes | Article Fig. 3 · README |
| `fig4_governance_drift.drawio` | Model governance / PRODUCTION binding + PSI drift reports | Article Fig. 4 · README |

## Open and edit

1. Go to <https://app.diagrams.net> (or use draw.io Desktop).
2. **File → Open from → Device…** and select a `.drawio` file from this folder (or unzip
   `IndustryGuard_Diagrams_drawio.zip` first).
3. Export via **File → Export as** (PDF/PNG/SVG) to refresh the figures.
