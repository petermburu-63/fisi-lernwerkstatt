/*
 * perm_audit.c — Schreibgeschuetzter POSIX-Berechtigungspruefer (Lab 08).
 * Nutzt openat()/fdopendir()/fstatat() ohne Shell-Subprozesse oder PATH_MAX.
 */

/* _XOPEN_SOURCE 700 exposes S_ISVTX (XSI) alongside POSIX.1-2008 *at() APIs. */
#define _XOPEN_SOURCE 700

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <grp.h>
#include <limits.h>
#include <pwd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#ifndef O_CLOEXEC
#define O_CLOEXEC 0
#endif

#ifndef O_NOFOLLOW
#define O_NOFOLLOW 0
#endif

typedef struct {
    char *path;
    const char *kind;
    const char *severity;
    unsigned int mode;
    uid_t uid;
    gid_t gid;
} Finding;

typedef struct {
    Finding *items;
    size_t count;
    size_t capacity;
    size_t scanned_entries;
    size_t skipped_entries;
    size_t high_count;
    size_t medium_count;
    size_t info_count;
    dev_t root_dev;
    int same_fs;
    int max_depth;
    int include_info;
    int check_owners;
} AuditCtx;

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

static char *dup_str(const char *s) {
    size_t len = strlen(s);
    char *copy = malloc(len + 1);
    if (!copy) {
        return NULL;
    }
    memcpy(copy, s, len + 1);
    return copy;
}

static char *join_path(const char *base, const char *name) {
    size_t blen = strlen(base);
    size_t nlen = strlen(name);
    int need_slash = (blen > 0 && base[blen - 1] != '/');
    if (blen > SIZE_MAX - nlen - (size_t)need_slash - 1) {
        return NULL;
    }
    size_t total = blen + (size_t)need_slash + nlen + 1;
    char *out = malloc(total);
    if (!out) {
        return NULL;
    }
    memcpy(out, base, blen);
    size_t pos = blen;
    if (need_slash) {
        out[pos++] = '/';
    }
    memcpy(out + pos, name, nlen + 1);
    return out;
}

static int add_finding(AuditCtx *ctx, const char *path, const char *kind,
                       const char *severity, const struct stat *st) {
    if (ctx->count == ctx->capacity) {
        size_t next_cap = ctx->capacity ? ctx->capacity * 2 : 16;
        if (next_cap < ctx->capacity ||
            next_cap > SIZE_MAX / sizeof(*ctx->items)) {
            return 0;
        }
        Finding *next = realloc(ctx->items, next_cap * sizeof(*ctx->items));
        if (!next) {
            return 0;
        }
        ctx->items = next;
        ctx->capacity = next_cap;
    }

    char *path_copy = dup_str(path);
    if (!path_copy) {
        return 0;
    }

    Finding *f = &ctx->items[ctx->count++];
    f->path = path_copy;
    f->kind = kind;
    f->severity = severity;
    f->mode = (unsigned int)(st->st_mode & 07777);
    f->uid = st->st_uid;
    f->gid = st->st_gid;

    if (strcmp(severity, "HIGH") == 0) {
        ctx->high_count++;
    } else if (strcmp(severity, "MEDIUM") == 0) {
        ctx->medium_count++;
    } else {
        ctx->info_count++;
    }
    return 1;
}

static void free_ctx(AuditCtx *ctx) {
    for (size_t i = 0; i < ctx->count; i++) {
        free(ctx->items[i].path);
    }
    free(ctx->items);
    ctx->items = NULL;
    ctx->count = 0;
    ctx->capacity = 0;
}

static int cmp_finding(const void *a, const void *b) {
    const Finding *fa = (const Finding *)a;
    const Finding *fb = (const Finding *)b;
    int cmp = strcmp(fa->path, fb->path);
    if (cmp != 0) {
        return cmp;
    }
    return strcmp(fa->kind, fb->kind);
}

static int evaluate_entry(AuditCtx *ctx, const char *path,
                          const struct stat *st) {
    ctx->scanned_entries++;

    if (S_ISREG(st->st_mode)) {
        if ((st->st_mode & S_ISUID) != 0) {
            if (!add_finding(ctx, path, "SUID_FILE", "HIGH", st)) {
                return 0;
            }
        }
        if ((st->st_mode & S_ISGID) != 0) {
            if (!add_finding(ctx, path, "SGID_FILE", "MEDIUM", st)) {
                return 0;
            }
        }
        if ((st->st_mode & S_IWOTH) != 0) {
            if (!add_finding(ctx, path, "WORLD_WRITABLE_FILE", "HIGH", st)) {
                return 0;
            }
        }
    } else if (S_ISDIR(st->st_mode)) {
        if ((st->st_mode & S_IWOTH) != 0) {
            if ((st->st_mode & S_ISVTX) == 0) {
                if (!add_finding(ctx, path, "WORLD_WRITABLE_DIR_NO_STICKY",
                                 "HIGH", st)) {
                    return 0;
                }
            } else if (ctx->include_info) {
                if (!add_finding(ctx, path, "WORLD_WRITABLE_DIR_STICKY",
                                 "INFO", st)) {
                    return 0;
                }
            }
        }
    }

    if (ctx->check_owners && !S_ISLNK(st->st_mode)) {
        errno = 0;
        int missing_user = (getpwuid(st->st_uid) == NULL && errno == 0);
        errno = 0;
        int missing_group = (getgrgid(st->st_gid) == NULL && errno == 0);
        if (missing_user || missing_group) {
            const char *kind =
                (missing_user && missing_group)
                    ? "UNOWNED_UID_GID"
                    : (missing_user ? "UNOWNED_UID" : "UNOWNED_GID");
            if (!add_finding(ctx, path, kind, "MEDIUM", st)) {
                return 0;
            }
        }
    }

    return 1;
}

static int walk_dir(AuditCtx *ctx, int dirfd, const char *display_path,
                    int depth) {
    DIR *dir = fdopendir(dirfd);
    if (!dir) {
        close(dirfd);
        ctx->skipped_entries++;
        return 1;
    }

    int ok = 1;
    struct dirent *entry;
    while ((entry = readdir(dir)) != NULL) {
        if (strcmp(entry->d_name, ".") == 0 ||
            strcmp(entry->d_name, "..") == 0) {
            continue;
        }

        char *child_path = join_path(display_path, entry->d_name);
        if (!child_path) {
            ok = 0;
            break;
        }

        struct stat st;
        if (fstatat(dirfd, entry->d_name, &st, AT_SYMLINK_NOFOLLOW) != 0) {
            ctx->skipped_entries++;
            free(child_path);
            continue;
        }

        if (!evaluate_entry(ctx, child_path, &st)) {
            free(child_path);
            ok = 0;
            break;
        }

        if (S_ISDIR(st.st_mode)) {
            if (ctx->same_fs && st.st_dev != ctx->root_dev) {
                free(child_path);
                continue;
            }
            if (depth >= ctx->max_depth) {
                ctx->skipped_entries++;
                free(child_path);
                continue;
            }
            int subfd = openat(dirfd, entry->d_name,
                               O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC);
            if (subfd < 0) {
                ctx->skipped_entries++;
                free(child_path);
                continue;
            }
            struct stat sub_st;
            if (fstat(subfd, &sub_st) != 0 ||
                sub_st.st_dev != st.st_dev ||
                sub_st.st_ino != st.st_ino) {
                close(subfd);
                ctx->skipped_entries++;
                free(child_path);
                continue;
            }
            if (!walk_dir(ctx, subfd, child_path, depth + 1)) {
                free(child_path);
                ok = 0;
                break;
            }
        }

        free(child_path);
    }

    closedir(dir);
    return ok;
}

static int parse_depth(const char *s, int *out) {
    if (!s || *s == '\0') {
        return 0;
    }
    for (const char *p = s; *p; p++) {
        if (*p < '0' || *p > '9') {
            return 0;
        }
    }
    char *end = NULL;
    errno = 0;
    long val = strtol(s, &end, 10);
    if (errno == ERANGE || end == s || *end != '\0' || val < 1 || val > 256) {
        return 0;
    }
    *out = (int)val;
    return 1;
}

static void print_usage(const char *program) {
    fprintf(stderr,
            "Aufruf: %s [--path PFAD] [--json] [--same-fs] [--max-depth N]\n"
            "           [--include-info] [--check-owners] [--fail-on-findings]\n",
            program);
}

static void emit_json(const char *target, const AuditCtx *ctx) {
    puts("{");
    fputs("  \"target\": ", stdout);
    print_json_escaped(target);
    puts(",");
    printf("  \"scanned_entries\": %zu,\n", ctx->scanned_entries);
    printf("  \"skipped_entries\": %zu,\n", ctx->skipped_entries);
    puts("  \"counts\": {");
    printf("    \"HIGH\": %zu,\n", ctx->high_count);
    printf("    \"MEDIUM\": %zu,\n", ctx->medium_count);
    printf("    \"INFO\": %zu\n", ctx->info_count);
    puts("  },");
    puts("  \"findings\": [");
    for (size_t i = 0; i < ctx->count; i++) {
        const Finding *f = &ctx->items[i];
        puts("    {");
        fputs("      \"path\": ", stdout);
        print_json_escaped(f->path);
        puts(",");
        printf("      \"kind\": \"%s\",\n", f->kind);
        printf("      \"severity\": \"%s\",\n", f->severity);
        printf("      \"mode\": \"%04o\",\n", f->mode);
        printf("      \"uid\": %lu,\n", (unsigned long)f->uid);
        printf("      \"gid\": %lu\n", (unsigned long)f->gid);
        printf("    }%s\n", (i + 1 < ctx->count) ? "," : "");
    }
    puts("  ]");
    puts("}");
}

static void emit_text(const char *target, const AuditCtx *ctx) {
    printf("=== POSIX-Berechtigungspruefung (%s) ===\n", target);
    printf("Geprueft: %zu  Uebersprungen: %zu\n",
           ctx->scanned_entries, ctx->skipped_entries);
    printf("Funde: HIGH=%zu  MEDIUM=%zu  INFO=%zu\n\n",
           ctx->high_count, ctx->medium_count, ctx->info_count);
    if (ctx->count == 0) {
        puts("Keine auffaelligen Berechtigungen gefunden.");
        return;
    }
    for (size_t i = 0; i < ctx->count; i++) {
        const Finding *f = &ctx->items[i];
        printf("[%-6s] %-28s %04o uid=%lu gid=%lu %s\n",
               f->severity, f->kind, f->mode,
               (unsigned long)f->uid, (unsigned long)f->gid, f->path);
    }
}

int main(int argc, char **argv) {
    const char *target = ".";
    int as_json = 0;
    int fail_on_findings = 0;

    AuditCtx ctx = {0};
    ctx.max_depth = 64;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--path") == 0 && i + 1 < argc) {
            target = argv[++i];
        } else if (strcmp(argv[i], "--json") == 0) {
            as_json = 1;
        } else if (strcmp(argv[i], "--same-fs") == 0) {
            ctx.same_fs = 1;
        } else if (strcmp(argv[i], "--include-info") == 0) {
            ctx.include_info = 1;
        } else if (strcmp(argv[i], "--check-owners") == 0) {
            ctx.check_owners = 1;
        } else if (strcmp(argv[i], "--fail-on-findings") == 0) {
            fail_on_findings = 1;
        } else if (strcmp(argv[i], "--max-depth") == 0 && i + 1 < argc) {
            if (!parse_depth(argv[++i], &ctx.max_depth)) {
                fprintf(stderr, "FEHLER: --max-depth muss 1..256 sein.\n");
                return 2;
            }
        } else if (strcmp(argv[i], "-h") == 0 ||
                   strcmp(argv[i], "--help") == 0) {
            print_usage(argv[0]);
            return 0;
        } else if (argv[i][0] != '-' && i == argc - 1) {
            target = argv[i];
        } else {
            print_usage(argv[0]);
            return 2;
        }
    }

    int root_fd = open(target, O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (root_fd < 0) {
        fprintf(stderr, "FEHLER: Verzeichnis konnte nicht geoeffnet werden: %s (%s)\n",
                target, strerror(errno));
        return 2;
    }

    struct stat root_st;
    if (fstat(root_fd, &root_st) != 0 || !S_ISDIR(root_st.st_mode)) {
        close(root_fd);
        fprintf(stderr, "FEHLER: Ziel ist kein Verzeichnis: %s\n", target);
        return 2;
    }
    ctx.root_dev = root_st.st_dev;

    int ok = evaluate_entry(&ctx, target, &root_st);
    if (ok) {
        ok = walk_dir(&ctx, root_fd, target, 0);
    } else {
        close(root_fd);
    }

    if (!ok) {
        fprintf(stderr, "FEHLER: Speicherfehler waehrend der Pruefung.\n");
        free_ctx(&ctx);
        return 2;
    }

    if (ctx.count > 1) {
        qsort(ctx.items, ctx.count, sizeof(*ctx.items), cmp_finding);
    }

    if (as_json) {
        emit_json(target, &ctx);
    } else {
        emit_text(target, &ctx);
    }

    int has_actionable = (ctx.high_count > 0 || ctx.medium_count > 0);
    free_ctx(&ctx);
    return (fail_on_findings && has_actionable) ? 1 : 0;
}
