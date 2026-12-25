# Article diagrams (draw.io sources)

The four figures of the microservices article are editable **draw.io / diagrams.net**
files, kept here as the source of truth:

| Source | Exported figure |
|---|---|
| `drawio/fig1_architecture.drawio` | `../figures/fig1_architecture.{pdf,png}` |
| `drawio/fig2_event_pipeline.drawio` | `../figures/fig2_event_pipeline.{pdf,png}` |
| `drawio/fig3_deployment.drawio` | `../figures/fig3_deployment.{pdf,png}` |
| `drawio/fig4_governance_drift.drawio` | `../figures/fig4_governance_drift.{pdf,png}` |

Open any `.drawio` file in <https://app.diagrams.net> or draw.io Desktop to edit it.
The diagrams use plain draw.io shapes (square corners, no sketch effect) with the classic
draw.io colour palette. The architecture figure follows the common container-diagram layout:
client applications on the left, a Docker Host frame containing a gateway bar, one row per
microservice with its database, and a Kafka event bus on the right; numbered lanes describe
the main synchronous interactions between services.

## Re-export

With draw.io Desktop installed (Windows example):

```powershell
$drawio = "$env:LOCALAPPDATA\Programs\draw.io\draw.io.exe"
foreach ($name in @("fig1_architecture","fig2_event_pipeline","fig3_deployment","fig4_governance_drift")) {
  & $drawio -x -f pdf --crop -b 14 -o "rapport-ms\figures\$name.pdf" "rapport-ms\diagrams\drawio\$name.drawio"
  & $drawio -x -f png --scale 2 -b 14 -o "rapport-ms\figures\$name.png" "rapport-ms\diagrams\drawio\$name.drawio"
}
```

The PNG copies used in the top-level README live in `docs/images/readme/`.
