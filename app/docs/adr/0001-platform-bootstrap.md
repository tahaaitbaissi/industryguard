# ADR-0001: Bootstrap the IndustryGuard Java platform

- **Status:** Accepted
- **Date:** 2026-12-07
- **Owner:** Platform
- **Related:** `app/docs/architecture/sprint1/IndustryGuard_Sprint1_Architecture_Microservices.pdf`

## Context

The architecture dossier (`app/docs/architecture/`) specifies ten Spring Boot 4.2 services, Kafka,
Keycloak, Eureka/Config and TimescaleDB. The delivery window is short and the reference
project for engineering style (ReguFlow) runs Spring Boot 3.3.13 / Java 21 with a proven
local toolchain. The ML model already exists as a FastAPI service in `ig4/service.py`.

Starting all ten services, Kafka and Keycloak at once would delay the first working loop
and multiply the failure surface.

## Decision

Build the platform incrementally in `app/backend/`, starting with the core loop:

- Spring Boot **3.3.13** and Java 21, matching the proven reference setup.
- **JJWT identity service** instead of Keycloak for the first milestone; Keycloak remains
  the production target from `app/docs/architecture`.
- Four deployables first: gateway, identity, asset, inference.
- The inference service calls the **Python FastAPI model** over HTTP; no model is loaded
  in the JVM.
- One PostgreSQL server in Docker with one database per service; Flyway per service.
- Kafka, Eureka/Config and the remaining services come after the core loop is green.

## Consequences

Positive:

- A working end-to-end path (login -> asset -> prediction) is available quickly.
- The JWT contract and tenant model are fixed before more services depend on them.
- The Python model stays the single source of truth for inference.

Negative / risks:

- The first milestone diverges from the versions and the identity provider in the
  dossier; a later ADR must cover the migration to Keycloak and Spring Boot 4.2 if the
  course requires it.
- Synchronous calls replace the event backbone until Kafka is introduced; the API
  contracts are written so the calls can later become event consumers.

## Alternatives considered

- **Full ten-service stack from day one:** rejected, too much scaffolding before any
  working behaviour.
- **Keep the platform inside the Python repository:** rejected, the Java services need
  their own build and deployment unit.
- **Use Keycloak immediately:** rejected for the first milestone; the identity service is
  the only issuer and the tokens are standard JWTs, so Keycloak can replace it without
  changing the downstream services.
