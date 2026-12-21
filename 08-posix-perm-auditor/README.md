# 08-posix-perm-auditor

Reines POSIX-C11-Werkzeug zur lesenden Suche nach riskanten Dateiberechtigungen unter Linux und WSL. Es verwendet `openat()`, `fdopendir()` und `fstatat(..., AT_SYMLINK_NOFOLLOW)` statt Shell-Subprozessen oder zusammengesetzter Pfadpuffer.

## Warum `openat()` statt `opendir()` + `stat()`?

- Kein folgen von symbolischen Links auf Verzeichnisse (Schutz vor Ausbrüchen aus dem Zielordner)
- Kein klassisches **TOCTOU**-Zeitfenster zwischen Prüfung und Öffnen (`fstat()` nach `openat()` prüft `st_dev` und `st_ino`)
- Keine starre `PATH_MAX`-Begrenzung

## Prüfumfang

| Kennung | Schweregrad | Bedeutung |
|---|---|---|
| `SUID_FILE` | `HIGH` | Reguläre Datei mit gesetztem Set-UID-Bit (`4xxx`) |
| `SGID_FILE` | `MEDIUM` | Reguläre Datei mit gesetztem Set-GID-Bit (`2xxx`) |
| `WORLD_WRITABLE_FILE` | `HIGH` | Reguläre Datei, für alle beschreibbar (`o+w`) |
| `WORLD_WRITABLE_DIR_NO_STICKY` | `HIGH` | Verzeichnis mit `o+w` ohne Sticky-Bit (`+t`) — jeder lokale Benutzer kann Dateien darin umbenennen oder löschen |
| `WORLD_WRITABLE_DIR_STICKY` | `INFO` | Verzeichnis mit `o+w` und Sticky-Bit (z. B. `1777`, nur mit `--include-info`) |
| `UNOWNED_UID` / `UNOWNED_GID` | `MEDIUM` | Verwaiste UID/GID ohne Eintrag in `/etc/passwd` bzw. `/etc/group` (nur mit `--check-owners`) |

## Bauen und Ausführen

```bash
make
./perm_audit --path /tmp --same-fs --include-info
./perm_audit --path /srv/lab --json --check-owners --fail-on-findings
make test
```

Exit-Codes: `0` (sauber oder ohne `--fail-on-findings`), `1` (Funde mit `HIGH` oder `MEDIUM` bei gesetztem `--fail-on-findings`), `2` (Aufruf-, Ziel- oder Speicherfehler).
