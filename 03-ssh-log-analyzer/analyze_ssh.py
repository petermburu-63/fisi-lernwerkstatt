#!/usr/bin/env python3
"""Read-only SSH auth.log parser for detecting repeated failed logins."""

import argparse
import re
from collections import Counter, defaultdict
from pathlib import Path

FAILED_RE = re.compile(
    r"Failed password for (?:invalid user )?(?P<user>\S+) from (?P<ip>\d{1,3}(?:\.\d{1,3}){3})"
)
ACCEPTED_RE = re.compile(
    r"Accepted (?P<method>\S+) for (?P<user>\S+) from (?P<ip>\d{1,3}(?:\.\d{1,3}){3})"
)


def parse_log(log_path: Path):
    failed_by_ip = Counter()
    users_by_ip = defaultdict(set)
    accepted = []

    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            m_fail = FAILED_RE.search(line)
            if m_fail:
                ip = m_fail.group("ip")
                failed_by_ip[ip] += 1
                users_by_ip[ip].add(m_fail.group("user"))
                continue

            m_ok = ACCEPTED_RE.search(line)
            if m_ok:
                accepted.append(
                    (m_ok.group("ip"), m_ok.group("user"), m_ok.group("method"))
                )

    return failed_by_ip, users_by_ip, accepted


def main():
    parser = argparse.ArgumentParser(description="Analyze SSH auth.log entries.")
    parser.add_argument("logfile", type=Path, help="Path to auth.log file")
    parser.add_argument(
        "--threshold", type=int, default=5, help="Flag IPs with >= N failures"
    )
    args = parser.parse_args()

    if not args.logfile.exists():
        raise SystemExit(f"Log file not found: {args.logfile}")

    failed_by_ip, users_by_ip, accepted = parse_log(args.logfile)

    print(f"=== SSH Log Summary ({args.logfile}) ===")
    print(f"Threshold: >= {args.threshold} failed attempts\n")

    print("[Flagged IPs - Possible Brute Force]")
    flagged = [(ip, n) for ip, n in failed_by_ip.most_common() if n >= args.threshold]
    if not flagged:
        print("  None")
    for ip, count in flagged:
        users = ", ".join(sorted(users_by_ip[ip]))
        print(f"  ALERT  {ip:<15}  failures={count:<4}  users=[{users}]")

    print("\n[All Failed Sources]")
    for ip, count in failed_by_ip.most_common():
        print(f"  {ip:<15}  failures={count}")

    print("\n[Accepted Logins]")
    for ip, user, method in accepted:
        note = "  <- check: password login" if method == "password" else ""
        print(f"  OK     {ip:<15}  user={user:<10}  method={method}{note}")


if __name__ == "__main__":
    main()
