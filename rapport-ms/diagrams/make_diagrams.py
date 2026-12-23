"""Generate the vector figures of the IndustryGuard microservices article.

Run from the repository root:
    ml/.venv/Scripts/python rapport-ms/diagrams/make_diagrams.py

Outputs PDF (for LaTeX) and PNG previews in rapport-ms/figures/.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

OUT = Path(__file__).resolve().parent.parent / "figures"
OUT.mkdir(parents=True, exist_ok=True)

INK = "#0F172A"
MUTED = "#475569"
LINE = "#94A3B8"
BLUE = "#2563EB"
BLUE_SOFT = "#EFF6FF"
GREEN = "#15803D"
GREEN_SOFT = "#F0FDF4"
AMBER = "#B45309"
AMBER_SOFT = "#FFFBEB"
RED = "#B91C1C"
RED_SOFT = "#FEF2F2"
SLATE_SOFT = "#F8FAFC"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})


def new_fig(width_in: float, height_in: float, xmax: float, ymax: float):
    fig, ax = plt.subplots(figsize=(width_in, height_in))
    ax.set_xlim(0, xmax)
    ax.set_ylim(0, ymax)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    return fig, ax


def box(ax, x, y, w, h, title, lines=(), fill="white", edge=LINE, title_color=INK,
        title_size=8.0, line_size=6.2, radius=0.7, lw=1.1, align="center"):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0,rounding_size={radius}",
        linewidth=lw, edgecolor=edge, facecolor=fill, zorder=2,
    )
    ax.add_patch(patch)
    cx = x + w / 2 if align == "center" else x + 1.2
    ha = "center" if align == "center" else "left"
    if lines:
        ax.text(cx, y + h - 1.05, title, ha=ha, va="top", fontsize=title_size,
                fontweight="bold", color=title_color, zorder=3)
        for i, line in enumerate(lines):
            ax.text(cx, y + h - 2.55 - i * 1.55, line, ha=ha, va="top",
                    fontsize=line_size, color=MUTED, zorder=3)
    else:
        ax.text(cx, y + h / 2, title, ha=ha, va="center", fontsize=title_size,
                fontweight="bold", color=title_color, zorder=3)
    return patch


def arrow(ax, start, end, label=None, dashed=False, color=MUTED, rad=0.0,
          label_offset=(0, 0.6), lw=1.25, style="-|>", fontsize=6.0,
          label_color=None, ha="center", va="bottom"):
    patch = FancyArrowPatch(
        start, end, arrowstyle=style, mutation_scale=11,
        linewidth=lw, color=color, zorder=4,
        linestyle=(0, (3, 2)) if dashed else "solid",
        connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0,
    )
    ax.add_patch(patch)
    if label:
        mx = (start[0] + end[0]) / 2 + label_offset[0]
        my = (start[1] + end[1]) / 2 + label_offset[1]
        ax.text(mx, my, label, ha=ha, va=va, fontsize=fontsize,
                color=label_color or color, zorder=5)


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", pad_inches=0.05)
    fig.savefig(OUT / f"{name}.png", dpi=180, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


# --------------------------------------------------------------------------- fig 1
def figure_architecture():
    fig, ax = new_fig(12.6, 6.9, 126, 68)

    box(ax, 2, 54, 23, 12, "Keycloak 26 (OIDC)", [
        "realm industryguard",
        "roles + tenant claim",
        "RS256 tokens · JWKS",
    ], fill=AMBER_SOFT, edge="#D97706", title_color=AMBER)
    box(ax, 2, 32, 23, 12, "Operator console", [
        "React + TypeScript",
        "nginx :5173 / :30081",
        "alerts · orders · KPIs",
    ], fill=BLUE_SOFT, edge=BLUE, title_color=BLUE)

    box(ax, 30, 35, 12, 20, "API Gateway", [
        "Spring Cloud",
        "Gateway",
        ":9080",
        "routes /api/v1/**",
    ], fill="white", edge=INK, title_size=8.4, line_size=5.8, lw=1.4)

    region = FancyBboxPatch(
        (47, 20), 52, 46, boxstyle="round,pad=0,rounding_size=1.0",
        linewidth=1.1, edgecolor=LINE, facecolor=SLATE_SOFT, zorder=1,
        linestyle=(0, (4, 3)),
    )
    ax.add_patch(region)
    ax.text(48.5, 65.2,
            "10 domain services — one PostgreSQL 16 database each (Flyway)",
            fontsize=7.2, color=MUTED, va="top", ha="left", style="italic")

    left_services = [
        ("identity :9081", ["Keycloak bridge", "login · me · users", "identitydb"]),
        ("asset :9082", ["sites · assets", "sensors", "assetdb"]),
        ("ingestion :9083", ["measurements", "idempotent intake", "ingestiondb"]),
        ("maintenance :9086", ["work orders", "feedback loop", "maintenancedb"]),
        ("notification :9087", ["webhook fan-out", "retries · retry API", "notificationdb"]),
    ]
    right_services = [
        ("alert :9085", ["rules · SLA", "dedup · lifecycle", "alertdb"]),
        ("inference :9084", ["calls ML · stores", "model name/version", "inferencedb"]),
        ("model-registry :9089", ["stages · checksum", "PRODUCTION promotion", "modelregistrydb"]),
        ("reporting :9088", ["live KPI summary", "token fan-out (no DB)"]),
        ("drift :9090", ["PSI drift reports", "persisted history", "driftdb"]),
    ]
    centers = [58.6, 50.8, 43.0, 35.2, 27.4]
    for (title, lines), c in zip(left_services, centers):
        box(ax, 49.5, c - 3.3, 22.5, 6.6, title, lines, title_size=7.6, line_size=5.9)
    for (title, lines), c in zip(right_services, centers):
        box(ax, 75.5, c - 3.3, 22.0, 6.6, title, lines, title_size=7.6, line_size=5.9)

    box(ax, 103, 54, 21, 12, "ML service", [
        "Python 3.12 · FastAPI",
        "PyTorch CNN1D · :8123",
        "cnn.pt artifact",
    ], fill=GREEN_SOFT, edge=GREEN, title_color=GREEN, title_size=7.8, line_size=6.0)
    box(ax, 103, 29, 21, 14, "Apache Kafka", [
        "KRaft broker :9092",
        "topic predictions",
        "dead-letter topic *.DLT",
    ], fill=AMBER_SOFT, edge="#D97706", title_color=AMBER, title_size=7.8, line_size=6.0)

    arrow(ax, (13.5, 54), (13.5, 44.2), "token endpoint\n+ Admin API", dashed=True,
          color=AMBER, label_offset=(0, -3.6), fontsize=5.8)
    arrow(ax, (25, 42), (30, 44), "HTTPS", color=BLUE, label_offset=(0, 0.5), fontsize=5.8)
    arrow(ax, (42, 45), (49.2, 45), "HTTP\nJWT", color=INK, label_offset=(0, 0.6), fontsize=5.8)
    arrow(ax, (25, 59), (49.2, 58.6), "token · Admin API", dashed=True,
          color=AMBER, rad=-0.05, label_offset=(-1.0, 1.2), fontsize=5.8)

    arrow(ax, (97.5, 52.4), (103, 58.2), "predict", color=GREEN,
          label_offset=(-1.6, 0.4), fontsize=5.8)
    arrow(ax, (97.5, 49.4), (103, 40.2), "event", color=AMBER,
          label_offset=(1.1, -0.9), fontsize=5.8)

    ax.text(2, 16.2,
            "Solid arrows: synchronous HTTP with DTOs (caller token forwarded). Dashed: OIDC / model lookup. Orange: Kafka events.",
            fontsize=6.5, color=MUTED)
    ax.text(2, 12.3,
            "Every service validates the Keycloak RS256 token against the realm JWK set, maps realm roles to ROLE_* authorities and scopes every row by the tenant claim.",
            fontsize=6.5, color=MUTED)
    ax.text(2, 8.4,
            "No shared database and no cross-service JPA relations: bounded contexts communicate only through HTTP contracts and the predictions topic.",
            fontsize=6.5, color=MUTED)
    save(fig, "fig1_architecture")


# --------------------------------------------------------------------------- fig 2
def figure_event_pipeline():
    fig, ax = new_fig(12.6, 5.5, 128, 56)

    tx = FancyBboxPatch((1.5, 25), 39, 28, boxstyle="round,pad=0,rounding_size=1.0",
                        linewidth=1.2, edgecolor=BLUE, facecolor=BLUE_SOFT, zorder=1)
    ax.add_patch(tx)
    ax.text(3, 51.6, "inference-service — one DB transaction", fontsize=8.2,
            fontweight="bold", color=BLUE, va="top")
    box(ax, 3.5, 39.5, 35, 8.5, "predictions", [
        "id · assetId · label · confidence",
        "modelName · modelVersion",
    ], fill="white", title_size=7.4, line_size=5.9)
    box(ax, 3.5, 27.5, 35, 9.0, "outbox_events", [
        "topic · key · payload (JSON)",
        "attempts · published_at NULL",
    ], fill="white", edge=BLUE, title_size=7.4, line_size=5.9)
    ax.text(21, 22.8, "same transaction: prediction + event row", ha="center",
            fontsize=6.0, color=MUTED, style="italic")

    box(ax, 47, 34, 16, 13, "OutboxRelay", [
        "poll pending",
        "send · mark sent",
        "failure: attempts++",
    ], fill="white", edge=BLUE, title_color=BLUE, title_size=7.8, line_size=6.0)
    arrow(ax, (40.5, 41.5), (46.8, 41.5), "relay", color=BLUE, label_offset=(0, 0.7), fontsize=5.9)

    box(ax, 70, 35, 19, 11, "Kafka topic", [
        "industryguard.predictions",
        "key = tenantId · at-least-once",
    ], fill=AMBER_SOFT, edge="#D97706", title_color=AMBER, title_size=7.8, line_size=5.9)
    arrow(ax, (63, 41.5), (69.8, 41.5), "publish", color=AMBER, label_offset=(0, 0.7), fontsize=5.9)

    box(ax, 96, 25, 30, 23, "alert-service consumer", [
        "processed_predictions guard:",
        "duplicate prediction id → ignore",
        "rule counters · dedup · SLA",
        "poison record → retries → DLT",
    ], fill=GREEN_SOFT, edge=GREEN, title_color=GREEN, title_size=8.0, line_size=6.0)
    arrow(ax, (89, 41.5), (95.8, 40), "consume", color=AMBER, label_offset=(0, 0.7), fontsize=5.9)

    box(ax, 96, 6, 30, 12, "Alert + maintenance loop", [
        "OPEN → ACKNOWLEDGED → CLOSED",
        "work order feedback → KPIs",
    ], fill=BLUE_SOFT, edge=BLUE, title_color=BLUE, title_size=7.8, line_size=6.0)
    arrow(ax, (111, 25), (111, 18.3), "raise alert", color=GREEN,
          label_offset=(0.8, 0), fontsize=5.9, ha="left")

    box(ax, 58, 6, 25, 14, "Dead-letter topic", [
        "industryguard.predictions.DLT",
        "after 2 retries",
        "kafka_dlt-* headers",
        "inspect / replay",
    ], fill=RED_SOFT, edge=RED, title_color=RED, title_size=7.6, line_size=5.9)

    arrow(ax, (55, 34), (68, 18), "broker down:\nrow stays pending", dashed=True,
          color=RED, rad=-0.12, label_offset=(-5.2, 2.0), fontsize=5.7)
    arrow(ax, (99, 25), (83.5, 17), "failing\nmessage", dashed=True, color=RED,
          rad=-0.08, label_offset=(-1.8, 2.0), fontsize=5.7)

    ax.text(1.5, 16.5,
            "Guarantee: a broker outage never loses a prediction event (pending row retried until published);",
            fontsize=6.3, color=MUTED)
    ax.text(1.5, 12.5,
            "redelivery never double-counts anomalies (idempotent consumer).",
            fontsize=6.3, color=MUTED)
    ax.text(1.5, 2.0,
            "ADRs document the same producer/consumer conventions for future alert and notification events.",
            fontsize=6.3, color=MUTED)
    save(fig, "fig2_event_pipeline")


# --------------------------------------------------------------------------- fig 3
def figure_deployment():
    fig, ax = new_fig(12.6, 5.4, 122, 50)

    ax.add_patch(Rectangle((1, 2), 58, 45, fill=False, edgecolor=LINE, linewidth=1.0,
                           linestyle=(0, (4, 3))))
    ax.text(2.5, 45.4, "(a) Local stack — Docker Compose", fontsize=9.0, fontweight="bold",
            color=INK, va="top")
    ax.text(2.5, 42.0, "docker compose up -d --build → 16 containers healthy",
            fontsize=6.9, color=BLUE, va="top", fontweight="bold")
    box(ax, 3, 29, 26, 10, "Infrastructure", [
        "postgres:16-alpine · :5433",
        "Kafka KRaft :9094",
        "Keycloak :8090",
    ], fill=SLATE_SOFT, title_size=7.4, line_size=6.0)
    box(ax, 31, 29, 26, 10, "Domain + edge", [
        "10 Spring services + gateway",
        "ports 9080–9090",
        "one image template per service",
    ], fill=SLATE_SOFT, title_size=7.4, line_size=6.0)
    box(ax, 3, 15, 26, 11, "ML service", [
        "industryguard/ml image",
        "cnn.pt bound read-only",
        "/health/ready → 503 while loading",
    ], fill=GREEN_SOFT, edge=GREEN, title_color=GREEN, title_size=7.4, line_size=6.0)
    box(ax, 31, 15, 26, 11, "Console", [
        "nginx + React build",
        ":5173 → proxies /api/ to gateway",
    ], fill=BLUE_SOFT, edge=BLUE, title_color=BLUE, title_size=7.4, line_size=6.0)
    ax.text(3, 9.6, "One PostgreSQL 16 server, one database per service (Flyway).",
            fontsize=6.2, color=MUTED)
    ax.text(3, 6.0, "Weights stay out of Git (GitHub Release artifact, ml/outputs/service).",
            fontsize=6.2, color=MUTED)
    ax.text(3, 2.8, "smoke.ps1 drives the full loop through the gateway.",
            fontsize=6.2, color=MUTED)

    ax.add_patch(Rectangle((63, 2), 58, 45, fill=False, edgecolor=LINE, linewidth=1.0,
                           linestyle=(0, (4, 3))))
    ax.text(64.5, 45.4, "(b) Docker Desktop Kubernetes — namespace industryguard",
            fontsize=8.6, fontweight="bold", color=INK, va="top")
    ax.text(64.5, 42.0, "kubectl apply -k app/k8s → workloads Ready",
            fontsize=6.9, color=BLUE, va="top", fontweight="bold")
    box(ax, 65, 29, 26, 10, "Stateful workloads", [
        "postgres + 2 Gi PVC · kafka",
        "keycloak + realm ConfigMap",
    ], fill=SLATE_SOFT, title_size=7.4, line_size=6.0)
    box(ax, 93, 29, 26, 10, "Application pods", [
        "11 Deployments + Services",
        "images pinned :1.0.0",
    ], fill=SLATE_SOFT, title_size=7.4, line_size=6.0)
    box(ax, 65, 15, 26, 11, "Configuration", [
        "industryguard-config",
        "industryguard-secrets (dev)",
        "enableServiceLinks: false",
    ], fill=AMBER_SOFT, edge="#D97706", title_color=AMBER, title_size=7.4, line_size=6.0)
    box(ax, 93, 15, 26, 11, "Probes & entry", [
        "actuator readiness/liveness",
        "/health/ready for CNN pod",
        "port-forward frontend :30081",
    ], fill=BLUE_SOFT, edge=BLUE, title_color=BLUE, title_size=7.4, line_size=6.0)
    ax.text(65, 9.6, "Real CNN image built from ml/Dockerfile; weights never in Git.",
            fontsize=6.2, color=MUTED)
    ax.text(65, 6.0, "Hikari pools sized for a laptop cluster; immutable tags, explicit probes.",
            fontsize=6.2, color=MUTED)
    ax.text(65, 2.8, "Docker Desktop kind mode: NodePorts reached through port-forward.ps1.",
            fontsize=6.2, color=MUTED)
    save(fig, "fig3_deployment")


# --------------------------------------------------------------------------- fig 4
def figure_governance_and_drift():
    fig, ax = new_fig(12.6, 5.2, 122, 48)

    ax.text(2, 46.5, "(a) Model governance and inference binding", fontsize=8.8,
            fontweight="bold", color=INK, va="top")
    box(ax, 2, 29, 21, 12, "Register version", [
        "name, version, checksum",
        "metrics map",
        "stage = STAGING",
    ], title_size=7.6, line_size=6.0)
    box(ax, 29, 29, 21, 12, "Promote (ADMIN)", [
        "one PRODUCTION per name",
        "previous PRODUCTION",
        "→ ARCHIVED",
    ], fill=AMBER_SOFT, edge="#D97706", title_color=AMBER, title_size=7.6, line_size=6.0)
    box(ax, 56, 29, 22, 12, "PRODUCTION query", [
        "GET /api/v1/models/",
        "production?name=…",
        "tenant scoped",
    ], fill=GREEN_SOFT, edge=GREEN, title_color=GREEN, title_size=7.6, line_size=6.0)
    box(ax, 85, 29, 34, 12, "inference-service", [
        "resolves PRODUCTION version per prediction",
        "sends {name, version, checksum} to ML",
        "stores modelName + modelVersion · none → 503",
    ], fill=BLUE_SOFT, edge=BLUE, title_color=BLUE, title_size=7.6, line_size=6.0)
    arrow(ax, (23, 35), (28.8, 35), color=MUTED)
    arrow(ax, (50, 35), (55.8, 35), color=MUTED)
    arrow(ax, (78, 35), (84.8, 35), "HTTP", color=BLUE, label_offset=(0, 0.7), fontsize=5.8)

    ax.text(2, 23.5, "(b) Drift monitoring over stored measurement windows", fontsize=8.8,
            fontweight="bold", color=INK, va="top")
    box(ax, 2, 5, 22, 14, "ingestion-service", [
        "measurements (tenant)",
        "raw window endpoint",
        "GET …/{id}/window",
    ], title_size=7.6, line_size=6.0)
    box(ax, 31, 5, 26, 14, "drift-service", [
        "oldest windows = reference",
        "newest windows = current",
        "PSI amplitude distribution",
        "+ PSI 8 band energy shares",
    ], fill=BLUE_SOFT, edge=BLUE, title_color=BLUE, title_size=7.6, line_size=6.0)
    box(ax, 64, 5, 22, 14, "Decision", [
        "score = mean(PSI)",
        "≥ 0.2 → DRIFT_DETECTED",
        "< 0.2 → HEALTHY",
    ], fill=GREEN_SOFT, edge=GREEN, title_color=GREEN, title_size=7.6, line_size=6.0)
    box(ax, 93, 5, 26, 14, "Persistence & API", [
        "drift_reports (driftdb)",
        "GET /api/v1/drift?assetId=",
        "GET /api/v1/drift/reports",
        "short history → null score",
    ], title_size=7.6, line_size=6.0)
    arrow(ax, (24, 12), (30.8, 12), "token\nforwarded", color=MUTED,
          label_offset=(0, -2.6), fontsize=5.7)
    arrow(ax, (57, 12), (63.8, 12), color=MUTED)
    arrow(ax, (86, 12), (92.8, 12), "persist", color=MUTED, label_offset=(0, 0.7), fontsize=5.8)
    ax.text(2, 0.8,
            "No score is synthesized: insufficient history returns INSUFFICIENT_DATA with score = null; each assessment is persisted.",
            fontsize=6.2, color=MUTED)
    save(fig, "fig4_governance_drift")


if __name__ == "__main__":
    figure_architecture()
    figure_event_pipeline()
    figure_deployment()
    figure_governance_and_drift()
    print("figures written to", OUT)
