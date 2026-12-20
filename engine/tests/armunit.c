/* armunit.c: what a reference emulator cannot check, against the ARM Architecture Reference Manual (ARMv4T) and the
   ARM920T TRM: unaligned access, exceptions and their returns, banked registers, the MMU's page walk, domains,
   permissions and fault codes, CP15, Thumb BL, BX, POP {PC}, LDM with ^, wait for interrupt.
   gcc -O2 -o /tmp/armunit tests/armunit.c arm.c && /tmp/armunit      (exit 1 on any failure) */
#include "../arm.h"
#include <stdio.h>
#include <string.h>
#define MEMSZ (8u << 20)
static unsigned char M[MEMSZ];        /* physical memory: 8 MB from address 0 */
static uint32_t rd_(void *o, uint32_t a, int n) { (void)o; uint32_t v = 0; if ((uint64_t)a + n <= MEMSZ) memcpy(&v, M + a, n); return v; }
static void wr_(void *o, uint32_t a, uint32_t v, int n) { (void)o; if ((uint64_t)a + n <= MEMSZ) memcpy(M + a, &v, n); }
/* -DFAST: the core's fast path to plain memory too (arm.c); the tests must pass both ways */
#ifdef FAST
static uint8_t *hp_(void *o, uint32_t a, int w) { (void)o; (void)w; a &= ~0xfffu; return (uint64_t)a + 0x1000 <= MEMSZ ? M + a : NULL; }
static ARMBus B = { rd_, wr_, 0, hp_ };
#else
static ARMBus B = { rd_, wr_, 0, NULL };
#endif
static ARMState S;
static int pass, fail;
#define CHECK(what, cond) do { if (cond) pass++; else { fail++; printf("FAIL %s\n", what); } } while (0)
static void w32(uint32_t a, uint32_t v) { memcpy(M + a, &v, 4); }
static void w16(uint32_t a, uint32_t v) { memcpy(M + a, &v, 2); }
static uint32_t r32(uint32_t a) { uint32_t v; memcpy(&v, M + a, 4); return v; }
static void fresh(uint32_t pc) { memset(M, 0, MEMSZ); arm_reset(&S); S.r[15] = pc; }
static int mode(void) { return arm_get_cpsr(&S) & 0x1f; }

int main(void)
{
    /* ------------------------------------------------ unaligned LDR rotates, STR aligns (ARM ARM A4.1.23, A4.1.99) */
    fresh(0x1000);
    w32(0x2000, 0x44332211);
    S.r[1] = 0x2001; w32(0x1000, 0xe5910000);              /* LDR r0, [r1] */
    arm_steps(&S, &B, 1);
    CHECK("LDR from address+1 is the aligned word rotated right by 8", S.r[0] == 0x11443322);
    S.r[15] = 0x1004; S.r[1] = 0x2003; w32(0x1004, 0xe5910000);
    arm_steps(&S, &B, 1);
    CHECK("LDR from address+3 rotates by 24", S.r[0] == 0x33221144);
    S.r[15] = 0x1008; S.r[1] = 0x2006; S.r[2] = 0xaabbccdd; w32(0x1008, 0xe5812000);   /* STR r2, [r1] */
    arm_steps(&S, &B, 1);
    CHECK("STR to address+2 writes the aligned word", r32(0x2004) == 0xaabbccdd);

    /* ------------------------------------------------ SWI: mode, LR, SPSR, vector, and MOVS PC, LR back */
    fresh(0x1000);
    arm_set_cpsr(&S, 0x10 | 0x20000000);                 /* USR, C set, interrupts enabled */
    S.r[13] = 0x5555; S.r[14] = 0x6666;
    w32(0x1000, 0xef000012);                              /* SWI 0x12 */
    w32(0x0008, 0xe1b0f00e);                              /* MOVS pc, lr */
    arm_steps(&S, &B, 1);
    CHECK("SWI enters SVC mode", mode() == 0x13);
    CHECK("SWI sets I", arm_get_cpsr(&S) & 0x80);
    CHECK("SWI: LR is the next instruction", S.r[14] == 0x1004);
    CHECK("SWI: SPSR is the old CPSR", S.spsr == (0x10 | 0x20000000u));
    CHECK("SWI: PC is the vector", S.r[15] == 0x08);
    CHECK("SWI: SVC has its own SP", S.r[13] != 0x5555);
    arm_steps(&S, &B, 1);
    CHECK("MOVS pc, lr returns to USR", mode() == 0x10 && S.r[15] == 0x1004);
    CHECK("... with the user SP and LR back", S.r[13] == 0x5555 && S.r[14] == 0x6666);
    CHECK("... and the flags restored", (arm_get_cpsr(&S) >> 28) == 2);

    /* ------------------------------------------------ high vectors (CP15 c1 bit 13) */
    fresh(0x1000);
    S.cp15_ctrl |= 1u << 13;
    w32(0x1000, 0xef000000);
    arm_steps(&S, &B, 1);
    CHECK("with the V bit, SWI goes to 0xffff0008", S.r[15] == 0xffff0008u);

    /* ------------------------------------------------ undefined instruction */
    fresh(0x1000);
    w32(0x1000, 0xe7f000f0);                              /* permanently undefined */
    arm_steps(&S, &B, 1);
    CHECK("UND enters UND mode at 0x04 with LR = next", mode() == 0x1b && S.r[15] == 0x04 && S.r[14] == 0x1004);
    fresh(0x1000);
    w32(0x1000, 0xee111f10);                              /* MRC p15? no: MRC p15 is cp 15; this is c1 via cp15 */
    arm_set_cpsr(&S, 0x10);
    w32(0x1000, 0xee110f10);                              /* MRC p15, 0, r0, c1, c0, 0 in USR mode */
    arm_steps(&S, &B, 1);
    CHECK("CP15 from user mode is undefined", mode() == 0x1b);

    /* ------------------------------------------------ IRQ and FIQ: entry, LR, banked r8-r12 for FIQ, return */
    /* an exception's entry and the first instruction of its handler run in one step */
    fresh(0x1000);
    arm_set_cpsr(&S, 0x13);                               /* SVC, interrupts enabled */
    w32(0x1000, 0xe1a00000);                              /* NOP */
    w32(0x0018, 0xea000038);                              /* B 0x100 */
    w32(0x0100, 0xe25ef004);                              /* SUBS pc, lr, #4 */
    arm_set_irq(&S, 1);
    arm_steps(&S, &B, 1);
    CHECK("IRQ: IRQ mode, at the handler", mode() == 0x12 && S.r[15] == 0x100);
    CHECK("IRQ: LR_irq is the interrupted instruction + 4", S.r[14] == 0x1004);
    CHECK("IRQ: I set, F unchanged, SPSR the old CPSR", (arm_get_cpsr(&S) & 0xc0) == 0x80 && (S.spsr & 0x1f) == 0x13);
    arm_set_irq(&S, 0);
    arm_steps(&S, &B, 1);
    CHECK("SUBS pc, lr, #4 resumes the interrupted instruction in SVC", S.r[15] == 0x1000 && mode() == 0x13);
    fresh(0x1000);
    arm_set_cpsr(&S, 0x13);
    for (int i = 8; i < 13; i++) S.r[i] = 0xa00 + i;
    w32(0x001c, 0xe3a08077);                              /* MOV r8, #0x77 (in the FIQ handler) */
    arm_set_fiq(&S, 1);
    arm_steps(&S, &B, 2);                                   /* enter FIQ, run the handler's MOV */
    CHECK("FIQ: mode FIQ, I and F set", mode() == 0x11 && (arm_get_cpsr(&S) & 0xc0) == 0xc0);
    CHECK("FIQ: r8 is FIQ's own", S.r[8] == 0x77);
    arm_set_fiq(&S, 0);
    arm_set_cpsr(&S, 0x13);
    CHECK("back in SVC, r8-r12 are SVC's again", S.r[8] == 0xa08 && S.r[12] == 0xa0c);

    /* ------------------------------------------------ wait for interrupt (MCR p15, 0, r0, c7, c0, 4) */
    fresh(0x1000);
    arm_set_cpsr(&S, 0x13);
    w32(0x1000, 0xee070f90);
    int n = arm_steps(&S, &B, 10);
    CHECK("wait for interrupt halts", S.halted && n == 1 && S.r[15] == 0x1004);
    arm_set_irq(&S, 1);
    arm_steps(&S, &B, 1);
    CHECK("an IRQ wakes it", !S.halted && mode() == 0x12 && S.r[14] == 0x1008);

    /* ------------------------------------------------ LDM with ^ and no PC: user registers */
    fresh(0x1000);
    arm_set_cpsr(&S, 0x10); S.r[13] = 0x1111; S.r[14] = 0x2222;
    arm_set_cpsr(&S, 0x13); S.r[13] = 0x3000;
    w32(0x3000, 0xaaaa); w32(0x3004, 0xbbbb);
    w32(0x1000, 0xe8dd6000);                              /* LDMIA sp, {sp, lr}^ */
    arm_steps(&S, &B, 1);
    CHECK("LDM ^ loads the user SP and LR, not SVC's", S.r[13] == 0x3000);
    arm_set_cpsr(&S, 0x1f);
    CHECK("... user SP and LR are the loaded values", S.r[13] == 0xaaaa && S.r[14] == 0xbbbb);

    /* ------------------------------------------------ Thumb: BX in, BL, POP {PC} stays in Thumb (ARMv4T), BX out */
    fresh(0x1000);
    arm_set_cpsr(&S, 0x13);
    S.r[13] = 0x6000;
    S.r[0] = 0x2001; w32(0x1000, 0xe12fff10);             /* BX r0 -> Thumb at 0x2000 */
    w16(0x2000, 0xf000); w16(0x2002, 0xf804);             /* BL +8 -> 0x200c */
    w16(0x200c, 0xb500);                                   /* PUSH {lr} */
    w16(0x200e, 0xbd00);                                   /* POP {pc} */
    arm_steps(&S, &B, 1);
    CHECK("BX r0 with bit 0 enters Thumb", (arm_get_cpsr(&S) & 0x20) && S.r[15] == 0x2000);
    arm_steps(&S, &B, 2);
    CHECK("BL: target and LR (return address | 1)", S.r[15] == 0x200c && S.r[14] == 0x2005);
    arm_steps(&S, &B, 2);
    CHECK("POP {pc} returns to 0x2004 and stays in Thumb", S.r[15] == 0x2004 && (arm_get_cpsr(&S) & 0x20));
    S.r[1] = 0x3000; w16(0x2004, 0x4708);                 /* BX r1 -> ARM */
    arm_steps(&S, &B, 1);
    CHECK("BX to an even address leaves Thumb", !(arm_get_cpsr(&S) & 0x20) && S.r[15] == 0x3000);
    fresh(0x2000);
    arm_set_cpsr(&S, 0x33);
    w16(0x2000, 0xdf05);                                   /* SWI 5 in Thumb */
    arm_steps(&S, &B, 1);
    CHECK("Thumb SWI: ARM state, LR = next Thumb instruction", !(arm_get_cpsr(&S) & 0x20) && S.r[14] == 0x2002 && (S.spsr & 0x20));

    /* ------------------------------------------------ the MMU */
    /* page table at 0x100000: VA 0x00000000 section -> PA 0, manager; VA 0x00400000 coarse, domain 2 -> L2 at 0x104000:
       VA 0x00400000 small page -> PA 0x200000, AP 2 (user read-only); VA 0x00401000 -> fault.
       VA 0x00500000 section, domain 1 (no access); VA 0x00600000 section, AP 1 (privileged only), domain 2 client. */
    fresh(0x1000);
    arm_set_cpsr(&S, 0x13);
    w32(0x100000 + (0x000 << 2), 0x00000000 | (3 << 10) | 2);
    w32(0x100000 + (0x004 << 2), 0x00104000 | (2 << 5) | 1);            /* coarse table, domain 2 (client) */
    w32(0x104000 + (0x00 << 2), 0x00200000 | (0xaa << 4) | 2);           /* AP 2 in all four subpages */
    w32(0x104000 + (0x01 << 2), 0);
    w32(0x100000 + (0x005 << 2), 0x00500000 | (1 << 5) | (3 << 10) | 2);
    w32(0x100000 + (0x006 << 2), 0x00600000 | (2 << 5) | (1 << 10) | 2);
    w32(0x200010, 0xcafe0001);
    S.cp15_ttb = 0x100000;
    S.cp15_dac = 3 | (0 << 2) | (1 << 4);                 /* domain 0 manager, 1 no access, 2 client */
    S.cp15_ctrl |= 1;                                      /* MMU on */
    arm_tlb_flush(&S);
    S.r[1] = 0x00400010; w32(0x1000, 0xe5910000);         /* LDR r0, [r1] */
    arm_steps(&S, &B, 1);
    CHECK("MMU: small page maps VA 0x400010 to PA 0x200010", S.r[0] == 0xcafe0001);
    S.r[15] = 0x1004; S.r[1] = 0x00401000; w32(0x1004, 0xe5910000);
    arm_steps(&S, &B, 1);
    CHECK("MMU: an empty L2 entry is a page translation fault (FSR 7, FAR = VA)", mode() == 0x17 && (S.cp15_fsr & 15) == 7 && S.cp15_far == 0x00401000);
    CHECK("data abort: LR = aborted instruction + 8, vector 0x10", S.r[14] == 0x100c && S.r[15] == 0x10);
    arm_set_cpsr(&S, 0x13);
    S.r[15] = 0x1008; S.r[1] = 0x00500000; w32(0x1008, 0xe5910000);
    arm_steps(&S, &B, 1);
    CHECK("MMU: domain with no access is a section domain fault (FSR 9, domain 1)", (S.cp15_fsr & 15) == 9 && ((S.cp15_fsr >> 4) & 15) == 1);
    arm_set_cpsr(&S, 0x13);
    S.r[15] = 0x100c; S.r[1] = 0x00600000; w32(0x100c, 0xe5910000);
    arm_steps(&S, &B, 1);
    CHECK("MMU: AP 1 reads in SVC", mode() == 0x13);
    w32(0x1010, 0xe5910000); S.r[15] = 0x1010;
    arm_set_cpsr(&S, 0x10);
    arm_steps(&S, &B, 1);
    CHECK("MMU: AP 1 from USR is a section permission fault (FSR 13)", mode() == 0x17 && (S.cp15_fsr & 15) == 13);
    arm_set_cpsr(&S, 0x10);
    S.r[15] = 0x1014; S.r[1] = 0x00400010; S.r[0] = 5; w32(0x1014, 0xe5810000);   /* STR r0, [r1] from USR: AP 2 */
    arm_steps(&S, &B, 1);
    CHECK("MMU: user write to AP 2 is a page permission fault (FSR 15)", mode() == 0x17 && (S.cp15_fsr & 15) == 15);
    arm_set_cpsr(&S, 0x13);
    S.r[15] = 0x00401000;
    arm_steps(&S, &B, 1);
    CHECK("prefetch abort: unmapped code, LR = address + 4, vector 0x0c", mode() == 0x17 && S.r[15] == 0x0c && S.r[14] == 0x00401004);
    /* CP15 reads */
    fresh(0x1000);
    w32(0x1000, 0xee100f10);                              /* MRC p15, 0, r0, c0, c0, 0 */
    arm_steps(&S, &B, 1);
    CHECK("CP15 c0: ARM920T ID", S.r[0] == 0x41129200);
    S.r[1] = 0x00104000; w32(0x1004, 0xee021f10);         /* MCR p15, 0, r1, c2, c0, 0 */
    arm_steps(&S, &B, 1);
    CHECK("CP15 c2: TTB written", S.cp15_ttb == 0x00104000);

    printf("%d passed, %d failed\n", pass, fail);
    return fail ? 1 : 0;
}
