"""Makes test/data/*.pb, random.json and spans.json with the official Protobuf messages of OpenTelemetry; run it again when a file there changes.

    pip install opentelemetry-proto && python3 test/fixtures.py

logs.json, events.json and trace.json are the examples of https://github.com/open-telemetry/opentelemetry-proto (Apache 2.0), unchanged.
"""
import base64
import json
import math
import pathlib
import random

from google.protobuf import json_format
from opentelemetry.proto.collector.logs.v1.logs_service_pb2 import ExportLogsServiceRequest
from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

DATA = pathlib.Path(__file__).parent / "data"
TEXTS = ["", "a", "çay ☕", "😀 \"quoted\" \\ / \n\t\r\b\f\x01", "x" * 200, "\u2028é"]


def swap_ids(node, change):
    """OTLP writes ids as hex, the JSON form of Protobuf as base64."""
    if isinstance(node, list):
        for v in node:
            swap_ids(v, change)
    if isinstance(node, dict):
        for k, v in node.items():
            if k in ("traceId", "spanId", "parentSpanId"):
                node[k] = change(v)
            else:
                swap_ids(v, change)


def to_base64(text):
    return base64.b64encode(bytes.fromhex(text)).decode()


def to_hex(text):
    data = base64.b64decode(text)
    return data.hex() if random.random() < 0.5 else data.hex().upper()


def fill(value, depth):
    kind = random.randrange(8 if depth < 4 else 6)
    if kind == 1:
        value.string_value = random.choice(TEXTS)
    elif kind == 2:
        value.bool_value = random.random() < 0.5
    elif kind == 3:
        value.int_value = random.choice([0, 1, -1, 2**63 - 1, -(2**63), random.getrandbits(40)])
    elif kind == 4:
        value.double_value = random.choice([0.0, -0.0, 1.5, 5e-324, 1.7976931348623157e308, math.inf, -math.inf, random.random()])
    elif kind == 5:
        value.bytes_value = random.randbytes(random.randrange(6))
    elif kind == 6:
        value.array_value.SetInParent()
        for _ in range(random.randrange(4)):
            fill(value.array_value.values.add(), depth + 1)
    elif kind == 7:
        value.kvlist_value.SetInParent()
        fill_attributes(value.kvlist_value.values, depth + 1)


def fill_attributes(attributes, depth):
    for i in range(random.randrange(4)):
        a = attributes.add(key=f"key.{i}{random.choice(TEXTS)}")
        fill(a.value, depth)


def random_request():
    request = ExportLogsServiceRequest()
    for _ in range(4):
        r = request.resource_logs.add(schema_url=random.choice(TEXTS))
        fill_attributes(r.resource.attributes, 0)
        r.resource.dropped_attributes_count = random.getrandbits(32)
        for _ in range(3):
            s = r.scope_logs.add(schema_url=random.choice(TEXTS))
            s.scope.name = random.choice(TEXTS)
            s.scope.version = random.choice(TEXTS)
            fill_attributes(s.scope.attributes, 0)
            for _ in range(8):
                log = s.log_records.add(
                    time_unix_nano=random.choice([0, 2**64 - 1, random.getrandbits(61)]),
                    observed_time_unix_nano=random.getrandbits(61),
                    severity_number=random.randrange(25),
                    severity_text=random.choice(TEXTS),
                    dropped_attributes_count=random.getrandbits(3),
                    flags=random.choice([0, 1, 2**32 - 1]),
                    trace_id=random.choice([b"", random.randbytes(16)]),
                    span_id=random.choice([b"", random.randbytes(8)]),
                    event_name=random.choice(TEXTS),
                )
                fill(log.body, 0)
                fill_attributes(log.attributes, 0)
    return request


def random_traces():
    request = ExportTraceServiceRequest()
    for _ in range(3):
        r = request.resource_spans.add(schema_url=random.choice(TEXTS))
        fill_attributes(r.resource.attributes, 0)
        for _ in range(2):
            s = r.scope_spans.add(schema_url=random.choice(TEXTS))
            s.scope.name = random.choice(TEXTS[1:])
            fill_attributes(s.scope.attributes, 0)
            for _ in range(6):
                span = s.spans.add(
                    trace_id=random.randbytes(16),
                    span_id=random.randbytes(8),
                    parent_span_id=random.choice([b"", random.randbytes(8)]),
                    trace_state=random.choice(TEXTS),
                    name=random.choice(TEXTS),
                    kind=random.randrange(6),
                    start_time_unix_nano=random.getrandbits(61),
                    end_time_unix_nano=random.getrandbits(61),
                    dropped_attributes_count=random.getrandbits(3),
                    dropped_events_count=random.getrandbits(3),
                    dropped_links_count=random.getrandbits(3),
                    flags=random.choice([0, 1, 0x300, 2**32 - 1]),
                )
                fill_attributes(span.attributes, 0)
                for _ in range(random.randrange(3)):
                    event = span.events.add(time_unix_nano=random.getrandbits(61), name=random.choice(TEXTS),
                                            dropped_attributes_count=random.getrandbits(3))
                    fill_attributes(event.attributes, 0)
                for _ in range(random.randrange(3)):
                    link = span.links.add(trace_id=random.randbytes(16), span_id=random.randbytes(8),
                                          trace_state=random.choice(TEXTS), flags=random.choice([0, 1, 0x100]))
                    fill_attributes(link.attributes, 0)
                # A status with nothing in it is the same as none, and only the official library keeps the difference.
                code, message = random.randrange(3), random.choice(TEXTS)
                if code or message:
                    span.status.code = code
                    span.status.message = message
    return request


def write(name, request):
    tree = json_format.MessageToDict(request, use_integers_for_enums=True)
    swap_ids(tree, to_hex)
    (DATA / f"{name}.json").write_text(json.dumps(tree, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    (DATA / f"{name}.pb").write_bytes(request.SerializeToString())


def main():
    random.seed(1)
    write("random", random_request())
    for name in ("logs", "events"):
        tree = json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))
        swap_ids(tree, to_base64)
        request = json_format.ParseDict(tree, ExportLogsServiceRequest())
        (DATA / f"{name}.pb").write_bytes(request.SerializeToString())
    tree = json.loads((DATA / "trace.json").read_text(encoding="utf-8"))
    swap_ids(tree, to_base64)
    (DATA / "trace.pb").write_bytes(json_format.ParseDict(tree, ExportTraceServiceRequest()).SerializeToString())
    random.seed(2)
    write("spans", random_traces())


main()
