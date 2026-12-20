/* glib.c: a small key file store in place of GLib's, for x49gp's module state. CryptSecure (Opey's IT), GPL-2.0-or-later. */
#include "glib.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#include <fcntl.h>
#include <unistd.h>

typedef struct Ent { char *group, *key, *value; struct Ent *next; } Ent;
struct GKeyFile { Ent *head, *tail; };

static char *sdup(const char *s) { size_t n = strlen(s) + 1; char *d = malloc(n); memcpy(d, s, n); return d; }

GKeyFile *g_key_file_new(void) { return calloc(1, sizeof(GKeyFile)); }
void g_key_file_free(GKeyFile *k)
{
    if (!k) return;
    for (Ent *e = k->head, *n; e; e = n) { n = e->next; free(e->group); free(e->key); free(e->value); free(e); }
    free(k);
}
static Ent *find(GKeyFile *k, const char *g, const char *key)
{
    for (Ent *e = k->head; e; e = e->next) if (!strcmp(e->group, g) && !strcmp(e->key, key)) return e;
    return NULL;
}
void g_key_file_set_value(GKeyFile *k, const char *g, const char *key, const char *v)
{
    Ent *e = find(k, g, key);
    if (e) { free(e->value); e->value = sdup(v); return; }
    /* keep a group's keys together: insert after the group's last key, else at the end */
    e = calloc(1, sizeof(Ent)); e->group = sdup(g); e->key = sdup(key); e->value = sdup(v);
    Ent *last = NULL;
    for (Ent *x = k->head; x; x = x->next) if (!strcmp(x->group, g)) last = x;
    if (last) { e->next = last->next; last->next = e; if (k->tail == last) k->tail = e; }
    else { if (k->tail) k->tail->next = e; else k->head = e; k->tail = e; }
}
static GError not_found = { "key not found" };
static GError load_failed = { "cannot read the file" };
gchar *g_key_file_get_value(GKeyFile *k, const char *g, const char *key, GError **err)
{
    Ent *e = find(k, g, key);
    if (!e) { if (err) *err = &not_found; return NULL; }
    return sdup(e->value);
}
gchar *g_key_file_get_string(GKeyFile *k, const char *g, const char *key, GError **err)
{ return g_key_file_get_value(k, g, key, err); }

gboolean g_key_file_load_from_data(GKeyFile *k, const char *data, size_t len, int flags, GError **err)
{
    (void)flags; (void)err;
    char group[1024] = "";
    size_t i = 0;
    while (i < len) {
        size_t j = i; while (j < len && data[j] != '\n') j++;
        char line[1024]; size_t n = j - i < sizeof line - 1 ? j - i : sizeof line - 1;
        memcpy(line, data + i, n); line[n] = 0;
        if (n && line[n - 1] == '\r') line[--n] = 0;
        if (line[0] == '[') { char *c = strchr(line, ']'); if (c) { *c = 0; snprintf(group, sizeof group, "%s", line + 1); } }
        else if (line[0] && line[0] != '#') {
            char *eq = strchr(line, '=');
            if (eq) { *eq = 0; g_key_file_set_value(k, group, line, eq + 1); }
        }
        i = j + 1;
    }
    return TRUE;
}
gboolean g_key_file_load_from_file(GKeyFile *k, const char *file, int flags, GError **err)
{
    /* open/read, so the web build's in-memory files serve it too */
    int fd = open(file, O_RDONLY);
    if (fd < 0) { if (err) *err = &load_failed; return FALSE; }
    size_t cap = 4096, n = 0; char *b = malloc(cap);
    for (;;) { if (n == cap) b = realloc(b, cap *= 2); ssize_t r = read(fd, b + n, cap - n); if (r <= 0) break; n += r; }
    close(fd);
    gboolean ok = g_key_file_load_from_data(k, b, n, flags, err);
    free(b); return ok;
}
gchar *g_key_file_to_data(GKeyFile *k, gsize *len, GError **err)
{
    (void)err;
    size_t cap = 4096, n = 0; char *out = malloc(cap); out[0] = 0;
    const char *cur = NULL;
    for (Ent *e = k->head; e; e = e->next) {
        size_t need = strlen(e->group) + strlen(e->key) + strlen(e->value) + 8;
        if (n + need >= cap) { while (n + need >= cap) cap *= 2; out = realloc(out, cap); }
        if (!cur || strcmp(cur, e->group)) { n += sprintf(out + n, "%s[%s]\n", cur ? "\n" : "", e->group); cur = e->group; }
        n += sprintf(out + n, "%s=%s\n", e->key, e->value);
    }
    if (len) *len = n;
    return out;
}
void g_free(void *p) { free(p); }
gboolean g_path_is_absolute(const char *p) { return p && p[0] == '/'; }
const gchar *g_get_home_dir(void) { const char *h = getenv("HOME"); return h ? h : "/"; }
gchar *g_build_filename(const gchar *first, ...)
{
    va_list ap; char buf[4096]; size_t n = 0; buf[0] = 0;
    const char *s = first;
    va_start(ap, first);
    while (s) {
        if (*s) n += snprintf(buf + n, sizeof buf - n, "%s%s", (n && buf[n - 1] != '/') ? "/" : "", s);
        s = va_arg(ap, const char *);
    }
    va_end(ap);
    return sdup(buf);
}
