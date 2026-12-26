# Implementation roadmap

Stage 0 is the existing Python prototype. All other stages are planned until their exit tests are demonstrated. See [architecture](ARCHITECTURE.md) and [technology map](README.md#technology-map).

## Implementation milestones

| Stage | Implementation | Acceptance criteria |
| --- | --- | --- |
| 0 · Foundation | Python 3.12, Decimal, unittest, GitHub Actions, private S3 CloudFormation template | Fresh checkout reproduces two synthetic fills and EUR 996.793 without secrets. |
| 1 · Clotho integration | Java 25 LTS, Maven Wrapper, compatible stable Spring Boot/Spring AI BOM, ChatClient, structured output, read-only tools, stub model, JUnit 5, Mockito, WireMock | Typed Clotho response; unknown tool and invalid arguments rejected; offline tests pass. |
| 2 · Grounded Clotho | PostgreSQL, Flyway, Spring JDBC, pgvector, embeddings, metadata-filtered RAG, immutable evidence | Compare keyword/vector/hybrid retrieval on 30 dated queries; no future chunks or citations. Measure recall, grounded claims, abstention, latency and cost. |
| 3 · Kafka and messaging | Docker Compose, KRaft Kafka, Spring Kafka, Python aiokafka, partitioning, consumer groups, offsets, Avro, Apicurio Registry, AsyncAPI, Testcontainers | Java producer and Python consumer interoperate. Duplicate, retry, dead-letter, incompatible schema, restart and independent replay tests pass. |
| 4 · Redis and stream processing | Spring Data Redis/Lettuce, TTL, cache-aside, Kafka Streams windowed aggregation, Micrometer | Cache flush/outage falls back to PostgreSQL; no balance changes. Compare cached vs uncached latency and rebuild read-only projections. |
| 5 · Lachesis and research API | pandas, NumPy, UTC/availability fixtures, Decimal, pytest, Hypothesis, Ruff, coverage.py; Spring MVC, Bean Validation, Jackson, OpenAPI, Pydantic, JUnit, AssertJ, MockMvc, Testcontainers, JaCoCo | Future changes cannot alter earlier decisions. Same calendar benchmark; idempotency, concurrent duplicate requests, migrations and worker timeout/recovery tests pass. |
| 6 · Atropos | scikit-learn, expanding windows, quantiles, MLflow experiment tracking, Java validation and paper ledger | Compare held-out pinball loss and interval coverage against naive forecasts. Reject crossed quantiles, stale evidence and risk breaches. Reconcile all synthetic fills. |
| 7 · Agent orchestration | Spring AI tools, MCP read-only server/client, bounded workflows, structured outputs, model/provider adapters; benchmark a Python LangGraph adapter against the same workflow | Same manifest for all agents; compare fixed vs model-selected tools, measure failures/cost; no direct exchange write access. |
| 8 · Messaging reliability | Transactional outbox, Debezium CDC experiment, Kafka projections, SQS Standard jobs/results, LocalStack, boto3, AWS SDK, DLQs; RabbitMQ comparison | Kill worker after commit; redeliver and accept one result. Replay committed events without triggering fills. Compare queue vs stream semantics. |
| 8A · Kubernetes runtime | Multi-stage Docker, kind, kubectl, Deployments, Services, Jobs, probes, resource requests/limits, ConfigMaps, Secrets, namespaces, RBAC, network policies, PVCs; Helm and Kustomize; Strimzi Kafka operator | Deploy API and Python worker locally; verify readiness, rollout/rollback, persistence and worker restart. Replay synthetic messages without duplicate fills. |
| 9 · Software factory | YAML + JSON Schema, Jinja2, Maven/Java and Python/Angular templates, reusable GitHub Actions, Helm charts and Kustomize overlays, Argo CD GitOps; Backstage optional | Scaffold twice with no diff, preserve handwritten code, reject invalid inputs, independently verify generated test expectations. Argo CD reconciles a deliberately introduced drift; rollback via Git revert. |
| 10 · Paper desk | Angular, TypeScript, RxJS, generated OpenAPI client, reactive forms, ECharts, SSE or polling, TestBed, Vitest, ESLint, Playwright, axe-core | Submit, compare, inspect dated sources and reconcile ledger; keyboard-only demo; Chromium PR checks and Firefox/WebKit nightly. |
| 11 · Quality and LLMOps | GitHub Actions, Docker multi-stage builds, prompt/eval versioning, OpenTelemetry Collector, Micrometer, Prometheus, Grafana, k6, Trivy, Syft SBOM, cfn-lint, Helm lint, kubeconform; KEDA Kafka lag scaler | Credential-free PR gates, nightly eval and load checks; trace model costs and lag; scan and promote immutable image digests. KEDA scales stateless consumers under load without violating idempotency; test lag, restart and downscale. |
| 12 · AWS sandbox | CloudFormation, IAM, GitHub OIDC, ECR, Amazon EKS (Kubernetes target), ECS Fargate (alternative), RDS/pgvector, private S3, CloudFront, CloudWatch, budgets; Bedrock comparison | Reviewed change set and separate approval; deploy one selected runtime, verify smoke test and GitOps rollback, tear down and account for retained resources. Compare EKS vs ECS cost and operational complexity first. |
| 13 · Managed service experiments | Amazon MSK vs Strimzi, ElastiCache, SQS, optional Terraform comparison | Keep managed streaming/cache only after local measurements and cost review. No automatic provisioning. |

## Guarantees and scope

- PostgreSQL is authoritative for cash, fills, run state and risk. Redis is disposable; Kafka supports replayable events and independent consumers, not direct trading.
- Implement Kafka and Redis locally in stages 3 and 4. Evaluate SQS for bounded jobs in stage 8. Deploy the local Kubernetes runtime in stage 8A before the factory/GitOps stage; keep Docker Compose for lightweight development. Select managed services based on measured throughput, recovery behaviour and cost.
- Partition market events by instrument and committed run facts by run ID; use event ID, event/availability time, correlation ID, schema version and sequence. Publish transactionally via the outbox; consumers remain idempotent.
- Keep CI independent of model/cloud credentials; use recorded responses and synthetic fixtures. A live-model or AWS run needs a separate approved budget and scoped identity.
- Kubernetes workloads use least-privilege service accounts and resource limits; no credentials in manifests or Git. Stateful data remains authoritative outside ephemeral pods. Do not claim completed implementation until tests and documentation prove it. No exchange order-writing or real funds.

## First pull requests

- Implement a typed Clotho response and a read-only Spring AI tool for synthetic evidence. Cover both with offline tests.
- Extend the existing Python replay with a timestamped candle fixture, late-correction regression and passive benchmark. Record revision, input hash and fee assumptions.
- Submit Kafka event delivery and Redis caching as separate changes. Keep the Python baseline runnable without either service.
