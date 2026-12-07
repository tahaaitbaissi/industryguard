# -*- coding: utf-8 -*-
"""Generate every PlantUML source for the two sprint reports from the model."""
from __future__ import annotations
import re
from pathlib import Path

from model_services import SERVICES, EVENTS, TOPICS
from model_processes import PROCESSES
from model_sequences import SEQUENCES, GLOBAL_UC

ROOT = Path(__file__).resolve().parent.parent
S1 = ROOT / "sprint1" / "diagrams"
S2 = ROOT / "sprint2" / "diagrams"
S1.mkdir(parents=True, exist_ok=True)
S2.mkdir(parents=True, exist_ok=True)

SKIN = """skinparam backgroundColor #FFFFFF
skinparam shadowing false
skinparam defaultFontName "Segoe UI"
skinparam defaultFontSize 12
skinparam ArrowColor #4A6FA5
skinparam ArrowThickness 1.2
skinparam componentBorderColor #4A6FA5
skinparam componentBackgroundColor #EDF2F9
skinparam componentFontColor #1F2D3D
skinparam packageBorderColor #9FB3C8
skinparam packageBackgroundColor #FAFCFF
skinparam databaseBackgroundColor #FDF6E3
skinparam databaseBorderColor #B58900
skinparam queueBackgroundColor #EAF7EE
skinparam queueBorderColor #2E7D4F
skinparam actorBorderColor #4A6FA5
skinparam noteBackgroundColor #FFF9E6
skinparam noteBorderColor #D9B44A
hide stereotype
"""

ACTOR_ALIAS = {
    "Administrateur plateforme": "ADM",
    "Administrateur de tenant": "TADM",
    "Ingenieur fiabilite": "RE",
    "Technicien de maintenance": "TECH",
    "Operateur": "OP",
    "Data scientist": "DS",
    "Superviseur": "SUP",
    "Passerelle capteurs": "GW",
    "Systeme": "SYS",
    "Tous les acteurs": "ALL",
    "Tous": "ALL",
}


def svc_alias(key: str) -> str:
    return key.replace("-service", "").replace("-", "_").upper()


def db_alias(key: str) -> str:
    return svc_alias(key) + "DB"


def camel_to_snake(s: str) -> str:
    s = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", s)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s).lower()


def generic(s: str) -> str:
    return s.replace("<", "~").replace(">", "~")


SQL_TYPE = {
    "UUID": "uuid", "String": "varchar(160)", "Instant": "timestamptz",
    "boolean": "boolean", "int": "integer", "double": "double precision",
    "jsonb": "jsonb", "float[]": "real[]", "text": "text",
    "LocalDate": "date", "Set<Permission>": "jsonb", "Set<String>": "jsonb",
    "TenantPlan": "varchar(32)", "TenantStatus": "varchar(32)",
    "RoleCode": "varchar(32)", "LineStatus": "varchar(32)",
    "AssetCategory": "varchar(32)", "Criticality": "varchar(32)",
    "ComponentType": "varchar(32)", "SensorKind": "varchar(32)",
    "Protocol": "varchar(32)", "BatchStatus": "varchar(32)",
    "MeasurementStatus": "varchar(32)", "Environment": "varchar(32)",
    "DeploymentStatus": "varchar(32)", "Severity": "varchar(32)",
    "AlertStatus": "varchar(32)", "AlertEventType": "varchar(32)",
    "Channel": "varchar(32)", "Priority": "varchar(32)",
    "WorkOrderStatus": "varchar(32)", "Verdict": "varchar(32)",
    "NotificationStatus": "varchar(32)", "ReportFormat": "varchar(32)",
    "RunStatus": "varchar(32)", "MlTask": "varchar(32)", "Stage": "varchar(32)",
}


def sql_type(t: str) -> str:
    if t in SQL_TYPE:
        return SQL_TYPE[t]
    if t.startswith("Set<") or t.startswith("List<") or t.startswith("Map<"):
        return "jsonb"
    return "varchar(64)"


def write(path: Path, text: str):
    path.write_text(text.strip() + "\n", encoding="utf-8")


# --------------------------------------------------------------------------- sprint 1
def arch_global():
    lines = ["@startuml", "!theme plain", SKIN,
             "left to right direction", "skinparam nodesep 16", "skinparam ranksep 55",
             'actor "Utilisateur" as U', 'actor "Passerelle capteurs" as GW',
             'component "API Gateway\\nSpring Cloud Gateway" as APIGW',
             'component "Keycloak 26.8\\nOIDC" as KC',
             'component "Eureka + Config" as PLAT',
             'component "Prometheus / Grafana\\nLoki / Tempo" as OBS',
             'package "Acquisition et analyse" {',
             '  [ingestion-service] as ING',
             '  [feature-service] as FEAT',
             '  [inference-service] as INF',
             "}",
             'package "Exploitation" {',
             '  [alert-service] as AL',
             '  [maintenance-service] as MA',
             '  [notification-service] as NO',
             "}",
             'package "Referentiels et pilotage" {',
             '  [identity-service] as IDN',
             '  [asset-service] as AST',
             '  [reporting-service] as REP',
             '  [model-registry-service] as MREG',
             "}",
             'queue "Apache Kafka 4.1\\nevenements" as K',
             'queue "RabbitMQ 4.x\\nnotifications" as RMQ',
             "U --> APIGW : HTTPS / JWT",
             "GW --> APIGW : HTTPS / mTLS",
             "APIGW --> KC : JWKS",
             "APIGW --> ING : REST",
             "APIGW --> FEAT : REST",
             "APIGW --> INF : REST / gRPC",
             "APIGW --> AL : REST",
             "APIGW --> MA : REST",
             "APIGW --> NO : REST",
             "APIGW --> IDN : REST",
             "APIGW --> AST : REST",
             "APIGW --> REP : REST",
             "APIGW --> MREG : REST",
             "ING ..> K : mesure",
             "FEAT ..> K : features",
             "INF ..> K : predictions",
             "AL ..> K : alertes",
             "MA ..> K : ordres / feedback",
             "REP ..> K : lecture",
             "MREG ..> K : modeles",
             "NO --> RMQ : files",
             "PLAT ..> ING : annuaire",
             "OBS ..> ING : OTLP",
             "@enduml"]
    write(S1 / "arch_global.puml", "\n".join(lines))


def arch_data():
    relational = ["identity-service", "asset-service", "inference-service", "alert-service",
                  "maintenance-service", "notification-service", "reporting-service",
                  "model-registry-service"]
    lines = ["@startuml", "!theme plain", SKIN, "left to right direction",
             "skinparam nodesep 10", "skinparam ranksep 55",
             'package "Services" {']
    for key in SERVICES:
        lines.append(f'  [{key}] as {svc_alias(key)}')
    lines += ["}", 'package "PostgreSQL 18 - une base par service" {']
    for key in relational:
        lines.append(f'  database "{key.replace("-service","db")}" as {db_alias(key)}')
    lines += ["}", 'package "Magasins specialises" {',
              '  database "telemetrydb\\nTimescaleDB" as TS',
              '  database "feature_store\\nTimescaleDB" as FTS',
              '  database "Redis 7\\ncache / dedup" as REDIS',
              '  collections "MinIO\\nS3" as S3', "}"]
    lines += [f"{svc_alias('identity-service')} --> {db_alias('identity-service')}",
              f"{svc_alias('asset-service')} --> {db_alias('asset-service')}",
              f"{svc_alias('inference-service')} --> {db_alias('inference-service')}",
              f"{svc_alias('alert-service')} --> {db_alias('alert-service')}",
              f"{svc_alias('maintenance-service')} --> {db_alias('maintenance-service')}",
              f"{svc_alias('notification-service')} --> {db_alias('notification-service')}",
              f"{svc_alias('reporting-service')} --> {db_alias('reporting-service')}",
              f"{svc_alias('model-registry-service')} --> {db_alias('model-registry-service')}",
              f"{svc_alias('ingestion-service')} --> TS",
              f"{svc_alias('feature-service')} --> FTS",
              f"{svc_alias('asset-service')} --> REDIS : cache",
              f"{svc_alias('inference-service')} --> REDIS : modele",
              f"{svc_alias('alert-service')} --> REDIS : dedup",
              f"{svc_alias('ingestion-service')} --> S3 : signaux",
              f"{svc_alias('feature-service')} --> S3 : Parquet",
              f"{svc_alias('inference-service')} --> S3 : artefacts",
              f"{svc_alias('model-registry-service')} --> S3 : modeles",
              f"{svc_alias('reporting-service')} --> S3 : exports",
              "@enduml"]
    write(S1 / "arch_data.puml", "\n".join(lines))


def context_map():
    lines = ["@startuml", "!theme plain", SKIN, "left to right direction",
             "skinparam packageStyle rectangle",
             'package "Identite" {',
             '  [Identite et acces] as IDN',
             "}",
             'package "Actifs" {',
             '  [Actifs et capteurs] as AST',
             "}",
             'package "Acquisition" {',
             '  [Ingestion] as ING',
             "}",
             'package "Analytique" {',
             '  [Features] as FEAT',
             '  [Inference] as INF',
             "}",
             'package "Surveillance" {',
             '  [Alertes] as AL',
             "}",
             'package "Maintenance" {',
             '  [Ordres de travail] as MA',
             "}",
             'package "Diffusion" {',
             '  [Notifications] as NO',
             "}",
             'package "Pilotage" {',
             '  [Reporting] as REP',
             "}",
             'package "MLOps" {',
             '  [Registre de modeles] as MR',
             "}",
             "IDN --> AST : client / fournisseur",
             "AST --> ING : conformiste",
             "ING --> FEAT : langage publie",
             "FEAT --> INF : langage publie",
             "INF --> AL : langage publie",
             "AL --> MA : client / fournisseur",
             "AL --> NO : langage publie",
             "MA --> NO : langage publie",
             "MA --> MR : anti-corruption",
             "AL --> REP : langage publie",
             "MA --> REP : langage publie",
             "INF --> REP : langage publie",
             "MR --> INF : client / fournisseur",
             "REP ..> AST : lecture",
             "@enduml"]
    write(S1 / "arch_context_map.puml", "\n".join(lines))


def security_view():
    lines = ["@startuml", "!theme plain", SKIN, "left to right direction",
             'actor "Utilisateur" as U', 'actor "Service interne" as S',
             'component "UI web" as UI', 'component "Keycloak\\nOIDC / OAuth2" as KC',
             'component "API Gateway" as G', 'component "Microservice" as MS',
             "U --> UI : HTTPS", "UI --> KC : Authorization Code + PKCE",
             "KC --> UI : JWT 15 min + refresh 8 h",
             "UI --> G : Bearer JWT", "G --> KC : JWKS / introspection",
             "G --> MS : JWT + claims (tenant, roles)",
             "S --> G : client credentials", "G --> MS : mTLS + token",
             "note right of MS : verification du scope\\n+ filtre tenant_id", "@enduml"]
    write(S1 / "arch_security.puml", "\n".join(lines))


def resilience_view():
    lines = ["@startuml", "!theme plain", SKIN, "left to right direction",
             'component "ingestion-service" as ING', 'component "feature-service" as FEAT',
             'component "inference-service" as INF', 'component "model-registry" as REG',
             'component "notification-service" as NO', 'queue "Kafka" as K',
             'component "Resilience4j" as R4J',
             "ING --> K : outbox + idempotence", "K --> FEAT : bulkhead 4",
             "FEAT --> K : retry borne", "K --> INF : bulkhead 8",
             "INF --> REG : circuit breaker\\n+ cache 5 min",
             "INF --> K : DLQ si echec", "K --> NO : retry exponentiel\\n+ DLQ RabbitMQ",
             "R4J ..> INF : timeouts / CB", "R4J ..> REG : CB / bulkhead",
             "note bottom of R4J : 50 % d'echecs sur 10 appels\\nouverture 30 s, half-open", "@enduml"]
    write(S1 / "arch_resilience.puml", "\n".join(lines))


def deployment_view():
    lines = ["@startuml", "!theme plain", SKIN, "top to bottom direction",
             'node "Cluster Kubernetes (prod)" {',
             '  node "ns-industryguard" {',
             '    component "gateway (2)" as GW',
             '    component "services metier (2-10 chacun)" as SVC',
             '    component "keycloak (2)" as KC',
             "  }",
             '  node "ns-data" {',
             '    database "PostgreSQL / TimescaleDB" as PG',
             '    database "Redis" as R',
             '    collections "MinIO" as S3',
             "  }",
             '  node "ns-messaging" {',
             '    queue "Kafka (KRaft, 3)" as K',
             '    queue "RabbitMQ (3)" as RMQ',
             "  }",
             '  node "ns-observability" {',
             '    component "Prometheus / Grafana / Loki / Tempo" as OBS',
             "  }",
             "}",
             "GW --> SVC : HTTP", "SVC --> PG : JDBC", "SVC --> K : evenements",
             "SVC --> R : cache", "SVC --> S3 : objets", "SVC --> OBS : OTLP",
             "@enduml"]
    write(S1 / "arch_deployment.puml", "\n".join(lines))


# --------------------------------------------------------------------------- sprint 2
def uc_global():
    lines = ["@startuml", "!theme plain", SKIN, "left to right direction",
             "skinparam packageStyle rectangle", "skinparam nodesep 12", "skinparam ranksep 40"]
    lines += ['actor "Administrateur plateforme" as ADM',
              'actor "Administrateur de tenant" as TADM',
              'actor "Ingenieur fiabilite" as RE',
              'actor "Technicien de maintenance" as TECH',
              'actor "Operateur" as OP',
              'actor "Data scientist" as DS',
              'actor "Superviseur" as SUP',
              'actor "Passerelle capteurs" as GW',
              'actor "Systeme" as SYS',
              'actor "Tous les acteurs" as ALL']
    cats = ["Acces", "Administration", "Referentiel", "Acquisition",
            "Surveillance", "Maintenance", "Pilotage", "MLOps"]
    n = 0
    for cat in cats:
        ucs = [u for u in GLOBAL_UC if u[2] == cat]
        if not ucs:
            continue
        lines.append(f'rectangle "{cat}" {{')
        for name, al, _ in ucs:
            n += 1
            lines.append(f'  usecase "{name}" as UC{n}')
            lines.append(f"  {al} --> UC{n}")
        lines.append("}")
    lines.append("@enduml")
    write(S2 / "uc_global.puml", "\n".join(lines))


def uc_service(key):
    s = SERVICES[key]
    lines = ["@startuml", "!theme plain", SKIN, "left to right direction",
             f'rectangle "{key}" {{']
    used = []
    for i, (uid, name, actor) in enumerate(s["use_cases"], 1):
        a = f"UC{i}"
        lines.append(f'  usecase "{name}" as {a}')
        al = ACTOR_ALIAS.get(actor, "SYS")
        used.append((al, a))
    lines.append("}")
    for al, a in used:
        lines.append(f"{al} --> {a}")
    lines.append("@enduml")
    write(S2 / f"uc_{key}.puml", "\n".join(lines))


def class_service(key):
    s = SERVICES[key]
    lines = ["@startuml", "!theme plain", SKIN, "hide circle",
             "skinparam classAttributeIconSize 0",
             f'package "{key}" {{']
    for ent, fields in s["entities"].items():
        lines.append(f"class {ent} {{")
        for f, t, note in fields:
            suffix = ""
            if note == "PK":
                suffix = " <<PK>>"
            elif note == "FK":
                suffix = " <<FK>>"
            elif note:
                suffix = f" {{{note}}}"
            lines.append(f"  - {f} : {generic(t)}{suffix}")
        lines.append("}")
    for a, ca, b, label in s["relations"]:
        right = "0..*" if ca == "1" else ca
        lines.append(f'{a} "1" --> "{right}" {b} : {label}')
    lines.append("}")
    lines.append("@enduml")
    write(S2 / f"class_{key}.puml", "\n".join(lines))


def er_service(key):
    s = SERVICES[key]
    lines = ["@startuml", "!theme plain", SKIN, "hide circle", "skinparam linetype ortho"]
    table = {}
    for ent, fields in s["entities"].items():
        t = camel_to_snake(ent)
        table[ent] = t
        lines.append(f'entity "{t}" as {t} {{')
        for f, tp, note in fields:
            col = camel_to_snake(f)
            if note == "PK":
                lines.append(f"  * {col} : {sql_type(tp)} <<PK>>")
            else:
                mark = " <<FK>>" if note == "FK" else ""
                lines.append(f"  --")
                lines.append(f"  {col} : {sql_type(tp)}{mark}")
        lines.append("}")
    for a, ca, b, label in s["relations"]:
        lines.append(f"{table[a]} ||--o{{ {table[b]} : {label}")
    lines.append("@enduml")
    write(S2 / f"er_{key}.puml", "\n".join(lines))


def internal_service(key):
    s = SERVICES[key]
    lines = ["@startuml", "!theme plain", SKIN, "left to right direction",
             f'package "{key}" {{',
             '  component "REST Controller" as C',
             '  component "Application\\nService" as S',
             '  component "Domain\\nModel" as D',
             '  component "Repository" as R',
             '  component "DTO /\\nMapper" as M',
             '  component "Outbox\\nPublisher" as O',
             "}",
             f'database "{s["db"].split(" - ")[-1]}" as DB',
             "C --> S : commandes", "C --> M : conversion",
             "S --> D : regles", "S --> R : persistance",
             "R --> DB : SQL", "S --> O : evenements",
             "O --> DB : outbox",
             "note right of M : MapStruct + Bean Validation", "@enduml"]
    write(S2 / f"internal_{key}.puml", "\n".join(lines))


def sequence(s):
    write(S2 / f"seq_{s['key']}.puml", s["puml"])


def bpmn_swimlane(p):
    lines = ["@startuml", "!theme plain", SKIN, "skinparam ActivityBackgroundColor #EDF2F9",
             "skinparam ActivityBorderColor #4A6FA5", "skinparam ActivityDiamondBackgroundColor #FFF9E6"]
    current = None
    for lane, step in p["steps"]:
        if lane != current:
            lines.append(f"|{lane}|")
            current = lane
        lines.append(f":{step};")
    lines.append("note right")
    for q, a in p["decisions"]:
        lines.append(f"**{q}** {a}")
    lines.append("end note")
    lines.append("@enduml")
    write(S2 / f"bpmn_{p['file']}.puml", "\n".join(lines))


if __name__ == "__main__":
    arch_global(); arch_data(); context_map(); security_view(); resilience_view(); deployment_view()
    uc_global()
    for key in SERVICES:
        uc_service(key); class_service(key); er_service(key); internal_service(key)
    for s in SEQUENCES:
        sequence(s)
    for p in PROCESSES:
        bpmn_swimlane(p)
    print("generated", len(list(S1.glob('*.puml'))), "sprint1 +",
          len(list(S2.glob('*.puml'))), "sprint2 puml files")
