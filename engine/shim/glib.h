/* glib.h: the few GLib calls x49gp's modules use (a key file of [section] key=value, paths, free).
   CryptSecure (Opey's IT), GPL-2.0-or-later. */
#ifndef SHIM_GLIB_H
#define SHIM_GLIB_H
#include <stddef.h>
#include <stdint.h>
typedef char gchar;
typedef int gboolean;
typedef size_t gsize;
typedef struct { const char *message; } GError;
typedef struct GKeyFile GKeyFile;
#ifndef TRUE
#define TRUE 1
#define FALSE 0
#endif
#define G_KEY_FILE_NONE 0
#define G_KEY_FILE_KEEP_COMMENTS 1

GKeyFile *g_key_file_new(void);
void g_key_file_free(GKeyFile *k);
gboolean g_key_file_load_from_file(GKeyFile *k, const char *file, int flags, GError **err);
gboolean g_key_file_load_from_data(GKeyFile *k, const char *data, size_t len, int flags, GError **err);
gchar *g_key_file_to_data(GKeyFile *k, gsize *len, GError **err);
gchar *g_key_file_get_value(GKeyFile *k, const char *group, const char *key, GError **err);
gchar *g_key_file_get_string(GKeyFile *k, const char *group, const char *key, GError **err);
void g_key_file_set_value(GKeyFile *k, const char *group, const char *key, const char *value);
void g_free(void *p);
gboolean g_path_is_absolute(const char *p);
const gchar *g_get_home_dir(void);
gchar *g_build_filename(const gchar *first, ...);
#endif
