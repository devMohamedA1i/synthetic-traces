"""Deterministic OpenTelemetry-style synthetic trace generation."""

from __future__ import annotations

import hashlib
import random


class TraceGenerator:
    def __init__(self, seed=42, services=("frontend", "api", "db", "cache")):
        self.rng = random.Random(seed)
        self.services = list(services or ["service"])

    def _hex(self, nbytes):
        return self.rng.getrandbits(nbytes * 8).to_bytes(nbytes, "big").hex()

    def _span(self, trace_id, parent_id, service, name, start_ns, duration_ns, attributes):
        return {
            "trace_id": trace_id,
            "span_id": self._hex(8),
            "parent_span_id": parent_id,
            "name": name,
            "service": service,
            "start_ns": start_ns,
            "end_ns": start_ns + duration_ns,
            "duration_ns": duration_ns,
            "status": "ERROR" if attributes.get("http.status_code", 200) >= 500 else "OK",
            "attributes": attributes,
        }

    def generate_trace(self, start_ns=1700000000000000000, root_service=None):
        trace_id = self._hex(16)
        root_service = root_service or self.services[0]
        root_duration = self.rng.randint(50_000_000, 300_000_000)
        spans = []
        root = self._span(
            trace_id,
            None,
            root_service,
            "GET /checkout",
            start_ns,
            root_duration,
            {"http.method": "GET", "http.route": "/checkout", "http.status_code": 200},
        )
        spans.append(root)
        remaining = root_duration
        child_services = [s for s in self.services if s != root_service] or self.services
        for i in range(self.rng.randint(1, 4)):
            if remaining <= 0:
                break
            service = child_services[i % len(child_services)]
            duration = max(1_000_000, int(remaining * self.rng.uniform(0.2, 0.6)))
            offset = self.rng.randint(0, max(0, remaining - duration))
            child_start = start_ns + offset
            child = self._span(
                trace_id,
                root["span_id"],
                service,
                f"{service}.handle",
                child_start,
                duration,
                {
                    "http.status_code": 200 if self.rng.random() > 0.1 else 503,
                    "db.system": "postgresql" if service == "db" else "",
                },
            )
            child["attributes"] = {k: v for k, v in child["attributes"].items() if v != ""}
            spans.append(child)
            grandchild_duration = max(1, int(duration * self.rng.uniform(0.2, 0.5)))
            grandchild = self._span(
                trace_id,
                child["span_id"],
                service,
                f"{service}.query",
                child_start + duration // 4,
                grandchild_duration,
                {"db.statement": "SELECT ..."} if service == "db" else {},
            )
            spans.append(grandchild)
        spans.sort(key=lambda s: s["start_ns"])
        return {"trace_id": trace_id, "spans": spans, "duration_ns": root_duration}

    def generate(self, count=5, start_ns=1700000000000000000):
        traces = []
        current = start_ns
        for _ in range(int(count)):
            trace = self.generate_trace(start_ns=current)
            traces.append(trace)
            current += trace["duration_ns"] + self.rng.randint(0, 100_000_000)
        return traces

    def to_otlp(self, traces):
        resources = []
        for trace in traces:
            by_service = {}
            for span in trace["spans"]:
                by_service.setdefault(span["service"], []).append(span)
            for service, service_spans in by_service.items():
                resources.append(
                    {
                        "resource": {"service.name": service},
                        "scope_spans": [
                            {
                                "spans": [
                                    {
                                        "trace_id": s["trace_id"],
                                        "span_id": s["span_id"],
                                        "parent_span_id": s["parent_span_id"] or "",
                                        "name": s["name"],
                                        "start_time_unix_nano": str(s["start_ns"]),
                                        "end_time_unix_nano": str(s["end_ns"]),
                                        "status": {"code": 2 if s["status"] == "ERROR" else 1},
                                        "attributes": [
                                            {"key": k, "value": {"string_value": str(v)}}
                                            for k, v in s["attributes"].items()
                                        ],
                                    }
                                    for s in service_spans
                                ],
                            }
                        ],
                    }
                )
        return {"resource_spans": resources}


def fingerprint(trace):
    h = hashlib.sha256()
    for span in trace.get("spans", []):
        h.update(span["span_id"].encode())
        h.update(span["name"].encode())
    return h.hexdigest()[:16]
