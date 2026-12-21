/*
 * export_policy.c — Schreibgeschützter Ubuntu-/WSL-Konfigurationssammler für Lab 06.
 * Liest /etc/login.defs, sshd_config und passende SSH-Drop-in-Dateien.
 * Gibt einen JSON-Entwurf aus, ohne die Systemkonfiguration zu verändern.
 */

#define _POSIX_C_SOURCE 200809L

#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define LINE_BUF_SIZE 1024
#define MAX_CONF_FILES 64
#define MAX_PATH_LEN 512

typedef struct {
    int has_pass_min_len;
    long pass_min_len;
    int has_pass_max_days;
    long pass_max_days;
    int has_login_defs_file;
    int has_sshd_file;
    int sshd_match_seen;
    int has_root_login;
    char root_login[32];
    int has_pw_auth;
    char pw_auth[16];
    int has_kbd_auth;
    char kbd_auth[16];
    int has_auth_methods;
    char auth_methods[128];
    int has_max_auth_tries;
    long max_auth_tries;
    int include_depth;
} ConfigState;

static char *trim_whitespace(char *s) {
    while (*s && isspace((unsigned char)*s)) {
        s++;
    }
    size_t len = strlen(s);
    while (len > 0 && isspace((unsigned char)s[len - 1])) {
        s[--len] = '\0';
    }
    return s;
}

static void str_to_lower(char *s) {
    for (; *s; s++) {
        *s = (char)tolower((unsigned char)*s);
    }
}

static int parse_strict_long(const char *s, long *out) {
    if (!s || *s == '\0') {
        return 0;
    }
    char *end = NULL;
    errno = 0;
    long value = strtol(s, &end, 10);
    if (errno != 0 || end == s || *end != '\0') {
        return 0;
    }
    *out = value;
    return 1;
}

static void print_json_escaped(const char *s) {
    putchar('"');
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"') {
            fputs("\\\"", stdout);
        } else if (c == '\\') {
            fputs("\\\\", stdout);
        } else if (c == '\b') {
            fputs("\\b", stdout);
        } else if (c == '\f') {
            fputs("\\f", stdout);
        } else if (c == '\n') {
            fputs("\\n", stdout);
        } else if (c == '\r') {
            fputs("\\r", stdout);
        } else if (c == '\t') {
            fputs("\\t", stdout);
        } else if (c < 0x20) {
            printf("\\u%04x", c);
        } else {
            putchar((int)c);
        }
    }
    putchar('"');
}

static void copy_lower_bounded(char *dst, size_t dst_size, const char *src) {
    size_t i = 0;
    for (; i + 1 < dst_size && src[i] != '\0'; i++) {
        dst[i] = (char)tolower((unsigned char)src[i]);
    }
    dst[i] = '\0';
}

static int cmp_str_ptr(const void *a, const void *b) {
    const char *sa = *(const char *const *)a;
    const char *sb = *(const char *const *)b;
    return strcmp(sa, sb);
}

static void parse_login_defs(const char *path, ConfigState *st) {
    FILE *fp = fopen(path, "r");
    if (!fp) {
        return;
    }
    st->has_login_defs_file = 1;

    char buf[LINE_BUF_SIZE];
    while (fgets(buf, sizeof(buf), fp)) {
        char *line = trim_whitespace(buf);
        if (*line == '\0' || *line == '#') {
            continue;
        }
        char *hash = strchr(line, '#');
        if (hash) {
            *hash = '\0';
            line = trim_whitespace(line);
        }
        char *key = line;
        char *p = line;
        while (*p && !isspace((unsigned char)*p)) {
            p++;
        }
        if (*p == '\0') {
            continue;
        }
        *p++ = '\0';
        char *value = trim_whitespace(p);
        long num = 0;
        if (strcmp(key, "PASS_MIN_LEN") == 0 &&
            parse_strict_long(value, &num)) {
            st->has_pass_min_len = 1;
            st->pass_min_len = num;
        } else if (strcmp(key, "PASS_MAX_DAYS") == 0 &&
                   parse_strict_long(value, &num)) {
            st->has_pass_max_days = 1;
            st->pass_max_days = num;
        }
    }
    fclose(fp);
}

static void parse_sshd_file(const char *path, const char *dropin_dir,
                            ConfigState *st);

static void parse_dropin_dir(const char *dir_path, ConfigState *st) {
    if (!dir_path || st->include_depth > 2) {
        return;
    }
    DIR *dp = opendir(dir_path);
    if (!dp) {
        return;
    }
    char *files[MAX_CONF_FILES];
    size_t count = 0;
    struct dirent *ent;
    while ((ent = readdir(dp)) != NULL && count < MAX_CONF_FILES) {
        size_t n = strlen(ent->d_name);
        if (n > 5 && strcmp(ent->d_name + n - 5, ".conf") == 0) {
            char full[MAX_PATH_LEN];
            int wrote = snprintf(full, sizeof(full), "%s/%s", dir_path,
                                 ent->d_name);
            if (wrote > 0 && (size_t)wrote < sizeof(full)) {
                char *dup = strdup(full);
                if (dup) {
                    files[count++] = dup;
                }
            }
        }
    }
    closedir(dp);

    qsort(files, count, sizeof(files[0]), cmp_str_ptr);
    st->include_depth++;
    for (size_t i = 0; i < count; i++) {
        parse_sshd_file(files[i], NULL, st);
        free(files[i]);
    }
    st->include_depth--;
}

static void parse_sshd_file(const char *path, const char *dropin_dir,
                            ConfigState *st) {
    FILE *fp = fopen(path, "r");
    if (!fp) {
        return;
    }
    st->has_sshd_file = 1;

    char buf[LINE_BUF_SIZE];
    while (fgets(buf, sizeof(buf), fp)) {
        char *line = trim_whitespace(buf);
        if (*line == '\0' || *line == '#') {
            continue;
        }
        char *key = line;
        char *p = line;
        while (*p && !isspace((unsigned char)*p) && *p != '=') {
            p++;
        }
        if (*p == '\0') {
            continue;
        }
        *p++ = '\0';
        while (*p && (isspace((unsigned char)*p) || *p == '=')) {
            p++;
        }
        char *value = trim_whitespace(p);
        str_to_lower(key);

        if (strcmp(key, "match") == 0) {
            st->sshd_match_seen = 1;
            break;
        }
        if (strcmp(key, "include") == 0 && dropin_dir != NULL) {
            if (strstr(value, "sshd_config.d") != NULL) {
                parse_dropin_dir(dropin_dir, st);
            }
            continue;
        }

        if (strcmp(key, "permitrootlogin") == 0 && !st->has_root_login) {
            st->has_root_login = 1;
            copy_lower_bounded(st->root_login, sizeof(st->root_login), value);
        } else if (strcmp(key, "passwordauthentication") == 0 &&
                   !st->has_pw_auth) {
            st->has_pw_auth = 1;
            copy_lower_bounded(st->pw_auth, sizeof(st->pw_auth), value);
        } else if ((strcmp(key, "kbdinteractiveauthentication") == 0 ||
                    strcmp(key, "challengeresponseauthentication") == 0) &&
                   !st->has_kbd_auth) {
            st->has_kbd_auth = 1;
            copy_lower_bounded(st->kbd_auth, sizeof(st->kbd_auth), value);
        } else if (strcmp(key, "authenticationmethods") == 0 &&
                   !st->has_auth_methods) {
            st->has_auth_methods = 1;
            copy_lower_bounded(st->auth_methods, sizeof(st->auth_methods),
                               value);
        } else if (strcmp(key, "maxauthtries") == 0 &&
                   !st->has_max_auth_tries) {
            long num = 0;
            if (parse_strict_long(value, &num) && num >= 0) {
                st->has_max_auth_tries = 1;
                st->max_auth_tries = num;
            }
        }
    }
    fclose(fp);
}

static void print_usage(const char *prog) {
    fprintf(stderr,
            "Aufruf: %s [--login-defs PFAD] [--sshd-config PFAD] "
            "[--sshd-dir PFAD]\n",
            prog);
}

int main(int argc, char **argv) {
    const char *login_defs_path = "/etc/login.defs";
    const char *sshd_config_path = "/etc/ssh/sshd_config";
    const char *sshd_dir_path = "/etc/ssh/sshd_config.d";

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--login-defs") == 0 && i + 1 < argc) {
            login_defs_path = argv[++i];
        } else if (strcmp(argv[i], "--sshd-config") == 0 && i + 1 < argc) {
            sshd_config_path = argv[++i];
        } else if (strcmp(argv[i], "--sshd-dir") == 0 && i + 1 < argc) {
            sshd_dir_path = argv[++i];
        } else if (strcmp(argv[i], "-h") == 0 ||
                   strcmp(argv[i], "--help") == 0) {
            print_usage(argv[0]);
            return 0;
        } else {
            print_usage(argv[0]);
            return 2;
        }
    }

    ConfigState st;
    memset(&st, 0, sizeof(st));
    parse_login_defs(login_defs_path, &st);
    parse_sshd_file(sshd_config_path, sshd_dir_path, &st);

    char host[128] = "unknown";
    if (gethostname(host, sizeof(host) - 1) != 0) {
        strncpy(host, "unknown", sizeof(host) - 1);
    }
    host[sizeof(host) - 1] = '\0';
    long eff_max_tries = st.has_max_auth_tries
                             ? st.max_auth_tries
                             : (st.has_sshd_file ? 6 : -1);

    puts("{");
    fputs("  \"environment\": ", stdout);
    print_json_escaped(host);
    puts(",");
    if (st.has_pass_min_len) {
        printf("  \"min_password_length\": %ld,\n", st.pass_min_len);
    }
    if (st.has_pass_max_days) {
        long mapped_expiry =
            (st.pass_max_days >= 99999) ? 0 : st.pass_max_days;
        printf("  \"forced_periodic_expiry_days\": %ld,\n", mapped_expiry);
    }
    if (eff_max_tries >= 0) {
        printf("  \"max_failed_attempts\": %ld,\n", eff_max_tries);
    }

    puts("  \"_raw_sources\": {");
    printf("    \"login_defs_found\": %s,\n",
           st.has_login_defs_file ? "true" : "false");
    printf("    \"sshd_config_found\": %s,\n",
           st.has_sshd_file ? "true" : "false");
    printf("    \"PASS_MIN_LEN\": ");
    if (st.has_pass_min_len) {
        printf("%ld,\n", st.pass_min_len);
    } else {
        puts("null,");
    }
    printf("    \"PASS_MAX_DAYS\": ");
    if (st.has_pass_max_days) {
        printf("%ld,\n", st.pass_max_days);
    } else {
        puts("null,");
    }
    fputs("    \"PermitRootLogin\": ", stdout);
    if (st.has_root_login) {
        print_json_escaped(st.root_login);
        puts(",");
    } else {
        puts("null,");
    }
    fputs("    \"PasswordAuthentication\": ", stdout);
    if (st.has_pw_auth) {
        print_json_escaped(st.pw_auth);
        puts(",");
    } else {
        puts("null,");
    }
    fputs("    \"KbdInteractiveAuthentication\": ", stdout);
    if (st.has_kbd_auth) {
        print_json_escaped(st.kbd_auth);
        puts(",");
    } else {
        puts("null,");
    }
    fputs("    \"AuthenticationMethods\": ", stdout);
    if (st.has_auth_methods) {
        print_json_escaped(st.auth_methods);
        puts(",");
    } else {
        puts("null,");
    }
    printf("    \"MaxAuthTries_explicit\": ");
    if (st.has_max_auth_tries) {
        printf("%ld,\n", st.max_auth_tries);
    } else {
        puts("null,");
    }
    printf("    \"sshd_match_block_seen\": %s\n",
           st.sshd_match_seen ? "true" : "false");
    puts("  },");
    puts("  \"_manual_review_required\": [");
    puts("    \"breached_password_check (check PAM pam_pwquality / dictionary rules)\",");
    puts("    \"mfa_enabled_privileged (check PAM /etc/pam.d/sudo & FIDO2/TOTP)\",");
    puts("    \"phishing_resistant_mfa_remote (verify AuthenticationMethods + /etc/pam.d/sshd)\",");
    puts("    \"shared_admin_accounts (audit /etc/passwd UID 0 and sudoers policy)\",");
    puts("    \"password_manager_approved (organizational IT policy)\"");
    puts("  ],");
    puts("  \"_notes\": \"PASS_MAX_DAYS >= 99999 mapped to 0 (no forced expiry). OpenSSH uses first-match-wins; verify full effective config with 'sudo sshd -T' when available.\"");
    puts("}");
    return 0;
}
