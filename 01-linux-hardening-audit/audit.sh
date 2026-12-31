#!/usr/bin/env bash

set -euo pipefail

OUTPUT="audit_report.md"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out)
      [[ $# -ge 2 ]] || { echo "Fehlender Pfad für --out" >&2; exit 2; }
      OUTPUT="$2"
      shift 2
      ;;
    -h|--help)
      echo "Aufruf: $0 [--out PFAD]" >&2
      exit 0
      ;;
    *)
      echo "Unbekannte Option: $1" >&2
      exit 2
      ;;
  esac
done

mkdir -p "$(dirname "$OUTPUT")"

{
  printf '# Prüfung der Linux-Systemhärtung\n\n'
  printf 'Erstellt: %s\n\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

  printf '## SSH\n\n'
  if [[ $EUID -ne 0 ]]; then
    printf "> Hinweis: Ohne Root-/sudo-Rechte können SSH-, Firewall- oder \`/etc\`-Werte unvollständig sein.\n\n"
  fi
  if command -v sshd >/dev/null 2>&1; then
    printf '```\n'
    sshd -T 2>/dev/null | grep -E '^(permitrootlogin|passwordauthentication|kbdinteractiveauthentication|authenticationmethods|maxauthtries) ' || true
    printf '```\n\n'
  else
    printf 'sshd ist nicht installiert oder nicht verfügbar.\n\n'
  fi


  printf '## Firewall\n\n'
  if command -v ufw >/dev/null 2>&1; then
    printf '```\n'
    ufw status verbose 2>/dev/null || true
    printf '```\n\n'
  else
    printf 'UFW ist nicht installiert oder nicht verfügbar.\n\n'
  fi

  printf '## Konten mit UID 0\n\n'
  printf '```\n'
  awk -F: '$3 == 0 { print $1 ":" $3 ":" $7 }' /etc/passwd 2>/dev/null || true
  printf '```\n\n'

  printf '## Wichtige Pfade unter /etc\n\n'
  printf '| Pfad | Modus | Eigentümer |\n|---|---|---|\n'
  for path in /etc/passwd /etc/group /etc/shadow /etc/ssh/sshd_config; do
    if [[ -e "$path" ]]; then
      stat -c "| %n | %a | %U:%G |" "$path"
    else
      printf '| %s | fehlt | - |\n' "$path"
    fi
  done
  printf '\n'

  printf '## Verfügbare Werkzeuge\n\n'
  printf '| Werkzeug | Pfad |\n|---|---|\n'
  for tool in bash gcc clang node python3 pwsh jq awk ss ufw sshd; do
    if path=$(command -v "$tool" 2>/dev/null); then
      printf '| %s | %s |\n' "$tool" "$path"
    else
      printf '| %s | nicht installiert |\n' "$tool"
    fi
  done
  printf '\n'

  printf '## Abhörende TCP-Ports\n\n'
  printf '```\n'
  if command -v ss >/dev/null 2>&1; then
    ss -ltn 2>/dev/null || true
  else
    printf 'ss ist nicht verfügbar.\n'
  fi
  printf '```\n\n'

  printf '## Abhörende UDP-Ports\n\n'
  printf '```\n'
  if command -v ss >/dev/null 2>&1; then
    ss -lun 2>/dev/null || true
  else
    printf 'ss ist nicht verfügbar.\n'
  fi
  printf '```\n'
} > "$OUTPUT"

printf 'Prüfbericht wurde geschrieben nach %s\n' "$OUTPUT"
