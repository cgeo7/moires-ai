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

- [Architecture](ARCHITECTURE.md) covers the Java 21 / Spring Boot orchestration layer, Spring AI tool boundaries, Python analytics, Angular dashboard and AWS design.
- [Roadmap](ROADMAP.md) defines milestones and acceptance tests.
- [Replay](replay.py) and [tests](test_replay.py) establish a deterministic baseline before adding AI.
- [CloudFormation](research-bucket.yaml) describes private AWS storage for experiment artefacts. CI validates the template without deploying it.

The three agents and dashboard are planned. This repository tracks the implementation and evaluation of each experiment. The domain is reserved for a future demo.
