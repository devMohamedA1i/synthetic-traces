"""CLI for qa-synthetic-traces."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import __version__
from .core import TraceGenerator


def build_parser():
    p = argparse.ArgumentParser(
        prog="qa-synthetic-traces", description="Generate synthetic distributed traces."
    )
    p.add_argument("--count", type=int, default=3)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--otlp", action="store_true", help="emit OTLP-shaped JSON")
    p.add_argument("--output", "-o", type=Path, default=None)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    generator = TraceGenerator(seed=args.seed)
    traces = generator.generate(count=args.count)
    payload = generator.to_otlp(traces) if args.otlp else {"traces": traces}
    text = json.dumps(payload, indent=2)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {len(traces)} traces")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
