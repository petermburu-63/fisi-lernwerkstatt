#!/usr/bin/env python3
"""Create and verify SHA-256 integrity manifests for local directories."""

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
        if not item.is_file():
            continue
        if item.resolve() == resolved_manifest:
            continue
        hashes[item.relative_to(root).as_posix()] = sha256_file(item)
    return hashes


def create_manifest(target: Path, manifest_path: Path) -> int:
    if not target.is_dir():
        print(f"ERROR: Directory not found: {target}", file=sys.stderr)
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
    print(f"Manifest written: {manifest_path} ({len(files)} files)")
    return 0


def verify_manifest(target: Path, manifest_path: Path) -> int:
    if not target.is_dir():
        print(f"ERROR: Directory not found: {target}", file=sys.stderr)
        return 2
    if not manifest_path.is_file():
        print(f"ERROR: Manifest not found: {manifest_path}", file=sys.stderr)
        return 2

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = manifest.get("files", {})
    actual = collect_hashes(target, manifest_path)

    modified = sorted(
        name for name in expected if name in actual and expected[name] != actual[name]
    )
    missing = sorted(name for name in expected if name not in actual)
    added = sorted(name for name in actual if name not in expected)

    print(f"=== Backup Integrity Check ({target}) ===")
    print(f"Baseline files : {len(expected)}")
    print(f"Current files  : {len(actual)}")
    print(f"Modified       : {len(modified)}")
    print(f"Missing        : {len(missing)}")
    print(f"Added          : {len(added)}")

    for name in modified:
        print(f"  MODIFIED  {name}")
    for name in missing:
        print(f"  MISSING   {name}")
    for name in added:
        print(f"  ADDED     {name}")

    if modified or missing or added:
        print("RESULT: FAIL (integrity drift detected)")
        return 1

    print("RESULT: PASS (all SHA-256 checksums match)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create or verify SHA-256 backup manifests."
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    create = subcommands.add_parser("create", help="Create a baseline manifest")
    create.add_argument("directory", type=Path)
    create.add_argument("--manifest", type=Path, default=Path("manifest.json"))

    verify = subcommands.add_parser("verify", help="Verify against a manifest")
    verify.add_argument("directory", type=Path)
    verify.add_argument("--manifest", type=Path, default=Path("manifest.json"))

    args = parser.parse_args()
    if args.command == "create":
        return create_manifest(args.directory, args.manifest)
    return verify_manifest(args.directory, args.manifest)


if __name__ == "__main__":
    raise SystemExit(main())
