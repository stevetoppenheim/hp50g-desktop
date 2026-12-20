#!/usr/bin/env python3
"""armdiff.py: the ARM920T interpreter (arm.c) against Unicorn (QEMU's ARM core, ARM926 model), one instruction at a
time from the same random state: registers, flags and memory must match afterwards. ARMv4T encodings only (the
ARM920T's), with the forms the ARM Architecture Reference Manual calls UNPREDICTABLE left out.
    python3 tests/armdiff.py [count per kind]      (exit 1 on any difference)"""
import ctypes, os, random, struct, subprocess, sys
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_MODE_THUMB, UcError
from unicorn.arm_const import *

HERE = os.path.dirname(os.path.abspath(__file__))
SO = '/tmp/armtest.so'
# FAST=1 in the environment: with the core's fast path to plain memory (arm.c), compared with the reference the same way
subprocess.check_call(['gcc', '-O2', '-shared', '-fPIC'] + (['-DFAST'] if os.environ.get('FAST') else []) + ['-o', SO, os.path.join(HERE, 'armtest.c'), os.path.join(HERE, '..', 'arm.c')])
L = ctypes.CDLL(SO)
L.t_get_reg.restype = ctypes.c_uint32; L.t_get_cpsr.restype = ctypes.c_uint32; L.t_mem.restype = ctypes.POINTER(ctypes.c_ubyte)
BASE, SIZE, CODE, DATA = 0x10000, 0x40000, 0x18000, 0x20000
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
R = random.Random(1)
UREG = [UC_ARM_REG_R0 + i for i in range(13)] + [UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC]

def rnd32():
    return R.choice([0, 1, 0xffffffff, 0x80000000, 0x7fffffff, R.getrandbits(32), R.getrandbits(32), R.getrandbits(8), R.getrandbits(32)])

def run_one(code, thumb, regs, flags, data):
    # mine
    L.t_reset()
    m = L.t_mem()
    blob = code + b'\0' * 8
    for i, b in enumerate(blob): m[CODE - BASE + i] = b
    for i, b in enumerate(data): m[DATA - BASE + i] = b
    L.t_set_cpsr(0xd3 | (flags << 28))           # SVC mode, IRQ and FIQ masked, as Unicorn's state below
    for i in range(15): L.t_set_reg(i, regs[i])
    if thumb: L.t_set_cpsr(0xd3 | 0x20 | (flags << 28))
    L.t_set_reg(15, CODE)
    L.t_run(1)
    mine = [L.t_get_reg(i) for i in range(16)] + [L.t_get_cpsr() & 0xf00000ff]
    mymem = bytes(m[DATA - BASE + i] for i in range(len(data)))
    # Unicorn
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB if thumb else UC_MODE_ARM)
    u.ctl_set_cpu_model(UC_CPU_ARM_926)          # the ARM9 nearest the ARM920T; no silent fallback to a newer core
    u.mem_map(BASE, SIZE)
    u.mem_write(CODE, blob); u.mem_write(DATA, data)
    u.reg_write(UC_ARM_REG_CPSR, 0xd3 | (0x20 if thumb else 0) | (flags << 28))
    for i in range(15): u.reg_write(UREG[i], regs[i])
    try:
        u.emu_start(CODE | (1 if thumb else 0), CODE + 0x100, count=1)
    except UcError as e:
        REFUSED.append((hex(int.from_bytes(code, 'little')), str(e)))
        return None
    ref = [u.reg_read(r) for r in UREG] + [u.reg_read(UC_ARM_REG_CPSR) & 0xf00000ff]
    refmem = bytes(u.mem_read(DATA, len(data)))
    return mine, ref, mymem, refmem

def setup_regs(regs, bases, smalls, align):
    for i in bases: regs[i] = DATA + 0x100 + R.randrange(0, 0x400, 4)
    for i in smalls: regs[i] = R.randrange(0, 0x40) * align

# ---------------------------------------------------------------- generators of ARMv4T instructions
# each returns (instruction, registers holding a base address, registers holding a small offset, offset alignment);
# word and halfword accesses are kept aligned: there QEMU (and so Unicorn) does not follow ARMv4 (tests below)
def g_dp():
    cond = 14 if R.random() < .8 else R.randrange(15)
    opc = R.randrange(16); S = 1 if opc in (8, 9, 10, 11) else R.randrange(2)
    rn, rd = R.randrange(15), R.randrange(15)
    if opc in (13, 15): rn = 0            # MOV, MVN: Rn should be zero (ARM ARM)
    if 8 <= opc <= 11: rd = 0              # TST, TEQ, CMP, CMN: Rd should be zero
    kind = R.randrange(3)
    if kind == 0: op2 = (1 << 25) | (R.randrange(16) << 8) | R.randrange(256)
    elif kind == 1: op2 = (R.randrange(32) << 7) | (R.randrange(4) << 5) | R.randrange(15)
    else: op2 = (R.randrange(15) << 8) | (R.randrange(4) << 5) | 0x10 | R.randrange(15)
    return (cond << 28) | (opc << 21) | (S << 20) | (rn << 16) | (rd << 12) | op2, [], [], 1

def g_mul():
    if R.random() < .5:
        rd, rn, rs, rm = R.sample(range(15), 4)
        A = R.randrange(2)
        if not A: rn = 0                   # MUL: Rn should be zero
        return (14 << 28) | (A << 21) | (R.randrange(2) << 20) | (rd << 16) | (rn << 12) | (rs << 8) | 0x90 | rm, [], [], 1
    hi, lo, rs, rm = R.sample(range(15), 4)
    return (14 << 28) | (1 << 23) | (R.randrange(8) << 20) | (hi << 16) | (lo << 12) | (rs << 8) | 0x90 | rm, [], [], 1

def g_ldst():
    P, U, B, W, Lb = R.randrange(2), R.randrange(2), R.randrange(2), R.randrange(2), R.randrange(2)
    if not P: W = 0                          # the T forms need user permissions: not with the MMU off
    rn, rd = R.sample(range(15), 2)
    if R.random() < .5:
        return (14 << 28) | (1 << 26) | (P << 24) | (U << 23) | (B << 22) | (W << 21) | (Lb << 20) | (rn << 16) | (rd << 12) | (R.randrange(256) & (~0 if B else ~3)), [rn], [], 1
    rm = R.choice([x for x in range(15) if x not in (rn, rd)])
    return (14 << 28) | (1 << 26) | (1 << 25) | (P << 24) | (U << 23) | (B << 22) | (W << 21) | (Lb << 20) | (rn << 16) | (rd << 12) | (R.randrange(3) << 7) | rm, [rn], [rm], 4

def g_half():
    P, U, I, W, Lb = R.randrange(2), R.randrange(2), R.randrange(2), R.randrange(2), R.randrange(2)
    if not P: W = 0
    sh = R.choice([1, 2, 3]) if Lb else 1
    rn, rd, rm = R.sample(range(15), 3)
    if I:
        off = R.randrange(256) & (~0 if sh == 2 else ~1)
        return (14 << 28) | (P << 24) | (U << 23) | (1 << 22) | (W << 21) | (Lb << 20) | (rn << 16) | (rd << 12) | ((off & 0xf0) << 4) | 0x90 | (sh << 5) | (off & 15), [rn], [], 1
    return (14 << 28) | (P << 24) | (U << 23) | (W << 21) | (Lb << 20) | (rn << 16) | (rd << 12) | 0x90 | (sh << 5) | rm, [rn], [rm], 2

def g_ldm():
    P, U, W, Lb = R.randrange(2), R.randrange(2), R.randrange(2), R.randrange(2)
    rn = R.randrange(15)
    lst = R.getrandbits(15) & ~(1 << rn) or (1 << ((rn + 1) % 15))
    return (14 << 28) | (4 << 25) | (P << 24) | (U << 23) | (W << 21) | (Lb << 20) | (rn << 16) | lst, [rn], [], 1

def g_swp():
    rn, rd, rm = R.sample(range(15), 3)
    return (14 << 28) | (1 << 24) | (R.randrange(2) << 22) | (rn << 16) | (rd << 12) | 0x90 | rm, [rn], [], 1

def g_branch():
    return (R.randrange(15) << 28) | (5 << 25) | (R.randrange(2) << 24) | R.randrange(0, 0x40), [], [], 1

def g_psr():
    if R.random() < .5: return (14 << 28) | (1 << 24) | (0xf << 16) | (R.randrange(15) << 12), [], [], 1      # MRS Rd, CPSR
    return (14 << 28) | (0x12 << 20) | (8 << 16) | (0xf << 12) | R.randrange(15), [], [], 1                     # MSR CPSR_f, Rm

KINDS_ARM = [g_dp, g_dp, g_dp, g_mul, g_ldst, g_ldst, g_half, g_ldm, g_swp, g_branch, g_psr]

def t_gen():
    k = R.randrange(14); lo = lambda: R.randrange(8)
    if k == 0: return (R.randrange(3) << 11) | (R.randrange(32) << 6) | (lo() << 3) | lo(), [], [], 1
    if k == 1: return (3 << 11) | (R.randrange(4) << 9) | (lo() << 6) | (lo() << 3) | lo(), [], [], 1
    if k == 2: return (1 << 13) | (R.randrange(4) << 11) | (lo() << 8) | R.randrange(256), [], [], 1
    if k == 3: return 0x4000 | (R.randrange(16) << 6) | (lo() << 3) | lo(), [], [], 1
    if k == 4:
        o = R.randrange(3); rd = R.randrange(15); rs = R.randrange(15)
        if rd < 8 and rs < 8: rs += 8
        return 0x4400 | (o << 8) | ((rd & 8) << 4) | (rs << 3) | (rd & 7), [], [], 1
    if k == 5:
        ro, rb, rd = R.sample(range(8), 3)
        return 0x5000 | (R.randrange(8) << 9) | (ro << 6) | (rb << 3) | rd, [rb], [ro], 4
    if k == 6:
        rb, rd = R.sample(range(8), 2)
        return 0x6000 | (R.randrange(4) << 11) | (R.randrange(32) << 6) | (rb << 3) | rd, [rb], [], 1
    if k == 7:
        rb, rd = R.sample(range(8), 2)
        return 0x8000 | (R.randrange(2) << 11) | (R.randrange(32) << 6) | (rb << 3) | rd, [rb], [], 1
    if k == 8: return 0x9000 | (R.randrange(2) << 11) | (lo() << 8) | R.randrange(256), [13], [], 1
    if k == 9: return 0xa000 | (R.randrange(2) << 11) | (lo() << 8) | R.randrange(256), [13], [], 1
    if k == 10: return 0xb000 | (R.randrange(2) << 7) | R.randrange(128), [13], [], 1
    if k == 11: return 0xb400 | (R.randrange(2) << 11) | (R.randrange(2) << 8) | R.randrange(1, 256), [13], [], 1
    if k == 12:
        rb = lo(); lst = (R.randrange(1, 256) & ~(1 << rb)) or (1 << ((rb + 1) % 8))
        return 0xc000 | (R.randrange(2) << 11) | (rb << 8) | lst, [rb], [], 1
    return 0xd000 | (R.randrange(14) << 8) | R.randrange(256), [], [], 1

REFUSED = []
bad = 0; total = 0; skipped = 0
for thumb in (False, True):
    for t in range(N * (len(KINDS_ARM) if not thumb else 14) // (11 if not thumb else 14)):
        gen = R.choice(KINDS_ARM) if not thumb else t_gen
        op, bases, smalls, align = gen()
        regs = [rnd32() for _ in range(15)]
        setup_regs(regs, bases, smalls, align)
        if thumb and 13 not in smalls: regs[13] = DATA + 0x800
        flags = R.randrange(16)
        data = bytes(R.getrandbits(8) for _ in range(0x1000))
        code = struct.pack('<H' if thumb else '<I', op)
        r = run_one(code, thumb, regs, flags, data)
        if r is None: skipped += 1; continue
        total += 1
        mine, ref, mm, rm = r
        if mine != ref or mm != rm:
            bad += 1
            if bad <= 15:
                diff = [('r%d' % i if i < 16 else 'cpsr', hex(a), hex(b)) for i, (a, b) in enumerate(zip(mine, ref)) if a != b]
                print('FAIL %s %s: %s%s' % ('thumb' if thumb else 'arm', hex(op), diff, ' memory differs' if mm != rm else ''))
import collections
for why, n in collections.Counter(w for _, w in REFUSED).most_common(5): print('  refused by Unicorn: %d x %s (e.g. %s)' % (n, why, next(o for o, w in REFUSED if w == why)))
print('%d instructions compared (%d skipped: Unicorn refused them), %d differ' % (total, skipped, bad))
sys.exit(1 if bad else 0)
