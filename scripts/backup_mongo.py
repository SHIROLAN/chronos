#!/usr/bin/env python3
"""MongoDB backup script for Chronos."""
import argparse
import os
import subprocess
import sys
from datetime import UTC, datetime


def backup_mongo(
    uri: str = "mongodb://localhost:27017",
    database: str = "chronos",
    backup_dir: str = "./backups",
    compression: str = "gzip",
):
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    backup_name = f"{database}_{timestamp}"
    backup_path = os.path.join(backup_dir, backup_name)

    os.makedirs(backup_path, exist_ok=True)

    cmd = [
        "mongodump",
        f"--uri={uri}",
        f"--db={database}",
        f"--out={backup_path}",
        f"--gzip" if compression == "gzip" else "",
    ]
    cmd = [c for c in cmd if c]

    print(f"Starting backup: {backup_name}")
    print(f"  URI: {uri}")
    print(f"  Database: {database}")
    print(f"  Output: {backup_path}")

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        size = sum(
            os.path.getsize(os.path.join(dp, f))
            for dp, _, filenames in os.walk(backup_path)
            for f in filenames
        )
        print(f"Backup complete: {backup_path} ({size} bytes)")
        return backup_path
    else:
        print(f"Backup failed: {result.stderr}", file=sys.stderr)
        sys.exit(1)


def cleanup_old_backups(
    backup_dir: str = "./backups",
    retention_days: int = 30,
):
    import glob
    from datetime import timedelta

    cutoff = datetime.now() - timedelta(days=retention_days)
    pattern = os.path.join(backup_dir, "chronos_*")

    removed = 0
    for path in sorted(glob.glob(pattern)):
        dir_name = os.path.basename(path)
        try:
            date_str = dir_name.replace("chronos_", "")
            dir_date = datetime.strptime(date_str, "%Y%m%d_%H%M%S")
            if dir_date < cutoff:
                subprocess.run(["rm", "-rf", path], check=True)
                removed += 1
                print(f"Removed old backup: {path}")
        except (ValueError, subprocess.CalledProcessError):
            continue

    print(f"Cleaned up {removed} old backups")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Chronos MongoDB Backup")
    parser.add_argument("--uri", default="mongodb://localhost:27017")
    parser.add_argument("--database", default="chronos")
    parser.add_argument("--backup-dir", default="./backups")
    parser.add_argument("--cleanup", action="store_true")
    parser.add_argument("--retention-days", type=int, default=30)
    args = parser.parse_args()

    if args.cleanup:
        cleanup_old_backups(args.backup_dir, args.retention_days)
    else:
        backup_mongo(args.uri, args.database, args.backup_dir)
