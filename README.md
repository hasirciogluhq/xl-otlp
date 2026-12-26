# xl-otlp

Reads [OpenTelemetry](https://opentelemetry.io/docs/specs/otlp/) data (OTLP) sent as Protobuf or JSON, for
[xlang](https://github.com/hasirciogluhq/xlang).

It is the part of a telemetry server between the HTTP body and the store: bytes in, typed records out, and the bodies of the answers the
specification asks for. It knows no HTTP library. Logs work; traces and metrics are not built yet.

## Install

```bash
xl pkg add github.com/hasirciogluhq/xl-otlp
xl pkg install
```

## Usage

```xlang
from "std" import String, Result, Option, println
from "github.com/hasirciogluhq/xl-otlp" import encodingOf, readLogs, attribute, Value, acceptedBody, badRequestBody

/// Answers a POST to /v1/logs.
fn answer(contentType: *String, body: *String) -> (i32, String) {
    switch encodingOf(contentType) {
        case Option.None { return (415, String()) }
        case Option.Some(encoding) {
            switch readLogs(body, encoding) {
                case Result.Err(p) { return (400, badRequestBody(encoding, &p)) }
                case Result.Ok(logs) {
                    for r in logs.resourceLogs {
                        for s in r.scopeLogs {
                            for record in s.logRecords { println("{} {}", record.time(), &record.severityText) }
                        }
                    }
                    return (200, acceptedBody(encoding))
                }
            }
        }
    }
}
```

[examples/show.xl](examples/show.xl) prints the records of a file.

| | |
|---|---|
| `encodingOf(&contentType) -> Option<Encoding>` | `Protobuf` or `Json`; `None` for another type |
| `contentTypeOf(encoding)` | the `Content-Type` of the answer |
| `readLogs(&body, encoding) -> Result<ExportLogsServiceRequest, Problem>` | the records of a request, already without its gzip |
| `readLogsWithin(&body, encoding, &limits)` | the same with your own `Limits` for size (64 MiB), depth (100 messages) and number of elements |
| `attribute(&attributes, "service.name") -> *Value` | the value of an attribute, `nil` without one |
| `acceptedBody(encoding)` | the body for 200 |
| `partialLogsBody(encoding, rejected, &message)` | the body for 200 when some records were not taken |
| `badRequestBody(encoding, &problem)` | the body for 400, with the place of the problem |
| `failureBody(encoding, &message)` | the body for any other 4xx or 5xx |

The messages have the names and fields of [opentelemetry-proto](https://github.com/open-telemetry/opentelemetry-proto). A `LogRecord`
also has `time()`, which is when it happened or else when it was seen, and `level()`, the range of its severity number.

## What is taken

- Fields that are not known are passed over, in both encodings.
- Text that is not UTF-8 is repaired with U+FFFD. The specification asks for that; the request is not refused.
- A trace or span id of a wrong length, with zeros only or not in hex is empty in the record: it then belongs to no trace.
- An `intValue` in JSON that does not fit an `i64` becomes a `Double`. The JavaScript SDK sends 1e21 this way, and one attribute should
  not cost the whole request.
- Everything else that breaks the rules of the encoding gives a `Problem` with the path (`resourceLogs[0].scopeLogs[0].logRecords[3]`).

## Not built

- Traces, metrics and profiles.
- gRPC, and writing requests: this is the side of the server.
- The references into a string table (`*_strindex`), which only profiles use, are ignored without a warning.
- Entity references of a resource (`entity_refs`), still in development in the specification, are ignored.

## Development

```bash
xl test          # inline tests, then both encodings against bytes of the official library
test/run.sh      # what CI runs
```

`test/fixtures.py` makes those bytes. `test/data/logs.json` and `test/data/events.json` are the examples of opentelemetry-proto
(Apache 2.0).

Releases are made by [release-please](https://github.com/googleapis/release-please) from
[Conventional Commits](https://www.conventionalcommits.org/) on `main`.

## License

Apache 2.0
