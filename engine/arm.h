/* arm.h: an ARM920T (ARMv4T) interpreter for the HP 50g, written for WebAssembly.
   CryptSecure (Opey's IT), GPL-2.0-or-later, as x49gp, whose S3C2410 peripherals it runs with.
   It replaces QEMU's code generator, which cannot run in a browser. */
#ifndef ARM_H
#define ARM_H
#include <stdint.h>

/* processor modes */
enum { M_USR = 0x10, M_FIQ = 0x11, M_IRQ = 0x12, M_SVC = 0x13, M_ABT = 0x17, M_UND = 0x1b, M_SYS = 0x1f };

typedef struct ARMState {
    uint32_t r[16];            /* the registers of the current mode */
    uint32_t N, Z, C, V;       /* the flags, each 0 or 1 */
    uint32_t cpsr_ctl;         /* I, F, T and mode bits of the CPSR (the flags live above) */
    uint32_t spsr;             /* the current mode's SPSR */
    /* banked registers, saved when the mode changes */
    uint32_t usr_r8_12[5], fiq_r8_12[5];
    uint32_t r13[6], r14[6], spsrs[6];   /* indexed by bank: usr/sys, fiq, irq, svc, abt, und */
    /* CP15 */
    uint32_t cp15_ctrl, cp15_ttb, cp15_dac, cp15_fsr, cp15_far, cp15_pid;
    /* pending interrupt lines and halt (wait for interrupt) */
    int irq_line, fiq_line, halted;
    /* set by the machine to end arm_run after the current instruction (a timer moved earlier, a power change) */
    int exit_req;
    /* for the shim: instructions executed, and the processor's clock cycles in fifths (ARM_CYCLE_UNITS), which the
       machine's clock is built on. The cycle model (arm.c, cycle costs): an instruction 1 cycle, a taken branch 2 more
       (ARM9TDMI: a branch takes 3), a data access 6.8 more (fitted to HP 50g timings: tests/speed50.js) */
    uint64_t steps, cycles;
    uint64_t taken, memops;   /* taken branches (any write of r15) and data accesses */
} ARMState;

/* memory through the shim: physical addresses */
#define ARM_CYCLE_UNITS 5          /* cycles are counted in fifths of a cycle */

typedef struct ARMBus {
    uint32_t (*read)(void *opaque, uint32_t paddr, int size);            /* size 1, 2 or 4 */
    void (*write)(void *opaque, uint32_t paddr, uint32_t value, int size);
    void *opaque;
    /* optional: the host memory of the 4 KB physical page at paddr when it is plain memory, for reading (RAM and
       flash) or writing (RAM only); NULL for a device or for flash writes. The core then reads and writes such pages
       directly, after the MMU has allowed the access once (arm.c, the fast path). */
    uint8_t *(*host_page)(void *opaque, uint32_t paddr, int write);
} ARMBus;

void arm_reset(ARMState *s);
/* runs instructions until `cycles` cycle units (fifths of a processor cycle) have passed (at least one instruction); returns the number of
   instructions run (stops early when halted or asked to) */
int arm_run(ARMState *s, ARMBus *bus, int64_t cycles);
/* runs n instructions, whatever they cost (for the tests); returns the number run */
int arm_steps(ARMState *s, ARMBus *bus, int n);
void arm_set_irq(ARMState *s, int level);
void arm_set_fiq(ARMState *s, int level);
uint32_t arm_get_cpsr(const ARMState *s);
void arm_set_cpsr(ARMState *s, uint32_t v);   /* switches the register bank when the mode changes */
void arm_tlb_flush(ARMState *s);
#endif
