# Article diagrams (draw.io sources)

The four figures of the microservices article are editable **draw.io / diagrams.net**
files. The original editable sources are also provided in `rapport-ms/industryguard_architecture.zip`
and in `deliverables/drawio/`.

| Source | Exported figure | Content |
|---|---|---|
| `drawio/fig1_architecture.drawio` | `../figures/fig1_architecture.{pdf,png}` | Client apps, API gateway, one row per microservice with its database, ML service and Kafka event bus; numbered synchronous interactions (1)–(4) |
| `drawio/fig2_event_pipeline.drawio` | `../figures/fig2_event_pipeline.{pdf,png}` | Transactional outbox → Kafka → idempotent alert consumer → DLT |
| `drawio/fig3_deployment.drawio` | `../figures/fig3_deployment.{pdf,png}` | Docker Compose stack vs Docker Desktop Kubernetes |
| `drawio/fig4_governance_drift.drawio` | `../figures/fig4_governance_drift.{pdf,png}` | Model governance / PRODUCTION binding + PSI drift reports |

Open any `.drawio` file in <https://app.diagrams.net> or draw.io Desktop to edit it
(**File → Open from → Device…**). The same architecture figure is used in the Sprint 1
cahier des charges and the Sprint 2 conception dossier (`app/docs/architecture/sprint*/diagrams/arch_global.drawio`).

## Re-export (draw.io Desktop, Windows)

```powershell
$drawio = "$env:LOCALAPPDATA\Programs\draw.io\draw.io.exe"
foreach ($name in @("fig1_architecture","fig2_event_pipeline","fig3_deployment","fig4_governance_drift")) {
  & $drawio -x -f pdf --crop -b 14 -o "rapport-ms\figures\$name.pdf" "rapport-ms\diagrams\drawio\$name.drawio"
  & $drawio -x -f png --scale 2 -b 14 -o "rapport-ms\figures\$name.png" "rapport-ms\diagrams\drawio\$name.drawio"
}
```
