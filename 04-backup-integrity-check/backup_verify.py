#!/usr/bin/env python3
"""SHA-256-Prüfbestände für lokale Verzeichnisse erstellen und verifizieren."""

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CHUNK_SIZE = 65536


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        while chunk := file_handle.read(CHUNK_SIZE):
            digest.update(chunk)
    return digest.hexdigest()


def collect_hashes(root: Path, manifest_path: Path) -> dict[str, str]:
    resolved_manifest = manifest_path.resolve()
    hashes = {}
    for item in sorted(root.rglob("*")):
        if item.is_symlink():
            continue
        if not item.is_file():
            continue
        if item.resolve() == resolved_manifest:
            continue
        hashes[item.relative_to(root).as_posix()] = sha256_file(item)
    return hashes


def create_manifest(target: Path, manifest_path: Path) -> int:
    if not target.is_dir():
        print(f"FEHLER: Verzeichnis nicht gefunden: {target}", file=sys.stderr)
        return 2

    files = collect_hashes(target, manifest_path)
    manifest = {
        "algorithm": "sha256",
        "created_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file_count": len(files),
        "files": files,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Prüfbestand geschrieben: {manifest_path} ({len(files)} Dateien)")
    return 0


def verify_manifest(target: Path, manifest_path: Path) -> int:
    if not target.is_dir():
        print(f"FEHLER: Verzeichnis nicht gefunden: {target}", file=sys.stderr)
        return 2
    if not manifest_path.is_file():
        print(f"FEHLER: Prüfbestand nicht gefunden: {manifest_path}", file=sys.stderr)
        return 2

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(
            f"FEHLER: Prüfbestand enthält ungültiges JSON: "
            f"{manifest_path} ({exc})",
            file=sys.stderr,
        )
        return 2
    if not isinstance(manifest, dict):
        print(
            f"FEHLER: Prüfbestand muss ein JSON-Objekt enthalten: "
            f"{manifest_path}",
            file=sys.stderr,
        )
        return 2
    if manifest.get("algorithm") != "sha256":
        print(
            f"FEHLER: Nicht unterstützter Prüfalgorithmus in "
            f"{manifest_path}",
            file=sys.stderr,
        )
        return 2
    expected = manifest.get("files")
    if not isinstance(expected, dict) or not all(
        isinstance(key, str) and isinstance(val, str)
        for key, val in expected.items()
    ):
        print(
            f"FEHLER: Ungültiges 'files'-Schema im Prüfbestand: "
            f"{manifest_path}",
            file=sys.stderr,
        )
        return 2
    actual = collect_hashes(target, manifest_path)

    modified = sorted(
        name for name in expected if name in actual and expected[name] != actual[name]
    )
    missing = sorted(name for name in expected if name not in actual)
    added = sorted(name for name in actual if name not in expected)

    print(f"=== Prüfung der Backup-Integrität ({target}) ===")
    print(f"Ausgangsbestand : {len(expected)}")
    print(f"Aktueller Bestand: {len(actual)}")
    print(f"Verändert       : {len(modified)}")
    print(f"Fehlend         : {len(missing)}")
    print(f"Neu             : {len(added)}")

    for name in modified:
        print(f"  VERÄNDERT  {name}")
    for name in missing:
        print(f"  FEHLEND    {name}")
    for name in added:
        print(f"  NEU        {name}")

    if modified or missing or added:
        print("ERGEBNIS: FEHLGESCHLAGEN (Integritätsabweichung erkannt)")
        return 1

    print("ERGEBNIS: BESTANDEN (alle SHA-256-Prüfsummen stimmen)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="SHA-256-Prüfbestände für Backups erstellen oder verifizieren."
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    create = subcommands.add_parser("create", help="Ausgangsbestand erstellen")
    create.add_argument("directory", type=Path)
    create.add_argument("--manifest", type=Path, default=Path("manifest.json"))

    verify = subcommands.add_parser(
        "verify", help="Gegen einen Prüfbestand verifizieren"
    )
    verify.add_argument("directory", type=Path)
    verify.add_argument("--manifest", type=Path, default=Path("manifest.json"))

    args = parser.parse_args()
    if args.command == "create":
        return create_manifest(args.directory, args.manifest)
    return verify_manifest(args.directory, args.manifest)


if __name__ == "__main__":
    raise SystemExit(main())
