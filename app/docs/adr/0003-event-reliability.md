# ADR-0003 — Reliable event delivery: outbox, idempotent consumer, dead-letter topic

## Status

Accepted (December 2026).

## Context

The prediction flow is `inference-service` → Kafka topic `industryguard.predictions` →
`alert-service`. Previously the prediction was committed to PostgreSQL and then published
to Kafka as two independent operations: if the broker was unavailable at publish time the
event was lost and no rule was evaluated. On the consumer side nothing prevented a
redelivered event from advancing the consecutive-anomaly counter twice, and a poison
message had no retry or dead-letter path.

## Decision

1. **Transactional outbox in `inference-service`.** `PredictionService` saves the
   prediction and an `outbox_events` row (payload = serialized `PredictionEvent`, topic,
   key) in the same database transaction (`V3__outbox_events.sql`). `OutboxRelay` polls
   pending rows every 2 s (configurable via `OUTBOX_POLL_INTERVAL_MS`), publishes with
   `KafkaTemplate` and marks `published_at` only after the send completes. On failure the
   row stays pending and `attempts` is incremented; it is retried on the next poll.
   Delivery is therefore **at-least-once** and a broker outage cannot lose an event.
2. **Idempotent consumer in `alert-service`.** Every evaluated prediction id is recorded
   in `processed_predictions` (`V3__processed_predictions.sql`) in the same transaction as
   the rule counters and alerts. A redelivered `PredictionEvent` is ignored: it neither
   advances counters nor creates a new alert.
3. **Retries and dead-letter topic.** The consumer uses `ErrorHandlingDeserializer` (JSON
   delegate) and a `DefaultErrorHandler` with `FixedBackOff(200 ms, 2 retries)` and a
   `DeadLetterPublishingRecoverer` writing failed records to
   `industryguard.predictions.DLT` with the standard `kafka_dlt-*` headers (topic auto
   created by `KafkaConfig`). The DLT can be inspected and replayed.

## Event contract conventions for future producers

- Every event carries a stable unique identifier (`predictionId`, future `alertId`), the
  `tenantId`, the aggregate id and an occurrence timestamp.
- Producers that persist state and emit an event must use the transactional outbox
  (write state + outbox row in one transaction, relay asynchronously); do not publish
  inline on the request path.
- Every consumer must be idempotent on the event identifier and configured with the
  shared error handler so failures land on `<topic>.DLT` after bounded retries.
- Topic names: `industryguard.predictions` (and `.DLT`); future alert/notification events
  follow the same pattern (`industryguard.alerts`, `industryguard.alerts.DLT`).

## Verification

- `PredictionIntegrationTest.outboxRetriesAfterBrokerFailureAndNeverLosesTheEvent`:
  a failed Kafka send leaves the row pending with `attempts=1`; the next relay publishes
  exactly once and a second relay is a no-op.
- `AlertIntegrationTest.ignoresADuplicatePredictionIdFromRest` and
  `ignoresARedeliveredPredictionEventAndDoesNotDoubleCount`.
- `AlertIntegrationTest.deadLettersAPoisonMessageAfterRetries`.

## Consequences

- Events survive broker downtime, at the cost of at-least-once duplicate delivery, which
  consumers absorb via idempotency.
- Alert-created/notification events added later must follow the same conventions.
