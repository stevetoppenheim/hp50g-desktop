/* web50.c: the HP 50g machine's exports for the page (WebAssembly, wasm32-wasi reactor).
   The page serves the files (config, flash, sram, s3c2410-sram, the SD card image) through WASI, as the 48GX page does.
   CryptSecure (Opey's IT), GPL-2.0-or-later. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "machine.h"

#define EXPORT(n) __attribute__((export_name(n)))
__attribute__((import_module("env"), import_name("js_utc_offset_west"))) int js_utc_offset_west(void);

struct tm *cs_localtime(const time_t *t)
{
    time_t l = *t - js_utc_offset_west();
    return gmtime(&l);
}

static char namebuf[64];
EXPORT("h50_name_buf") char *h50_name_buf(void) { return namebuf; }
EXPORT("h50_set_clock") void h50_set_clock(double ms) { x49gp_machine_set_clock((int64_t)ms * 1000); }
EXPORT("h50_init") int h50_init(void) { return x49gp_machine_init("config"); }
EXPORT("h50_save") int h50_save(void) { return x49gp_machine_save("config"); }
EXPORT("h50_run") double h50_run(double us) { return (double)x49gp_machine_run((int64_t)us); }
EXPORT("h50_key_count") int h50_key_count(void) { return x49gp_key_count(); }
EXPORT("h50_key_find") int h50_key_find(void) { namebuf[63] = 0; return x49gp_key_find(namebuf); }
EXPORT("h50_key") void h50_key(int i, int down) { x49gp_key(i, down); }
EXPORT("h50_lcd") const uint8_t *h50_lcd(void) { return x49gp_display(); }
EXPORT("h50_ann") const uint8_t *h50_ann(void) { return x49gp_annunciators(); }
EXPORT("h50_display_on") int h50_display_on(void) { return x49gp_display_on(); }
EXPORT("h50_sleeping") int h50_sleeping(void) { return x49gp_core()->halted; }
EXPORT("h50_instructions") double h50_instructions(void) { return (double)x49gp_core()->steps; }
EXPORT("h50_counter") double h50_counter(int i) { return (double)(i == 0 ? x49gp_core()->taken : x49gp_core()->memops); }
EXPORT("h50_pc") uint32_t h50_pc(void) { return x49gp_core()->r[15]; }
EXPORT("h50_reg") uint32_t h50_reg(int i) { return x49gp_core()->r[i & 15]; }
EXPORT("h50_cpsr") uint32_t h50_cpsr(void) { return arm_get_cpsr(x49gp_core()); }
EXPORT("h50_step") void h50_step(void) { x49gp_machine_step(); }
uint32_t ldl_phys(uintptr_t a);
EXPORT("h50_peek") uint32_t h50_peek(uint32_t a) { return ldl_phys(a); }
/* the beeper's changes: h50_sound_next() returns 1 and fills h50_sound_t/h50_sound_hz, or 0 */
static double snd_t, snd_hz;
EXPORT("h50_sound_next") int h50_sound_next(void) { return x49gp_sound_read(&snd_t, &snd_hz); }
EXPORT("h50_sound_t") double h50_sound_t(void) { return snd_t; }
EXPORT("h50_sound_hz") double h50_sound_hz(void) { return snd_hz; }
/* the HP 82240 printer's bytes, -1 when there are none */
EXPORT("h50_printer_read") int h50_printer_read(void) { return x49gp_printer_read(); }
EXPORT("h50_printer_errors") unsigned h50_printer_errors(void) { return x49gp_printer_errors(); }
/* the RPL system's memory: n nibbles (at most 4096) from Saturn address a into h50_nib_buf */
static uint8_t nibbuf[4096];
EXPORT("h50_nib_buf") uint8_t *h50_nib_buf(void) { return nibbuf; }
EXPORT("h50_nibbles") void h50_nibbles(uint32_t a, int n) { x49gp_saturn_nibbles(a, n > 4096 ? 4096 : n, nibbuf); }
