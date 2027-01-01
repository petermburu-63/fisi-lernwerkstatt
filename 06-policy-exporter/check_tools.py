#!/usr/bin/env python3
"""Prüft verfügbare Systemwerkzeuge (Diagnose-Zusatztool für Lab 06)."""

import subprocess
import sys
from typing import List, Tuple

TOOLS = [
    ("bash", ["bash", "--version"]),
    ("gcc", ["gcc", "--version"]),
    ("clang", ["clang", "--version"]),
    ("python3", ["python3", "--version"]),
    ("pwsh", ["pwsh", "--version"]),
    ("jq", ["jq", "--version"]),
    ("awk", ["awk", "--version"]),
    ("ss", ["ss", "-V"]),
    ("ufw", ["ufw", "version"]),
    ("sshd", ["sshd", "-V"]),  # schreibt auf stderr
]


def check_tool(name: str, cmd: List[str]) -> Tuple[bool, str]:
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=3)
        # sshd -V schreibt auf stderr
        output = (result.stdout or result.stderr).strip().split('\n')[0]
        return True, output
    except (FileNotFoundError, subprocess.TimeoutExpired, subprocess.SubprocessError):
        return False, "nicht installiert oder Fehler"


def main() -> int:
    print("=== Werkzeug-Check ===")
    all_ok = True
    for name, cmd in TOOLS:
        ok, detail = check_tool(name, cmd)
        status = "OK" if ok else "FEHLT"
        print(f"[{status:5}] {name:<8} -> {detail}")
        if not ok:
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
