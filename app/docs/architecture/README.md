# IndustryGuard — Livrables Sprint 1 & Sprint 2

Dossier de conception microservices pour le projet **IndustryGuard** (plateforme de
maintenance prédictive pour équipements industriels), réalisé par Taha Ait Baissi,
Mohamed Amine El Hezzam et Khalil Boucetta (EMSI Marrakech).

## Livrables

| Livrable | Fichier | Contenu |
|---|---|---|
| **Sprint 1** | `sprint1/IndustryGuard_Sprint1_Architecture_Microservices.pdf` | Architecture microservices complète, 51 pages : besoins, acteurs, domaines, 10 services, communications, technologies, sécurité, résilience, ADR, risques, plan de livraison. |
| **Sprint 2** | `sprint2/IndustryGuard_Sprint2_Conception_Detaillee.pdf` | Conception détaillée, 80 pages : 4 processus BPMN 2.0, cas d'utilisation globaux et par service, 10 diagrammes de classes, 10 modèles de données, 8 séquences, catalogue API, catalogue d'événements, architecture interne, traçabilité. |

Les PDF `sprint1/sprint1.pdf` et `sprint2/sprint2.pdf` sont les fichiers compilés de travail
(identiques aux livrables nommés).

## Couverture du cahier des charges

- Sprint 1 — T1.1 à T1.14 : `sprint1/generated/coverage_s1.tex` (table en annexe A du PDF).
- Sprint 2 — T2.1 à T2.15 : `sprint2/generated/coverage_s2.tex` (table en annexe A du PDF).

## Structure

```
app/docs/architecture/
├── design/                     # source unique de vérité
│   ├── model_services.py       # 10 services, entités, API, événements, ADR
│   ├── model_processes.py      # BPMN, cas d'utilisation détaillés
│   ├── model_sequences.py      # scénarios d'interaction
│   ├── bpmn_specs.py           # graphes BPMN (nœuds, couloirs, flux)
│   ├── gen_diagrams.py         # génère tous les .puml
│   ├── gen_tables.py           # génère tous les .tex
│   ├── gen_sprint2_sections.py # sections répétitives du sprint 2
│   ├── gen_bpmn.py             # génère les .bpmn (avec et sans couloirs)
├── sprint1/
│   ├── sprint1.tex             # rapport LaTeX
│   ├── diagrams/               # .puml + .png
│   └── generated/              # tables .tex générées
├── sprint2/
│   ├── sprint2.tex
│   ├── diagrams/               # 53 diagrammes PlantUML
│   ├── bpmn/                   # 4 processus .bpmn + rendus PNG
│   └── generated/
└── tools/
    ├── plantuml.jar            # PlantUML 1.2026.10
    └── bpmn/                   # bpmn-auto-layout + bpmn-to-image (Node)
```

## Reconstruire

Prérequis : Java 21, Python 3.15, Node 24, MiKTeX.

```powershell
cd design
python gen_diagrams.py          # .puml
python gen_tables.py            # tables .tex
python gen_sprint2_sections.py  # sections .tex
python gen_bpmn.py              # .bpmn

# rendu PlantUML
java -jar ..\tools\plantuml.jar -tpng -Sdpi=200 ..\sprint1\diagrams
java -jar ..\tools\plantuml.jar -tpng -Sdpi=200 ..\sprint2\diagrams

# rendu BPMN (Node, une fois)
cd ..\tools\bpmn
node layout_batch.js
python transpose_all.py          # bascule le flux en vertical
foreach ($n in @("P1_acquisition_analyse","P2_traitement_alerte","P3_cycle_vie_modele","P4_onboarding_actif")) {
  npx bpmn-to-image "..\..\sprint2\bpmn\$($n)_vertical.bpmn;..\..\sprint2\bpmn\$($n)_vertical.png" --no-footer --scale=2
}

# compilation
cd ..\..\sprint1
pdflatex sprint1.tex && pdflatex sprint1.tex
cd ..\sprint2
pdflatex sprint2.tex && pdflatex sprint2.tex
```

## Décisions structurantes (défense)

1. **Dix services, pas un monolithe** : les profils de charge sont opposés (ingestion
   temps réel, inférence CPU/GPU, CRUD d'actifs, reporting analytique). Un déploiement
   unique imposerait de dimensionner tout le système pour le pic d'ingestion.
2. **Une base par service** : PostgreSQL pour le relationnel, TimescaleDB pour la
   télémétrie, MinIO pour les signaux et artefacts, Redis pour les caches. Aucune jointure
   inter-services ; la cohérence passe par les événements.
3. **Kafka + RabbitMQ, volontairement** : Kafka est un journal rejouable pour le domaine ;
   RabbitMQ est une file de travail avec DLQ et routage pour les notifications. Deux
   sémantiques différentes, deux outils.
4. **Sécurité déléguée** : Keycloak/OIDC, JWT courts, scopes, isolation multi-tenant à
   trois niveaux (jeton, filtre applicatif, base).
5. **Cohérence par conception** : les deux rapports sont générés depuis le même modèle ;
   la matrice de traçabilité relie exigences, cas d'utilisation, API, événements et
   entités, et huit contrôles de cohérence sont documentés.

## Hypothèses

Le domaine IndustryGuard est utilisé comme fil conducteur : il prolonge le projet de
maintenance prédictive déjà réalisé (modèles CNN/TCN) en plateforme de production. Les
volumétries (500 capteurs, 5 000 msg/s en pointe) et les contraintes (trois étudiants,
six jours, données hébergées au Maroc) sont explicitées dans le rapport du sprint 1.

## Versions

Spring Boot 4.2.0, Spring Cloud 2026.0.0, Keycloak 26.8, Kafka 4.1, RabbitMQ 4.x,
PostgreSQL 18, Kubernetes 1.34+, PlantUML 1.2026.10, décembre 2026.
