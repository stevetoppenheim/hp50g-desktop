# Engine changes

The engine is three parts:

* `engine/arm.c`, `engine/arm.h`: the ARM920T interpreter, written for this project (ARMv4T, ARM and Thumb, the
  exception modes, CP15 and the MMU with its TLB, and a fast path for plain memory). Checked by `engine/tests/armunit.c`
  (41 checks) and against the Unicorn engine on random instructions by `engine/tests/armdiff.py` (19,830 compared, 0
  differ, with and without the fast path).
* `engine/shim/`: what x49gp expected of QEMU, written for this project: the 4 KB page map, the machine's clock and
  timers, the CPU module's save and restore, file maps, the keys, the sound and infrared-printer decoders, and the
  page's exports (`web50.c`).
* `engine/x49gp/`: x49gp's Samsung S3C2410 peripherals (GPL v2), unchanged except where marked `CryptSecure port`.
  Every changed file and every change, from a comparison with x49gp's source:

## Faults fixed in x49gp

| File | Fault | Fix |
|---|---|---|
| `s3c2410_intc.c` | Clearing SRCPND re-evaluated the interrupt lines only for a level interrupt still asserted, so a cleared edge interrupt kept FIQ up and its handler ran again at once: the 50g's beep, which counts timer 2's cycles in its FIQ handler, lasted one cycle | The lines are re-evaluated on every write |
| `s3c2410_intc.c` | FIQ ignored INTMSK | INTMSK masks FIQ too, as on the S3C2410 |
| `s3c2410_intc.c` | `1 << 31` overflowed a signed int (found by UndefinedBehaviorSanitizer) | The masks are `1u << n` throughout |
| `s3c2410_timer.c` | A timer's period was TCNTB ticks | TCNTB+1 ticks: the count runs down to 0 inclusive (Linux's Samsung PWM driver, `samsung_set_periodic()`, loads TCNTB with the ticks per period less one) |
| `s3c2410_watchdog.c` | The interval, in PCLK cycles, was taken as microseconds, so the watchdog ran 18.75 times too slow at 75 MHz; the firmware times infrared printing with it | Counted in nanoseconds of the emulated clock |
| `s3c2410_watchdog.c` | WTCNT read back a stale value | WTCNT reads as it is now |
| `s3c2410_watchdog.c` | Writing WTCON restarted the count | The count keeps running |
| `s3c2410_spi.c` | A transfer finished at once | It takes as long as on the S3C2410: 8 bits at PCLK / 2 / (SPPRE + 1), the interrupt at the end |
| `sram.c` | The mirror above the SRAM was mapped as separate memory | The mirror is the same memory |

## Changes for the browser

| File | Change |
|---|---|
| `s3c2410_lcd.c` | The display goes to a framebuffer the page draws (16 grey levels) and to the annunciators, in place of GTK |
| `s3c2410_rtc.c` | The RTC reads the machine's emulated clock (it starts at the computer's time); WebAssembly has no time zone, so the page gives its offset |
| `s3c2410_power.c` | The machine's clock follows the firmware's clock settings (75 MHz busy, 12 MHz idle) |
| `flash.c`, `sram.c`, `s3c2410_sram.c` | Files are mapped through `shim_mmap`, `shim_msync` and `shim_munmap`, as WebAssembly has no mmap |
| `module.c` | The physical memory is reserved through `shim_mmap`; QEMU's dirty-page tracking is not used |

## Timing: the cycle model

The machine's clock is built on the processor's cycles (`engine/arm.c`): an instruction 1 cycle, a taken branch 2 more
(ARM's ARM9TDMI timing gives a branch 3 cycles), and a data access 6.8 more, fitted to the HP 50g running the HP
Museum's N-Queens benchmark in 90.3 s. With it the firmware's own clock and the page's Real speed agree with a real
50g on that benchmark (`tests/speed50.js`).

## Known differences

* HP's BUZZER test screen labels its key tone "120MS"; here it sounds for 61 ms, timed by timer 4 as the boot loader
  sets it. No fault in the emulation explains it; it has not been compared with a real 50g.
* x49gp prints messages about registers it does not model to the console; they change nothing.
