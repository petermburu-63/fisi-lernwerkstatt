#!/usr/bin/env python3
"""Report whether selected development and administration tools are available."""

import shutil

TOOLS = ("bash", "gcc", "clang", "node", "go", "rustc", "pwsh", "jq", "awk")


def main():
    for tool in TOOLS:
        path = shutil.which(tool)
        print(f"{tool}: {path or 'not installed'}")


if __name__ == "__main__":
    main()
