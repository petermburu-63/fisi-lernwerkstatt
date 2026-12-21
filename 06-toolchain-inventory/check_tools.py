#!/usr/bin/env python3
"""Prüft, ob ausgewählte Entwicklungs- und Administrationswerkzeuge verfügbar sind."""

import shutil

TOOLS = ("bash", "gcc", "clang", "node", "go", "rustc", "pwsh", "jq", "awk")


def main():
    for tool in TOOLS:
        path = shutil.which(tool)
        print(f"{tool}: {path or 'nicht installiert'}")


if __name__ == "__main__":
    main()
