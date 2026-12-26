# Development roadmap

Stage 0 is the existing Python prototype. All other stages are planned until their exit tests are demonstrated. Start with the small Spring AI learning lab while extending the reproducible baseline. See [architecture](ARCHITECTURE.md) and [technology map](README.md#technology-map).

## Ordered implementation and learning milestones

| Stage | Introduce | Exit test |
| --- | --- | --- |
| 0 · Foundation | Python 3.12, Decimal, unittest, GitHub Actions, private S3 CloudFormation template | Fresh checkout reproduces two synthetic fills and EUR 996.793 without secrets. |
| 1 · Spring AI lab | Java 25 LTS, Maven Wrapper, compatible stable Spring Boot/Spring AI BOM, ChatClient, structured output, read-only tools, stub model, JUnit 5, Mockito, WireMock | Typed Clotho response; unknown tool and invalid arguments rejected; offline tests pass. |
| 2 · Grounded Clotho | PostgreSQL, Flyway, Spring JDBC, pgvector, embeddings, metadata-filtered RAG, immutable evidence | Compare keyword/vector/hybrid retrieval on 30 dated queries; no future chunks or citations. Measure recall, grounded claims, abstention, latency and cost. |
| 3 · Kafka and messaging | Docker Compose, KRaft Kafka, Spring Kafka, Python aiokafka, partitioning, consumer groups, offsets, Avro, Apicurio Registry, AsyncAPI, Testcontainers | Java producer and Python consumer interoperate. Duplicate, retry, dead-letter, incompatible schema, restart and independent replay tests pass. |
| 4 · Redis and stream processing | Spring Data Redis/Lettuce, TTL, cache-aside, Kafka Streams windowed aggregation, Micrometer | Cache flush/outage falls back to PostgreSQL; no balance changes. Compare cached vs uncached latency and rebuild read-only projections. |
| 5 · Lachesis and research API | pandas, NumPy, UTC/availability fixtures, Decimal, pytest, Hypothesis, Ruff, coverage.py; Spring MVC, Bean Validation, Jackson, OpenAPI, Pydantic, JUnit, AssertJ, MockMvc, Testcontainers, JaCoCo | Future changes cannot alter earlier decisions. Same calendar benchmark; idempotency, concurrent duplicate requests, migrations and worker timeout/recovery tests pass. |
| 6 · Atropos | scikit-learn, expanding windows, quantiles, MLflow experiment tracking, Java validation and paper ledger | Compare held-out pinball loss and interval coverage against naive forecasts. Reject crossed quantiles, stale evidence and risk breaches. Reconcile all synthetic fills. |
| 7 · Agent orchestration | Spring AI tools, MCP read-only server/client, bounded workflows, structured outputs, model/provider adapters; compare LangGraph in an isolated Python lab | Same manifest for all agents; compare fixed vs model-selected tools, measure failures/cost; no direct exchange write access. |
| 8 · Messaging reliability | Transactional outbox, Debezium CDC experiment, Kafka projections, SQS Standard jobs/results, LocalStack, boto3, AWS SDK, DLQs; RabbitMQ comparison | Kill worker after commit; redeliver and accept one result. Replay committed events without triggering fills. Compare queue vs stream semantics. |
| 9 · Software factory | YAML + JSON Schema, Jinja2, Maven/Java and Python/Angular templates, reusable GitHub Actions; Backstage optional | Scaffold twice with no diff, preserve handwritten code, reject invalid inputs, independently verify generated test expectations. |
| 10 · Paper desk | Angular, TypeScript, RxJS, generated OpenAPI client, reactive forms, ECharts, SSE or polling, TestBed, Vitest, ESLint, Playwright, axe-core | Submit, compare, inspect dated sources and reconcile ledger; keyboard-only demo; Chromium PR checks and Firefox/WebKit nightly. |
| 11 · Quality and LLMOps | GitHub Actions, Docker multi-stage builds, prompt/eval versioning, OpenTelemetry, Micrometer, k6, security scanners, Trivy, Syft SBOM, cfn-lint | Credential-free PR gates, nightly eval and load checks; trace model costs and lag; scan and promote immutable image digests. |
| 12 · AWS sandbox | CloudFormation, IAM, GitHub OIDC, ECR, ECS Fargate, RDS/pgvector, private S3, CloudFront, CloudWatch, budgets; Bedrock comparison | Reviewed change set and separate approval; deploy synthetic smoke test, roll back, tear down and account for retained resources. |
| 13 · Managed service experiments | Amazon MSK, ElastiCache, SQS, optional Terraform comparison | Keep managed streaming/cache only after local measurements and cost review. No automatic provisioning. |

## Guarantees and scope

- PostgreSQL is authoritative for cash, fills, run state and risk. Redis is disposable; Kafka supports replayable events and independent consumers, not direct trading.
- Kafka and Redis are required **local learning milestones**, not mandatory cloud dependencies. SQS is a bounded work-queue comparison; choose the deployment transport from evidence.
- Partition market events by instrument and committed run facts by run ID; use event ID, event/availability time, correlation ID, schema version and sequence. Publish transactionally via the outbox; consumers remain idempotent.
- Keep CI independent of model/cloud credentials; use recorded responses and synthetic fixtures. A live-model or AWS run needs a separate approved budget and scoped identity.
- Do not claim completed implementation until tests and documentation prove it. No exchange order-writing or real funds.

## Course-to-lab mapping

1. Spring AI reference and Samples and Workshops: https://docs.spring.io/spring-ai/reference/ — stages 1–2.
2. DeepLearning.AI: Getting Structured LLM Output; Retrieval Augmented Generation; Building and Evaluating Advanced RAG Applications — stages 1–2.
3. Confluent Developer: Apache Kafka 101, Kafka Streams and Schema Registry 101 — stages 3–4 and 8: https://developer.confluent.io/courses/
4. Redis University: Get started with Redis; Redis for Java Developers — stage 4: https://redis.io/dev/
5. DeepLearning.AI Machine Learning Specialization — stages 5–6; Agentic AI, MCP: Build Rich-Context AI Apps with Anthropic, Evaluating AI Agents, LLMOps — stages 7 and 11. Search course titles at https://www.deeplearning.ai/; access may require subscription.
6. GitHub Actions reusable workflows and Backstage Software Templates — stage 9: https://docs.github.com/en/actions/ and https://backstage.io/docs/features/software-templates/
7. Playwright and axe-core — stage 10: https://playwright.dev/ and https://github.com/dequelabs/axe-core
8. AWS Skill Builder: IAM, cloud fundamentals, ECS, CloudFormation, Amazon Bedrock Getting Started, messaging — stages 12–13: https://skillbuilder.aws/

## First pull requests

- Complete the Spring AI lab: typed response and read-only synthetic evidence tool, with offline tests.
- Extend the existing Python replay with a timestamped candle fixture, late-correction regression and passive benchmark. Record revision, input hash and fee assumptions.
- Introduce Kafka and Redis only through separately reviewable local labs and keep the baseline runnable without them.
