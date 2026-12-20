#!/bin/sh
# Every HP 50g test, in order, on the current build (scripts/build.py, then scripts/pages.py for the Try page). Summary
# in $OUT (default /tmp/h50_all.txt); each test's full output in $LOGS. A test that crashes or exits non-zero is
# reported with the end of its log, so it cannot pass unseen.
# The Try-page editions need the WordPress mock served:  (cd dist/mock && python3 -m http.server 8750)
cd "$(dirname "$0")/.."
OUT=${OUT:-/tmp/h50_all.txt}; : > "$OUT"
LOGS=${LOGS:-/tmp/h50_logs}; mkdir -p "$LOGS"
run() { name="$1"; shift; "$@" > "$LOGS/$name.log" 2>&1; rc=$?
  r=$(grep -E "^FAIL|passed|failed|^RESULT|differ|Traceback|Error:" "$LOGS/$name.log" | grep -v "^register" | tail -3; tail -1 "$LOGS/$name.log"); echo "== $name" >> "$OUT"; echo "$r" >> "$OUT"
  if [ $rc -ne 0 ]; then echo "FAIL exit $rc (full log: $LOGS/$name.log)" >> "$OUT"; tail -15 "$LOGS/$name.log" | sed 's/^/  | /' >> "$OUT"; fi; }
# before anything: the Try page must be served and be this build, or its editions would test nothing or an old page
V=$(python3 -c "import sys; sys.path.insert(0, 'scripts'); from build import VERSION; print(VERSION)")
TRY=${TRY_URL:-http://localhost:8750/wp50g.html}
if ! curl -s "$TRY" | grep -q "$V"; then echo "FAIL preflight: $TRY is not served, or is not version $V (serve dist/mock on port 8750)" >> "$OUT"; exit 1; fi
N=$(mktemp -d)
run armunit sh -c "gcc -O2 -w -Iengine -Iengine/shim engine/tests/armunit.c engine/arm.c -o $N/armunit && $N/armunit"
run armdiff python3 engine/tests/armdiff.py 10000
run armdiff-fast env FAST=1 python3 engine/tests/armdiff.py 10000
run native sh tests/native50.sh "$N"
run wasmboot node tests/wasmboot.js "$N/flash.bin" engine/hp50g.wasm "$N/native.pgm"
run keymap node tests/keymap50.js "$N/flash.bin" engine/hp50g.wasm
run features node tests/features50.js
run stack node tests/stack50.js
run units node tests/units50.js
run manual node tests/manual50.js
run apps node tests/apps50.js
run diag node tests/diag50.js
run lib node tests/lib50.js
run stress node tests/stress50.js
run speed node tests/speed50.js
run browser timeout 1800 xvfb-run -a python3 tests/browser50.py
run desktop timeout 2400 xvfb-run -a python3 tests/desktop50.py
run sound timeout 900 xvfb-run -a python3 tests/sound50.py
run settings timeout 900 xvfb-run -a python3 tests/settings50.py
run selftest-ui timeout 900 xvfb-run -a python3 tests/selftest_ui50.py
run memory timeout 2400 xvfb-run -a python3 tests/memory50.py
run pin timeout 2400 xvfb-run -a python3 tests/pin50.py
run ext timeout 900 xvfb-run -a python3 tests/ext50.py
run touch timeout 2400 xvfb-run -a python3 tests/touch50.py "file://$(pwd)/dist/HP-50g.html" "$TRY"
run webkit timeout 2400 xvfb-run -a python3 tests/webkit50.py
run layout timeout 1200 xvfb-run -a python3 tests/layout50.py
rm -rf "$N"
echo DONE >> "$OUT"
