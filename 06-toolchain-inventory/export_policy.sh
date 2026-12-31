#!/usr/bin/env bash
# Schreibgeschützter Ubuntu-/WSL-Konfigurationssammler für Lab 06.
# Verwendet Bash und Standard-Systemwerkzeuge; Python, pip und jq sind nicht nötig.

set -euo pipefail
export LC_ALL=C

LOGIN_DEFS="/etc/login.defs"
SSHD_CONFIG="/etc/ssh/sshd_config"
SSHD_DIR="/etc/ssh/sshd_config.d"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --login-defs)
      [[ $# -ge 2 ]] || { echo "Fehlender Pfad für --login-defs" >&2; exit 2; }
      LOGIN_DEFS="$2"
      shift 2
      ;;
    --sshd-config)
      [[ $# -ge 2 ]] || { echo "Fehlender Pfad für --sshd-config" >&2; exit 2; }
      SSHD_CONFIG="$2"
      shift 2
      ;;
    --sshd-dir)
      [[ $# -ge 2 ]] || { echo "Fehlender Pfad für --sshd-dir" >&2; exit 2; }
      SSHD_DIR="$2"
      shift 2
      ;;
    -h|--help)
      echo "Aufruf: $0 [--login-defs PFAD] [--sshd-config PFAD] [--sshd-dir PFAD]" >&2
      exit 0
      ;;
    *)
      echo "Unbekannte Option: $1" >&2
      exit 2
      ;;
  esac
done

parse_nonneg_long() {
  local value="$1"
  [[ "$value" =~ ^[0-9]+$ ]] || return 1
  while [[ ${#value} -gt 1 && "${value:0:1}" == 0 ]]; do
    value="${value:1}"
  done
  [[ ${#value} -le 19 ]] || return 1
  # Compare 19-digit values lexicographically to avoid signed 64-bit overflow.
  # shellcheck disable=SC2071
  if [[ ${#value} -eq 19 && "$value" > "9223372036854775807" ]]; then
    return 1
  fi
  PARSED_NUM=$((10#$value))
}

json_escape() {
  local value="$1"
  local out="" i len ch code
  value="${value//\\/\\\\}"
  value="${value//\"/\\\"}"
  value="${value//$'\b'/\\b}"
  value="${value//$'\f'/\\f}"
  value="${value//$'\n'/\\n}"
  value="${value//$'\r'/\\r}"
  value="${value//$'\t'/\\t}"
  if [[ "$value" =~ [[:cntrl:]] ]]; then
    len=${#value}
    for ((i = 0; i < len; i++)); do
      ch="${value:i:1}"
      printf -v code '%d' "'$ch"
      if ((code >= 0 && code < 32)); then
        printf -v ch '\\u%04x' "$code"
      fi
      out+="$ch"
    done
    value="$out"
  fi
  printf '"%s"' "$value"
}

login_defs_found=false
pass_min_len=""
pass_max_days=""

if [[ -r "$LOGIN_DEFS" && ! -d "$LOGIN_DEFS" ]]; then
  login_defs_found=true
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%%#*}"
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -z "$line" ]] && continue
    key=""
    value=""
    extra=""
    read -r key value extra <<< "$line" || true
    case "$key" in
      PASS_MIN_LEN)
        if [[ -z "$extra" ]] && parse_nonneg_long "$value"; then
          pass_min_len="$PARSED_NUM"
        fi
        ;;
      PASS_MAX_DAYS)
        if [[ -z "$extra" ]] && parse_nonneg_long "$value"; then
          pass_max_days="$PARSED_NUM"
        fi
        ;;
    esac
  done < "$LOGIN_DEFS"
fi

sshd_found=false
sshd_match_seen=false
root_login=""
pw_auth=""
kbd_auth=""
auth_methods=""
max_auth_tries=""

parse_sshd_stream() {
  local file="$1"
  local allow_include="$2"
  local line key value file_path
  local -a dropins=()
  [[ -r "$file" && ! -d "$file" ]] || return 0
  sshd_found=true

  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%%#*}"
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -z "$line" ]] && continue

    if [[ "$line" =~ ^([^[:space:]=]+)[[:space:]=]+(.+)$ ]]; then
      key="${BASH_REMATCH[1],,}"
      value="${BASH_REMATCH[2]}"
      value="${value#"${value%%[![:space:]]*}"}"
    else
      continue
    fi

    if [[ "$key" == "match" ]]; then
      sshd_match_seen=true
      break
    fi

    if [[ "$key" == "include" && "$allow_include" == "1" &&
          "$value" == *"sshd_config.d"* && -d "$SSHD_DIR" ]]; then
      shopt -s nullglob
      dropins=("$SSHD_DIR"/*.conf)
      shopt -u nullglob
      for file_path in "${dropins[@]}"; do
        [[ -f "$file_path" ]] || continue
        parse_sshd_stream "$file_path" "0"
        if [[ "$sshd_match_seen" == "true" ]]; then
          break
        fi
      done
      if [[ "$sshd_match_seen" == "true" ]]; then
        break
      fi
      continue
    fi

    value="${value,,}"
    case "$key" in
      permitrootlogin)
        if [[ -z "$root_login" ]]; then root_login="$value"; fi
        ;;
      passwordauthentication)
        if [[ -z "$pw_auth" ]]; then pw_auth="$value"; fi
        ;;
      kbdinteractiveauthentication|challengeresponseauthentication)
        if [[ -z "$kbd_auth" ]]; then kbd_auth="$value"; fi
        ;;
      authenticationmethods)
        if [[ -z "$auth_methods" ]]; then auth_methods="$value"; fi
        ;;
      maxauthtries)
        if [[ -z "$max_auth_tries" ]] && parse_nonneg_long "$value"; then
          max_auth_tries="$PARSED_NUM"
        fi
        ;;
    esac
  done < "$file"
}

parse_sshd_stream "$SSHD_CONFIG" "1"

host="$(hostname 2>/dev/null || echo unknown)"
effective_max_tries="$max_auth_tries"
if [[ -z "$effective_max_tries" && "$sshd_found" == "true" ]]; then
  effective_max_tries=6
fi

emit_str_or_null() {
  if [[ -n "$1" ]]; then json_escape "$1"; else printf 'null'; fi
}
emit_num_or_null() {
  if [[ -n "$1" ]]; then printf '%s' "$1"; else printf 'null'; fi
}

printf '{\n'
printf '  "environment": %s,\n' "$(json_escape "$host")"
if [[ -n "$pass_min_len" ]]; then
  printf '  "min_password_length": %s,\n' "$pass_min_len"
fi
if [[ -n "$pass_max_days" ]]; then
  mapped_expiry="$pass_max_days"
  if (( 10#$pass_max_days >= 99999 )); then mapped_expiry=0; fi
  printf '  "forced_periodic_expiry_days": %s,\n' "$mapped_expiry"
fi
if [[ -n "$effective_max_tries" ]]; then
  printf '  "max_failed_attempts": %s,\n' "$effective_max_tries"
fi
printf '  "_raw_sources": {\n'
printf '    "login_defs_found": %s,\n' "$login_defs_found"
printf '    "sshd_config_found": %s,\n' "$sshd_found"
printf '    "PASS_MIN_LEN": %s,\n' "$(emit_num_or_null "$pass_min_len")"
printf '    "PASS_MAX_DAYS": %s,\n' "$(emit_num_or_null "$pass_max_days")"
printf '    "PermitRootLogin": %s,\n' "$(emit_str_or_null "$root_login")"
printf '    "PasswordAuthentication": %s,\n' "$(emit_str_or_null "$pw_auth")"
printf '    "KbdInteractiveAuthentication": %s,\n' "$(emit_str_or_null "$kbd_auth")"
printf '    "AuthenticationMethods": %s,\n' "$(emit_str_or_null "$auth_methods")"
printf '    "MaxAuthTries_explicit": %s,\n' "$(emit_num_or_null "$max_auth_tries")"
printf '    "sshd_match_block_seen": %s\n' "$sshd_match_seen"
printf '  },\n'
printf '  "_manual_review_required": [\n'
printf '    "breached_password_check (check PAM pam_pwquality / dictionary rules)",\n'
printf '    "mfa_enabled_privileged (check PAM /etc/pam.d/sudo & FIDO2/TOTP)",\n'
printf '    "phishing_resistant_mfa_remote (verify AuthenticationMethods + /etc/pam.d/sshd)",\n'
printf '    "shared_admin_accounts (audit /etc/passwd UID 0 and sudoers policy)",\n'
printf '    "password_manager_approved (organizational IT policy)"\n'
printf '  ],\n'
printf '  "_notes": "PASS_MAX_DAYS >= 99999 mapped to 0 (no forced expiry). OpenSSH uses first-match-wins; verify full effective config with '\''sudo sshd -T'\'' when available."\n'
printf '}\n'
