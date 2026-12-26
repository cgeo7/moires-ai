# Moires AI

[![CI](https://github.com/cgeo7/moires-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/cgeo7/moires-ai/actions/workflows/ci.yml) · **moires.ai** · Research prototype

**Can an AI agent improve a trading decision when it only sees what was known at the time?**

Moires AI is a hands-on engineering project for answering that question. The experiment pairs a reproducible market replay with three specialists inspired by the Greek Fates. Each has a different job and a different way to measure failure.

| Specialist | Responsibility | Evaluation |
| --- | --- | --- |
| Lachesis | Historical analysis and strategy backtesting | Out-of-sample results after costs vs buy-and-hold |
| Clotho | Live market intelligence and retrieval-augmented generation (RAG) | Citation accuracy, freshness and abstention |
| Atropos | Forecast distributions and downside risk | Interval coverage, calibration and drawdown |

## Run the first experiment

With Python 3.12, from the repository root, run

```sh
python replay.py
python -m unittest -v
```

The example buys one fictional unit after a rising close and sells after a falling close. Signals execute one observation later. The sample starts with €1,000 and ends with **€996.793** after two fills at 10 basis points per fill. Change the fourth price and watch how a delayed exit affects the result.

The replay uses synthetic prices and decimal arithmetic. No model, account, network or exchange credentials are required. There is no real order routing.

## Project map

- [Architecture](ARCHITECTURE.md) covers the Java 25 / Spring Boot orchestration layer, Spring AI tool boundaries, Python analytics, Angular dashboard and AWS design.
- [Roadmap](ROADMAP.md) defines milestones and acceptance tests.
- [Replay](replay.py) and [tests](test_replay.py) establish a deterministic baseline before adding AI.
- [CloudFormation](research-bucket.yaml) describes private AWS storage for experiment artefacts. CI validates the template without deploying it.

The three agents and dashboard are planned. This repository tracks the implementation and evaluation of each experiment. The domain is reserved for a future demo.

## Technology map

**What works today.** Python 3.12 runs the synthetic replay with Decimal and unittest. GitHub Actions provides CI. The CloudFormation template defines a private research bucket. Running the example needs only Python.

**What we plan to build.** The stages below follow the [roadmap](ROADMAP.md). The queue, software factory and expanded tooling are proposed implementation choices. The rest of this guide describes the target system.

| Stage | Technology | Job in Moires AI |
| --- | --- | --- |
| 5 · Lachesis | Python, pandas, NumPy, Decimal | Align UTC candles, calculate rolling features and evaluate walk-forward splits. Keep fees, cash and fills in decimal arithmetic. |
| 9 · Software factory | YAML, JSON Schema, Python, Jinja2 | Generate strategy modules, fixtures, tests and reports for review. |
| 1, 5 · Research API | Java 25 LTS, compatible stable Spring Boot, Spring MVC, Bean Validation, Maven | Accept runs, validate horizons and costs, coordinate the three specialists and expose status through REST. Start with one modular application. |
| 2 · Storage | PostgreSQL, Flyway, Spring JDBC | Version the schema and persist input manifests, runs, decisions and paper fills. Enforce uniqueness in the database. |
| 5 · Contracts | OpenAPI, JSON Schema, Jackson, Pydantic | Generate the TypeScript API client from OpenAPI. Validate versioned Java/Python messages against shared JSON examples in both builds. |
| 8 · Work queue comparison | SQS Standard, transactional outbox, boto3, AWS SDK for Java | Queue backtests, retry interrupted work and isolate failed messages. |
| 1–2 · Clotho | compatible stable Spring AI, embeddings, PostgreSQL with pgvector | Index dated evidence, restrict retrieval by availability and rank eligible passages by similarity. Return cited claims or an abstention. |
| 6 · Atropos | Spring AI, Python statistics, Java risk rules | Combine history and evidence into return quantiles. Python scores forecasts. Java rejects invalid distributions and enforces exposure limits before simulation. |
| 10 · Dashboard | Angular, TypeScript, reactive forms, RxJS, Apache ECharts | Submit experiments, poll until completion, compare equity and drawdown, and inspect citations, rejected decisions and fills. |
| 11–12 · Runtime | Docker, Amazon ECR, ECS Fargate, RDS PostgreSQL | Package the API and worker separately, deploy immutable images and keep durable state outside containers. |
| 12 · Web and archive | CloudFront, private S3 origins, CloudFormation | Serve Angular assets separately from research artefacts. Archive manifests, model responses and evaluation reports under the run ID. |
| 4 · Cache lab | Redis, Spring Data Redis, Lettuce | Test whether caching completed summaries reduces dashboard latency and PostgreSQL load. |
| 3–4 · Streaming | Apache Kafka (KRaft), Spring Kafka, aiokafka, Kafka Streams, Avro, Apicurio Registry, AsyncAPI | Rebuild analytics and audit views from committed events without repeating work or posting fills. |

Kafka and Redis are core local labs before AWS; MSK and ElastiCache remain optional managed-service experiments. Follow the [ordered milestones and course mapping](ROADMAP.md#ordered-implementation-and-learning-milestones).

Keep model selection configurable. Compare candidate chat and embedding models on the same dated queries, latency and cost. Record the model ID, prompt version and embedding version with each run. Re-index documents when changing embedding spaces.

## AI and platform engineering

- Spring AI tool calling, structured outputs, MCP (read-only), fixed versus agent-selected workflows; evaluate LangGraph separately.
- Python scikit-learn and MLflow for forecasting, held-out evaluation and experiment records.
- Reusable GitHub Actions, versioned Java/Python/Angular templates, JSON Schema and Jinja2; optional Backstage self-service scaffolding.
- RabbitMQ/SQS comparisons for work queues, Kafka for replayable event streams, Redis for disposable cache.

## Messaging and background work

Start with a direct Java-to-Python adapter using versioned JSON. Learn Kafka in a local Docker Compose/KRaft stack first: Java and Python consumers, schema compatibility, per-key order, retries, DLQs and independent replay. Use Kafka Streams for projections and evaluate Debezium for CDC. Compare **Amazon SQS Standard** when parallel backtests need independent scheduling or retries. The API contract stays the same. Angular receives a run ID immediately and reads status from PostgreSQL through the API.

1. **Accept.** Spring Boot handles `POST /api/v1/runs`. A repeated idempotency key with identical input returns the existing run. A changed payload returns HTTP 409. Save the run and an outbox row in one transaction.
2. **Dispatch.** A publisher sends `ReplayRequested.v1` to the jobs queue via the AWS SDK for Java. Include message ID, run ID, attempt ID, UTC cutoff, strategy version, trace context and a reference to the immutable input manifest. Keep candles and documents out of the message.
3. **Compute.** A Python worker uses boto3 to receive jobs, verify the input checksum and write results under a deterministic artefact key. Extend the visibility timeout during long runs. Publish `ReplayCompleted.v1` with the result checksum to a separate results queue before acknowledging the job.
4. **Apply once.** Spring records the result and advances the run in a transaction. Ignore duplicate completions and obsolete attempts. Enforce a unique key on run ID and fill sequence. Only the simulator can post to the paper ledger.
5. **Recover.** Retry transient failures with bounded backoff. Quarantine malformed messages and route exhausted retries to a dead-letter queue. Record the failure against the run and alert on queue age and dead-letter count. Redrive only after correcting the cause.

## Software factory

The first product of the factory is a **repeatable way to add a strategy**. A contributor supplies a versioned YAML specification with the strategy ID, parameters, lookback, horizon, allowed inputs, cost model and benchmark. A Python generator validates it against JSON Schema and renders Jinja2 templates.

| Factory output | What the contributor gets | How CI checks it |
| --- | --- | --- |
| Strategy module | Typed Python entry point, parameter model and an explicit unfinished signal function | Import the module and fail if the placeholder is still active |
| Research fixtures | Timestamped candles, a correction after the cutoff and a passive benchmark | Run both strategies on the same calendar and compare fees and fill timing |
| Test suite | Parameterised pytest cases, sample JSON requests and expected responses | Check schema compatibility, deterministic replay and independence from future observations |
| Experiment report | Markdown template with assumptions, equity curve, drawdown and failure cases | Attach measured results and the exact input hash to the pull request |

For example, a moving-average strategy with a 20-candle lookback gets a warm-up test for the first 19 observations. The author implements the signal and independently checks the expected fills. Regenerating the same specification must produce no diff and leave handwritten code untouched.

Use reusable GitHub Actions workflows for build, test and packaging. An AI coding assistant may draft the implementation, tests and documentation in a branch. A reviewer checks the assumptions and expected outcomes before merging. The generator cannot approve its own changes, replace benchmark results or deploy.

## Delivery pipelines

| Trigger | Jobs and tools | Required outcome |
| --- | --- | --- |
| Pull request | Run Python, Java, Angular and infrastructure checks in parallel. Use Ruff, pytest, `mvn verify`, JUnit 5, npm ci, ESLint, Vitest and cfn-lint. | Block merge on failed checks. Publish JUnit XML and coverage from coverage.py, JaCoCo and Vitest. |
| Pull request integration | Start disposable PostgreSQL with pgvector, Kafka, Redis, LocalStack for SQS/S3 and WireMock for external services. Apply Flyway migrations and run contract and browser tests. | A clean environment reproduces the reference run with no AWS or model credentials. Attach Playwright traces on failure. |
| Main branch | Build Docker images and Angular assets once. Scan images with Trivy, generate a software bill of materials with Syft and record commit SHA, image digests and asset checksum. | Publish passing artefacts to ECR and versioned storage. Promote the same build across environments. |
| Nightly | Run the full browser matrix, larger walk-forward datasets, retrieval evaluations and k6 load tests. Isolate any live model evaluation behind an explicit spending limit. | Compare with the last accepted baseline, report regressions and keep unsuccessful experiments. |
| Manual release | Use GitHub Environments approval and OIDC for a scoped AWS role. Review the CloudFormation change set, migrate the schema and deploy to a sandbox. | Smoke-test a synthetic run and verify the ledger before promotion. Roll back to prior image digests and web assets if the check fails. |

Pin dependencies and action revisions. Give pull requests read-only permissions and keep deployment credentials out of untrusted builds. Use backward-compatible schema changes so the previous application can run during rollback. Record the release manifest and cleanup steps, including retained S3 data.

## Test strategy

| Level | Tools | Failure the test should catch |
| --- | --- | --- |
| Quantitative unit and property tests | unittest, pytest, Hypothesis | Fees deducted twice, fills on the signal candle, duplicate timestamps or future data changing an earlier decision |
| Java domain tests | JUnit 5, AssertJ, Mockito | Stale quotes, crossed quantiles, insufficient cash or exposure breaches reaching the ledger |
| API and worker contracts | MockMvc, JSON Schema, Pydantic | A renamed field, ambiguous timestamp, lost decimal precision or unsupported schema version crossing the Java/Python boundary |
| Persistence and messaging | Testcontainers, PostgreSQL, LocalStack | Concurrent duplicate requests creating two runs, lost outbox events or a retried completion posting a second fill |
| Model and feed integration | WireMock, recorded model responses | Timeouts, rate limits, unsupported citations or a document containing instructions that alter tool behaviour |
| Frontend | Angular TestBed, Vitest, HttpTestingController | Invalid form submission, polling after completion or displaying an abstention as a system error |
| Browser and accessibility | Playwright, axe-core, keyboard checks | Broken navigation, inaccessible evidence panels or a chart disagreeing with the underlying ledger |
| Performance and operations | k6, OpenTelemetry, CloudWatch | Slow submissions, queue backlog, worker saturation or missing trace links between API and worker |

### End-to-end acceptance scenario

1. Start the production Angular build, Spring Boot API, Python worker and disposable dependencies. Seed a synthetic market fixture and a document first available one minute after the cutoff. Stub only external feeds and model calls.
2. Use Playwright to enter the symbol, cutoff and fee assumptions. Submit the run twice with the same idempotency key. Verify both requests identify one run and the UI shows one history entry.
3. Let the worker complete, then replay its completion message. Check the ledger through the API and compare it with the UI. For the original replay fixture (100, 110, 105, 102) at 10 basis points per fill, expect two fills and exactly EUR 996.793 in the ledger before display rounding.
4. Open the evidence panel by keyboard. Confirm the late document is absent. Repeat with no eligible evidence and verify that Clotho abstains with a visible reason.
5. In a separate failure case, interrupt the worker after writing its result but before acknowledgement. Verify that retry completes without a second ledger entry. For a permanently invalid payload, verify a visible failure and a dead-letter record.
6. Run Chromium on pull requests and add Firefox and WebKit nightly. Use isolated run IDs and wait for observable state transitions. Capture the trace, screenshot, run ID and sanitised logs on failure.

### Research quality and observability

Run the baseline, history-only and retrieval-assisted variants against identical time splits and transaction costs. Exclude training labels that overlap the test horizon. For Clotho, start with 30 dated queries and fail on any future evidence. Report citation accuracy and abstention rate separately. For Atropos, compare pinball loss and interval coverage against a zero-return forecast and historical quantiles.

Propagate trace context across HTTP, Kafka and SQS. Track consumer lag, cache hits, model tokens and costs. Use Micrometer and OpenTelemetry for API latency, worker duration, retries and model usage. Keep run IDs in structured logs and traces, outside metric labels. Track queue age, dead letters, failed runs and cost per experiment in CloudWatch. Set AWS budget alerts before the first sandbox release.

