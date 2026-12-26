# Development roadmap

Each milestone ends with a reproducible demo and a short engineering note documenting one failed assumption.

| Stage | Deliverable | Exit test |
| --- | --- | --- |
| 0 · Foundation | Synthetic Python replay, unit tests, GitHub Actions and AWS archive template | A fresh checkout reproduces the example without secrets |
| 1 · Lachesis | Import UTC candles, add spread and slippage, walk-forward splits and buy-and-hold | Changing future prices cannot change earlier fills. Publish an equity curve and net drawdown |
| 2 · Research API | Java 21, Spring Boot, PostgreSQL, Flyway and a Python adapter | JUnit and Testcontainers verify duplicate submissions, timeouts and a golden Python response |
| 3 · Clotho | Read-only feed, embeddings, pgvector and Spring AI retrieval | Evaluate 30 dated queries. Exclude every future document and report unsupported claims and abstentions |
| 4 · Atropos | Quantile forecasts, risk limits and stress scenarios | Compare held-out pinball loss and interval coverage with naive baselines. Reject invalid model output |
| 5 · Paper desk | Angular run comparison, evidence drawer and simulated portfolio | Playwright replays a run, checks keyboard navigation and reconciles every fill to cash |
| 6 · AWS demo | CloudFormation stacks, monitoring, budget alerts and manual release workflow | Rebuild a sandbox, smoke-test a synthetic run, roll back and document cost and cleanup |

## First pull request

Add a timestamped candle fixture and a loader that rejects duplicate or out-of-order observations. Run the existing strategy and a passive benchmark on the same calendar. Record the input hash and fee assumptions in both results. Include a regression test where a late correction changes only subsequent decisions.
