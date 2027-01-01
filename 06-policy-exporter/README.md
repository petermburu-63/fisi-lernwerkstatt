# 06-policy-exporter

**Schreibgeschützter Konfigurationssammler** für Ubuntu/WSL-Systeme.
Exportiert relevante Sicherheitsparameter aus `/etc/login.defs` und `/etc/ssh/sshd_config` (inkl. `sshd_config.d/`) als **JSON-Entwurf**, der von Lab 07 (`check_orp4.py`) gegen die BSI-Grundschutz++-Baseline geprüft wird.

## Komponenten

| Datei | Sprache | Zweck |
|---|---|---|
| `export_policy.c` | C11 | Schnelle, dependency-freie Referenzimplementierung |
| `export_policy.sh` | Bash | Portabler Fallback ohne Compiler |
| `check_tools.py` | Python 3 | **Zusatztool**: prüft verfügbare Systemwerkzeuge (gcc, sshd, ufw, …) |
| `test_export_policy.py` | Python 3 | Unit-Tests für C- und Bash-Exporter (Parität) |
| `fixtures/` | – | Test-Fixtures für `login.defs` und `sshd_config` |

> **Hinweis**: Der Ordner hieß früher `06-toolchain-inventory`. Da 98 % der Logik der Policy-Export ist, wurde er in `06-policy-exporter` umbenannt. `check_tools.py` bleibt als diagnostisches Zusatztool erhalten.

## Build & Test
```bash
make -C 06-policy-exporter          # baut export_policy (C)
make -C 06-policy-exporter test     # Python-Unit-Tests
```

## Nutzung
```bash
# C-Version (schnell, keine Deps)
./06-policy-exporter/export_policy \
  --login-defs /etc/login.defs \
  --sshd-config /etc/ssh/sshd_config \
  --sshd-dir /etc/ssh/sshd_config.d

# Bash-Version (portabel)
./06-policy-exporter/export_policy.sh \
  --login-defs /etc/login.defs \
  --sshd-config /etc/ssh/sshd_config \
  --sshd-dir /etc/ssh/sshd_config.d
```

Beide geben identisches JSON auf stdout aus (siehe `test_export_policy.py` für Schema).

## Pipeline-Integration
```bash
# Lab 06 -> Lab 07 -> Lab 10
./06-policy-exporter/export_policy ... > draft.json
python3 07-bsi-grundschutz-check/check_orp4.py draft.json --json > policy_run.json
python3 10-audit-history-sqlite/history_store.py ingest-policy policy_run.json --db history.db --host lab01
```

## Fixtures
`fixtures/login.defs` und `fixtures/sshd_config`/`fixtures/sshd_config.d/*.conf` dienen als reproduzierbare Testdaten für CI und `make demo`.
