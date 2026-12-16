import json

from qa_synthetic_traces import TraceGenerator, fingerprint
from qa_synthetic_traces.cli import main


def test_trace_structure():
    traces = TraceGenerator(seed=3).generate(count=2)
    assert len(traces) == 2
    first = traces[0]
    root = first["spans"][0]
    assert root["parent_span_id"] is None
    for span in first["spans"]:
        assert span["end_ns"] == span["start_ns"] + span["duration_ns"]
        assert span["start_ns"] >= root["start_ns"]
        assert span["end_ns"] <= root["end_ns"]
    assert TraceGenerator(seed=3).generate(count=2) == traces


def test_otlp_shape():
    generator = TraceGenerator(seed=1)
    otlp = generator.to_otlp(generator.generate(count=1))
    services = {r["resource"]["service.name"] for r in otlp["resource_spans"]}
    assert "frontend" in services
    assert fingerprint(generator.generate(count=1)[0])


def test_cli(capsys):
    assert main(["--count", "1", "--otlp", "--json"] if False else ["--count", "1", "--otlp"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert "resource_spans" in payload
