#!/usr/bin/env bash
# Schreibgeschützter Ubuntu-/WSL-Konfigurationssammler für Lab 06.
# Verwendet Bash und Standard-Systemwerkzeuge; Python, pip und jq sind nicht nötig.

set -euo pipefail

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

json_escape() {
  local s="$1"
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  s="${s//$'\n'/\\n}"
  s="${s//$'\r'/\\r}"
  s="${s//$'\t'/\\t}"
  printf '"%s"' "$s"
}

login_defs_found=false
pass_min_len=""
pass_max_days=""

if [[ -r "$LOGIN_DEFS" ]]; then
  login_defs_found=true
  while IFS= read -r line; do
    line="${line%%#*}"
    line="$(awk '{$1=$1; print}' <<< "$line")"
    [[ -z "$line" ]] && continue
    read -r key val _ <<< "$line" || true
    case "$key" in
      PASS_MIN_LEN)
        [[ "$val" =~ ^[0-9]+$ ]] && pass_min_len="$val"
        ;;
      PASS_MAX_DAYS)
        [[ "$val" =~ ^[0-9]+$ ]] && pass_max_days="$val"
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
  local file_path
  [[ -r "$file" ]] || return 0
  sshd_found=true

  while IFS= read -r line; do
    line="${line#"${line%%[![:space:]]*}"}"
    line="${line%"${line##*[![:space:]]}"}"
    [[ -z "$line" || "$line" == \#* ]] && continue

    local key val
    if [[ "$line" =~ ^([^[:space:]=]+)[[:space:]=]+(.+)$ ]]; then
      key="${BASH_REMATCH[1],,}"
      val="${BASH_REMATCH[2]}"
      val="${val#"${val%%[![:space:]]*}"}"
    else
      continue
    fi

    if [[ "$key" == "match" ]]; then
      sshd_match_seen=true
      break
    fi

    if [[ "$key" == "include" && "$allow_include" == "1" &&
          "$val" == *"sshd_config.d"* && -d "$SSHD_DIR" ]]; then
      shopt -s nullglob
      local -a dropins=()
      dropins=("$SSHD_DIR"/*.conf)
      shopt -u nullglob
      local -a sorted_dropins=()
      while IFS= read -r file_path; do
        sorted_dropins+=("$file_path")
      done < <(printf '%s\n' "${dropins[@]}" | LC_ALL=C sort)
      for file_path in "${sorted_dropins[@]}"; do
        parse_sshd_stream "$file_path" "0"
      done
      continue
    fi

    val="${val,,}"
    case "$key" in
      permitrootlogin)
        [[ -z "$root_login" ]] && root_login="$val"
        ;;
      passwordauthentication)
        [[ -z "$pw_auth" ]] && pw_auth="$val"
        ;;
      kbdinteractiveauthentication|challengeresponseauthentication)
        [[ -z "$kbd_auth" ]] && kbd_auth="$val"
        ;;
      authenticationmethods)
        [[ -z "$auth_methods" ]] && auth_methods="$val"
        ;;
      maxauthtries)
        [[ -z "$max_auth_tries" && "$val" =~ ^[0-9]+$ ]] &&
          max_auth_tries="$val"
        ;;
    esac
  done < "$file"
}

parse_sshd_stream "$SSHD_CONFIG" "1"

host="$(hostname 2>/dev/null || echo unknown)"
eff_max_tries="$max_auth_tries"
if [[ -z "$eff_max_tries" && "$sshd_found" == "true" ]]; then
  eff_max_tries=6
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
  (( pass_max_days >= 99999 )) && mapped_expiry=0
  printf '  "forced_periodic_expiry_days": %s,\n' "$mapped_expiry"
fi
if [[ -n "$eff_max_tries" ]]; then
  printf '  "max_failed_attempts": %s,\n' "$eff_max_tries"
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
