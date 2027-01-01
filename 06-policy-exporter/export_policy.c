/*
 * export_policy.c — Schreibgeschützter Ubuntu-/WSL-Konfigurationssammler.
 * Liest Login- und SSH-Konfiguration und gibt einen JSON-Entwurf aus.
 */

#define _POSIX_C_SOURCE 200809L

#include <ctype.h>
#include <dirent.h>
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

typedef struct {
    int has_pass_min_len;
    long pass_min_len;
    int has_pass_max_days;
    long pass_max_days;
    int has_login_defs_file;
    int has_sshd_file;
    int sshd_match_seen;
    char *root_login;
    char *pw_auth;
    char *kbd_auth;
    char *auth_methods;
    int has_max_auth_tries;
    long max_auth_tries;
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

static int parse_nonneg_long(const char *s, long *out) {
    if (!s || *s == '\0') {
        return 0;
    }
    for (const char *p = s; *p; p++) {
        if (!isdigit((unsigned char)*p)) {
            return 0;
        }
    }

    char *end = NULL;
    errno = 0;
    long value = strtol(s, &end, 10);
    if (errno == ERANGE || end == s || *end != '\0' || value < 0) {
        return 0;
    }
    *out = value;
    return 1;
}

static char *dup_lower(const char *s) {
    size_t len = strlen(s);
    char *copy = malloc(len + 1);
    if (!copy) {
        return NULL;
    }
    for (size_t i = 0; i < len; i++) {
        copy[i] = (char)tolower((unsigned char)s[i]);
    }
    copy[len] = '\0';
    return copy;
}

static int set_first_value(char **destination, const char *value) {
    if (*destination) {
        return 1;
    }
    *destination = dup_lower(value);
    return *destination != NULL;
}

static void free_state(ConfigState *state) {
    free(state->root_login);
    free(state->pw_auth);
    free(state->kbd_auth);
    free(state->auth_methods);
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

static int cmp_str_ptr(const void *a, const void *b) {
    const char *sa = *(const char *const *)a;
    const char *sb = *(const char *const *)b;
    return strcmp(sa, sb);
}

static int add_dropin(char ***files, size_t *count, size_t *capacity,
                      const char *dir, const char *name) {
    size_t dir_len = strlen(dir);
    size_t name_len = strlen(name);
    if (dir_len > SIZE_MAX - name_len - 2) {
        return 0;
    }
    char *path = malloc(dir_len + name_len + 2);
    if (!path) {
        return 0;
    }
    snprintf(path, dir_len + name_len + 2, "%s/%s", dir, name);

    if (*count == *capacity) {
        size_t next_capacity = *capacity ? *capacity * 2 : 8;
        if (next_capacity < *capacity ||
            next_capacity > SIZE_MAX / sizeof(**files)) {
            free(path);
            return 0;
        }
        char **next = realloc(*files, next_capacity * sizeof(**files));
        if (!next) {
            free(path);
            return 0;
        }
        *files = next;
        *capacity = next_capacity;
    }
    (*files)[(*count)++] = path;
    return 1;
}

static int parse_sshd_file(const char *path, const char *dropin_dir,
                           int skip_non_regular, ConfigState *state);

static int parse_dropin_dir(const char *dir_path, ConfigState *state) {
    DIR *dir = opendir(dir_path);
    if (!dir) {
        return 1;
    }

    char **files = NULL;
    size_t count = 0;
    size_t capacity = 0;
    struct dirent *entry;
    while ((entry = readdir(dir)) != NULL) {
        size_t name_len = strlen(entry->d_name);
        if (entry->d_name[0] == '.' || name_len <= 5 ||
            strcmp(entry->d_name + name_len - 5, ".conf") != 0) {
            continue;
        }
        if (!add_dropin(&files, &count, &capacity, dir_path, entry->d_name)) {
            closedir(dir);
            for (size_t i = 0; i < count; i++) {
                free(files[i]);
            }
            free(files);
            return 0;
        }
    }
    closedir(dir);

    if (count > 1) {
        qsort(files, count, sizeof(*files), cmp_str_ptr);
    }
    int ok = 1;
    for (size_t i = 0; i < count; i++) {
        if (!parse_sshd_file(files[i], NULL, 1, state)) {
            ok = 0;
        }
        free(files[i]);
        if (state->sshd_match_seen) {
            for (size_t j = i + 1; j < count; j++) {
                free(files[j]);
            }
            break;
        }
    }
    free(files);
    return ok;
}

static int parse_login_defs(const char *path, ConfigState *state) {
    FILE *file = fopen(path, "r");
    if (!file) {
        return 1;
    }
    struct stat info;
    if (fstat(fileno(file), &info) == 0 && S_ISDIR(info.st_mode)) {
        fclose(file);
        return 1;
    }
    state->has_login_defs_file = 1;

    char *line = NULL;
    size_t capacity = 0;
    ssize_t length;
    int ok = 1;
    while ((length = getline(&line, &capacity, file)) != -1) {
        (void)length;
        char *hash = strchr(line, '#');
        if (hash) {
            *hash = '\0';
        }
        char *text = trim_whitespace(line);
        if (*text == '\0') {
            continue;
        }
        char *key = text;
        char *value = key;
        while (*value && !isspace((unsigned char)*value)) {
            value++;
        }
        if (*value == '\0') {
            continue;
        }
        *value++ = '\0';
        value = trim_whitespace(value);

        long number;
        if (strcmp(key, "PASS_MIN_LEN") == 0 &&
            parse_nonneg_long(value, &number)) {
            state->has_pass_min_len = 1;
            state->pass_min_len = number;
        } else if (strcmp(key, "PASS_MAX_DAYS") == 0 &&
                   parse_nonneg_long(value, &number)) {
            state->has_pass_max_days = 1;
            state->pass_max_days = number;
        }
    }
    if (ferror(file)) {
        ok = 0;
    }
    free(line);
    fclose(file);
    return ok;
}

static int parse_sshd_file(const char *path, const char *dropin_dir,
                           int skip_non_regular, ConfigState *state) {
    FILE *file = fopen(path, "r");
    if (!file) {
        return 1;
    }
    struct stat info;
    if (fstat(fileno(file), &info) != 0 ||
        (skip_non_regular ? !S_ISREG(info.st_mode) : S_ISDIR(info.st_mode))) {
        fclose(file);
        return 1;
    }
    state->has_sshd_file = 1;

    char *line = NULL;
    size_t capacity = 0;
    ssize_t length;
    int ok = 1;
    while ((length = getline(&line, &capacity, file)) != -1) {
        (void)length;
        char *hash = strchr(line, '#');
        if (hash) {
            *hash = '\0';
        }
        char *text = trim_whitespace(line);
        if (*text == '\0') {
            continue;
        }

        char *key = text;
        char *value = text;
        while (*value && !isspace((unsigned char)*value) && *value != '=') {
            value++;
        }
        if (*value == '\0') {
            continue;
        }
        *value++ = '\0';
        while (*value && (isspace((unsigned char)*value) || *value == '=')) {
            value++;
        }
        value = trim_whitespace(value);
        if (*value == '\0') {
            continue;
        }
        str_to_lower(key);

        if (strcmp(key, "match") == 0) {
            state->sshd_match_seen = 1;
            break;
        }
        if (strcmp(key, "include") == 0 && dropin_dir &&
            strstr(value, "sshd_config.d") != NULL) {
            if (!parse_dropin_dir(dropin_dir, state)) {
                ok = 0;
            }
            if (state->sshd_match_seen) {
                break;
            }
            continue;
        }

        if (strcmp(key, "permitrootlogin") == 0) {
            ok = set_first_value(&state->root_login, value) && ok;
        } else if (strcmp(key, "passwordauthentication") == 0) {
            ok = set_first_value(&state->pw_auth, value) && ok;
        } else if (strcmp(key, "kbdinteractiveauthentication") == 0 ||
                   strcmp(key, "challengeresponseauthentication") == 0) {
            ok = set_first_value(&state->kbd_auth, value) && ok;
        } else if (strcmp(key, "authenticationmethods") == 0) {
            ok = set_first_value(&state->auth_methods, value) && ok;
        } else if (strcmp(key, "maxauthtries") == 0 &&
                   !state->has_max_auth_tries) {
            long number;
            if (parse_nonneg_long(value, &number)) {
                state->has_max_auth_tries = 1;
                state->max_auth_tries = number;
            }
        }
    }
    if (ferror(file)) {
        ok = 0;
    }
    free(line);
    fclose(file);
    return ok;
}

static void print_nullable_string(const char *value) {
    if (value) {
        print_json_escaped(value);
    } else {
        fputs("null", stdout);
    }
}

static void print_nullable_long(int present, long value) {
    if (present) {
        printf("%ld", value);
    } else {
        fputs("null", stdout);
    }
}

static void print_usage(const char *program) {
    fprintf(stderr,
            "Aufruf: %s [--login-defs PFAD] [--sshd-config PFAD] "
            "[--sshd-dir PFAD]\n",
            program);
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

    ConfigState state = {0};
    int ok = parse_login_defs(login_defs_path, &state);
    ok = parse_sshd_file(sshd_config_path, sshd_dir_path, 0, &state) && ok;
    if (!ok) {
        fprintf(stderr, "FEHLER: Speicher- oder Lesefehler beim Einlesen.\n");
        free_state(&state);
        return 2;
    }

    char host[128] = "unknown";
    if (gethostname(host, sizeof(host) - 1) != 0) {
        strncpy(host, "unknown", sizeof(host) - 1);
    }
    host[sizeof(host) - 1] = '\0';
    long effective_max_tries = state.has_max_auth_tries
                                   ? state.max_auth_tries
                                   : (state.has_sshd_file ? 6 : -1);

    puts("{");
    fputs("  \"environment\": ", stdout);
    print_json_escaped(host);
    puts(",");
    if (state.has_pass_min_len) {
        printf("  \"min_password_length\": %ld,\n", state.pass_min_len);
    }
    if (state.has_pass_max_days) {
        long expiry_days =
            state.pass_max_days >= 99999 ? 0 : state.pass_max_days;
        printf("  \"forced_periodic_expiry_days\": %ld,\n", expiry_days);
    }
    if (effective_max_tries >= 0) {
        printf("  \"max_failed_attempts\": %ld,\n", effective_max_tries);
    }

    puts("  \"_raw_sources\": {");
    printf("    \"login_defs_found\": %s,\n",
           state.has_login_defs_file ? "true" : "false");
    printf("    \"sshd_config_found\": %s,\n",
           state.has_sshd_file ? "true" : "false");
    fputs("    \"PASS_MIN_LEN\": ", stdout);
    print_nullable_long(state.has_pass_min_len, state.pass_min_len);
    puts(",");
    fputs("    \"PASS_MAX_DAYS\": ", stdout);
    print_nullable_long(state.has_pass_max_days, state.pass_max_days);
    puts(",");
    fputs("    \"PermitRootLogin\": ", stdout);
    print_nullable_string(state.root_login);
    puts(",");
    fputs("    \"PasswordAuthentication\": ", stdout);
    print_nullable_string(state.pw_auth);
    puts(",");
    fputs("    \"KbdInteractiveAuthentication\": ", stdout);
    print_nullable_string(state.kbd_auth);
    puts(",");
    fputs("    \"AuthenticationMethods\": ", stdout);
    print_nullable_string(state.auth_methods);
    puts(",");
    fputs("    \"MaxAuthTries_explicit\": ", stdout);
    print_nullable_long(state.has_max_auth_tries, state.max_auth_tries);
    puts(",");
    printf("    \"sshd_match_block_seen\": %s\n",
           state.sshd_match_seen ? "true" : "false");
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

    free_state(&state);
    return 0;
}
