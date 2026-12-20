/* sim50.c: runs the 50g machine natively for tests. CryptSecure (Opey's IT), GPL-2.0-or-later.
   SIM50_CLOCK_MS fixes the start time (milliseconds since 1970) so runs repeat exactly.
   sim50 CONFIG SCRIPT: the script's lines are
     run MS             run for MS milliseconds of emulated time
     key NAME [MS]      press a key, hold it MS ms (default 80), release, then run 300 ms
     shot FILE.pgm      save the display (131 x 80, 4x scale) as a PGM picture
     ann                print the annunciators
     pc                 print the program counter, mode and instruction count
     save               save the machine's state to CONFIG */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../shim/machine.h"
uint32_t ldl_phys(uintptr_t addr);

static void shot(const char *f)
{
    const uint8_t *fb = x49gp_display();
    FILE *o = fopen(f, "wb");
    fprintf(o, "P5\n%d %d\n255\n", 131 * 4, 80 * 4);
    for (int y = 0; y < 80 * 4; y++)
        for (int x = 0; x < 131 * 4; x++) fputc(255 - fb[(y / 4) * 131 + x / 4] * 17, o);
    fclose(o);
}

int main(int argc, char **argv)
{
    if (argc < 3) { fprintf(stderr, "usage: sim50 CONFIG SCRIPT\n"); return 2; }
    if (getenv("SIM50_CLOCK_MS")) x49gp_machine_set_clock(atoll(getenv("SIM50_CLOCK_MS")) * 1000);
    int e = x49gp_machine_init(argv[1]);
    if (e) { fprintf(stderr, "init failed: %d\n", e); return 1; }
    FILE *sc = fopen(argv[2], "r");
    char line[256];
    while (fgets(line, sizeof line, sc)) {
        char cmd[32] = "", a[128] = ""; int ms = 0;
        if (sscanf(line, "%31s %127s %d", cmd, a, &ms) < 1 || cmd[0] == '#') continue;
        if (!strcmp(cmd, "run")) x49gp_machine_run((int64_t)atoi(a) * 1000);
        else if (!strcmp(cmd, "step")) { int n = atoi(a); for (int i = 0; i < n; i++) { x49gp_machine_step(); const ARMState *c = x49gp_core(); for (int j = 0; j < 16; j++) printf("%08x%c", c->r[j], j == 15 ? '\n' : ' '); } }
        else if (!strcmp(cmd, "runus")) x49gp_machine_run((int64_t)atoi(a));
        else if (!strcmp(cmd, "key")) {
            int k = x49gp_key_find(a);
            if (k < 0) { fprintf(stderr, "no key %s\n", a); return 1; }
            x49gp_key(k, 1); x49gp_machine_run((ms ? ms : 80) * 1000LL);
            x49gp_key(k, 0); x49gp_machine_run(300000);
        }
        else if (!strcmp(cmd, "shot")) shot(a);
        else if (!strcmp(cmd, "ann")) { const uint8_t *n = x49gp_annunciators(); printf("ann %d %d %d %d %d %d on=%d\n", n[0], n[1], n[2], n[3], n[4], n[5], x49gp_display_on()); }
        else if (!strcmp(cmd, "pc")) { const ARMState *c = x49gp_core(); printf("pc %08x cpsr %08x steps %llu halted %d\n", c->r[15], arm_get_cpsr(c), (unsigned long long)c->steps, c->halted); }
        else if (!strcmp(cmd, "regs")) { const ARMState *c = x49gp_core(); for (int i = 0; i < 16; i++) printf("r%d=%08x%c", i, c->r[i], i % 8 == 7 ? '\n' : ' '); printf("mmu ctrl %08x ttb %08x\n", c->cp15_ctrl, c->cp15_ttb); }
        else if (!strcmp(cmd, "mem")) { uint32_t ad = strtoul(a, 0, 16); printf("mem %08x: %08x %08x %08x %08x\n", ad, ldl_phys(ad), ldl_phys(ad + 4), ldl_phys(ad + 8), ldl_phys(ad + 12)); }
        else if (!strcmp(cmd, "sound")) { double t, hz; while (x49gp_sound_read(&t, &hz)) printf("sound %.0f us %.1f Hz\n", t, hz); }
        else if (!strcmp(cmd, "printer")) { int b, n = 0; printf("printer:"); while ((b = x49gp_printer_read()) >= 0) { printf(" %02x", b); n++; } printf(" (%d bytes, %u bad frames)\n", n, x49gp_printer_errors()); }
        else if (!strcmp(cmd, "save")) x49gp_machine_save(argv[1]);
        fflush(stdout);
    }
    return 0;
}
