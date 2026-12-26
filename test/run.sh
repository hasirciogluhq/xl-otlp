#!/usr/bin/env bash
# The tests at -O0 and -O2, then the example on both encodings of the same request.
set -u
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
fail=0

xl pkg install || exit 1
for opt in -O0 -O2; do
  echo "== xl test $opt"
  xl test "$opt" || fail=1
done
want="1544712660300000000 my.service Information: Example log record"
if xl build examples/show.xl -o "$work/show.exe"; then
  for file in logs.json logs.pb; do
    got=$("$work/show.exe" "test/data/$file" | tr -d '\r')
    if [ "$got" = "$want" ]; then echo "ok   [show $file]"; else echo "FAIL [show $file]: $got"; fail=1; fi
  done
else
  fail=1
fi
exit $fail
