#!/bin/sh
# native50.sh OUT_DIR: builds the native engine (engine/tests/sim50.c, gcc) and, in OUT_DIR, a blank 50g (the flash image
# as scripts/build.py makes it, zeroed RAM), then runs the script tests/wasmboot.js compares against: the first start,
# NO, OK, 1 2 3 ENTER, and writes OUT_DIR/flash.bin and OUT_DIR/native.pgm.
#   sh tests/native50.sh /tmp/n50 && node tests/wasmboot.js /tmp/n50/flash.bin engine/hp50g.wasm /tmp/n50/native.pgm
set -e
cd "$(dirname "$0")/.."
D=$(mkdir -p "$1" && cd "$1" && pwd)
gcc -O2 -w -Iengine/shim -Iengine/x49gp/include engine/arm.c engine/shim/shim.c engine/shim/glib.c engine/shim/machine.c engine/x49gp/*.c engine/tests/sim50.c -lm -o "$D/sim50"
python3 -c "import sys; sys.path.insert(0, 'scripts'); import build; sys.stdout.buffer.write(build.flash_image())" > "$D/flash.bin"
cp "$D/flash.bin" "$D/flash-50g"
head -c 524288 /dev/zero > "$D/sram"; head -c 4096 /dev/zero > "$D/s3c2410-sram"
printf '[x49gp]\nbasename=\n[flash]\nfilename=%s/flash-50g\n[sram]\nfilename=%s/sram\n[s3c2410-sram]\nfilename=%s/s3c2410-sram\n[s3c2410-sdi]\nfilename=\n' "$D" "$D" "$D" > "$D/config"
printf 'run 10000\nkey F6\nrun 5000\nkey ENTER\nrun 2000\nkey 1\nkey 2\nkey 3\nkey ENTER\nrun 2000\nshot %s/native.pgm\n' "$D" > "$D/script"
SIM50_CLOCK_MS=1766160000000 "$D/sim50" "$D/config" "$D/script" > /dev/null 2>&1
test -s "$D/native.pgm"
