#!/usr/bin/env bash

set -euo pipefail

OUTPUT="audit_report.md"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --out)
      [[ $# -ge 2 ]] || { echo "Missing path for --out" >&2; exit 2; }
      OUTPUT="$2"
      shift 2
      ;;
    -h|--help)
      echo "Usage: $0 [--out PATH]" >&2
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 2
      ;;
  esac
done

{
  printf '# Linux Hardening Audit\n\n'
  printf 'Generated: %s\n\n' "$(date -u '+%Y-%m-%dT%H:%M:%SZ')"

  printf '## SSH\n\n'
  if command -v sshd >/dev/null 2>&1; then
    printf '```\n'
    sshd -T 2>/dev/null | grep -E '^(permitrootlogin|passwordauthentication|kbdinteractiveauthentication|authenticationmethods|maxauthtries) ' || true
    printf '```\n\n'
  else
    printf 'SSHD not installed or unavailable.\n\n'
  fi

  printf '## Firewall\n\n'
  if command -v ufw >/dev/null 2>&1; then
    printf '```\n'
    ufw status verbose 2>/dev/null || true
    printf '```\n\n'
  else
    printf 'UFW not installed or unavailable.\n\n'
  fi

  printf '## Accounts with UID 0\n\n'
  printf '```\n'
  awk -F: '$3 == 0 { print $1 ":" $3 ":" $7 }' /etc/passwd 2>/dev/null || true
  printf '```\n\n'

  printf '## Important /etc paths\n\n'
  printf '| Path | Mode | Owner |\n|---|---|---|\n'
  for path in /etc/passwd /etc/group /etc/shadow /etc/ssh/sshd_config; do
    if [[ -e "$path" ]]; then
      stat -c "| %n | %a | %U:%G |" "$path"
    else
      printf '| %s | missing | - |\n' "$path"
    fi
  done
  printf '\n'

  printf '## Listening TCP ports\n\n'
  printf '```\n'
  if command -v ss >/dev/null 2>&1; then
    ss -ltn 2>/dev/null || true
  else
    printf 'ss is unavailable.\n'
  fi
  printf '```\n\n'

  printf '## Listening UDP ports\n\n'
  printf '```\n'
  if command -v ss >/dev/null 2>&1; then
    ss -lun 2>/dev/null || true
  else
    printf 'ss is unavailable.\n'
  fi
  printf '```\n'
} > "$OUTPUT"

printf 'Audit written to %s\n' "$OUTPUT"
