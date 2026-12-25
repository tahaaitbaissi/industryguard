# IndustryGuard — draw.io source diagrams

Editable draw.io / diagrams.net sources for the figures of the microservices article
(`rapport-ms/`) and of the architecture overview reused in the Sprint 1 / Sprint 2 dossiers.

| File | Figure | Used in |
|---|---|---|
| `fig1_architecture.drawio` | Microservice architecture (clients, API gateway/BFF, one row per service with its database, Kafka event bus, numbered interactions 1–6) | Article Fig. 1 · Sprint 1 `arch_global` · Sprint 2 §9.1 · README |
| `fig2_event_pipeline.drawio` | Transactional outbox → Kafka → idempotent alert consumer → dead-letter topic | Article Fig. 2 · README |
| `fig3_deployment.drawio` | Docker Compose stack vs Docker Desktop Kubernetes | Article Fig. 3 · README |
| `fig4_governance_drift.drawio` | Model governance / PRODUCTION binding + PSI drift reports | Article Fig. 4 · README |

## Open and edit

1. Go to <https://app.diagrams.net> (or use draw.io Desktop).
2. **File → Open from → Device…** and select a `.drawio` file from this folder.
   Everything (boxes, arrows, colours, labels) is a native draw.io object: drag, resize,
   recolour or relabel freely.
3. Export via **File → Export as** (PDF/PNG/SVG) to refresh the figures.

## Re-export from the command line (draw.io Desktop)

```powershell
$drawio = "$env:LOCALAPPDATA\Programs\draw.io\draw.io.exe"
foreach ($name in @("fig1_architecture","fig2_event_pipeline","fig3_deployment","fig4_governance_drift")) {
  & $drawio -x -f pdf --crop -b 14 -o "rapport-ms\figures\$name.pdf" "rapport-ms\diagrams\drawio\$name.drawio"
  & $drawio -x -f png --scale 2 -b 14 -o "rapport-ms\figures\$name.png" "rapport-ms\diagrams\drawio\$name.drawio"
}
```

Canonical sources live in `rapport-ms/diagrams/drawio/`; copies for the dossiers live in
`app/docs/architecture/sprint1/diagrams/arch_global.drawio` and
`app/docs/architecture/sprint2/diagrams/arch_global.drawio` (same architecture figure).
