/* shim.c: QEMU's memory and interrupt calls for x49gp's S3C2410 peripherals, over arm.c.
   CryptSecure (Opey's IT), GPL-2.0-or-later.
   The physical address space is a map of 4 KB pages; each page is RAM (at an offset in phys_ram_base), ROMD (reads
   from RAM, writes to a device) or a device. As QEMU 0.x: a device gets the physical address; a ROMD device gets, on
   As QEMU 0.10 (x49gp built without QEMU_OLD): a device gets the address as an offset from the start of the region it
   was registered with. */
#include "cpu.h"
void x49gp_sound_check(void);   /* machine.c */
#include <stdlib.h>
#include <string.h>
#include <stdio.h>

#define PAGES (1u << 20)                 /* 4 GB in 4 KB pages */
static uint32_t page_map[PAGES];         /* phys_offset per page, QEMU's encoding; 0 is never a valid entry here */
static uint8_t page_set[PAGES];          /* 1 when the page has been registered */
static uint32_t page_base[PAGES];        /* start of the region the page was registered in */
#define IO_MAX 64
static CPUReadMemoryFunc **io_read[IO_MAX];
static CPUWriteMemoryFunc **io_write[IO_MAX];
static void *io_opaque[IO_MAX];
static int io_n = 4;                      /* 0 RAM, 1 ROM, 2 unassigned, 3 not dirty: as QEMU */

uint8_t *phys_ram_base;
CPUState *cpu_single_env;

int cpu_register_io_memory(CPUReadMemoryFunc **mem_read, CPUWriteMemoryFunc **mem_write, void *opaque)
{
    if (io_n >= IO_MAX) { fprintf(stderr, "shim: too many devices\n"); abort(); }
    io_read[io_n] = mem_read; io_write[io_n] = mem_write; io_opaque[io_n] = opaque;
    return io_n++ << IO_MEM_SHIFT;
}

void cpu_register_physical_memory(target_phys_addr_t start, ram_addr_t size, ram_addr_t phys_offset)
{
    uint32_t first = (uint32_t)start >> 12, n = (uint32_t)((size + 0xfff) >> 12);
    int ram = (phys_offset & ~TARGET_PAGE_MASK) == IO_MEM_RAM || (phys_offset & IO_MEM_ROMD);
    for (uint32_t i = 0; i < n; i++) {
        page_map[first + i] = (uint32_t)phys_offset + (ram ? (i << 12) : 0);
        page_set[first + i] = 1;
        page_base[first + i] = (uint32_t)start;
    }
    /* a page's mapping changed (the flash going between read mode and command mode): the core's fast path must not
       keep the old host memory */
    if (cpu_single_env) arm_tlb_flush(&cpu_single_env->core);
}

static inline uint32_t read_dev(int idx, target_phys_addr_t a, int size)
{
    CPUReadMemoryFunc **f = io_read[idx];
    if (!f) return 0;
    return f[size == 1 ? 0 : size == 2 ? 1 : 2](io_opaque[idx], a);
}
static inline void write_dev(int idx, target_phys_addr_t a, uint32_t v, int size)
{
    CPUWriteMemoryFunc **f = io_write[idx];
    if (!f) return;
    f[size == 1 ? 0 : size == 2 ? 1 : 2](io_opaque[idx], a, v);
}

static uint32_t bus_read(void *o, uint32_t pa, int size)
{
    (void)o;
    uint32_t pg = pa >> 12;
    if (!page_set[pg]) return 0;
    uint32_t e = page_map[pg], low = e & ~TARGET_PAGE_MASK;
    if (low == IO_MEM_RAM || (low & IO_MEM_ROMD)) {
        uint8_t *p = phys_ram_base + (e & TARGET_PAGE_MASK) + (pa & 0xfff);
        uint32_t v = 0; memcpy(&v, p, size); return v;
    }
    return read_dev(low >> IO_MEM_SHIFT, pa - page_base[pg], size);
}

static void bus_write(void *o, uint32_t pa, uint32_t v, int size)
{
    (void)o;
    uint32_t pg = pa >> 12;
    if (!page_set[pg]) return;
    uint32_t e = page_map[pg], low = e & ~TARGET_PAGE_MASK;
    if (low == IO_MEM_RAM) { memcpy(phys_ram_base + (e & TARGET_PAGE_MASK) + (pa & 0xfff), &v, size); return; }
    if (low & IO_MEM_ROMD) {
        write_dev((low & ~IO_MEM_ROMD) >> IO_MEM_SHIFT, pa - page_base[pg], v, size);
        return;
    }
    write_dev(low >> IO_MEM_SHIFT, pa - page_base[pg], v, size);
    /* the beeper: timer 2 and port B (machine.c) */
    if ((pa >= 0x51000000 && pa < 0x51000040) || (pa >= 0x56000010 && pa < 0x56000020)) x49gp_sound_check();
}

/* the host memory of a plain-memory page, for the core's fast path (arm.c): RAM for reading and writing, ROMD (flash)
   for reading only (writes go to the flash device); NULL for a device */
static uint8_t *host_page(void *o, uint32_t pa, int write)
{
    (void)o;
    uint32_t pg = pa >> 12;
    if (!page_set[pg]) return NULL;
    uint32_t e = page_map[pg], low = e & ~TARGET_PAGE_MASK;
    if (low == IO_MEM_RAM || (!write && (low & IO_MEM_ROMD))) return phys_ram_base + (e & TARGET_PAGE_MASK);
    return NULL;
}

ARMBus shim_bus = { bus_read, bus_write, 0, host_page };

uint32_t ldl_phys(target_phys_addr_t a) { return bus_read(0, (uint32_t)a, 4); }
void stl_phys(target_phys_addr_t a, uint32_t v) { bus_write(0, (uint32_t)a, v, 4); }

void cpu_interrupt(CPUState *env, int mask)
{
    env->interrupt_request |= mask;
    if (mask & CPU_INTERRUPT_HARD) arm_set_irq(&env->core, 1);
    if (mask & CPU_INTERRUPT_FIQ) arm_set_fiq(&env->core, 1);
    if (mask & CPU_INTERRUPT_EXIT) env->exit_request = 1;
}
void cpu_reset_interrupt(CPUState *env, int mask)
{
    env->interrupt_request &= ~mask;
    if (mask & CPU_INTERRUPT_HARD) arm_set_irq(&env->core, 0);
    if (mask & CPU_INTERRUPT_FIQ) arm_set_fiq(&env->core, 0);
}
void cpu_exit(CPUState *env) { env->exit_request = 1; }
/* a reset (the firmware switching the calculator off, the watchdog) keeps the instruction count: the machine's clock
   is built on it and must not go back */
void cpu_reset(CPUState *env)
{
    uint64_t steps = env->core.steps, cycles = env->core.cycles, taken = env->core.taken, memops = env->core.memops;
    arm_reset(&env->core);
    env->core.steps = steps; env->core.cycles = cycles; env->core.taken = taken; env->core.memops = memops;
    env->interrupt_request = 0;
}
void tlb_flush(CPUState *env, int g) { (void)g; arm_tlb_flush(&env->core); }

void *qemu_vmalloc(size_t size) { void *p = calloc(1, size); return p; }
void *qemu_malloc(size_t size) { return malloc(size); }
void *qemu_mallocz(size_t size) { return calloc(1, size); }
void qemu_free(void *p) { free(p); }

/* file-backed memory: up to 8 maps, read in at map time and written back on msync */
#include <unistd.h>
static struct { void *addr; size_t len; int fd; off_t off; } maps[8];
void *shim_mmap(void *addr, size_t len, int prot, int flags, int fd, off_t off)
{
    (void)prot; (void)flags;
    if (fd < 0) { void *p = calloc(1, len); return p ? p : (void *)-1; }
    size_t got = 0;
    while (got < len) { ssize_t r = pread(fd, (uint8_t *)addr + got, len - got, off + got); if (r <= 0) break; got += r; }
    if (got < len) memset((uint8_t *)addr + got, 0, len - got);
    for (int i = 0; i < 8; i++) if (!maps[i].addr) { maps[i].addr = addr; maps[i].len = len; maps[i].fd = fd; maps[i].off = off; break; }
    return addr;
}
int shim_msync(void *addr, size_t len, int flags)
{
    (void)flags;
    for (int i = 0; i < 8; i++) if (maps[i].addr == addr) {
        size_t n = len < maps[i].len ? len : maps[i].len, put = 0;
        while (put < n) { ssize_t w = pwrite(maps[i].fd, (uint8_t *)addr + put, n - put, maps[i].off + put); if (w <= 0) return -1; put += w; }
        return 0;
    }
    return 0;
}
int shim_munmap(void *addr, size_t len)
{
    (void)len;
    for (int i = 0; i < 8; i++) if (maps[i].addr == addr) maps[i].addr = NULL;
    return 0;
}
