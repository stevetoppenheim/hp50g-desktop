/* cpu.h: what x49gp's S3C2410 peripherals need from QEMU, provided over arm.c (the ARM920T interpreter).
   CryptSecure (Opey's IT), GPL-2.0-or-later. Replaces QEMU 0.x's cpu.h and exec-all.h for this port. */
#ifndef SHIM_CPU_H
#define SHIM_CPU_H
#include <stdint.h>
#include <stddef.h>
#include <inttypes.h>
#include "../arm.h"

#ifndef container_of
#define container_of(ptr, type, member) ({ const typeof(((type *)0)->member) *__mptr = (ptr); (type *)((char *)__mptr - offsetof(type, member)); })
#endif

typedef uintptr_t target_phys_addr_t;   /* a physical address, or a host address for ROMD writes (as QEMU 0.x) */
typedef uintptr_t ram_addr_t;
typedef uint32_t target_ulong;

typedef uint32_t CPUReadMemoryFunc(void *opaque, target_phys_addr_t addr);
typedef void CPUWriteMemoryFunc(void *opaque, target_phys_addr_t addr, uint32_t value);

/* the CPU as the peripherals see it */
typedef struct CPUARMState {
    ARMState core;
    uint32_t interrupt_request;
    int exit_request;
} CPUARMState;
typedef CPUARMState CPUState;

#define CPU_INTERRUPT_EXIT 0x01
#define CPU_INTERRUPT_HARD 0x02
#define CPU_INTERRUPT_FIQ 0x10
#define EXCP_HALTED 0x10003
#define EXCP_DEBUG 0x10002

#define TARGET_PAGE_BITS 12
#define TARGET_PAGE_SIZE (1u << TARGET_PAGE_BITS)
#define TARGET_PAGE_MASK (~(TARGET_PAGE_SIZE - 1))

/* the phys_offset of cpu_register_physical_memory: RAM at an offset in phys_ram_base, or a device */
#define IO_MEM_SHIFT 3
#define IO_MEM_RAM (0 << IO_MEM_SHIFT)
#define IO_MEM_ROM (1 << IO_MEM_SHIFT)
#define IO_MEM_UNASSIGNED (2 << IO_MEM_SHIFT)
#define IO_MEM_NOTDIRTY (3 << IO_MEM_SHIFT)
#define IO_MEM_ROMD 1                    /* reads from RAM, writes to the device */

extern uint8_t *phys_ram_base;
extern CPUState *cpu_single_env;

int cpu_register_io_memory(CPUReadMemoryFunc **mem_read, CPUWriteMemoryFunc **mem_write, void *opaque);
void cpu_register_physical_memory(target_phys_addr_t start_addr, ram_addr_t size, ram_addr_t phys_offset);
void cpu_interrupt(CPUState *env, int mask);
void cpu_reset_interrupt(CPUState *env, int mask);
void cpu_reset(CPUState *env);
void cpu_exit(CPUState *env);
void tlb_flush(CPUState *env, int flush_global);
uint32_t ldl_phys(target_phys_addr_t addr);
void stl_phys(target_phys_addr_t addr, uint32_t val);
void *qemu_vmalloc(size_t size);
void *qemu_malloc(size_t size);
void *qemu_mallocz(size_t size);
void qemu_free(void *p);

typedef struct x49gp_timer_s QEMUTimer;
typedef struct BlockDriverState BlockDriverState;   /* no QEMU block layer: the SD card uses a raw image file */

/* host memory in the guest's byte order (little-endian; so are x86, ARM and WebAssembly hosts) */
#include <string.h>
static inline int ldub_p(const void *p) { return *(const uint8_t *)p; }
static inline int lduw_p(const void *p) { uint16_t v; memcpy(&v, p, 2); return v; }
static inline int ldl_p(const void *p) { uint32_t v; memcpy(&v, p, 4); return (int)v; }
static inline void stb_p(void *p, int v) { *(uint8_t *)p = v; }
static inline void stw_p(void *p, int v) { uint16_t x = v; memcpy(p, &x, 2); }
static inline void stl_p(void *p, int v) { uint32_t x = v; memcpy(p, &x, 4); }

/* file-backed memory without mmap (works the same in WebAssembly): the file is read into place and written back
   on msync; an anonymous map is zeroed memory */
#include <sys/types.h>
void *shim_mmap(void *addr, size_t len, int prot, int flags, int fd, off_t off);
int shim_msync(void *addr, size_t len, int flags);
int shim_munmap(void *addr, size_t len);

/* the machine's physical bus, for the interpreter and the run loop */
extern ARMBus shim_bus;
#endif
