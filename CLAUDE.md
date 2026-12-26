# xl-otlp

Reads OpenTelemetry data (OTLP) in its Protobuf and JSON encodings, for the xlang programming language.

## Commits

- Never add `Co-Authored-By` trailers or any AI attribution to commits, pull requests, tags or release notes unless explicitly asked.
- Write short [Conventional Commits](https://www.conventionalcommits.org/) (`feat: ...`, `fix: ...`) that say what changed.
- release-please makes the releases from them; never edit `CHANGELOG.md` or `.release-please-manifest.json`, or push a version tag, by hand.

## Layout

- `src/common.xl`, `src/logs.xl`, `src/traces.xl` and `src/metrics.xl` hold the messages, with the field numbers of
  [opentelemetry-proto](https://github.com/open-telemetry/opentelemetry-proto). A new signal gets a file like `logs.xl`.
- Protobuf is read by xl-proto. `src/reader.xl` knows JSON, `src/json.xl` which member goes into which field, `src/number.xl` numbers.
- `src/clean.xl` is what OTLP asks of a receiver after decoding, for both encodings. `src/request.xl` puts the parts together.
- `src/response.xl` writes the answers.

## Rules

- The official library decides what is right: `test/fixtures.py` writes the files both encodings are compared with. Run it again when a
  message gets a field.
- The input is not trusted. What a sender can write must end in a `Problem`, never in a panic, and the deepest body the limits allow
  must fit a stack of 256 KiB, that of a fiber.
- A helper of tests stands under `#if test` together with the tests that use it, or a program that imports the package does not build.

## Development

```sh
xl test          # inline tests and test/*.test.xl
test/run.sh      # what CI runs
```
