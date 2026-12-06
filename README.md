# NOVA — Research Laboratory Engine

NOVA is an experiment-driven research project built around a disciplined loop:

**QUESTION → HYPOTHESIS → PREDICTION → EXPERIMENT DESIGN → ACTION → OBSERVATION → COMPARISON → CONCLUSION → MODEL UPDATE**

This repository contains a small, deterministic Python foundation for that
loop. It makes an experiment explicit, executes a supplied action, compares
the observation with an expected result, records a conclusion, and stores the
evidence for later inspection.

> **Project status:** this repository is a reconstruction of the NOVA
> Research Laboratory foundation from the design and behavior documented in
> prior project work. It is not a recovered copy of the missing historical
> source tree. The current implementation is an initial, testable foundation,
> not a claim that every planned NOVA capability is complete.

## What is included

- A typed `Experiment` definition with input validation.
- An `ExperimentEngine` that runs all nine research stages.
- Structured results and an execution history.
- A configurable comparator for evaluating observations.
- An inspectable knowledge mapping updated only after a successful action.
- Consistent message-shaped error reporting, including permission failures.
- Automated tests for the core success, mismatch, validation, and failure paths.
- GitHub Actions test automation for Python 3.10, 3.11, and 3.12.

## Project structure

```text
NOVA/
├── .github/
│   └── workflows/
│       └── tests.yml
├── README.md
├── pyproject.toml
├── .gitignore
├── docs/
│   └── research-laboratory.md
├── research/
│   ├── __init__.py
│   └── experiment_engine.py
└── tests/
    └── test_experiment_engine.py
```

## Requirements

- Python 3.10 or newer.
- `pytest` to run the test suite.
- Runtime implementation uses only the Python standard library.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

## Run the tests

```bash
python -m pytest -q
```

## Quick example

```python
from research.experiment_engine import Experiment, ExperimentEngine

experiment = Experiment(
    question="Does adding two numbers produce the expected total?",
    hypothesis="The addition action combines both numbers.",
    prediction="The result will be 5.",
    design="Add the fixed inputs 2 and 3.",
    expected_result=5,
)

engine = ExperimentEngine()
result = engine.run(experiment, action=lambda: 2 + 3)

print(result.conclusion)
print(engine.model[experiment.question])
```

## Design boundaries

The current model is an explicit Python knowledge store, not a trained neural
network or an autonomous AI system. No external model provider, API key,
database, web service, or background agent is required. Those integrations
should be introduced only when their requirements, security boundaries, and
tests are defined.

See [the Research Laboratory guide](docs/research-laboratory.md) for the
lifecycle and failure behavior.
