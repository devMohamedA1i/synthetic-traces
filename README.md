# qa-synthetic-traces

Generates realistic OpenTelemetry-style distributed trace trees (nested spans, statuses, attributes) deterministically, with OTLP-shaped export. A Python package for property testing, fuzzing, and load simulation that runs locally, with a test suite designed to pass completely offline.

## Problem

Observability pipelines need test data without production traffic. This generator seeds span trees with parent/child timing containment and service attributes.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Generate traces as JSON:

```bash
qa-synthetic-traces --count 3 --seed 42
```

3. OTLP-shaped export:

```bash
qa-synthetic-traces --count 2 --otlp --output traces.json
```

## Architecture

Each trace roots at the first service with child spans (bounded inside the root window) and grandchildren. Span/trace IDs are hex from the seeded RNG; statuses flip to ERROR on 5xx attributes. OTLP export groups spans by service resource.

## Usage

```python
from qa_synthetic_traces import TraceGenerator

traces = TraceGenerator(seed=42).generate(count=3)
print(traces[0]["spans"][0]["name"])
```

CLI flags: `--count`, `--seed`, `--otlp`, and `--output/-o`.

## License

Apache-2.0. See [LICENSE](LICENSE).
