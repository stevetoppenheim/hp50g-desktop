#!/bin/sh
# Builds engine/hp50g.wasm: the ARM920T interpreter (arm.c), the QEMU stand-in (shim/), x49gp's S3C2410 peripherals
# (x49gp/, upstream with marked changes) and the page's exports (shim/web50.c), for wasm32-wasi with clang 18.
#   Ubuntu: apt install clang-18 lld-18 llvm-18 wasi-libc libclang-rt-18-dev-wasm32
set -e
cd "$(dirname "$0")"
mkdir -p obj
CF="--target=wasm32-wasi -O3 -D_WASI_EMULATED_SIGNAL -D_WASI_EMULATED_MMAN -D_WASI_EMULATED_PROCESS_CLOCKS -ffunction-sections -fdata-sections -ftrivial-auto-var-init=zero -Wall -Wno-unused-function -Ishim -Ix49gp/include"
for f in arm.c shim/shim.c shim/glib.c shim/machine.c shim/web50.c x49gp/*.c; do
  o=obj/$(echo "$f" | tr / _ | sed 's/\.c$/.o/')
  [ "$o" -nt "$f" ] && [ "$o" -nt "$0" ] && [ "$o" -nt arm.h ] && [ "$o" -nt shim/cpu.h ] || clang-18 $CF -c "$f" -o "$o"
done
clang-18 --target=wasm32-wasi -O3 -mexec-model=reactor obj/*.o -lwasi-emulated-signal -lwasi-emulated-mman -lwasi-emulated-process-clocks \
  -Wl,--gc-sections -Wl,--strip-all -Wl,--initial-memory=33554432 -Wl,--max-memory=268435456 -o hp50g.wasm
ls -l hp50g.wasm
