# Architecture

The [roadmap](ROADMAP.md) gives the build order. Today the Python replay runs locally. The diagrams describe the target system. The local stack uses Kafka for event replay, Redis for caching and Kubernetes for container orchestration. Managed services and the dashed SQS paths are optional deployment choices.

## Research runtime

```mermaid
flowchart TD
    Web["CloudFront and private S3"] --> UI["Angular · TypeScript · RxJS · ECharts"]
    UI -->|REST| API["Java 25 · Spring Boot MVC"]
    API -->|Cached summaries| Cache[("Redis")]
    API --> Run["Run coordinator"]
    Feed["Read-only feeds"] --> K["Kafka · market events"]
    K --> Ingest["Idempotent ingestion"]
    Ingest --> Data[("PostgreSQL · pgvector")]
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

**Application boundary.** Use a modular Java 25 LTS application with a compatible stable Spring Boot / Spring AI release pair. Pin compatible patch versions through Maven and the Spring AI BOM. Set the Maven compiler release, CI toolchain and container runtime to 25. Keep preview features disabled. Spring MVC and Bean Validation enforce the OpenAPI contract. Flyway manages the schema and Spring JDBC owns transactions. RDS hosts PostgreSQL in AWS.

**Research boundary.** Python 3.12 uses pandas and NumPy for time series and Decimal for money. The first adapter exchanges versioned JSON validated by Jackson-backed Java DTOs and Pydantic models against shared fixtures. The API and worker run as separate containers on local kind and the selected AWS runtime (EKS or ECS Fargate). Angular uses reactive forms for inputs, RxJS for status polling and ECharts for comparisons.

## Work queues and event streams

```mermaid
flowchart TD
    API["Spring Boot"] -->|Atomic write| DB[("Runs and transactional outbox")]
    DB --> Pub["Outbox relay"]
    Pub -.->|ReplayRequested| Jobs["SQS jobs"]
    Jobs --> Worker["Python worker · boto3"]
    Worker -->|ReplayCompleted| Results["SQS results"]
    Results --> Apply["Idempotent Java handler"]
    Apply -->|Commit before acknowledgement| DB
    Jobs -->|Exhausted retries| DLQ["Job dead-letter queue"]
    Results -->|Exhausted retries| Bad["Result dead-letter queue"]
    Pub -->|Committed facts| K["Apache Kafka"]
    K --> Metrics["Analytics projection"]
    K --> Audit["Audit projection"]
```

Start with the direct adapter. Stage 3 introduces Kafka locally, stage 4 introduces Redis and Kafka Streams, and stage 8 compares SQS work queues with replayable streams and adds the transactional outbox/CDC. Each transport has a distinct job.

| Component | Use it for | Correctness rule |
| --- | --- | --- |
| SQS Standard | Distribute replay jobs across workers with independent retries. Carry IDs and S3 manifest references. | Extend visibility for long jobs. Deduplicate results by run and attempt, reject stale attempts and enforce unique fill sequences. |
| Redis via Spring Data Redis | Cache immutable completed-run summaries; benchmark cold/warm and disabled cache. | Key by access scope, run ID and result version. Authorise first, expire entries and fall back to PostgreSQL on misses or timeouts. Never cache authoritative cash or risk decisions. |
| Kafka via Spring for Apache Kafka | Publish committed facts such as `RunCompleted.v1` and `PaperFillRecorded.v1` for independent consumers that need replay. | Partition by run ID, include event ID and sequence, preserve per-run publication order and deduplicate each projection. Replaying a topic must never trigger the simulator. |

The SQS relay and Kafka publisher track delivery independently. Only the results handler advances a queued replay. PostgreSQL remains authoritative if Redis is flushed or consumers fall behind.

### Local event contracts and reliability

- Kafka KRaft and Docker Compose; Spring Kafka producers/consumers and Python aiokafka. Partition price events by instrument and committed research facts by run ID. Include event ID, event and availability timestamps, schema version, correlation ID, and per-run sequence.
- Avro schemas with Apicurio Registry and compatibility checks; document channels and payloads in AsyncAPI. Kafka Streams builds windowed read-only aggregations. Test with Testcontainers, duplicate delivery, lag, restart, and dead-letter/replay fixtures.
- Publish committed domain facts via a transactional outbox; compare polling with Debezium CDC. Deduplicate database side effects; never assume transport-level exactly-once protects external side effects.
- Redis via Lettuce uses cache-aside and TTL; test cache outage and tenant/access-scope isolation. Redis never holds the authoritative ledger or risk state.
- Compare RabbitMQ routing/acknowledgements and SQS Standard visibility/retries in isolated integration tests. Evaluate MSK and ElastiCache only after local measurements and separate cost approval.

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

The factory generates starter code, tests and report templates using versioned YAML/JSON Schema and Jinja2, with Java/Maven, Python and Angular templates plus reusable workflows. Backstage Software Templates is a later platform-engineering comparison. Reviewers verify expected outcomes independently. CI uses recorded model responses. Nightly jobs run broader research evaluations and k6 load tests. Release jobs promote tested image digests and web assets. For Kubernetes, use a reviewed GitOps configuration change and Argo CD reconciliation. See the [pipeline checks](README.md#delivery-pipelines) for evidence and rollback requirements.

## Kubernetes deployment and GitOps

Stage 8A packages the API and Python worker as separately deployable, immutable containers on a local kind cluster. Docker Compose remains the fast development fallback. Stage 9 adds Helm, Kustomize and Argo CD; stage 11 adds observability, policy and workload scaling. Stage 12 evaluates Amazon EKS against ECS Fargate and deploys only the selected sandbox runtime.

```mermaid
flowchart TD
    CI["GitHub Actions · test, scan, SBOM"] --> Registry["OCI registry / ECR · immutable digests"]
    CI --> PR["Reviewed environment Git change"]
    PR --> Argo["Argo CD · Helm charts / Kustomize overlays"]
    subgraph K8s["Local kind / Amazon EKS"]
        Argo --> API["Spring Boot API Deployment + Service"]
        Argo --> Worker["Python workers Deployment / Jobs"]
        Argo --> Store["Local PostgreSQL pgvector + Redis"]
        Argo --> Operator["Strimzi operator + Kafka KRaft"]
        Operator --> Kafka["Kafka topics"]
        API --> Store
        API --> Kafka
        Kafka --> Worker
        KEDA["KEDA · Kafka lag"] -->|Scale consumer replicas| Worker
        Kafka --> KEDA
        API --> OTel["OpenTelemetry Collector"]
        Worker --> OTel
        OTel --> Prom["Prometheus metrics"]
        Prom --> Grafana["Grafana dashboards"]
    end
    Registry --> API
    Registry --> Worker
    UI["Angular via private S3 and CloudFront"] -->|HTTPS via load balancer / ingress| API
    API -.-> RDS["AWS RDS pgvector · authoritative state"]
    API -.-> Cache["Optional ElastiCache"]
    API -.-> MSK["Optional MSK instead of Strimzi"]
    MSK -.-> Worker
    MSK -.-> KEDA
```

- **Kubernetes resources:** namespaces, Deployments, Services, Jobs, ConfigMaps, Secrets references, startup/readiness/liveness probes, resource requests/limits, service accounts/RBAC, default-deny network policies with explicit dependencies, PVCs for local state. Select a CNI supporting NetworkPolicy for enforcement tests. Run non-root containers and make shutdown graceful. No secrets in Git; AWS workloads use scoped IAM via EKS Pod Identity or an approved equivalent.
- **Packaging and delivery:** Helm reusable application charts; Kustomize overlays for separate environment-specific manifest layers without competing ownership. GitHub Actions validates rendered manifests (Helm lint, kubeconform), builds and scans with Trivy, produces Syft SBOMs and publishes immutable digests. A reviewed Git change pins those digests; Argo CD reconciles desired state. Roll back by reverting Git and verify backward-compatible Flyway migrations. No direct production kubectl from PR workflows.
- **Messaging:** Strimzi manages local Kafka clusters, topics and users; use PVCs, explicit retention and SASL/TLS where appropriate. KEDA scales stateless Kafka consumers using consumer-group lag; cap replicas against partitions and resource budget, preserve graceful offset commit and idempotent database writes. Compare MSK vs Strimzi for AWS; never operate both without a justified experiment.
- **Observability:** Spring Micrometer and OpenTelemetry SDK/Collector propagate trace context across API/Kafka/worker; Prometheus scrapes metrics; Grafana dashboards show latency, consumer lag, retries, model cost and pod health. CloudWatch is the AWS integration. Track traces/logs separately; use an approved trace backend if deployed.
- **Verification:** disposable kind cluster, Helm/Kustomize rendering, Testcontainers external dependencies, Playwright smoke/E2E, k6 burst test; kill and restart a consumer, scale under lag, simulate Redis outage, assert no duplicate paper fills, and demonstrate Argo CD drift reconciliation and rollback. Validate network policy under a supporting CNI.
- **AWS boundary:** EKS node groups, ingress/ALB, IAM, private networking, ECR and CloudFormation (Terraform comparison optional); RDS remains authoritative, MSK and ElastiCache are optional managed replacements. Compare operational load and estimated costs against ECS Fargate. Provision only after approval and teardown planning.

## One research run

1. Angular posts a symbol, UTC cutoff, horizon, strategy version and cost assumptions to `POST /api/v1/runs`. Return 202 and a run ID. Reusing an idempotency key with a different payload returns 409.
2. Freeze an input manifest with source IDs, checksums and availability timestamps. Filter by availability at the cutoff, including revisions. Historical fills after a signal belong exclusively to the evaluator.
3. Lachesis runs expanding-window backtests on completed periods. Clotho retrieves only eligible evidence through read-only Spring AI tools. Treat retrieved text as untrusted data. Require source IDs and timestamps for claims. If evidence is stale or missing, return an abstention.
4. Atropos combines historical features and eligible retrieved features using Python/scikit-learn for numeric forecasts, while Spring AI explains return quantiles and downside scenarios. Compare against a zero-return forecast. Record model, prompt, parameters, inputs and permitted raw response for replay without another model call. Use a typed, bounded coordinator; compare fixed versus model-selected tools. MCP tools are read-only and allowlisted. Track experiments in MLflow and trace spans with OpenTelemetry.
5. Reject missing inputs, crossed quantiles, stale quotes, insufficient cash and exposure breaches in Java. Only the simulator changes balances. No agent has exchange write tools. Persist each fill once under a unique run and sequence number.
6. Angular polls `GET /api/v1/runs/{id}` for status, evidence, decisions, fees and equity. Show abstentions separately from failed runs.

## Evaluation and deployment

Compare baseline, history-only and history-plus-retrieval runs on identical time splits. Purge training labels overlapping the test horizon. Track calibration, drawdown, turnover, model latency and cost alongside returns. Preserve unsuccessful trials.

For AWS, serve Angular through CloudFront backed by private S3, run the API and Python worker on Amazon EKS or ECS Fargate after an explicit runtime decision, and use RDS PostgreSQL with pgvector. The initial CloudFormation template covers only the research archive. Future deployment requires a reviewed change set, scoped OIDC role, budget alarms and a teardown procedure. Keep CI independent of cloud and model credentials.
