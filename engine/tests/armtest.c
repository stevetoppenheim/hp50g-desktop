/* armtest.c: the interpreter with flat memory (MMU off), for tests/armdiff.py */
#include "../arm.h"
#include <string.h>
#define BASE 0x10000u
#define SIZE 0x40000u
static ARMState S;
static unsigned char MEM[SIZE];
static uint32_t rd_(void *o, uint32_t a, int n) { (void)o; uint32_t v = 0; if (a >= BASE && (uint64_t)a + n <= BASE + SIZE) memcpy(&v, MEM + a - BASE, n); return v; }
static void wr_(void *o, uint32_t a, uint32_t v, int n) { (void)o; if (a >= BASE && (uint64_t)a + n <= BASE + SIZE) memcpy(MEM + a - BASE, &v, n); }
/* -DFAST: the core's fast path to plain memory too (arm.c), so both ways are compared with the reference */
#ifdef FAST
static uint8_t *hp_(void *o, uint32_t a, int w) { (void)o; (void)w; a &= ~0xfffu; return (a >= BASE && (uint64_t)a + 0x1000 <= BASE + SIZE) ? MEM + a - BASE : NULL; }
static ARMBus BUS = { rd_, wr_, 0, hp_ };
#else
static ARMBus BUS = { rd_, wr_, 0, NULL };
#endif
void t_reset(void) { arm_reset(&S); memset(MEM, 0, SIZE); }
void t_set_reg(int i, uint32_t v) { S.r[i] = v; }
uint32_t t_get_reg(int i) { return S.r[i]; }
void t_set_cpsr(uint32_t v) { arm_set_cpsr(&S, v); }
uint32_t t_get_cpsr(void) { return arm_get_cpsr(&S); }
unsigned char *t_mem(void) { return MEM; }
int t_run(int n) { return arm_steps(&S, &BUS, n); }
