#!/usr/bin/env python3
"""MongoDB restore script for Chronos."""
import argparse
import glob
import os
import subprocess
import sys


def restore_mongo(
    backup_path: str,
    uri: str = "mongodb://localhost:27017",
    database: str = "chronos",
):
    if not os.path.exists(backup_path):
        print(f"Backup path not found: {backup_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Restoring from: {backup_path}")
    print(f"  URI: {uri}")
    print(f"  Database: {database}")

    cmd = [
        "mongorestore",
        f"--uri={uri}",
        f"--db={database}",
        f"--drop",
    ]

    gz_files = glob.glob(os.path.join(backup_path, "**", "*.gz"), recursive=True)
    if gz_files:
        cmd.append("--gzip")

    cmd.append(backup_path)

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        print(f"Restore complete from {backup_path}")
    else:
        print(f"Restore failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)


def list_backups(backup_dir: str = "./backups"):
    pattern = os.path.join(backup_dir, "chronos_*")
    backups = sorted(glob.glob(pattern), reverse=True)

    if not backups:
        print("No backups found")
        return

    print(f"Found {len(backups)} backup(s):")
    for path in backups:
        name = os.path.basename(path)
        size = sum(
            os.path.getsize(os.path.join(dp, f))
            for dp, _, filenames in os.walk(path)
            for f in filenames
        )
        print(f"  {name} ({size} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chronos MongoDB Restore")
    parser.add_argument("--backup-path", help="Path to backup directory")
    parser.add_argument("--uri", default="mongodb://localhost:27017")
    parser.add_argument("--database", default="chronos")
    parser.add_argument("--backup-dir", default="./backups")
    parser.add_argument("--list", action="store_true", help="List available backups")
    args = parser.parse_args()

    if args.list:
        list_backups(args.backup_dir)
    elif args.backup_path:
        restore_mongo(args.backup_path, args.uri, args.database)
    else:
        parser.print_help()
