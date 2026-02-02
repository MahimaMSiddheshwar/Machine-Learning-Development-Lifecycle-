#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
rewrite_history_random_dates.py

Rewrites ALL commits in the current Git repository:
  • Sets author/committer name and email to the provided values
  • Randomizes commit dates between --start and --end (inclusive)
  • Preserves DAG, branches, tags (via fast-export/fast-import)
  • Ensures commit timestamps are monotonically increasing in stream order
  • Updates annotated taggers to the same identity (keeps tag dates as-is)

USAGE (run from repo root):
  python rewrite_history_random_dates.py \
    --name "MahimaMSiddheshwar" \
    --email "mahimamahabaleshwar@gmail.com" \
    --start "2025-03-01" \
    --end "2025-09-01" \
    --tz -0400

After it finishes:
  git log --format='%h %ad | %an <%ae>' --all --decorate
  git push --force --tags origin 'refs/heads/*'

Tested on Git for Windows and GNU/Linux (October 2025).
"""

import argparse
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta

# ---------- helpers ----------


def sh(cmd, check=True, input_bytes=None):
    return subprocess.run(
        cmd, check=check, text=False,
        input=input_bytes, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )


def ensure_clean_tree():
    out = sh(["git", "status", "--porcelain"]).stdout.decode("utf-8", "ignore")
    if out.strip():
        raise SystemExit(
            "Error: working tree not clean. Commit or stash changes first.")


def ensure_git_repo():
    if not os.path.isdir(".git"):
        raise SystemExit(
            "Error: .git directory not found. Run in the repo root.")


def parse_args():
    ap = argparse.ArgumentParser(
        description="Rewrite Git history names/emails and randomize dates.")
    ap.add_argument("--name", required=True, help="New author/committer name")
    ap.add_argument("--email", required=True,
                    help="New author/committer email")
    ap.add_argument("--start", required=True, help="Start date (YYYY-MM-DD)")
    ap.add_argument("--end", required=True, help="End date (YYYY-MM-DD)")
    ap.add_argument("--tz", default="+0000",
                    help="Timezone offset for new commit dates (default +0000)")
    ap.add_argument("--seed", type=int, default=None,
                    help="Random seed for reproducibility (optional)")
    return ap.parse_args()


def to_epoch_seconds(dstr):
    # interpret as start of day in UTC
    dt = datetime.strptime(dstr, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    return int(dt.timestamp())


def make_monotonic_random_timestamps(n, start_ts, end_ts, seed=None):
    if start_ts >= end_ts:
        raise ValueError("Start must be earlier than end.")
    if seed is not None:
        random.seed(seed)
    # sample n uniform floats, sort, map to integer seconds
    rs = sorted(random.random() for _ in range(n))
    span = end_ts - start_ts
    ts = [start_ts + int(r * span) for r in rs]
    # enforce strict monotonicity (if duplicates) by bumping by 1s
    for i in range(1, n):
        if ts[i] <= ts[i-1]:
            ts[i] = ts[i-1] + 1
    # clamp last if we spilled slightly over end
    if ts[-1] > end_ts:
        shift = ts[-1] - end_ts
        for i in range(n):
            ts[i] -= shift
    return ts


def list_all_heads_and_tags():
    heads = sh(["git", "for-each-ref", "--format=%(refname)",
               "refs/heads"]).stdout.decode().splitlines()
    tags = sh(["git", "for-each-ref", "--format=%(refname)",
              "refs/tags"]).stdout.decode().splitlines()
    return [h for h in heads if h.strip()] + [t for t in tags if t.strip()]


def save_backup_refs(refs):
    # create backup namespace refs/backup/<refname-with-slashes>
    for r in refs:
        try:
            oid = sh(["git", "rev-parse", r]).stdout.strip()
            backup_ref = "refs/backup/" + r.replace("refs/", "")
            sh(["git", "update-ref", backup_ref, oid])
        except subprocess.CalledProcessError:
            # skip invalid ref
            pass


def git_gc_aggressive():
    try:
        sh(["git", "reflog", "expire", "--expire=now", "--all"])
        sh(["git", "gc", "--prune=now", "--aggressive"])
    except subprocess.CalledProcessError:
        pass

# ---------- main ----------


def main():
    ensure_git_repo()
    # print git version
    gv = sh(["git", "--version"]).stdout.decode().strip()
    print(f"[i] {gv}")

    ensure_clean_tree()

    args = parse_args()
    new_name = args.name
    new_email = args.email
    tz = args.tz  # e.g., +0000 or -0500
    start_ts = to_epoch_seconds(args.start)
    # end at end-of-day inclusive
    end_ts = to_epoch_seconds(args.end) + (24*3600 - 1)

    # safety backup refs
    refs = list_all_heads_and_tags()
    save_backup_refs(refs)
    print(f"[i] Saved {len(refs)} refs under refs/backup/*")

    # export stream to temp file
    with tempfile.TemporaryDirectory() as td:
        export_path = os.path.join(td, "export.stream")
        import_path = os.path.join(td, "import.stream")

        # Use date-order to get a stable commit traversal order
        exp = sh(["git", "fast-export", "--all",
                 "--date-order", "--reencode=yes"])
        with open(export_path, "wb") as f:
            f.write(exp.stdout)

        # first pass: count commits
        n_commits = 0
        with open(export_path, "rb") as f:
            for line in f:
                if line.startswith(b"commit "):
                    n_commits += 1
        if n_commits == 0:
            raise SystemExit("No commits found to rewrite.")

        print(f"[i] Commits to rewrite: {n_commits}")

        # generate random monotonic timestamps
        ts_list = make_monotonic_random_timestamps(
            n_commits, start_ts, end_ts, seed=args.seed)

        # regexes
        re_author = re.compile(rb'^author\s+.*?<.*?>\s+\d+\s+[+-]\d{4}\s*$')
        re_committer = re.compile(
            rb'^committer\s+.*?<.*?>\s+\d+\s+[+-]\d{4}\s*$')
        re_tagger = re.compile(rb'^tagger\s+.*?<.*?>\s+\d+\s+[+-]\d{4}\s*$')

        commit_idx = 0

        with open(export_path, "rb") as fi, open(import_path, "wb") as fo:
            for raw in fi:
                line = raw

                if line.startswith(b"commit "):
                    # start of a new commit; advance index
                    commit_idx += 1

                if re_author.match(line):
                    # set author identity and random date for this commit index
                    ts = ts_list[commit_idx-1]  # commit_idx is 1-based
                    newline = f"author {new_name} <{new_email}> {ts} {tz}\n".encode(
                        "utf-8")
                    fo.write(newline)
                    continue

                if re_committer.match(line):
                    ts = ts_list[commit_idx-1]
                    newline = f"committer {new_name} <{new_email}> {ts} {tz}\n".encode(
                        "utf-8")
                    fo.write(newline)
                    continue

                if re_tagger.match(line):
                    # Update tagger identity, keep original tag date to avoid surprising tag chronology
                    # If you also want random tag dates, replace similarly as above (optional).
                    # Parse existing timestamp to preserve it:
                    try:
                        # tagger NAME <EMAIL> 1234567890 +0000
                        parts = line.decode("utf-8", "ignore").strip().split()
                        # last two tokens are ts and tz
                        tag_ts, tag_tz = parts[-2], parts[-1]
                        newline = f"tagger {new_name} <{new_email}> {tag_ts} {tag_tz}\n".encode(
                            "utf-8")
                        fo.write(newline)
                        continue
                    except Exception:
                        # fallback to identity only, default to end_ts
                        newline = f"tagger {new_name} <{new_email}> {end_ts} {tz}\n".encode(
                            "utf-8")
                        fo.write(newline)
                        continue

                # passthrough any other line (blobs, trees, data, resets, tags, etc.)
                fo.write(line)

        # import the modified stream
        print("[i] Importing rewritten history...")
        imp = sh(["git", "fast-import", "--force"],
                 input_bytes=open(import_path, "rb").read())
        if imp.returncode != 0:
            sys.stderr.write(imp.stderr.decode("utf-8", "ignore"))
            raise SystemExit("fast-import failed")

    # cleanup & optimize
    git_gc_aggressive()
    print("[✓] Rewrite complete.")

    # next steps
    print("\n=== VERIFY & PUSH ===")
    print("1) Verify:")
    print("   git log --format='%h %ad | %an <%ae>' --date=iso --all --decorate")
    print("\n2) Force-push branches & tags:")
    print("   git push --force origin 'refs/heads/*'")
    print("   git push --force --tags")
    print("\nNote: Ensure the NEW email is verified on GitHub for commit attribution.")


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        print(str(e))
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)
