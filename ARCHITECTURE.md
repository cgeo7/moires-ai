# Architecture

## Target design

```mermaid
flowchart TD
    UI[Angular research dashboard] --> API[Java 21 · Spring Boot]
    API --> Run[Run coordinator]
    Run --> L[Lachesis]
    Run --> C[Clotho]
    L --> P[Python replay and statistics]
    C --> R[Spring AI retrieval and synthesis]
    R --> V[(PostgreSQL and pgvector)]
    Feed[Read-only market and news feeds] --> V
    L --> A[Atropos]
    C --> A
    A --> G{Deterministic risk checks}
    G -->|Pass| S[Paper ledger]
    G -->|Reject| Log[Decision trace]
    S --> Log
    Log --> Store[(Private S3 archive)]
```

Start with a modular Spring Boot application. A single transaction can persist a run and its paper fills. Keep statistical work in Python behind a versioned JSON interface so a notebook and the API can replay the same fixture. Introduce a queue only when concurrent runs justify retry and scheduling complexity.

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
