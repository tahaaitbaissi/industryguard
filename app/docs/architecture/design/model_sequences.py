# -*- coding: utf-8 -*-
"""High-level use cases and cleaned interaction scenarios."""

GLOBAL_UC = [
    ("S'authentifier", "ALL", "Acces"),
    ("Gerer les tenants", "ADM", "Administration"),
    ("Gerer utilisateurs et roles", "TADM", "Administration"),
    ("Gerer les actifs et capteurs", "RE", "Referentiel"),
    ("Enregistrer une mesure", "GW", "Acquisition"),
    ("Analyser une mesure", "SYS", "Acquisition"),
    ("Definir les regles d'alerte", "RE", "Surveillance"),
    ("Traiter une alerte", "OP", "Surveillance"),
    ("Planifier une intervention", "RE", "Maintenance"),
    ("Saisir un feedback", "TECH", "Maintenance"),
    ("Consulter les KPIs", "SUP", "Pilotage"),
    ("Generer un rapport", "RE", "Pilotage"),
    ("Gerer les modeles", "DS", "MLOps"),
    ("Promouvoir un modele", "ADM", "MLOps"),
]

SEQUENCES = [
    dict(key="S1", name="Mesure -> prediction -> alerte",
         caption="Scenario nominal: de la fenetre brute a la notification, en passant par les evenements.",
         puml=r"""
@startuml
autonumber
skinparam maxMessageSize 150
participant "Passerelle" as GW
participant "API Gateway" as APIGW
participant "ingestion-service" as ING
participant "feature-service" as FEAT
participant "inference-service" as INF
participant "model-registry" as REG
participant "alert-service" as AL
participant "notification-service" as NOT

GW -> APIGW : POST /api/v1/measurements\n(JWT, Idempotency-Key)
APIGW -> ING : route + validation JWT
ING -> ING : valider capteur, horodatage, longueur
ING -> ING : verifier idempotence
ING --> APIGW : 202 Accepted
APIGW --> GW : 202 Accepted
note right of ING : stockage MinIO + TimescaleDB\npuis publication de l'evenement

ING ->> FEAT : measurement.received (Kafka)
FEAT -> FEAT : extraire les features v3
FEAT ->> INF : features.ready (Kafka)

INF -> REG : GET /models/active (Feign + cache)
REG --> INF : modele + checksum
INF -> INF : calculer classe et probabilites
INF ->> AL : prediction.created (Kafka)

AL -> AL : charger la regle + deduplication
alt anomalie confirmee
  AL ->> NOT : alert.raised (Kafka)
  NOT -> NOT : envoyer e-mail / SMS / webhook
else pas d'anomalie
  AL -> AL : archiver la prediction
end
@enduml
"""),
    dict(key="S2", name="Alerte -> ordre de travail (saga)",
         caption="Saga par choreographie avec compensation si l'alerte est annulee.",
         puml=r"""
@startuml
autonumber
participant "alert-service" as AL
participant "notification-service" as NOT
participant "maintenance-service" as MA
participant "asset-service" as AST
participant "Technicien" as TECH

AL ->> NOT : alert.raised (Kafka)
AL ->> MA : alert.raised (Kafka)
NOT -> NOT : notifier les abonnes

MA -> AST : GET /assets/{id} (Feign)
AST --> MA : criticite, site, ligne
alt alerte critique ou SLA depasse
  MA -> MA : creer WorkOrder (PENDING)
  MA ->> NOT : maintenance.order.created
  NOT -> TECH : notifier le technicien
else alerte mineure
  MA -> MA : creer WorkOrder (PLANNED)
end

opt annulation de l'alerte
  AL ->> MA : alert.closed (CANCELLED)
  MA -> MA : compenser: WorkOrder CANCELLED
  MA ->> NOT : maintenance.order.cancelled
  NOT -> NOT : notifier l'annulation
end
@enduml
"""),
    dict(key="S3", name="Feedback terrain -> registre de modeles",
         caption="Le diagnostic du technicien devient une donnee d'entrainement et une mesure de qualite.",
         puml=r"""
@startuml
autonumber
actor "Technicien" as T
participant "maintenance-service" as MA
participant "alert-service" as AL
participant "model-registry" as REG
participant "reporting-service" as REP

T -> MA : POST /work-orders/{id}/feedback\n(verdict, cause racine, label confirme)
MA -> MA : valider et stocker le feedback
MA ->> AL : maintenance.feedback.recorded
AL -> AL : marquer la prediction (vrai/faux positif)

MA ->> REG : maintenance.feedback.recorded
REG -> REG : enrichir le jeu de feedback
REG -> REG : evaluer le besoin de reentrainement

MA ->> REP : maintenance.feedback.recorded
REP -> REP : mettre a jour le taux de faux positifs
@enduml
"""),
    dict(key="S4", name="Promotion d'un modele et rechargement a chaud",
         caption="Le registre publie l'evenement; l'inference bascule d'artefact sans coupure.",
         puml=r"""
@startuml
autonumber
participant "Data scientist" as DS
participant "model-registry" as REG
participant "Approbateur" as AP
participant "inference-service" as INF
participant "MinIO" as S3

DS -> REG : POST /models/{id}/versions
REG -> S3 : verifier l'artefact et le checksum
REG --> DS : version en STAGING

DS -> REG : POST /versions/{id}/promote
REG -> AP : demande d'approbation
AP --> REG : approuve
REG -> REG : enregistrer la promotion
REG ->> INF : model.promoted (Kafka)
REG --> DS : 200 OK

INF -> S3 : telecharger le nouvel artefact
INF -> INF : charger en memoire (double buffer)
INF -> INF : basculer le pointeur atomiquement
INF -> INF : journaliser le rechargement
@enduml
"""),
    dict(key="S5", name="Onboarding d'un actif",
         caption="Creation de la hierarchie, des capteurs et validation de la chaine d'acquisition.",
         puml=r"""
@startuml
autonumber
actor "Ingenieur fiabilite" as RE
participant "asset-service" as AST
participant "ingestion-service" as ING
participant "Passerelle" as GW

RE -> AST : POST /sites
AST --> RE : 201 Created
RE -> AST : POST /assets
AST --> RE : 201 Created
RE -> AST : POST /sensors
AST --> RE : 201 Created
RE -> AST : POST /sensors/{id}/bindings
AST --> RE : 201 Created
RE -> ING : POST /datasources
ING --> RE : 201 Created

RE -> GW : mesure de test
GW -> ING : POST /measurements
ING -> AST : GET /internal/v1/sensors/{id}
AST --> ING : capteur valide
ING --> GW : 202 Accepted
RE -> AST : PATCH /assets/{id} (ACTIVE)
@enduml
"""),
    dict(key="S6", name="Tableau de bord et rapport",
         caption="Lecture sur le modele de reporting, sans requete sur les bases transactionnelles.",
         puml=r"""
@startuml
autonumber
actor "Superviseur" as SV
participant "API Gateway" as G
participant "reporting-service" as REP
database "reportingdb" as DB
participant "MinIO" as S3

SV -> G : GET /api/v1/kpis?assetId&from&to
G -> REP : route (JWT, scope reporting:read)
REP -> DB : requete sur KpiSnapshot
DB --> REP : agregats
REP --> G : 200 List<KpiDto>
G --> SV : graphiques

SV -> G : POST /api/v1/reports
G -> REP : creer la definition
REP --> SV : 201 Created

note over REP : le planificateur declenche les rapports\net publie report.generated
REP -> S3 : ecrire PDF / CSV
REP -> DB : enregistrer ReportRun
@enduml
"""),
    dict(key="S7", name="Authentification et rafraichissement",
         caption="Authorization Code + PKCE pour l'UI, client credentials pour les services.",
         puml=r"""
@startuml
autonumber
actor "Utilisateur" as U
participant "UI" as UI
participant "Keycloak" as KC
participant "API Gateway" as G
participant "Service" as S

U -> UI : ouvrir l'application
UI -> KC : /authorize (PKCE, openid profile)
KC -> U : page de connexion + MFA
U --> KC : identifiants + second facteur
KC --> UI : code d'autorisation
UI -> KC : /token (code + verifier)
KC --> UI : access_token 15 min + refresh_token 8 h
UI -> G : GET /api/v1/assets (Bearer)
G -> G : verifier signature (JWKS), exp, scopes
G -> S : requete + claims (tenant_id, roles)
S --> G : 200
G --> UI : 200

opt expiration
  UI -> KC : grant_type=refresh_token
  KC --> UI : nouvel access_token
end
@enduml
"""),
    dict(key="S8", name="Panne de l'inference et degradation gracieuse",
         caption="Circuit breaker et reprise: l'ingestion continue meme si l'inference est indisponible.",
         puml=r"""
@startuml
autonumber
participant "ingestion-service" as ING
participant "feature-service" as FEAT
participant "inference-service" as INF
participant "alert-service" as AL

ING ->> FEAT : measurement.received
FEAT ->> INF : features.ready
INF -> INF : appel du modele
INF --> INF : timeout / 503

note over INF : Resilience4j\n50 % d'echecs sur 10 appels\n-> circuit OPEN 30 s
INF ->> AL : inference.failed (DLQ)

AL -> AL : marquer l'actif "analyse en attente"
note over ING : les mesures continuent d'etre acceptees\net stockees

INF -> INF : half-open apres 30 s
INF -> INF : reprise progressive
AL -> AL : rattrapage des predictions en attente
@enduml
"""),
]
