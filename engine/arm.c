/* arm.c: an ARM920T (ARMv4T: ARM and Thumb) interpreter for the HP 50g, written for WebAssembly.
   CryptSecure (Opey's IT), GPL-2.0-or-later. The MMU (CP15 with section, coarse and fine page tables, domains and
   access permissions), the exceptions and the banked registers follow the ARM Architecture Reference Manual (ARMv4T)
   and the ARM920T Technical Reference Manual. Checked instruction by instruction against Unicorn (tests/armdiff.py). */
#include "arm.h"
#include <string.h>

#define CPSR_T 0x20u
#define CPSR_F 0x40u
#define CPSR_I 0x80u

static int bank_of(uint32_t mode)
{
    switch (mode & 0x1f) {
    case M_FIQ: return 1;
    case M_IRQ: return 2;
    case M_SVC: return 3;
    case M_ABT: return 4;
    case M_UND: return 5;
    default: return 0;   /* USR and SYS share their registers */
    }
}

uint32_t arm_get_cpsr(const ARMState *s)
{
    return (s->N << 31) | (s->Z << 30) | (s->C << 29) | (s->V << 28) | s->cpsr_ctl;
}

static void switch_bank(ARMState *s, uint32_t from, uint32_t to)
{
    int a = bank_of(from), b = bank_of(to);
    if (a == b)
        return;
    s->r13[a] = s->r[13]; s->r14[a] = s->r[14]; s->spsrs[a] = s->spsr;
    if (a == 1) { memcpy(s->fiq_r8_12, &s->r[8], 20); memcpy(&s->r[8], s->usr_r8_12, 20); }
    if (b == 1) { memcpy(s->usr_r8_12, &s->r[8], 20); memcpy(&s->r[8], s->fiq_r8_12, 20); }
    s->r[13] = s->r13[b]; s->r[14] = s->r14[b]; s->spsr = s->spsrs[b];
}

void arm_set_cpsr(ARMState *s, uint32_t v)
{
    uint32_t old = s->cpsr_ctl & 0x1f, nm = v & 0x1f;
    if (nm != old)
        switch_bank(s, old, nm);
    s->N = v >> 31; s->Z = (v >> 30) & 1; s->C = (v >> 29) & 1; s->V = (v >> 28) & 1;
    s->cpsr_ctl = v & 0xff;
}

/* ---------------------------------------------------------------- the MMU */
#define TLB_N 1024
typedef struct { uint32_t vpage, ppage, perm; } TLBE;   /* perm bits: 1 priv read, 2 priv write, 4 user read, 8 user write */
static TLBE tlb[TLB_N];
static int tlb_valid[TLB_N];

/* the fast path: for each virtual 4 KB page, for privileged and user accesses, the host memory behind it, filled
   only after translate() has allowed the access (so the MMU's checks still apply) and only for plain memory (a device
   always goes through the bus). Cleared with the TLB, so a change to the page tables, the domains, the control
   register or the FCSE PID is seen. Memory written through it is the same memory, so code and data stay coherent. */
#define FAST_N 1024
typedef struct { uint32_t tag; uint8_t *host; } FastE;     /* tag: virtual page + 1 (0 is empty) */
static FastE fast_r[2][FAST_N], fast_w[2][FAST_N];

void arm_tlb_flush(ARMState *s) { (void)s; memset(tlb_valid, 0, sizeof tlb_valid); memset(fast_r, 0, sizeof fast_r); memset(fast_w, 0, sizeof fast_w); }

enum { ACC_READ = 0, ACC_WRITE = 1, ACC_FETCH = 2 };
static int mem_abort;      /* set by a faulting access; the instruction then takes the abort */

static uint32_t ap_perm(const ARMState *s, uint32_t ap)
{
    int S = (s->cp15_ctrl >> 8) & 1, R = (s->cp15_ctrl >> 9) & 1;
    switch (ap) {
    case 0: return S ? 1 : (R ? 5 : 0);
    case 1: return 3;
    case 2: return 7;
    default: return 15;
    }
}

/* virtual to physical; on a fault sets FSR/FAR (data accesses) and returns with *fault set */
static uint32_t translate(ARMState *s, ARMBus *bus, uint32_t va, int acc, int user, int *fault)
{
    *fault = 0;
    if (va < 0x02000000u)
        va |= s->cp15_pid & 0xfe000000u;          /* FCSE */
    if (!(s->cp15_ctrl & 1))
        return va;
    uint32_t vp = va >> 10, slot = (va >> 12) & (TLB_N - 1);
    uint32_t need = acc == ACC_WRITE ? (user ? 8 : 2) : (user ? 4 : 1);
    if (tlb_valid[slot] && tlb[slot].vpage == (vp >> 2) && (tlb[slot].perm & need))
        return tlb[slot].ppage | (va & 0xfff);
    /* the page table walk */
    uint32_t l1 = bus->read(bus->opaque, (s->cp15_ttb & 0xffffc000u) | ((va >> 20) << 2), 4);
    uint32_t dom = (l1 >> 5) & 15, pa, ap, status, pagemask;
    int section = 0;
    switch (l1 & 3) {
    case 0:
        status = 5; dom = 0; goto fault;   /* section translation fault (domain not valid yet) */
    case 2:
        section = 1;
        pa = (l1 & 0xfff00000u) | (va & 0x000fffffu); ap = (l1 >> 10) & 3; pagemask = 0xfff00000u;
        break;
    default: {
        uint32_t l2a = (l1 & 3) == 1 ? ((l1 & 0xfffffc00u) | ((va >> 10) & 0x3fc)) : ((l1 & 0xfffff000u) | ((va >> 8) & 0xffc));
        uint32_t l2 = bus->read(bus->opaque, l2a, 4);
        switch (l2 & 3) {
        case 0: status = 7; goto fault;
        case 1: pa = (l2 & 0xffff0000u) | (va & 0xffffu); ap = (l2 >> (4 + 2 * ((va >> 14) & 3))) & 3; pagemask = 0xffff0000u; break;
        case 2: pa = (l2 & 0xfffff000u) | (va & 0xfffu); ap = (l2 >> (4 + 2 * ((va >> 10) & 3))) & 3; pagemask = 0xfffff000u; break;
        default: pa = (l2 & 0xfffffc00u) | (va & 0x3ffu); ap = (l2 >> 4) & 3; pagemask = 0xfffffc00u; break;
        }
    }
    }
    {
        uint32_t d = (s->cp15_dac >> (dom * 2)) & 3, perm;
        if (d == 0 || d == 2) { status = section ? 9 : 11; goto fault; }
        perm = d == 3 ? 15 : ap_perm(s, ap);
        if (!(perm & need)) { status = section ? 13 : 15; goto fault; }
        /* cache the translation when one permission covers the whole 4 KB page (sections, large and small pages) */
        if (pagemask != 0xfffffc00u) { tlb[slot].vpage = vp >> 2; tlb[slot].ppage = pa & 0xfffff000u; tlb[slot].perm = perm; tlb_valid[slot] = 1; }
        return pa;
    }
fault:
    *fault = 1;
    if (acc != ACC_FETCH) { s->cp15_fsr = (dom << 4) | status; s->cp15_far = va; }
    return 0;
}

static int user_mode(const ARMState *s) { return (s->cpsr_ctl & 0x1f) == M_USR; }

static inline uint32_t host_get(const uint8_t *p, int size)
{
    if (size == 4) { uint32_t v; memcpy(&v, p, 4); return v; }
    if (size == 2) { uint16_t v; memcpy(&v, p, 2); return v; }
    return *p;
}
static inline void host_put(uint8_t *p, uint32_t v, int size)
{
    if (size == 4) memcpy(p, &v, 4);
    else if (size == 2) { uint16_t h = (uint16_t)v; memcpy(p, &h, 2); }
    else *p = (uint8_t)v;
}
static inline uint32_t mrd(ARMState *s, ARMBus *bus, uint32_t va, int size, int user)
{
    s->memops++;
    uint32_t vpg = va >> 12, off = va & 0xfff;
    FastE *e = &fast_r[user][vpg & (FAST_N - 1)];
    if (e->tag == vpg + 1 && off + size <= 0x1000) return host_get(e->host + off, size);
    int f;
    uint32_t pa = translate(s, bus, va, ACC_READ, user, &f);
    if (f) { mem_abort = 1; return 0; }
    if (bus->host_page) { uint8_t *h = bus->host_page(bus->opaque, pa, 0); if (h) { e->tag = vpg + 1; e->host = h; } }
    return bus->read(bus->opaque, pa, size);
}
static inline void mwr(ARMState *s, ARMBus *bus, uint32_t va, uint32_t v, int size, int user)
{
    s->memops++;
    uint32_t vpg = va >> 12, off = va & 0xfff;
    FastE *e = &fast_w[user][vpg & (FAST_N - 1)];
    if (e->tag == vpg + 1 && off + size <= 0x1000) { host_put(e->host + off, v, size); return; }
    int f;
    uint32_t pa = translate(s, bus, va, ACC_WRITE, user, &f);
    if (f) { mem_abort = 1; return; }
    if (bus->host_page) { uint8_t *h = bus->host_page(bus->opaque, pa, 1); if (h) { e->tag = vpg + 1; e->host = h; } }
    bus->write(bus->opaque, pa, v, size);
}

/* ---------------------------------------------------------------- exceptions */
enum { EX_RESET, EX_UND, EX_SWI, EX_PABT, EX_DABT, EX_IRQ, EX_FIQ };

static void take_exception(ARMState *s, int ex, uint32_t lr)
{
    static const uint32_t mode[] = { M_SVC, M_UND, M_SVC, M_ABT, M_ABT, M_IRQ, M_FIQ };
    static const uint32_t vec[] = { 0x00, 0x04, 0x08, 0x0c, 0x10, 0x18, 0x1c };
    uint32_t old = arm_get_cpsr(s);
    uint32_t nc = (old & ~(0x1fu | CPSR_T)) | mode[ex] | CPSR_I;
    if (ex == EX_FIQ || ex == EX_RESET) nc |= CPSR_F;
    arm_set_cpsr(s, nc);
    s->spsr = old;
    s->r[14] = lr;
    s->r[15] = ((s->cp15_ctrl >> 13) & 1 ? 0xffff0000u : 0) + vec[ex];
}

void arm_reset(ARMState *s)
{
    memset(s, 0, sizeof *s);
    s->cpsr_ctl = M_SVC | CPSR_I | CPSR_F;
    s->cp15_ctrl = 0x00000078u;      /* ARM920T reset value: MMU, caches off; bits 6:3 read as one */
    arm_tlb_flush(s);
}

void arm_set_irq(ARMState *s, int level) { s->irq_line = level; if (level) s->halted = 0; }
void arm_set_fiq(ARMState *s, int level) { s->fiq_line = level; if (level) s->halted = 0; }

/* ---------------------------------------------------------------- ARM helpers */
static inline uint32_t ror32(uint32_t v, unsigned n) { n &= 31; return n ? (v >> n) | (v << (32 - n)) : v; }

/* the shifter: returns the operand and sets *co to the shifter's carry out */
static inline uint32_t shift(uint32_t v, unsigned type, unsigned amt, int by_reg, uint32_t cin, uint32_t *co)
{
    *co = cin;
    switch (type) {
    case 0:   /* LSL */
        if (amt == 0) return v;
        if (amt < 32) { *co = (v >> (32 - amt)) & 1; return v << amt; }
        *co = amt == 32 ? (v & 1) : 0; return 0;
    case 1:   /* LSR */
        if (amt == 0) { if (by_reg) return v; amt = 32; }
        if (amt < 32) { *co = (v >> (amt - 1)) & 1; return v >> amt; }
        *co = amt == 32 ? (v >> 31) : 0; return 0;
    case 2:   /* ASR */
        if (amt == 0) { if (by_reg) return v; amt = 32; }
        if (amt < 32) { *co = (v >> (amt - 1)) & 1; return (uint32_t)((int32_t)v >> amt); }
        *co = v >> 31; return (v >> 31) ? 0xffffffffu : 0;
    default:  /* ROR, RRX */
        if (amt == 0) {
            if (by_reg) return v;
            *co = v & 1; return (cin << 31) | (v >> 1);
        }
        amt &= 31;
        if (amt == 0) { *co = v >> 31; return v; }
        *co = (v >> (amt - 1)) & 1; return ror32(v, amt);
    }
}

/* the condition codes: cond_tab[cond] has bit NZCV set when the condition holds for those flags (built once) */
static uint16_t cond_tab[16];
static void cond_init(void)
{
    for (unsigned c = 0; c < 16; c++) for (unsigned f = 0; f < 16; f++) {
        int N = f >> 3 & 1, Z = f >> 2 & 1, C = f >> 1 & 1, V = f & 1, r;
        switch (c) {
        case 0: r = Z; break; case 1: r = !Z; break; case 2: r = C; break; case 3: r = !C; break;
        case 4: r = N; break; case 5: r = !N; break; case 6: r = V; break; case 7: r = !V; break;
        case 8: r = C && !Z; break; case 9: r = !C || Z; break; case 10: r = N == V; break; case 11: r = N != V; break;
        case 12: r = !Z && N == V; break; case 13: r = Z || N != V; break; case 14: r = 1; break;
        default: r = 0;   /* NV: never, on ARMv4 */
        }
        if (r) cond_tab[c] |= 1u << f;
    }
}
static inline int cond_ok(const ARMState *s, unsigned c)
{
    return (cond_tab[c] >> ((s->N << 3) | (s->Z << 2) | (s->C << 1) | s->V)) & 1;
}

static inline void set_nz(ARMState *s, uint32_t r) { s->N = r >> 31; s->Z = r == 0; }

static uint32_t add_flags(ARMState *s, uint32_t a, uint32_t b, uint32_t c, int setf)
{
    uint64_t r64 = (uint64_t)a + b + c;
    uint32_t r = (uint32_t)r64;
    if (setf) { set_nz(s, r); s->C = (uint32_t)(r64 >> 32); s->V = ((~(a ^ b) & (a ^ r)) >> 31) & 1; }
    return r;
}

/* ---------------------------------------------------------------- one ARM instruction */
static int branched;        /* r15 was written: do not advance */

static void write_reg(ARMState *s, unsigned n, uint32_t v)
{
    if (n == 15) { s->r[15] = v; branched = 1; } else s->r[n] = v;
}

/* the user-mode register n, for LDM/STM with ^ */
static uint32_t *user_reg(ARMState *s, unsigned n)
{
    int b = bank_of(s->cpsr_ctl);
    if (n >= 8 && n <= 12 && b == 1) return &s->usr_r8_12[n - 8];
    if (n == 13 && b != 0) return &s->r13[0];
    if (n == 14 && b != 0) return &s->r14[0];
    return &s->r[n];
}

static void cp15_access(ARMState *s, uint32_t op, int load)
{
    unsigned crn = (op >> 16) & 15, rd = (op >> 12) & 15, crm = op & 15, op2 = (op >> 5) & 7;
    if (load) {   /* MRC */
        uint32_t v = 0;
        switch (crn) {
        case 0: v = op2 == 1 ? 0x0d172172u : 0x41129200u; break;   /* cache type, ID: ARM920T */
        case 1: v = s->cp15_ctrl; break;
        case 2: v = s->cp15_ttb; break;
        case 3: v = s->cp15_dac; break;
        case 5: v = s->cp15_fsr; break;
        case 6: v = s->cp15_far; break;
        case 13: v = s->cp15_pid; break;
        default: v = 0; break;
        }
        if (rd == 15) { s->N = v >> 31; s->Z = (v >> 30) & 1; s->C = (v >> 29) & 1; s->V = (v >> 28) & 1; }
        else s->r[rd] = v;
        return;
    }
    uint32_t v = s->r[rd];
    switch (crn) {
    case 1: s->cp15_ctrl = (v & 0xc000f387u) | 0x78u; arm_tlb_flush(s); break;
    case 2: s->cp15_ttb = v & 0xffffc000u; arm_tlb_flush(s); break;
    case 3: s->cp15_dac = v; arm_tlb_flush(s); break;
    case 5: s->cp15_fsr = v; break;
    case 6: s->cp15_far = v; break;
    case 7: if (crm == 0 && op2 == 4) s->halted = 1; break;    /* wait for interrupt */
    case 8: arm_tlb_flush(s); break;
    case 13: s->cp15_pid = v & 0xfe000000u; arm_tlb_flush(s); break;
    default: break;   /* caches, lockdown: nothing to model */
    }
}

static void exec_arm(ARMState *s, ARMBus *bus, uint32_t op, uint32_t pc)
{
    uint32_t *R = s->r;
    int user = user_mode(s);
    if (!cond_ok(s, op >> 28))
        return;
    unsigned b27_25 = (op >> 25) & 7;

    if (b27_25 == 0 || b27_25 == 1) {
        /* BX */
        if ((op & 0x0ffffff0u) == 0x012fff10u) {
            uint32_t t = R[op & 15];
            s->cpsr_ctl = (s->cpsr_ctl & ~CPSR_T) | ((t & 1) ? CPSR_T : 0);
            write_reg(s, 15, t & ~1u);
            return;
        }
        if (b27_25 == 0 && (op & 0x90) == 0x90) {
            unsigned b7_4 = (op >> 4) & 15;
            if (b7_4 == 9) {
                if ((op & 0x0fc00000u) == 0x00000000u) {   /* MUL, MLA */
                    unsigned rd = (op >> 16) & 15, rn = (op >> 12) & 15, rs = (op >> 8) & 15, rm = op & 15;
                    uint32_t r = R[rm] * R[rs];
                    if (op & (1u << 21)) r += R[rn];
                    if (op & (1u << 20)) set_nz(s, r);
                    R[rd] = r; return;
                }
                if ((op & 0x0f800000u) == 0x00800000u) {   /* UMULL, UMLAL, SMULL, SMLAL */
                    unsigned hi = (op >> 16) & 15, lo = (op >> 12) & 15, rs = (op >> 8) & 15, rm = op & 15;
                    uint64_t r;
                    if (op & (1u << 22)) r = (uint64_t)((int64_t)(int32_t)R[rm] * (int64_t)(int32_t)R[rs]);
                    else r = (uint64_t)R[rm] * R[rs];
                    if (op & (1u << 21)) r += ((uint64_t)R[hi] << 32) | R[lo];
                    R[lo] = (uint32_t)r; R[hi] = (uint32_t)(r >> 32);
                    if (op & (1u << 20)) { s->N = (uint32_t)(r >> 63); s->Z = r == 0; }
                    return;
                }
                if ((op & 0x0fb00ff0u) == 0x01000090u) {   /* SWP, SWPB */
                    unsigned rn = (op >> 16) & 15, rd = (op >> 12) & 15, rm = op & 15;
                    int byte = (op >> 22) & 1;
                    uint32_t a = R[rn], v = R[rm];
                    uint32_t t = mrd(s, bus, a & (byte ? ~0u : ~3u), byte ? 1 : 4, user);
                    if (mem_abort) return;
                    if (!byte) t = ror32(t, (a & 3) * 8);
                    mwr(s, bus, a & (byte ? ~0u : ~3u), v, byte ? 1 : 4, user);
                    if (mem_abort) return;
                    R[rd] = t; return;
                }
            } else {
                /* LDRH, STRH, LDRSB, LDRSH */
                unsigned P = (op >> 24) & 1, U = (op >> 23) & 1, I = (op >> 22) & 1, W = (op >> 21) & 1, L = (op >> 20) & 1;
                unsigned rn = (op >> 16) & 15, rd = (op >> 12) & 15, sh = (op >> 5) & 3;
                uint32_t off = I ? (((op >> 4) & 0xf0) | (op & 15)) : R[op & 15];
                uint32_t base = R[rn], a = P ? (U ? base + off : base - off) : base;
                uint32_t wb = U ? base + off : base - off;
                if (L) {
                    uint32_t v;
                    if (sh == 1) { v = mrd(s, bus, a & ~1u, 2, user); }
                    else if (sh == 2) { v = mrd(s, bus, a, 1, user); v = (uint32_t)(int32_t)(int8_t)v; }
                    else { v = mrd(s, bus, a & ~1u, 2, user); v = (uint32_t)(int32_t)(int16_t)v; }
                    if (mem_abort) return;
                    if (!P || W) if (rn != rd) R[rn] = wb;
                    write_reg(s, rd, v);
                } else {
                    uint32_t v = rd == 15 ? pc + 12 : R[rd];
                    mwr(s, bus, a & ~1u, v & 0xffff, 2, user);
                    if (mem_abort) return;
                    if (!P || W) write_reg(s, rn, wb);
                }
                return;
            }
        }
        unsigned opc = (op >> 21) & 15, S = (op >> 20) & 1;
        /* MRS, MSR */
        if (!S && opc >= 8 && opc <= 11) {
            int spsr = (op >> 22) & 1;
            if (!(op & (1u << 21))) {   /* MRS */
                R[(op >> 12) & 15] = spsr ? s->spsr : arm_get_cpsr(s);
                return;
            }
            uint32_t v = b27_25 == 1 ? ror32(op & 0xff, ((op >> 8) & 15) * 2) : R[op & 15];
            uint32_t mask = 0;
            if (op & (1u << 16)) mask |= 0x000000ffu;
            if (op & (1u << 17)) mask |= 0x0000ff00u;
            if (op & (1u << 18)) mask |= 0x00ff0000u;
            if (op & (1u << 19)) mask |= 0xff000000u;
            if (spsr) { if (bank_of(s->cpsr_ctl)) s->spsr = (s->spsr & ~mask) | (v & mask); }
            else {
                if (user) mask &= 0xff000000u;
                arm_set_cpsr(s, (arm_get_cpsr(s) & ~mask) | (v & mask));
            }
            return;
        }
        /* data processing */
        unsigned rn = (op >> 16) & 15, rdn = (op >> 12) & 15;
        uint32_t op2, co = s->C;
        uint32_t a = R[rn];
        if (b27_25 == 1) {
            unsigned rot = ((op >> 8) & 15) * 2;
            op2 = ror32(op & 0xff, rot);
            if (rot) co = op2 >> 31;
        } else if (op & 0x10) {   /* shift by register */
            uint32_t m = R[op & 15]; if ((op & 15) == 15) m = pc + 12;
            if (rn == 15) a = pc + 12;
            op2 = shift(m, (op >> 5) & 3, R[(op >> 8) & 15] & 0xff, 1, s->C, &co);
        } else {
            op2 = shift(R[op & 15], (op >> 5) & 3, (op >> 7) & 31, 0, s->C, &co);
        }
        uint32_t r = 0; int write = 1, logical = 0;
        switch (opc) {
        case 0: r = a & op2; logical = 1; break;
        case 1: r = a ^ op2; logical = 1; break;
        case 2: r = add_flags(s, a, ~op2, 1, S && rdn != 15); break;
        case 3: r = add_flags(s, op2, ~a, 1, S && rdn != 15); break;
        case 4: r = add_flags(s, a, op2, 0, S && rdn != 15); break;
        case 5: r = add_flags(s, a, op2, s->C, S && rdn != 15); break;
        case 6: r = add_flags(s, a, ~op2, s->C, S && rdn != 15); break;
        case 7: r = add_flags(s, op2, ~a, s->C, S && rdn != 15); break;
        case 8: r = a & op2; logical = 1; write = 0; break;
        case 9: r = a ^ op2; logical = 1; write = 0; break;
        case 10: r = add_flags(s, a, ~op2, 1, 1); write = 0; break;
        case 11: r = add_flags(s, a, op2, 0, 1); write = 0; break;
        case 12: r = a | op2; logical = 1; break;
        case 13: r = op2; logical = 1; break;
        case 14: r = a & ~op2; logical = 1; break;
        default: r = ~op2; logical = 1; break;
        }
        if (S && logical && (rdn != 15 || !write)) { set_nz(s, r); s->C = co; }
        if (write) {
            if (rdn == 15 && S) {            /* return from exception: CPSR from SPSR */
                uint32_t sp = s->spsr;
                if (bank_of(s->cpsr_ctl)) arm_set_cpsr(s, sp);
                write_reg(s, 15, r & ((arm_get_cpsr(s) & CPSR_T) ? ~1u : ~3u));
            } else write_reg(s, rdn, r);
        }
        return;
    }
    if (b27_25 == 2 || b27_25 == 3) {
        if (b27_25 == 3 && (op & 0x10)) { take_exception(s, EX_UND, pc + 4); branched = 1; return; }
        /* LDR, STR, LDRB, STRB (T forms with user permissions) */
        unsigned P = (op >> 24) & 1, U = (op >> 23) & 1, B = (op >> 22) & 1, W = (op >> 21) & 1, L = (op >> 20) & 1;
        unsigned rn = (op >> 16) & 15, rdd = (op >> 12) & 15;
        uint32_t off, co;
        if (b27_25 == 2) off = op & 0xfff;
        else off = shift(R[op & 15], (op >> 5) & 3, (op >> 7) & 31, 0, s->C, &co);
        uint32_t base = R[rn], a = P ? (U ? base + off : base - off) : base;
        uint32_t wb = U ? base + off : base - off;
        int u = user || (!P && W);
        if (L) {
            uint32_t v;
            if (B) v = mrd(s, bus, a, 1, u);
            else { v = mrd(s, bus, a & ~3u, 4, u); v = ror32(v, (a & 3) * 8); }
            if (mem_abort) return;
            if ((!P || W) && rn != rdd) R[rn] = wb;
            if (rdd == 15) { v &= ~3u; }
            write_reg(s, rdd, v);
        } else {
            uint32_t v = rdd == 15 ? pc + 8 : R[rdd];
            if (B) mwr(s, bus, a, v & 0xff, 1, u);
            else mwr(s, bus, a & ~3u, v, 4, u);
            if (mem_abort) return;
            if (!P || W) write_reg(s, rn, wb);
        }
        return;
    }
    if (b27_25 == 4) {
        /* LDM, STM */
        unsigned P = (op >> 24) & 1, U = (op >> 23) & 1, S = (op >> 22) & 1, W = (op >> 21) & 1, L = (op >> 20) & 1;
        unsigned rn = (op >> 16) & 15, list = op & 0xffff, n = 0;
        for (unsigned i = 0; i < 16; i++) n += (list >> i) & 1;
        uint32_t base = R[rn], start, wb;
        if (U) { start = P ? base + 4 : base; wb = base + 4 * n; }
        else { start = P ? base - 4 * n : base - 4 * n + 4; wb = base - 4 * n; }
        if (n == 0) { /* unpredictable on ARMv4; as QEMU: transfer r15, base changes by 0x40 */ list = 0x8000; n = 1; wb = U ? base + 0x40 : base - 0x40; if (!U) start = P ? base - 0x40 : base - 0x3c; }
        uint32_t a = start & ~3u;
        int usr_bank = S && (!L || !(list & 0x8000));
        if (L) {
            uint32_t vals[16];
            for (unsigned i = 0; i < 16; i++) if (list & (1u << i)) { vals[i] = mrd(s, bus, a, 4, user); if (mem_abort) return; a += 4; }
            if (W) R[rn] = wb;
            for (unsigned i = 0; i < 16; i++) if (list & (1u << i)) {
                if (i == 15) {
                    if (S) { if (bank_of(s->cpsr_ctl)) arm_set_cpsr(s, s->spsr); write_reg(s, 15, vals[15] & ((arm_get_cpsr(s) & CPSR_T) ? ~1u : ~3u)); }
                    else write_reg(s, 15, vals[15] & ~3u);
                } else if (usr_bank) *user_reg(s, i) = vals[i];
                else R[i] = vals[i];
            }
        } else {
            int first = 1;
            for (unsigned i = 0; i < 16; i++) if (list & (1u << i)) {
                uint32_t v = i == 15 ? pc + 8 : (usr_bank ? *user_reg(s, i) : R[i]);
                if (i == rn && !first && W) v = wb;      /* base stored after write-back when not first */
                mwr(s, bus, a, v, 4, user); if (mem_abort) return; a += 4; first = 0;
            }
            if (W) R[rn] = wb;
        }
        return;
    }
    if (b27_25 == 5) {
        /* B, BL */
        int32_t off = (int32_t)(op << 8) >> 6;
        if (op & (1u << 24)) R[14] = pc + 4;
        write_reg(s, 15, pc + 8 + (uint32_t)off);
        return;
    }
    if (b27_25 == 7 && (op & (1u << 24))) {
        take_exception(s, EX_SWI, pc + 4); branched = 1; return;
    }
    if (b27_25 == 7 && (op & 0x10) && ((op >> 8) & 15) == 15) {
        /* MRC, MCR to CP15: privileged only */
        if (user) { take_exception(s, EX_UND, pc + 4); branched = 1; return; }
        cp15_access(s, op, (op >> 20) & 1);
        return;
    }
    /* any other coprocessor, or CDP/LDC/STC: undefined on this machine */
    take_exception(s, EX_UND, pc + 4); branched = 1;
}

/* ---------------------------------------------------------------- one Thumb instruction */
static void exec_thumb(ARMState *s, ARMBus *bus, uint32_t op, uint32_t pc)
{
    uint32_t *R = s->r;
    int user = user_mode(s);
    uint32_t co;
    switch (op >> 13) {
    case 0:
        if (((op >> 11) & 3) != 3) {     /* LSL, LSR, ASR by immediate */
            unsigned type = (op >> 11) & 3, amt = (op >> 6) & 31, rs = (op >> 3) & 7, rd = op & 7;
            uint32_t r = shift(R[rs], type, amt, 0, s->C, &co);
            R[rd] = r; set_nz(s, r); s->C = co;
        } else {                          /* ADD, SUB register or 3-bit immediate */
            unsigned rd = op & 7, rs = (op >> 3) & 7;
            uint32_t b = (op & (1u << 10)) ? (op >> 6) & 7 : R[(op >> 6) & 7];
            R[rd] = (op & (1u << 9)) ? add_flags(s, R[rs], ~b, 1, 1) : add_flags(s, R[rs], b, 0, 1);
        }
        return;
    case 1: {                             /* MOV, CMP, ADD, SUB with an 8-bit immediate */
        unsigned rd = (op >> 8) & 7; uint32_t imm = op & 0xff;
        switch ((op >> 11) & 3) {
        case 0: R[rd] = imm; set_nz(s, imm); break;
        case 1: add_flags(s, R[rd], ~imm, 1, 1); break;
        case 2: R[rd] = add_flags(s, R[rd], imm, 0, 1); break;
        default: R[rd] = add_flags(s, R[rd], ~imm, 1, 1); break;
        }
        return;
    }
    case 2:
        if ((op >> 10) == 0x10) {         /* ALU operations */
            unsigned rd = op & 7, rs = (op >> 3) & 7; uint32_t a = R[rd], b = R[rs], r;
            switch ((op >> 6) & 15) {
            case 0: r = a & b; R[rd] = r; set_nz(s, r); break;
            case 1: r = a ^ b; R[rd] = r; set_nz(s, r); break;
            case 2: r = shift(a, 0, b & 0xff, 1, s->C, &co); R[rd] = r; set_nz(s, r); s->C = co; break;
            case 3: r = shift(a, 1, b & 0xff, 1, s->C, &co); R[rd] = r; set_nz(s, r); s->C = co; break;
            case 4: r = shift(a, 2, b & 0xff, 1, s->C, &co); R[rd] = r; set_nz(s, r); s->C = co; break;
            case 5: R[rd] = add_flags(s, a, b, s->C, 1); break;
            case 6: R[rd] = add_flags(s, a, ~b, s->C, 1); break;
            case 7: r = shift(a, 3, b & 0xff, 1, s->C, &co); R[rd] = r; set_nz(s, r); s->C = co; break;
            case 8: set_nz(s, a & b); break;
            case 9: R[rd] = add_flags(s, 0, ~b, 1, 1); break;
            case 10: add_flags(s, a, ~b, 1, 1); break;
            case 11: add_flags(s, a, b, 0, 1); break;
            case 12: r = a | b; R[rd] = r; set_nz(s, r); break;
            case 13: r = a * b; R[rd] = r; set_nz(s, r); break;
            case 14: r = a & ~b; R[rd] = r; set_nz(s, r); break;
            default: r = ~b; R[rd] = r; set_nz(s, r); break;
            }
            return;
        }
        if ((op >> 10) == 0x11) {         /* hi register operations, BX */
            unsigned rd = (op & 7) | ((op >> 4) & 8), rs = (op >> 3) & 15;
            uint32_t b = rs == 15 ? pc + 4 : R[rs];
            switch ((op >> 8) & 3) {
            case 0: { uint32_t a = rd == 15 ? pc + 4 : R[rd]; uint32_t r = a + b; if (rd == 15) write_reg(s, 15, r & ~1u); else R[rd] = r; break; }
            case 1: { uint32_t a = rd == 15 ? pc + 4 : R[rd]; add_flags(s, a, ~b, 1, 1); break; }
            case 2: if (rd == 15) write_reg(s, 15, b & ~1u); else R[rd] = b; break;
            default:
                s->cpsr_ctl = (s->cpsr_ctl & ~CPSR_T) | ((b & 1) ? CPSR_T : 0);
                write_reg(s, 15, b & ((b & 1) ? ~1u : ~3u));
                break;
            }
            return;
        }
        if ((op >> 11) == 9) {            /* LDR PC-relative */
            uint32_t a = ((pc + 4) & ~3u) + ((op & 0xff) << 2);
            uint32_t v = mrd(s, bus, a, 4, user); if (mem_abort) return;
            R[(op >> 8) & 7] = v; return;
        }
        {                                 /* load/store with a register offset */
            unsigned rd = op & 7; uint32_t a = R[(op >> 3) & 7] + R[(op >> 6) & 7];
            uint32_t v;
            switch ((op >> 9) & 7) {
            case 0: mwr(s, bus, a & ~3u, R[rd], 4, user); break;
            case 1: mwr(s, bus, a & ~1u, R[rd] & 0xffff, 2, user); break;
            case 2: mwr(s, bus, a, R[rd] & 0xff, 1, user); break;
            case 3: v = mrd(s, bus, a, 1, user); if (!mem_abort) R[rd] = (uint32_t)(int32_t)(int8_t)v; break;
            case 4: v = mrd(s, bus, a & ~3u, 4, user); if (!mem_abort) R[rd] = ror32(v, (a & 3) * 8); break;
            case 5: v = mrd(s, bus, a & ~1u, 2, user); if (!mem_abort) R[rd] = v; break;
            case 6: v = mrd(s, bus, a, 1, user); if (!mem_abort) R[rd] = v; break;
            default: v = mrd(s, bus, a & ~1u, 2, user); if (!mem_abort) R[rd] = (uint32_t)(int32_t)(int16_t)v; break;
            }
            return;
        }
    case 3: {                             /* load/store word or byte with a 5-bit immediate */
        unsigned rd = op & 7, B = (op >> 12) & 1, L = (op >> 11) & 1;
        uint32_t a = R[(op >> 3) & 7] + (((op >> 6) & 31) << (B ? 0 : 2));
        if (L) { uint32_t v = B ? mrd(s, bus, a, 1, user) : ror32(mrd(s, bus, a & ~3u, 4, user), (a & 3) * 8); if (!mem_abort) R[rd] = v; }
        else if (B) mwr(s, bus, a, R[rd] & 0xff, 1, user);
        else mwr(s, bus, a & ~3u, R[rd], 4, user);
        return;
    }
    case 4:
        if (!(op & (1u << 12))) {         /* LDRH, STRH with an immediate */
            unsigned rd = op & 7; uint32_t a = R[(op >> 3) & 7] + (((op >> 6) & 31) << 1);
            if (op & (1u << 11)) { uint32_t v = mrd(s, bus, a & ~1u, 2, user); if (!mem_abort) R[rd] = v; }
            else mwr(s, bus, a & ~1u, R[rd] & 0xffff, 2, user);
        } else {                          /* SP-relative load/store */
            unsigned rd = (op >> 8) & 7; uint32_t a = R[13] + ((op & 0xff) << 2);
            if (op & (1u << 11)) { uint32_t v = ror32(mrd(s, bus, a & ~3u, 4, user), (a & 3) * 8); if (!mem_abort) R[rd] = v; }
            else mwr(s, bus, a & ~3u, R[rd], 4, user);
        }
        return;
    case 5:
        if (!(op & (1u << 12))) {         /* ADD Rd, PC or SP, #imm */
            R[(op >> 8) & 7] = ((op & (1u << 11)) ? R[13] : ((pc + 4) & ~3u)) + ((op & 0xff) << 2);
            return;
        }
        if ((op & 0x0f00) == 0x0000) {    /* ADD SP, #±imm */
            uint32_t imm = (op & 0x7f) << 2;
            R[13] = (op & 0x80) ? R[13] - imm : R[13] + imm;
            return;
        }
        if ((op & 0x0600) == 0x0400) {    /* PUSH, POP */
            unsigned list = op & 0xff, n = 0, L = (op >> 11) & 1, extra = (op >> 8) & 1;
            for (unsigned i = 0; i < 8; i++) n += (list >> i) & 1;
            n += extra;
            if (L) {
                uint32_t a = R[13], v[9];
                for (unsigned i = 0; i < 8; i++) if (list & (1u << i)) { v[i] = mrd(s, bus, a & ~3u, 4, user); if (mem_abort) return; a += 4; }
                if (extra) { v[8] = mrd(s, bus, a & ~3u, 4, user); if (mem_abort) return; a += 4; }
                for (unsigned i = 0; i < 8; i++) if (list & (1u << i)) R[i] = v[i];
                R[13] = a;
                if (extra) write_reg(s, 15, v[8] & ~1u);    /* ARMv4T: POP {PC} stays in Thumb */
            } else {
                uint32_t a = R[13] - 4 * n, a0 = a;
                for (unsigned i = 0; i < 8; i++) if (list & (1u << i)) { mwr(s, bus, a & ~3u, R[i], 4, user); if (mem_abort) return; a += 4; }
                if (extra) { mwr(s, bus, a & ~3u, R[14], 4, user); if (mem_abort) return; }
                R[13] = a0;
            }
            return;
        }
        take_exception(s, EX_UND, pc + 2); branched = 1;
        return;
    case 6:
        if (!(op & (1u << 12))) {         /* LDMIA, STMIA */
            unsigned rb = (op >> 8) & 7, list = op & 0xff, L = (op >> 11) & 1;
            uint32_t a = R[rb];
            if (L) {
                uint32_t v[8];
                for (unsigned i = 0; i < 8; i++) if (list & (1u << i)) { v[i] = mrd(s, bus, a & ~3u, 4, user); if (mem_abort) return; a += 4; }
                R[rb] = a;
                for (unsigned i = 0; i < 8; i++) if (list & (1u << i)) R[i] = v[i];
            } else {
                for (unsigned i = 0; i < 8; i++) if (list & (1u << i)) { mwr(s, bus, a & ~3u, R[i], 4, user); if (mem_abort) return; a += 4; }
                R[rb] = a;
            }
            return;
        }
        {
            unsigned c = (op >> 8) & 15;
            if (c == 15) { take_exception(s, EX_SWI, pc + 2); branched = 1; return; }
            if (c == 14) { take_exception(s, EX_UND, pc + 2); branched = 1; return; }
            if (cond_ok(s, c)) write_reg(s, 15, pc + 4 + (uint32_t)((int32_t)(int8_t)(op & 0xff) << 1));
            return;
        }
    default:
        if (((op >> 11) & 3) == 0) {      /* B */
            write_reg(s, 15, pc + 4 + (uint32_t)(((int32_t)(op << 21)) >> 20));
            return;
        }
        if (((op >> 11) & 3) == 2) {      /* BL, first half */
            R[14] = pc + 4 + (uint32_t)(((int32_t)(op << 21)) >> 9);
            return;
        }
        if (((op >> 11) & 3) == 3) {      /* BL, second half */
            uint32_t t = R[14] + ((op & 0x7ff) << 1);
            R[14] = (pc + 2) | 1;
            write_reg(s, 15, t & ~1u);
            return;
        }
        take_exception(s, EX_UND, pc + 2); branched = 1;   /* BLX suffix: ARMv5, undefined here */
        return;
    }
}

/* ---------------------------------------------------------------- the run loop */
/* cycle costs in fifths of a cycle (see arm.h): an instruction 1 cycle; ARM's ARM9TDMI timing gives a taken branch 3
   cycles; the 6.8 cycles a data access costs on top were fitted to the HP 50g running the HP Museum's N-Queens
   benchmark in 90.3 s (tests/speed50.js) */
#define CYC_INSN 5
#define CYC_BRANCH 10
#define CYC_MEM 34
int arm_run(ARMState *s, ARMBus *bus, int64_t cycles)
{
    int i = 0;
    const uint64_t end = s->cycles + (cycles > 0 ? (uint64_t)cycles : 1);
    if (!cond_tab[14]) cond_init();
    s->exit_req = 0;
    for (; s->cycles < end; i++) {
        /* interrupts between instructions */
        if (s->fiq_line && !(s->cpsr_ctl & CPSR_F)) { s->halted = 0; take_exception(s, EX_FIQ, s->r[15] + 4); }
        else if (s->irq_line && !(s->cpsr_ctl & CPSR_I)) { s->halted = 0; take_exception(s, EX_IRQ, s->r[15] + 4); }
        if (s->halted || s->exit_req)
            break;
        uint32_t pc = s->r[15];
        int thumb = (s->cpsr_ctl & CPSR_T) != 0, f, um = user_mode(s);
        uint32_t op;
        {   /* the fetch: through the fast path when the page is plain memory the MMU has already allowed */
            FastE *e = &fast_r[um][(pc >> 12) & (FAST_N - 1)];
            if (e->tag == (pc >> 12) + 1) op = host_get(e->host + (pc & 0xfff), thumb ? 2 : 4);
            else {
                uint32_t pa = translate(s, bus, pc, ACC_FETCH, um, &f);
                if (f) { take_exception(s, EX_PABT, pc + 4); s->steps++; s->cycles += CYC_INSN + CYC_BRANCH; continue; }
                if (bus->host_page) { uint8_t *h = bus->host_page(bus->opaque, pa, 0); if (h) { e->tag = (pc >> 12) + 1; e->host = h; } }
                op = bus->read(bus->opaque, pa, thumb ? 2 : 4);
            }
        }
        branched = 0; mem_abort = 0;
        const uint64_t m0 = s->memops;
        /* while an instruction runs, r15 reads as its address + 8 (ARM) or + 4 (Thumb) */
        if (thumb) {
            s->r[15] = pc + 4;
            exec_thumb(s, bus, op, pc);
            if (!branched) s->r[15] = pc + 2;
        } else {
            s->r[15] = pc + 8;
            exec_arm(s, bus, op, pc);
            if (!branched) s->r[15] = pc + 4;
        }
        if (mem_abort) {   /* data abort: the instruction did not complete */
            take_exception(s, EX_DABT, pc + 8);
            mem_abort = 0;
        }
        if (branched) s->taken++;
        s->steps++;
        s->cycles += CYC_INSN + (branched ? CYC_BRANCH : 0) + (s->memops - m0) * CYC_MEM;
    }
    return i;
}
int arm_steps(ARMState *s, ARMBus *bus, int n)
{
    int i = 0;
    for (; i < n; i++) if (arm_run(s, bus, 1) < 1) break;
    return i;
}
