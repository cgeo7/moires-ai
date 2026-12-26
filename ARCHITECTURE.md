# Architecture

The [roadmap](ROADMAP.md) gives the build order. Today the Python replay runs locally. The diagrams describe the target system. Dashed paths are optional experiments.

## Research runtime

```mermaid
flowchart TD
    Web["CloudFront and private S3"] --> UI["Angular · TypeScript · RxJS · ECharts"]
    UI -->|REST| API["Java 25 · Spring Boot MVC"]
    API -.->|Cached summaries| Cache[("Redis")]
    API --> Run["Run coordinator"]
    Feed["Read-only feeds"] --> Data[("PostgreSQL · pgvector")]
    Run -->|Frozen inputs| L["Lachesis · Python analytics"]
    Run --> C["Clotho · Spring AI"]
    C -->|Dated retrieval| Data
    L -->|Features| A["Atropos · Spring AI"]
    C -->|Citations or abstention| A
    A --> Gate{"Java risk checks"}
    Gate -->|Pass| Sim["Paper simulator"]
    Gate -->|Reject| Trace["Decision trace"]
    Sim --> Trace
    Sim -->|Unique fills| Data
    Trace --> Data
    Trace --> Archive[("Private S3 archive")]
```

**Application boundary.** Use a modular Java 25 LTS application with Spring Boot 4.2.x and Spring AI 2.1.x. Pin compatible patch versions through Maven and the Spring AI BOM. Set the Maven compiler release, CI toolchain and container runtime to 25. Keep preview features disabled. Spring MVC and Bean Validation enforce the OpenAPI contract. Flyway manages the schema and Spring JDBC owns transactions. RDS hosts PostgreSQL in AWS.

**Research boundary.** Python 3.12 uses pandas and NumPy for time series and Decimal for money. The first adapter exchanges versioned JSON validated by Jackson-backed Java DTOs and Pydantic models against shared fixtures. The API and worker run as separate containers on ECS Fargate. Angular uses reactive forms for inputs, RxJS for status polling and ECharts for comparisons.

## Work queues and event streams

```mermaid
flowchart TD
    API["Spring Boot"] -->|Atomic write| DB[("Runs and transactional outbox")]
    DB --> Pub["Outbox relay"]
    Pub -->|ReplayRequested| Jobs["SQS jobs"]
    Jobs --> Worker["Python worker · boto3"]
    Worker -->|ReplayCompleted| Results["SQS results"]
    Results --> Apply["Idempotent Java handler"]
    Apply -->|Commit before acknowledgement| DB
    Jobs -->|Exhausted retries| DLQ["Job dead-letter queue"]
    Results -->|Exhausted retries| Bad["Result dead-letter queue"]
    Pub -.->|Committed facts| K["Apache Kafka"]
    K -.-> Metrics["Analytics projection"]
    K -.-> Audit["Audit projection"]
```

Start with the direct adapter. Introduce the queue path in stage 2B and test streaming separately in stage 7B. Each transport has a distinct job.

| Component | Use it for | Correctness rule |
| --- | --- | --- |
| SQS Standard | Distribute replay jobs across workers with independent retries. Carry IDs and S3 manifest references. | Extend visibility for long jobs. Deduplicate results by run and attempt, reject stale attempts and enforce unique fill sequences. |
| Redis via Spring Data Redis | Cache immutable completed-run summaries after measuring repeated reads. | Key by access scope, run ID and result version. Authorise first, expire entries and fall back to PostgreSQL on misses or timeouts. Never cache authoritative cash or risk decisions. |
| Kafka via Spring for Apache Kafka | Publish committed facts such as `RunCompleted.v1` and `PaperFillRecorded.v1` for independent consumers that need replay. | Partition by run ID, include event ID and sequence, preserve per-run publication order and deduplicate each projection. Replaying a topic must never trigger the simulator. |

The SQS relay and Kafka publisher track delivery independently. Only the results handler advances a queued replay. The database remains authoritative if Redis is flushed or Kafka consumers fall behind.

## Software factory and delivery

```mermaid
flowchart TD
    Spec["YAML strategy spec"] --> Gen["Python · JSON Schema · Jinja2"]
    Gen --> PR["Pull request and human review"]
    PR --> CI["GitHub Actions"]
    CI --> Unit["pytest · JUnit · Vitest"]
    CI --> Integration["Testcontainers · WireMock · LocalStack"]
    CI --> Browser["Playwright · axe-core"]
    Unit --> Build["Merge and build Docker images"]
    Integration --> Build
    Browser --> Build
    Build --> Scan["Trivy scan and Syft inventory"]
    Scan --> Registry["ECR images and S3 web assets"]
    Registry --> Release["Manual approval · OIDC · CloudFormation"]
    Release --> Sandbox["AWS sandbox smoke test"]
    Sandbox --> Monitor["CloudWatch · OpenTelemetry · Micrometer"]
```

The factory generates starter code, tests and report templates. Reviewers verify expected outcomes independently. CI uses recorded model responses. Nightly jobs run broader research evaluations and k6 load tests. Release jobs promote the tested image digests and web assets. See the [pipeline checks](README.md#delivery-pipelines) for evidence and rollback requirements.

## One research run

1. Angular posts a symbol, UTC cutoff, horizon, strategy version and cost assumptions to `POST /api/v1/runs`. Return 202 and a run ID. Reusing an idempotency key with a different payload returns 409.
2. Freeze an input manifest with source IDs, checksums and availability timestamps. Filter by availability at the cutoff, including revisions. Historical fills after a signal belong exclusively to the evaluator.
3. Lachesis runs expanding-window backtests on completed periods. Clotho retrieves only eligible evidence through read-only Spring AI tools. Treat retrieved text as untrusted data. Require source IDs and timestamps for claims. If evidence is stale or missing, return an abstention.
4. Atropos combines historical features and cited evidence into return quantiles and downside scenarios. Compare against a zero-return forecast. Record model, prompt, parameters, inputs and raw response for replay without another model call.
5. Reject missing inputs, crossed quantiles, stale quotes, insufficient cash and exposure breaches in Java. Only the simulator changes balances. No agent has exchange write tools. Persist each fill once under a unique run and sequence number.
6. Angular polls `GET /api/v1/runs/{id}` for status, evidence, decisions, fees and equity. Show abstentions separately from failed runs.

## Evaluation and deployment

Compare baseline, history-only and history-plus-retrieval runs on identical time splits. Purge training labels overlapping the test horizon. Track calibration, drawdown, turnover, model latency and cost alongside returns. Preserve unsuccessful trials.

For AWS, serve Angular through CloudFront backed by private S3, run the API and Python worker on ECS Fargate, and use RDS PostgreSQL with pgvector. The initial CloudFormation template covers only the research archive. Future deployment requires a reviewed change set, scoped OIDC role, budget alarms and a teardown procedure. Keep CI independent of cloud and model credentials.
