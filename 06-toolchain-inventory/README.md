# 06-toolchain-inventory

Lab 06 contains two read-only system inventory exercises: a Python tool-availability check and C/Bash collectors for selected local password and SSH configuration settings.

The exported JSON can be reviewed with `07-bsi-grundschutz-check/check_orp4.py` when the required policy fields are available.

## Tool availability check

```bash
python3 check_tools.py
```

The output shows each selected tool and its executable path, or `not installed` if it is unavailable. The script does not execute the listed tools.

## Export selected policy settings

The C and Bash versions read `/etc/login.defs` and the global SSH daemon configuration, including matching files from `sshd_config.d`. Both emit draft JSON to standard output and support alternate input paths for local testing.

```bash
gcc -std=c11 -Wall -Wextra -Werror -O2 -o export_policy export_policy.c
./export_policy > draft_policy.json

# Or use the Bash implementation
bash export_policy.sh > draft_policy.json
```

Both versions can be tested with fixture files instead of system configuration:

```bash
./export_policy \
  --login-defs ./fixtures/login.defs \
  --sshd-config ./fixtures/sshd_config \
  --sshd-dir ./fixtures/sshd_config.d
```

Run the parity tests with:

```bash
cd 06-toolchain-inventory
python3 -m unittest -v test_export_policy.py
```

The output is a draft for review, not a definitive effective-configuration report. OpenSSH configuration has additional rules; validate the effective settings with `sshd -T` where available. Treat generated output as potentially sensitive and do not publish it without reviewing it.

## Kurzbeschreibung (Deutsch)

Lab 06 umfasst zwei lesende Bestandsaufnahmen: Ein Python-Skript prüft die Verfügbarkeit ausgewählter Werkzeuge; Programme in C und Bash sammeln ausgewählte lokale Passwort- und SSH-Konfigurationen und geben einen JSON-Entwurf aus. Die Konfigurationssammler verändern keine Systemeinstellungen. Das Ergebnis muss fachlich geprüft werden; für die effektive SSH-Konfiguration sollte nach Möglichkeit `sshd -T` verwendet werden.
