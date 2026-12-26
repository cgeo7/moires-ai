# Development roadmap

Stage 0 contains the current prototype. Stages 1–6 build the paper research demo. Stage 7 contains independent experiments. Each stage ends with a repeatable demonstration and a short note on one assumption that failed. See the [architecture diagrams](ARCHITECTURE.md) and [technology map](README.md#technology-map).

## Build and validate the research system

| Stage | Introduce | Exit test |
| --- | --- | --- |
| 0 · Foundation | Python 3.12, Decimal, unittest, GitHub Actions and a CloudFormation template for private S3 storage | A fresh checkout reproduces two synthetic fills and EUR 996.793 without credentials or cloud resources. |
| 1A · Lachesis | pandas, NumPy, UTC fixtures, spread, slippage, walk-forward splits and buy-and-hold. Add Ruff, pytest, Hypothesis and coverage.py to CI. | Changing a future price cannot affect earlier fills. Compare equity, drawdown and fees on identical calendars. |
| 1B · Software factory | YAML strategy definitions, JSON Schema, Python and Jinja2. Generate modules, tests, fixtures and report templates through reusable GitHub Actions workflows. | Generate a moving-average strategy twice with no diff. Preserve handwritten code and reject unfinished signals. Review benchmark expectations independently. |
| 2A · Research API | Java 25 LTS, Maven, Spring Boot 4.2.x, Spring MVC, Bean Validation, OpenAPI, Jackson and Pydantic. Use Spring JDBC, PostgreSQL and Flyway. Start with direct JSON exchange. | JUnit 5, AssertJ, Mockito, MockMvc and Testcontainers verify migrations, timeouts, duplicate requests and a reference Python response. Publish JaCoCo coverage. |
| 2B · Queued replay | Once parallel runs require retries, add Docker workers, SQS Standard, dead-letter queues, S3 manifests, AWS SDK for Java, boto3 and a transactional outbox. Test locally with LocalStack. | Interrupt the worker after writing its result. Redeliver the job and completion. Verify one accepted result per attempt, then quarantine a poison message. |
| 3 · Clotho | Spring AI 2.1.x BOM, read-only tools, dated feeds, embeddings and pgvector. Use WireMock and recorded responses for offline tests. | Evaluate 30 dated queries with zero future documents. Measure citation accuracy, unsupported claims, abstention, latency and cost. |
| 4 · Atropos | Structured forecasts, Python scoring, Java risk checks and paper ledger. Add nightly evaluation against historical quantiles and zero return. | Report held-out pinball loss and interval coverage. Reject crossed quantiles, stale quotes and exposure breaches. Reconcile all fills and balances. |
| 5 · Paper desk | Angular, TypeScript, generated OpenAPI client, reactive forms, RxJS and Apache ECharts. Add TestBed, Vitest, HttpTestingController, ESLint, Playwright and axe-core. | Submit and compare runs, inspect evidence by keyboard and reconcile cash. Run Chromium on pull requests and Firefox and WebKit nightly. Test duplicate delivery when 2B is enabled. |

## Release and measure

| Stage | Introduce | Exit test |
| --- | --- | --- |
| 6A · Packaging | Multi-stage Docker builds, ECR, versioned S3 assets, Trivy, Syft and GitHub Actions release manifests. Add cfn-lint to infrastructure checks if absent. | Trace each image digest, asset checksum and software bill of materials to the same commit. Promote without rebuilding. |
| 6B · AWS sandbox | CloudFormation change sets, GitHub Environments, OIDC, ECS Fargate, RDS PostgreSQL with pgvector, CloudFront and separate private S3 buckets. Configure budgets before deployment. | Approve a sandbox release, run the synthetic smoke test, roll back to prior artefacts and document cleanup and retained storage. |
| 6C · Operational baseline | Micrometer, OpenTelemetry, CloudWatch dashboards and alerts, k6 nightly load tests. | Trace a run across the API and worker. Record p95 read latency, database load, throughput, queue age, failures and cost per run before adding infrastructure. |

## Optional experiments after the baseline

Both experiments can run locally with Testcontainers. Neither is required to release the demo. Use the same workload before and after each change and record the cost and operational trade-offs.

### 7A · Redis for repeated dashboard reads

- **Trigger.** The stage 6C traces show repeated completed-run reads driving database load or missing the latency target after query tuning.
- **Build.** Use Spring Data Redis and Lettuce for a cache-aside implementation. Compare cold, warm and disabled caches with k6. Consider Amazon ElastiCache only if the local results warrant a managed deployment.
- **Exit test.** Flush the cache and disconnect Redis during a run. Verify correct results from PostgreSQL, unchanged balances and isolation between access scopes. Keep the cache only if measured latency or load improves enough to justify its cost.

### 7B · Kafka for replayable research events

- **Trigger.** Analytics and audit consumers need independent offsets and historical replay. SQS continues to dispatch work to one worker per delivery.
- **Build.** Use Apache Kafka, Spring for Apache Kafka and versioned event schemas. Publish committed outbox facts keyed by run ID. Give each projection its own consumer group. Evaluate Amazon MSK only after the local experiment.
- **Exit test.** Stop one consumer, continue running experiments and rebuild its projection from retained events. Verify per-run sequence, duplicate handling, matching projection totals and no new fills. Measure consumer lag, replay duration and storage cost.

## First pull request

Add a timestamped candle fixture and a loader that rejects duplicate or out-of-order observations. Run the existing strategy and a passive benchmark on the same calendar. Record the input hash and fee assumptions in both results. Include a regression test where a late correction changes only subsequent decisions.
