# ADR-0005 — Keycloak / OIDC authentication

## Status

Accepted (December 2026). Supersedes the local HS256 JWT issuance described in ADR-0001.

## Context

`identity-service` used to store BCrypt password hashes and issue its own HS256 JWTs; every
service validated them with a shared secret. For a real deployment an external identity
provider is preferred: no local password store, standard OIDC tokens, central user and role
administration.

## Decision

1. **Keycloak is the only token issuer.** `app/docker/keycloak/realm-industryguard.json`
   defines realm `industryguard`, realm roles `ADMIN`, `ENGINEER`, `OPERATOR`, `VIEWER`,
   public client `industryguard-api` with direct access grants enabled, and the demo users
   (`admin@industryguard.ma` → ADMIN, `engineer@industryguard.ma` → ENGINEER, password
   `Password123!`, tenant attribute `11111111-1111-1111-1111-111111111111`). A protocol
   mapper copies the user attribute `tenantId` into the `tenant` claim; default Keycloak
   claims carry `email`, `name` and `realm_access.roles`.
2. **Services validate Keycloak RS256 tokens as OAuth2 resource servers.** The HS256
   `JwtService`/`JwtAuthenticationFilter` were removed from `common`. Every service adds
   `spring-boot-starter-oauth2-resource-server` (through `common`) with
   `spring.security.oauth2.resourceserver.jwt.jwk-set-uri` pointing at
   `.../realms/industryguard/protocol/openid-connect/certs`. `KeycloakJwtAuthenticationConverter`
   maps `realm_access.roles` to `ROLE_*` authorities (so `@PreAuthorize("hasRole('ADMIN')")`
   still works) and `TenantContextFilter` binds the `tenant` claim to `TenantContext` after
   the bearer filter and clears it after the request. No service accepts a locally signed
   token anymore.
3. **`identity-service` becomes a stateless Keycloak bridge** (no database, no Flyway):
   - `POST /api/v1/auth/login` performs the direct-access grant against Keycloak's token
     endpoint and returns the same `TokenResponse` shape as before. Invalid credentials are
     mapped to 400; Keycloak being unreachable maps to 503.
   - `GET /api/v1/auth/me` builds the profile from the validated token claims.
   - `GET/POST /api/v1/users` (ADMIN only) proxy the Keycloak Admin REST API, scoping
     `tenantId` user attributes to the caller's tenant. Keycloak 24+ strips unmanaged
     custom attributes through the Admin API, so before creating a user the proxy enables
     `unmanagedAttributePolicy = ENABLED` on the realm user profile (idempotent PUT); the
     realm import already carries `tenantId` on the demo users.
4. **Deployment wiring.** Compose runs `quay.io/keycloak/keycloak:26.0` (`start-dev
   --import-realm`, port 8090, health `/health/ready` on 9000). Kubernetes runs the same
   image with the realm mounted from a generated ConfigMap; `keycloak:8090` serves both the
   browser/identity flow and the JWK set inside the cluster. Demo admin credentials
   (`admin` / `admin`) and bootstrap secrets are development-only and documented as such.
5. **Tests** use a test-only RSA key pair shipped in the `common` test-jar
   (`TestTokens` + `industryguard-test-public.pem`); each service test points
   `public-key-location` at that public key, so the production validation code path (RS256
   resource server, converter, tenant filter) is exercised without running Keycloak in
   unit tests. Identity tests stub Keycloak with WireMock.

## Consequences

- Login, role checks and tenant isolation still work through the same console API and
  smoke script (`admin@industryguard.ma` / `Password123!`).
- Keycloak becomes a runtime dependency for login and token validation; a fresh compose
  project starts it before identity and the services.
- `identity-service` no longer needs `identitydb`; the database and its init entry are kept
  for backward compatibility of existing volumes and can be dropped in a later cleanup.
- Frontend code is unchanged: the login response and token usage are identical.
