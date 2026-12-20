/* machine.h: the HP 50g machine's interface for the page and the tests. CryptSecure (Opey's IT), GPL-2.0-or-later. */
#ifndef SHIM_MACHINE_H
#define SHIM_MACHINE_H
#include <stdint.h>
#include "../arm.h"
void x49gp_machine_set_clock(int64_t us);       /* before init: a fixed start time, for repeatable tests */
int x49gp_machine_init(const char *config);     /* loads the configuration and the memories it names */
int x49gp_machine_save(const char *config);
uint64_t x49gp_machine_run(int64_t us);          /* advances emulated time; returns the instructions run */
void x49gp_machine_step(void);                    /* one instruction (tests) */
int x49gp_key_count(void);
const char *x49gp_key_name(int i);
int x49gp_key_find(const char *name);
void x49gp_key(int i, int down);
const uint8_t *x49gp_display(void);              /* 80 rows of 131 pixels, grey 0..15 */
const uint8_t *x49gp_annunciators(void);         /* 6: transmit, left shift, right shift, alpha, battery, busy */
int x49gp_display_on(void);
const ARMState *x49gp_core(void);
void x49gp_saturn_nibbles(uint32_t saddr, int n, uint8_t *out);   /* the RPL system's memory, read only */
int x49gp_sound_read(double *t_us, double *hz);   /* the beeper's next change, 0 if none */
int x49gp_printer_read(void);
unsigned x49gp_printer_errors(void);             /* infrared frames that failed their checks */                    /* the next byte for the HP 82240 printer, or -1 */
#endif
