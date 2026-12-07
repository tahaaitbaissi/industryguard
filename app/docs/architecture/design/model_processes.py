# -*- coding: utf-8 -*-
"""Processes, use cases and interaction scenarios for IndustryGuard."""

# --------------------------------------------------------------------------- BPMN
PROCESSES = [
    dict(
        key="P1", file="P1_acquisition_analyse",
        name="Acquisition et analyse d'une mesure",
        objective=("Transformer une fenetre de signal brute en prediction d'etat, puis en alerte "
                   "si la regle de l'actif est satisfaite."),
        trigger="La passerelle capteur depose une mesure (REST ou gRPC).",
        outcome="Une prediction est stockee; une alerte est creee ou aucune action n'est requise.",
        actors=["Passerelle capteurs", "ingestion-service", "feature-service",
                "inference-service", "alert-service", "notification-service"],
        lanes=["Passerelle", "Ingestion", "Feature", "Inference", "Alerte"],
        steps=[
            ("Passerelle", "Collecter la fenetre de vibration"),
            ("Passerelle", "POST /api/v1/measurements"),
            ("Ingestion", "Valider capteur, horodatage, longueur"),
            ("Ingestion", "Verifier l'idempotence (capteur + debut + checksum)"),
            ("Ingestion", "Stocker le signal brut dans MinIO"),
            ("Ingestion", "Inserer la mesure dans TimescaleDB"),
            ("Ingestion", "Publier telemetry.measurement.received"),
            ("Feature", "Consommer l'evenement"),
            ("Feature", "Telecharger la fenetre brute"),
            ("Feature", "Extraire les features v3"),
            ("Feature", "Publier analytics.features.ready"),
            ("Inference", "Charger le modele actif (cache)"),
            ("Inference", "Calculer la classe et les probabilites"),
            ("Inference", "Stocker la prediction"),
            ("Inference", "Publier inference.prediction.created"),
            ("Alerte", "Charger la regle de l'actif"),
            ("Alerte", "Appliquer seuil et confirmations"),
            ("Alerte", "Dedupliquer et creer l'alerte"),
            ("Alerte", "Publier alert.raised"),
        ],
        decisions=[
            ("Mesure valide ?", "Non -> rejet 400 et journal d'audit; Oui -> continuer"),
            ("Anomalie confirmee ?", "Non -> prediction archivee sans alerte; Oui -> creer l'alerte"),
        ],
        kpis=["Latence mesure -> prediction (p95)", "Latence prediction -> alerte (p95)",
              "Taux de rejets", "Taux de mesures dedupliquees"],
        bpmn_description=("Evenement de debut: message 'measurement received'. Piscine unique, "
                          "cinq couloirs. Passerelle exclusive X1 apres validation; passerelle "
                          "exclusive X2 apres evaluation de la regle. Evenements de fin: "
                          "'measurement rejected' et 'alert raised'."),
    ),
    dict(
        key="P2", file="P2_traitement_alerte",
        name="Traitement d'une alerte jusqu'a sa cloture",
        objective=("Prendre en charge une alerte, notifier les abonnes, ouvrir un ordre de travail "
                   "si necessaire, tracer l'intervention et cloturer avec feedback."),
        trigger="Evenement alert.raised.",
        outcome="Alerte cloturee, ordre de travail termine, feedback enregistre.",
        actors=["alert-service", "notification-service", "maintenance-service",
                "Technicien", "reporting-service"],
        lanes=["Alerte", "Notification", "Maintenance", "Technicien", "Reporting"],
        steps=[
            ("Alerte", "Recevoir alert.raised"),
            ("Notification", "Charger les abonnements"),
            ("Notification", "Envoyer e-mail / SMS / webhook"),
            ("Alerte", "Attendre acquittement (SLA)"),
            ("Maintenance", "Creer l'ordre de travail"),
            ("Maintenance", "Affecter un technicien disponible"),
            ("Technicien", "Realiser l'intervention"),
            ("Technicien", "Saisir la cause racine et le verdict"),
            ("Maintenance", "Publier maintenance.feedback.recorded"),
            ("Alerte", "Cloturer l'alerte"),
            ("Reporting", "Mettre a jour MTBF / MTTR / faux positifs"),
        ],
        decisions=[
            ("Criticite haute ou alerte non acquittee dans le SLA ?",
             "Oui -> ordre de travail immediat; Non -> acquittement simple puis cloture"),
            ("Verdict du technicien ?",
             "Confirme -> feedback positif pour le modele; Infirme -> faux positif trace"),
        ],
        kpis=["Temps d'acquittement", "MTTR", "Taux de faux positifs", "Taux d'escalade"],
        bpmn_description=("Piscine 'Gestion d'alerte', cinq couloirs. Minuterie de SLA sur la tache "
                          "d'acquittement; passerelle exclusive vers la creation d'ordre de travail; "
                          "sous-processus d'intervention; evenement de fin 'alert closed'."),
    ),
    dict(
        key="P3", file="P3_cycle_vie_modele",
        name="Cycle de vie d'un modele ML",
        objective=("Enregistrer une version de modele, l'evaluer, la promouvoir et surveiller sa "
                   "derive en production."),
        trigger="Un data scientist publie une nouvelle version.",
        outcome="Une version est en production ou rejetee; la derive declenche un reentrainement.",
        actors=["Data scientist", "model-registry-service", "inference-service", "Monitoring"],
        lanes=["Data scientist", "Registre", "Inference", "Surveillance"],
        steps=[
            ("Data scientist", "Entrainer et evaluer hors ligne"),
            ("Data scientist", "Publier l'artefact et les metriques"),
            ("Registre", "Creer la version en staging"),
            ("Registre", "Verifier les seuils de qualite"),
            ("Registre", "Demander l'approbation"),
            ("Registre", "Promouvoir en production"),
            ("Registre", "Publier model.promoted"),
            ("Inference", "Recharger le modele a chaud"),
            ("Surveillance", "Comparer confiance et distribution"),
            ("Surveillance", "Emettre un rapport de derive"),
            ("Registre", "Publier model.retraining.requested"),
        ],
        decisions=[
            ("Metriques au-dessus des seuils ?",
             "Non -> version rejetee, retour au data scientist; Oui -> promotion"),
            ("Derive detectee ?",
             "Oui -> demande de reentrainement; Non -> poursuivre la surveillance"),
        ],
        kpis=["Temps de promotion", "Nombre de versions actives", "Derive (PSI)", "Taux de rollback"],
        bpmn_description=("Piscine 'MLOps', quatre couloirs. Passerelle de qualite, tache utilisateur "
                          "d'approbation, evenement de signal de derive avec condition."),
    ),
    dict(
        key="P4", file="P4_onboarding_actif",
        name="Onboarding d'un actif et de ses capteurs",
        objective=("Declarer un actif, ses composants et ses capteurs, puis valider la chaine "
                   "d'acquisition avant mise en service."),
        trigger="Nouvel equipement installe sur un site.",
        outcome="Actif actif, capteurs lies, source de donnees operationnelle.",
        actors=["Ingenieur fiabilite", "asset-service", "ingestion-service", "Administrateur"],
        lanes=["Ingenieur", "Actifs", "Ingestion", "Administration"],
        steps=[
            ("Ingenieur", "Creer le site et la ligne"),
            ("Actifs", "Creer l'actif et les composants"),
            ("Actifs", "Declarer les capteurs"),
            ("Actifs", "Lier les capteurs aux composants"),
            ("Ingestion", "Declarer la source de donnees"),
            ("Ingenieur", "Envoyer une mesure de test"),
            ("Ingestion", "Valider la mesure et le schema"),
            ("Administration", "Activer l'actif et les regles par defaut"),
        ],
        decisions=[
            ("Mesure de test valide ?",
             "Non -> corriger la liaison ou le protocole; Oui -> activer"),
        ],
        kpis=["Duree d'onboarding", "Taux d'echec de la mesure de test"],
        bpmn_description=("Piscine 'Onboarding', quatre couloirs, tache de test avec passerelle de "
                          "validation et evenement de fin 'asset activated'."),
    ),
]

# --------------------------------------------------------------------------- sequences
SEQUENCES = [
    dict(key="S1", name="Mesure -> prediction -> alerte",
         caption="Scenario nominal d'analyse, de l'ingestion a la notification.",
         puml=r"""
@startuml
autonumber
skinparam maxMessageSize 140
participant "Passerelle" as GW
participant "API Gateway" as APIGW
participant "ingestion-service" as ING
database "TimescaleDB" as TS
collections "MinIO" as S3
queue "Kafka" as K
participant "feature-service" as FEAT
participant "inference-service" as INF
participant "model-registry" as REG
participant "alert-service" as AL
participant "notification-service" as NOT

GW -> APIGW : POST /api/v1/measurements\n(JWT, Idempotency-Key)
APIGW -> ING : route + validation JWT
ING -> ING : valider capteur, horodatage, longueur
ING -> ING : verifier idempotence
ING -> S3 : PUT signal brut
ING -> TS : INSERT measurement
ING -> K : measurement.received
ING --> APIGW : 202 Accepted
APIGW --> GW : 202 Accepted

K -> FEAT : measurement.received
FEAT -> ING : GET /measurements/{id}/raw (URL presignee)
ING --> FEAT : 302 -> MinIO
FEAT -> S3 : GET signal
FEAT -> FEAT : extraire features v3
FEAT -> K : features.ready

K -> INF : features.ready
INF -> REG : GET /models/active (Feign + cache)
REG --> INF : modele + checksum
INF -> INF : predic(t)ion
INF -> K : prediction.created

K -> AL : prediction.created
AL -> AL : charger regle + dedup
alt anomalie confirmee
  AL -> K : alert.raised
  K -> NOT : alert.raised
  NOT -> NOT : envoyer e-mail / SMS / webhook
else pas d'anomalie
  AL -> AL : archiver la prediction
end
@enduml
"""),
    dict(key="S2", name="Alerte -> ordre de travail (saga)",
         caption="Saga par choreographie: notification, ordre de travail, compensation si annulation.",
         puml=r"""
@startuml
autonumber
participant "alert-service" as AL
queue "Kafka" as K
participant "notification-service" as NOT
participant "maintenance-service" as MA
participant "asset-service" as AS

AL -> K : alert.raised
K -> NOT : alert.raised
K -> MA : alert.raised
NOT -> NOT : notifier les abonnes

MA -> AS : GET /assets/{id} (Feign)
AS --> MA : criticite, site, ligne
alt alerte critique ou SLA depasse
  MA -> MA : creer WorkOrder (PENDING)
  MA -> K : maintenance.order.created
  K -> NOT : maintenance.order.created
  NOT -> NOT : notifier le technicien
else alerte mineure
  MA -> MA : creer WorkOrder (PLANNED)
end

opt annulation de l'alerte
  AL -> K : alert.closed (reason=CANCELLED)
  K -> MA : alert.closed
  MA -> MA : compenser: WorkOrder CANCELLED
  MA -> K : maintenance.order.cancelled
  K -> NOT : maintenance.order.cancelled
  NOT -> NOT : notifier l'annulation
end
@enduml
"""),
    dict(key="S3", name="Feedback terrain -> registre de modeles",
         caption="Boucle de retour: le diagnostic du technicien devient une donnee d'entrainement.",
         puml=r"""
@startuml
autonumber
participant "Technicien" as T
participant "maintenance-service" as MA
queue "Kafka" as K
participant "alert-service" as AL
participant "model-registry" as REG
participant "reporting-service" as REP

T -> MA : POST /work-orders/{id}/feedback\n(verdict, cause racine, label confirme)
MA -> MA : valider et stocker Feedback
MA -> K : maintenance.feedback.recorded
K -> AL : feedback.recorded
AL -> AL : marquer la prediction (vrai/faux positif)
K -> REG : feedback.recorded
REG -> REG : mettre a jour le jeu de feedback
REG -> REG : evaluer le besoin de reentrainement
K -> REP : feedback.recorded
REP -> REP : mettre a jour le taux de faux positifs
@enduml
"""),
    dict(key="S4", name="Promotion d'un modele et rechargement a chaud",
         caption="Le registre pousse l'evenement; l'inference recharge sans coupure.",
         puml=r"""
@startuml
autonumber
participant "Data scientist" as DS
participant "model-registry" as REG
participant "Approbateur" as AP
queue "Kafka" as K
participant "inference-service" as INF
collections "MinIO" as S3

DS -> REG : POST /models/{id}/versions
REG -> S3 : verifier l'artefact et le checksum
REG --> DS : version en STAGING

DS -> REG : POST /versions/{id}/promote (STAGING -> PRODUCTION)
REG -> AP : demande d'approbation
AP --> REG : approuve
REG -> REG : enregistrer Promotion
REG -> K : model.promoted
REG --> DS : 200 OK

K -> INF : model.promoted
INF -> S3 : telecharger le nouvel artefact
INF -> INF : charger en memoire (double buffer)
INF -> INF : basculer le pointeur atomiquement
INF -> K : inference.model.reloaded
@enduml
"""),
    dict(key="S5", name="Onboarding d'un actif",
         caption="Creation de la hierarchie, des capteurs et validation de la chaine d'acquisition.",
         puml=r"""
@startuml
autonumber
actor "Ingenieur fiabilite" as RE
participant "asset-service" as AS
participant "ingestion-service" as ING
participant "Passerelle" as GW

RE -> AS : POST /sites
AS --> RE : 201 Created
RE -> AS : POST /assets
AS --> RE : 201 Created
RE -> AS : POST /sensors
AS --> RE : 201 Created
RE -> AS : POST /sensors/{id}/bindings
AS --> RE : 201 Created
RE -> ING : POST /datasources
ING --> RE : 201 Created

RE -> GW : mesure de test
GW -> ING : POST /measurements
ING -> AS : GET /internal/v1/sensors/{id}
AS --> ING : capteur valide
ING --> GW : 202 Accepted
ING --> RE : evenement de validation
RE -> AS : PATCH /assets/{id} (status=ACTIVE)
@enduml
"""),
    dict(key="S6", name="Tableau de bord et rapport",
         caption="Lecture sur le modele de reporting, sans toucher aux bases transactionnelles.",
         puml=r"""
@startuml
autonumber
actor "Superviseur" as SV
participant "API Gateway" as G
participant "reporting-service" as REP
database "reportingdb" as DB
collections "MinIO" as S3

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
REP -> S3 : ecrire PDF/CSV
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
UI -> KC : /authorize (PKCE, scope openid profile)
KC -> U : page de connexion + MFA
U --> KC : identifiants + second facteur
KC --> UI : code d'autorisation
UI -> KC : /token (code + verifier)
KC --> UI : access_token (15 min) + refresh_token (8 h)
UI -> G : GET /api/v1/assets (Bearer)
G -> G : verifier signature (JWKS), exp, scopes
G -> S : requete + claims (tenant_id, roles)
S --> G : 200
G --> UI : 200

opt expiration
  UI -> KC : /token (grant_type=refresh_token)
  KC --> UI : nouvel access_token
end
@enduml
"""),
    dict(key="S8", name="Panne de l'inference et degradation gracieuse",
         caption="Circuit breaker, repli et reprise: l'ingestion continue meme si l'inference est indisponible.",
         puml=r"""
@startuml
autonumber
participant "ingestion-service" as ING
queue "Kafka" as K
participant "feature-service" as FEAT
participant "inference-service" as INF
participant "alert-service" as AL

ING -> K : measurement.received
K -> FEAT : measurement.received
FEAT -> K : features.ready
K -> INF : features.ready
INF -> INF : appel modele
INF --> INF : timeout / 503

note over INF : Resilience4j\ncircuit OPEN apres 50% d'echecs\n(10 appels, 30 s)
INF -> K : inference.failed (DLQ)
K -> AL : prediction absente
AL -> AL : marquer l'actif "analyse en attente"

note over K : les evenements restent dans le topic\n(retention 7 jours)
INF -> INF : half-open apres 30 s
INF -> K : reprend le traitement
AL -> AL : rattrapage et evaluation
@enduml
"""),
]

# --------------------------------------------------------------------------- use cases (text)
DETAILED_UC = [
    dict(id="UC-GL-01", title="Enregistrer et analyser une mesure",
         actors="Passerelle capteurs, systeme",
         goal="Obtenir une prediction d'etat pour une fenetre de mesure et declencher une alerte si necessaire.",
         pre=["La passerelle possede un client OAuth2 avec le scope ingestion:write.",
              "Le capteur est declare et lie a un actif actif."],
         main=["La passerelle envoie la fenetre et l'horodatage.",
               "Le systeme verifie le capteur, la longueur et l'idempotence.",
               "Le signal brut est stocke et la mesure indexee.",
               "L'evenement de mesure est publie.",
               "Les features sont extraites puis l'inference est executee.",
               "La regle de l'actif est evaluee; une alerte est creee si confirmee.",
               "L'accuse 202 est retourne a la passerelle."],
         alt=["Mesure invalide: rejet 400 et journal d'audit.",
              "Doublon: 200 avec l'identifiant existant.",
              "Inference indisponible: la mesure est acceptee, l'analyse est differee."],
         post=["La prediction est stockee; l'alerte eventuelle est visible dans le tableau de bord."]),
    dict(id="UC-GL-02", title="Traiter une alerte jusqu'a la cloture",
         actors="Operateur, technicien, ingenieur fiabilite",
         goal="Prendre en charge l'alerte, intervenir et cloturer avec un feedback exploitable.",
         pre=["Une alerte existe au statut OPEN."],
         main=["L'operateur consulte l'alerte et l'acquitte.",
               "Le systeme notifie les abonnes.",
               "Un ordre de travail est cree et affecte.",
               "Le technicien realise l'intervention et saisit le diagnostic.",
               "Le feedback est publie et l'alerte est cloturee.",
               "Les KPIs sont mis a jour."],
         alt=["Alerte non acquittee dans le SLA: escalade automatique.",
              "Faux positif: feedback negatif, alerte cloturee, modele signale."],
         post=["L'alerte est CLOSED; le feedback alimente le registre de modeles."]),
    dict(id="UC-GL-03", title="Promouvoir une version de modele",
         actors="Data scientist, administrateur plateforme",
         goal="Mettre en production un modele valide et recharger l'inference sans interruption.",
         pre=["La version est en STAGING avec des metriques conformes."],
         main=["Le data scientist demande la promotion.",
               "L'administrateur approuve.",
               "Le registre passe la version en PRODUCTION et publie model.promoted.",
               "L'inference telecharge l'artefact et bascule atomiquement.",
               "L'ancienne version passe en ARCHIVED."],
         alt=["Approbation refusee: la version reste en STAGING.",
              "Echec de chargement: rollback vers la version precedente."],
         post=["La version active est tracee; les predictions portent son identifiant."]),
    dict(id="UC-GL-04", title="Onboarder un actif",
         actors="Ingenieur fiabilite",
         goal="Rendre un equipement observable de bout en bout.",
         pre=["Le site existe; l'utilisateur a le role RELIABILITY_ENGINEER."],
         main=["Creer la ligne et l'actif.",
               "Declarer les composants et les capteurs.",
               "Lier les capteurs aux composants.",
               "Declarer la source de donnees.",
               "Envoyer une mesure de test et valider.",
               "Activer l'actif et les regles par defaut."],
         alt=["Mesure de test invalide: l'actif reste en DRAFT."],
         post=["L'actif est ACTIVE et produit des mesures exploitables."]),
    dict(id="UC-GL-05", title="Consulter les KPIs et generer un rapport",
         actors="Superviseur, ingenieur fiabilite",
         goal="Suivre la sante de la flotte et exporter une synthese.",
         pre=["Le modele de reporting est alimente."],
         main=["L'utilisateur choisit un actif et une periode.",
               "Le service interroge les snapshots.",
               "Les graphiques sont affiches.",
               "Un rapport est genere et stocke.",
               "Le lien de telechargement est retourne."],
         alt=["Periode sans donnees: message explicite, pas d'erreur 500."],
         post=["Le rapport est disponible dans MinIO et trace."]),
    dict(id="UC-GL-06", title="S'authentifier et acceder a l'API",
         actors="Tous les acteurs",
         goal="Obtenir un jeton et appeler les services selon ses droits.",
         pre=["Le compte existe et est actif dans le tenant."],
         main=["L'utilisateur s'authentifie via Keycloak (MFA).",
               "L'UI recoit un access token et un refresh token.",
               "La passerelle valide le JWT et propage les claims.",
               "Le service verifie le scope et le tenant."],
         alt=["Jeton expire: rafraichissement transparent.",
              "Scope insuffisant: 403."],
         post=["L'acces est trace dans l'audit."]),
]

UC_TABLE = [
    ("UC-AS-01", "Creer un site et une ligne", "Ingenieur fiabilite", "asset-service"),
    ("UC-AS-02", "Creer un actif", "Ingenieur fiabilite", "asset-service"),
    ("UC-AS-03", "Enregistrer un capteur", "Ingenieur fiabilite", "asset-service"),
    ("UC-AS-04", "Consulter la hierarchie", "Tous", "asset-service"),
    ("UC-IN-01", "Envoyer une mesure", "Passerelle", "ingestion-service"),
    ("UC-IN-02", "Envoyer un lot", "Passerelle", "ingestion-service"),
    ("UC-IN-03", "Consulter une mesure", "Ingenieur fiabilite", "ingestion-service"),
    ("UC-FE-01", "Declarer un jeu de features", "Data scientist", "feature-service"),
    ("UC-FE-02", "Extraire les features", "Systeme", "feature-service"),
    ("UC-IF-01", "Obtenir une prediction", "Systeme", "inference-service"),
    ("UC-IF-03", "Recharger le modele", "Administrateur", "inference-service"),
    ("UC-AL-01", "Definir une regle", "Ingenieur fiabilite", "alert-service"),
    ("UC-AL-02", "Consulter les alertes", "Operateur", "alert-service"),
    ("UC-AL-03", "Acquitter une alerte", "Operateur", "alert-service"),
    ("UC-MA-01", "Creer un ordre de travail", "Ingenieur fiabilite", "maintenance-service"),
    ("UC-MA-03", "Saisir une intervention", "Technicien", "maintenance-service"),
    ("UC-NO-01", "Envoyer une notification", "Systeme", "notification-service"),
    ("UC-RE-01", "Consulter les KPIs", "Superviseur", "reporting-service"),
    ("UC-MR-03", "Promouvoir une version", "Administrateur", "model-registry-service"),
    ("UC-ID-02", "Gerer les utilisateurs", "Administrateur tenant", "identity-service"),
]
