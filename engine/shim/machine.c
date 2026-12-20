/* machine.c: the HP 50g machine for the CryptSecure port. It takes the place of x49gp's main.c, timer.c and
   s3c2410_arm.c: one emulated clock, the timers, power states, keys, and the CPU's saved state.
   CryptSecure (Opey's IT), GPL-2.0-or-later.

   The clock: emulated time advances by the instructions the ARM runs, one instruction a cycle of the processor clock
   (FCLK, which the firmware sets: 12 MHz when idle, 75 MHz when busy), and, while the ARM sleeps, jumps to the next
   timer. A real ARM920T takes somewhat more than one cycle an instruction on average, so busy work runs a little faster
   than on a real 50g; waiting, timers, the clock and the beeper keep real time. Every peripheral reads this one clock, so timers, the display refresh and the watchdog
   agree with each other. The page paces it against the computer's clock; the tests run it as fast as they like.
   The real-time clock chip (s3c2410_rtc.c) still reads the date and time from the computer, as on x49gp. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <sys/time.h>
#include <x49gp.h>
#include <x49gp_timer.h>
#include <s3c2410.h>
#include "machine.h"
#include "keys50.h"
#include <block.h>          /* QEMU's timer types, which s3c2410_sdi.c uses */


x49gp_t *x49gp;
static CPUARMState cpu;
static int64_t clock_base;           /* emulated microseconds at power on: the computer's clock then */
static int64_t idle_us;              /* time spent asleep, added to the instruction time */

static uint64_t fclk = 75000000;      /* cycles a second now: the processor clock */
static uint64_t cyc_base;          /* processor cycles run when fclk last changed (arm.h: the cycle model) */
static int64_t run_us;               /* microseconds of running up to cyc_base */

int64_t x49gp_get_clock(void)
{
    return clock_base + idle_us + run_us + (int64_t)((cpu.core.cycles - cyc_base) * 1000000ULL / (fclk * ARM_CYCLE_UNITS));
}
void x49gp_fclk_changed(x49gp_t *x)
{
    uint64_t f = x->FCLK ? x->FCLK : 12000000;
    if (f == fclk) return;
    run_us += (int64_t)((cpu.core.cycles - cyc_base) * 1000000ULL / (fclk * ARM_CYCLE_UNITS));
    cyc_base = cpu.core.cycles; fclk = f;
    cpu.core.exit_req = 1;            /* the batch was sized for the old clock */
}

void x49gp_rtc_time(struct timeval *tv)
{
    int64_t us = x49gp_get_clock();
    tv->tv_sec = us / 1000000; tv->tv_usec = us % 1000000;
}

/* ------------------------------------------------------------------ timers (as x49gp: two sorted lists) */
struct x49gp_timer_s {
    long type;
    int64_t expires;
    x49gp_timer_cb_t cb;
    void *user_data;
    x49gp_timer_t *next;
};
static x49gp_timer_t *timer_lists[2];
QEMUClock *rt_clock = (void *)X49GP_TIMER_REALTIME;
QEMUClock *vm_clock = (void *)X49GP_TIMER_VIRTUAL;
int64_t ticks_per_sec = 1000000;

x49gp_timer_t *x49gp_new_timer(long type, x49gp_timer_cb_t cb, void *user_data)
{
    x49gp_timer_t *t = calloc(1, sizeof *t);
    if (!t) return NULL;
    t->type = type; t->cb = cb; t->user_data = user_data;
    return t;
}
void x49gp_del_timer(x49gp_timer_t *ts)
{
    for (x49gp_timer_t **pt = &timer_lists[ts->type]; *pt; pt = &(*pt)->next)
        if (*pt == ts) { *pt = ts->next; ts->next = NULL; return; }
}
void x49gp_free_timer(x49gp_timer_t *ts) { x49gp_del_timer(ts); free(ts); }
static int64_t run_until;            /* the end of the current instruction batch */
void x49gp_mod_timer(x49gp_timer_t *ts, int64_t expires)
{
    x49gp_del_timer(ts);
    x49gp_timer_t **pt = &timer_lists[ts->type];
    while (*pt && (*pt)->expires <= expires) pt = &(*pt)->next;
    ts->expires = expires; ts->next = *pt; *pt = ts;
    if (expires < run_until) cpu.core.exit_req = 1;     /* end the batch so the timer is on time */
}
int x49gp_timer_pending(x49gp_timer_t *ts)
{
    for (x49gp_timer_t *t = timer_lists[ts->type]; t; t = t->next) if (t == ts) return 1;
    return 0;
}
int64_t x49gp_timer_expires(x49gp_timer_t *ts) { return ts->expires; }
int x49gp_timer_init(x49gp_t *x) { (void)x; timer_lists[0] = timer_lists[1] = NULL; return 0; }

/* QEMU's timer calls (s3c2410_sdi.c uses them) */
QEMUTimer *qemu_new_timer(QEMUClock *clock, QEMUTimerCB *cb, void *opaque) { return x49gp_new_timer((long)clock, cb, opaque); }
void qemu_free_timer(QEMUTimer *ts) { x49gp_free_timer(ts); }
void qemu_mod_timer(QEMUTimer *ts, int64_t t) { x49gp_mod_timer(ts, t); }
void qemu_del_timer(QEMUTimer *ts) { x49gp_del_timer(ts); }
int qemu_timer_pending(QEMUTimer *ts) { return x49gp_timer_pending(ts); }
int64_t qemu_get_clock(QEMUClock *clock) { (void)clock; return x49gp_get_clock(); }

static void run_timers(int list, int64_t now)
{
    for (;;) {
        x49gp_timer_t *t = timer_lists[list];
        if (!t || t->expires > now) return;
        timer_lists[list] = t->next; t->next = NULL;
        t->cb(t->user_data);
    }
}
static int64_t next_expiry(void)
{
    int64_t e = INT64_MAX;
    if (x49gp->arm_idle != X49GP_ARM_OFF && timer_lists[X49GP_TIMER_VIRTUAL]) e = timer_lists[X49GP_TIMER_VIRTUAL]->expires;
    if (timer_lists[X49GP_TIMER_REALTIME] && timer_lists[X49GP_TIMER_REALTIME]->expires < e) e = timer_lists[X49GP_TIMER_REALTIME]->expires;
    return e;
}

/* ------------------------------------------------------------------ power states (as x49gp's main.c) */
void x49gp_set_idle(x49gp_t *x, x49gp_arm_idle_t idle)
{
    x->arm_idle = idle;
    if (idle == X49GP_ARM_RUN) cpu.core.halted = 0;
    else { cpu.core.halted = 1; cpu.core.exit_req = 1; }
}

/* ------------------------------------------------------------------ the CPU module: saves and restores the core */
static const char core_tag[] = "cryptsecure-arm920t-2";   /* 2: with the cycle count */
static int cpu_load(x49gp_module_t *m, GKeyFile *key)
{
    char *tag = g_key_file_get_value(key, m->name, "core", NULL);
    char *hex = g_key_file_get_value(key, m->name, "state", NULL);
    int ok = tag && hex && !strcmp(tag, core_tag) && strlen(hex) == 2 * sizeof(ARMState);
    cpu_reset(&cpu);
    if (ok) {
        uint8_t *p = (uint8_t *)&cpu.core;
        for (size_t i = 0; i < sizeof(ARMState); i++) { unsigned v; sscanf(hex + 2 * i, "%2x", &v); p[i] = v; }
        cpu.core.steps = 0; cpu.core.cycles = 0; cpu.core.exit_req = 0;
        arm_tlb_flush(&cpu.core);
    }
    g_free(tag); g_free(hex);
    return ok ? 0 : -EAGAIN;          /* no saved state: x49gp then powers on from reset */
}
static int cpu_save(x49gp_module_t *m, GKeyFile *key)
{
    char *hex = malloc(2 * sizeof(ARMState) + 1);
    const uint8_t *p = (const uint8_t *)&cpu.core;
    for (size_t i = 0; i < sizeof(ARMState); i++) sprintf(hex + 2 * i, "%02x", p[i]);
    g_key_file_set_value(key, m->name, "core", core_tag);
    g_key_file_set_value(key, m->name, "state", hex);
    free(hex);
    return 0;
}
static int cpu_reset_mod(x49gp_module_t *m, x49gp_reset_t r) { (void)m; if (r != X49GP_RESET_POWER_OFF) cpu_reset(&cpu); return 0; }
static int cpu_init_mod(x49gp_module_t *m) { (void)m; return 0; }
static int cpu_exit_mod(x49gp_module_t *m) { (void)m; return 0; }

/* ------------------------------------------------------------------ the machine */
uint8_t *phys_ram_dirty;              /* unused: QEMU's dirty map */
int phys_ram_size;

static void lcd_timer_cb(void *opaque)
{
    x49gp_t *x = opaque;
    x49gp_lcd_update(x);
    x49gp_mod_timer(x->lcd_timer, x49gp_get_clock() + X49GP_LCD_REFRESH_INTERVAL);
}

static int64_t clock_start;          /* set by the tests for a fixed start time; 0 means the computer's clock */
void x49gp_machine_set_clock(int64_t us) { clock_start = us; }

int x49gp_machine_init(const char *config)
{
    struct timeval tv; gettimeofday(&tv, NULL);
    clock_base = clock_start ? clock_start : tv.tv_sec * 1000000LL + tv.tv_usec;
    idle_us = 0; run_us = 0; cyc_base = 0; fclk = 75000000;

    x49gp = calloc(1, sizeof(x49gp_t));
    if (!x49gp) return -ENOMEM;
    INIT_LIST_HEAD(&x49gp->modules);
    x49gp->progname = "hp50g";
    x49gp->clk_tck = 100;
    x49gp->emulator_fclk = 75000000;
    x49gp->PCLK_ratio = 4;
    x49gp->PCLK = 75000000 / 4;

    memset(&cpu, 0, sizeof cpu);
    arm_reset(&cpu.core);
    x49gp->env = &cpu;
    cpu_single_env = &cpu;
    shim_bus.opaque = NULL;

    x49gp_timer_init(x49gp);
    x49gp->lcd_timer = x49gp_new_timer(X49GP_TIMER_VIRTUAL, lcd_timer_cb, x49gp);

    x49gp_module_t *m;
    if (x49gp_module_init(x49gp, "s3c2410-arm", cpu_init_mod, cpu_exit_mod, cpu_reset_mod, cpu_load, cpu_save, NULL, &m)
        || x49gp_module_register(m)) return -1;
    x49gp_flash_init(x49gp);
    x49gp_sram_init(x49gp);
    x49gp_s3c2410_init(x49gp);
    if (x49gp_modules_init(x49gp)) return -1;

    int error = x49gp_modules_load(x49gp, config);
    if (error) {
        if (error != -EAGAIN) return error;
        x49gp_modules_reset(x49gp, X49GP_RESET_POWER_ON);
    }
    x49gp_set_idle(x49gp, X49GP_ARM_RUN);
    x49gp_mod_timer(x49gp->lcd_timer, x49gp_get_clock());
    return 0;
}

int x49gp_machine_save(const char *config) { return x49gp_modules_save(x49gp, config); }

/* runs the machine for us microseconds of emulated time; returns the instructions run */
uint64_t x49gp_machine_run(int64_t us)
{
    int64_t end = x49gp_get_clock() + us;
    uint64_t start_steps = cpu.core.steps;
    while (x49gp_get_clock() < end) {
        int64_t now = x49gp_get_clock();
        int64_t until = next_expiry();
        if (until > end) until = end;
        if (x49gp->arm_idle == X49GP_ARM_RUN && !cpu.core.halted) {
            /* exactly the cycles until the clock reaches `until`: the first cycle count c with
               ((c - cyc_base) * 1000000) / (fclk * units) >= until - clock_base - idle_us - run_us, so a timer fires at the same
               instruction however the page slices the time */
            uint64_t target = cyc_base + ((uint64_t)(until - clock_base - idle_us - run_us) * fclk * ARM_CYCLE_UNITS + 999999) / 1000000;
            int64_t n = (int64_t)(target - cpu.core.cycles);
            if (n < 1) n = 1;
            if (n > 20000000) n = 20000000;
            run_until = until;
            x49gp_arm_idle_t prev = x49gp->arm_idle;
            arm_run(&cpu.core, &shim_bus, (int)n);
            run_until = INT64_MAX;
            if (x49gp->arm_idle != prev && x49gp->arm_idle == X49GP_ARM_OFF) {
                x49gp_lcd_update(x49gp);
                cpu_reset(&cpu);
                cpu.core.halted = 1;
            }
        } else {
            /* asleep or off: time passes to the next timer (or the end of this slice) */
            if (until > now) idle_us += until - now;
        }
        now = x49gp_get_clock();
        if (x49gp->arm_idle != X49GP_ARM_OFF) run_timers(X49GP_TIMER_VIRTUAL, now);
        run_timers(X49GP_TIMER_REALTIME, now);
    }
    return cpu.core.steps - start_steps;
}

/* one instruction, then any timers now due: for the tests' instruction-by-instruction comparisons */
void x49gp_machine_step(void)
{
    if (x49gp->arm_idle == X49GP_ARM_RUN && !cpu.core.halted) arm_run(&cpu.core, &shim_bus, 1);
    int64_t now = x49gp_get_clock();
    if (x49gp->arm_idle != X49GP_ARM_OFF) run_timers(X49GP_TIMER_VIRTUAL, now);
    run_timers(X49GP_TIMER_REALTIME, now);
}

/* ------------------------------------------------------------------ the beeper
   The 50g's beeper is on port B pin 2; for a tone the firmware makes the pin timer 2's output (TOUT2) and runs timer 2
   in auto-reload, a square wave at PCLK / (prescaler 1 + 1) / divider / (TCNTB2 + 1). The machine notes each change
   (on, off, a new pitch) with its emulated time, for the page to play. Checked after every write to the timers or
   port B (shim.c). */
uint32_t ldl_phys(target_phys_addr_t a);
static struct { double t_us, hz; } snd[256];
static int snd_head, snd_tail;
static double snd_hz;
void x49gp_sound_check(void)
{
    uint32_t tcfg0 = ldl_phys(0x51000000), tcfg1 = ldl_phys(0x51000004), tcon = ldl_phys(0x51000008);
    uint32_t tcntb2 = ldl_phys(0x51000024), gpbcon = ldl_phys(0x56000010);
    double hz = 0;
    if ((tcon & (1u << 12)) && ((gpbcon >> 4) & 3) == 2) {
        unsigned pre = (tcfg0 >> 8) & 0xff, mux = (tcfg1 >> 8) & 0xf;
        if (mux < 4) hz = (double)x49gp->PCLK / (pre + 1) / (2 << mux) / (tcntb2 + 1);
    }
    if (hz == snd_hz) return;
    snd_hz = hz;
    int next = (snd_head + 1) % 256;
    if (next == snd_tail) return;
    snd[snd_head].t_us = (double)(x49gp_get_clock() - clock_base); snd[snd_head].hz = hz; snd_head = next;
}
/* the next change: its time (microseconds since power on) and pitch (0: silent); returns 0 when there is none */
int x49gp_sound_read(double *t_us, double *hz)
{
    if (snd_tail == snd_head) return 0;
    *t_us = snd[snd_tail].t_us; *hz = snd[snd_tail].hz; snd_tail = (snd_tail + 1) % 256; return 1;
}

/* ------------------------------------------------------------------ the HP 82240 infrared printer
   The firmware sends the printer's "red-eye" infrared signal through SPI 0: each 1 bit is the LED on for one SPI bit
   time, so bytes of 10101010 are bursts of pulses at about 32.8 kHz. Red-eye: a byte is a frame of 3 start bursts in
   consecutive half-bits, then 12 bits (4 check bits, 8 data bits, the most significant first), a 1 being a burst in
   the first half of its bit time and a 0 in the second; a half-bit is 427.25 us (14 cycles of 32.768 kHz).
   The decoder rebuilds the bursts' times from the SPI bytes' times and reads the frames. */
#define HALF_NS 427246                /* 14 / 32768 s */
static int64_t ir_last_pulse_ns, ir_burst_ns[16];
static int ir_any;                   /* a pulse has been seen */
static int ir_nbursts;
static uint8_t prn_buf[8192];
static unsigned ir_bad;               /* frames that failed their checks (tests) */
unsigned x49gp_printer_errors(void) { return ir_bad; }
static int prn_head, prn_tail;
static void ir_frame_end(void)
{
    /* bursts of one frame: 3 start bursts, then one burst for each of the 12 bits. The half-bit is measured from the
       start bursts (the 50g's firmware times it with the watchdog: 409.6 us, within what the printer accepts) */
    if (ir_nbursts == 15) {
        int64_t t0 = ir_burst_ns[0], h = (ir_burst_ns[2] - t0) / 2;
        unsigned v = 0;
        int ok = h > HALF_NS / 2 && h < HALF_NS * 2;
        for (int k = 0; ok && k < 12; k++) {
            int64_t slot = ((ir_burst_ns[3 + k] - t0) * 2 + h) / (2 * h);     /* the nearest half-bit */
            if (slot == 3 + 2 * k) v = (v << 1) | 1;
            else if (slot == 4 + 2 * k) v = v << 1;
            else ok = 0;
        }
        /* the 4 check bits: each the parity of the data bits under its mask (HP 82240 red-eye) */
        static const uint8_t mask[4] = { 0x8b, 0xd5, 0xe6, 0x78 };
        for (int c = 0; ok && c < 4; c++)
            if (((v >> (8 + c)) & 1) != (unsigned)__builtin_parity(v & 0xff & mask[c])) ok = 0;
        if (!ok) ir_bad++;
        int next = (prn_head + 1) % (int)sizeof prn_buf;
        if (ok && next != prn_tail) { prn_buf[prn_head] = v & 0xff; prn_head = next; }
    }
    ir_nbursts = 0;
}
void x49gp_spi_tx(x49gp_t *x, int channel, uint8_t byte, int64_t start_us, int64_t bit_ns)
{
    (void)x;
    if (channel != 0) return;
    for (int i = 0; i < 8; i++) {
        if (!(byte & (0x80 >> i))) continue;
        int64_t t = start_us * 1000 + i * bit_ns;
        if (!ir_any || t - ir_last_pulse_ns > 100000) {   /* a gap of more than 100 us: a new burst */
            if (ir_nbursts && t - ir_burst_ns[ir_nbursts - 1] > 4 * HALF_NS) ir_frame_end();
            if (ir_nbursts < 16) ir_burst_ns[ir_nbursts++] = t;
        }
        ir_last_pulse_ns = t; ir_any = 1;
    }
}
int x49gp_printer_read(void)
{
    if (ir_nbursts && x49gp_get_clock() * 1000 - ir_last_pulse_ns > 4 * HALF_NS) ir_frame_end();
    if (prn_tail == prn_head) return -1;
    int b = prn_buf[prn_tail]; prn_tail = (prn_tail + 1) % (int)sizeof prn_buf; return b;
}

/* ------------------------------------------------------------------ keys (as x49gp's ui.c) */
int x49gp_key_count(void) { return (int)KEYS50; }
const char *x49gp_key_name(int i) { return i >= 0 && i < (int)KEYS50 ? keys50[i].name : NULL; }
int x49gp_key_find(const char *name)
{
    for (int i = 0; i < (int)KEYS50; i++) if (!strcmp(keys50[i].name, name)) return i;
    return -1;
}
void x49gp_key(int i, int down)
{
    if (i < 0 || i >= (int)KEYS50) return;
    const key50_t *k = &keys50[i];
    if (k->rowbit) {          /* the order of x49gp's ui.c: the interrupt line, then the matrix */
        s3c2410_io_port_g_set_bit(x49gp, k->eint, down);
        if (down) { x49gp->keybycol[k->column] |= k->rowbit; x49gp->keybyrow[k->row] |= k->columnbit; }
        else { x49gp->keybycol[k->column] &= ~k->rowbit; x49gp->keybyrow[k->row] &= ~k->columnbit; }
    } else {
        s3c2410_io_port_f_set_bit(x49gp, k->eint, down);
    }
}

/* ------------------------------------------------------------------ the Saturn memory the RPL system lives in
   The 50g runs HP's RPL system on a Saturn emulator in the ARM firmware. Its state is in SRAM at 0x08003340 (x49gp's
   saturn.h); its table read_map gives the ARM address of each page of 4096 nibbles (2 KB), the low nibble of each
   byte first (x49gp's sram.c). With firmware 2.15 the table starts one word later, at 0x08003344: there page 0 is
   flash 0x60000, page 0x7F flash 0x9F800 and page 0x80 RAM 0x08040000, each page 0x800 bytes after the last. Reads only: for the Stack panel, Copy and the tests. A page outside SRAM and
   flash reads as 0. */
uint32_t ldl_phys(target_phys_addr_t a);
static int saturn_byte(uint32_t saddr)
{
    saddr &= 0xfffff;
    uint32_t page = ldl_phys(0x08003344 + 4 * (saddr >> 12));
    uint32_t a = page | ((saddr >> 1) & 0x7ff);
    if (!(a < 0x00200000 || (a >= 0x08000000 && a < 0x08080000))) return 0;   /* flash or SRAM only */
    uint32_t w = ldl_phys(a & ~3u);
    return (w >> (8 * (a & 3))) & 0xff;
}
void x49gp_saturn_nibbles(uint32_t saddr, int n, uint8_t *out)
{
    for (int i = 0; i < n; i++) {
        uint32_t s = saddr + i;
        out[i] = (saturn_byte(s) >> ((s & 1) * 4)) & 0xf;
    }
}

/* ------------------------------------------------------------------ the display, for the page */
extern uint8_t x49gp_lcd_fb[80 * 131];
extern uint8_t x49gp_lcd_ann[6];
extern int x49gp_lcd_on;
const uint8_t *x49gp_display(void) { return x49gp_lcd_fb; }
const uint8_t *x49gp_annunciators(void) { return x49gp_lcd_ann; }
int x49gp_display_on(void) { return x49gp_lcd_on; }
const ARMState *x49gp_core(void) { return &cpu.core; }

/* ------------------------------------------------------------------ the QEMU block layer is not used */
int bdrv_init_called;
void bdrv_init(void) { bdrv_init_called = 1; }
BlockDriverState *bdrv_new(const char *name) { (void)name; return NULL; }
void bdrv_delete(BlockDriverState *bs) { (void)bs; }
int bdrv_open(BlockDriverState *bs, const char *f, int flags) { (void)bs; (void)f; (void)flags; return -1; }
int bdrv_pread(BlockDriverState *bs, int64_t o, void *b, int n) { (void)bs; (void)o; (void)b; (void)n; return -1; }
int bdrv_pwrite(BlockDriverState *bs, int64_t o, const void *b, int n) { (void)bs; (void)o; (void)b; (void)n; return -1; }
