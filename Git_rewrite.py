#!/usr/bin/env python3
"""
rewrite_git_identity.py

Rewrites ALL commits in the current Git repository so that both
the author and committer name/email are set to NEW_NAME / NEW_EMAIL
for the entire history (branches + tags).

USAGE:
  1) Put this file in the repo root (same folder as .git).
  2) Edit NEW_NAME and NEW_EMAIL below.
  3) Run:  python rewrite_git_identity.py
  4) When done, force-push to your remote (see instructions printed).

Notes:
- This uses `git filter-branch` (bundled with Git). It's destructive to history.
- It creates a local backup branch before rewriting.
- Ensure you have a clean working tree (no uncommitted changes).
"""

import os
import sys
import shutil
import subprocess
from datetime import datetime

# ========= EDIT THESE =========
NEW_NAME = "MahimaMSiddheshwar"
NEW_EMAIL = "mmsiddheshwar1998@gmail.com"
# =============================


def run(cmd, check=True, shell=False):
    result = subprocess.run(cmd, check=check, text=True,
                            capture_output=True, shell=shell)
    return result.stdout.strip()


def main():
    # 0) Basic validations
    if not os.path.isdir(".git"):
        print("Error: No .git directory found here. Run this from the root of your Git repository.")
        sys.exit(1)

    # Git present?
    try:
        git_version = run(["git", "--version"])
        print(f"[i] {git_version}")
    except subprocess.CalledProcessError:
        print("Error: Git not found on PATH.")
        sys.exit(1)

    # Sanity check: non-empty config
    if not NEW_NAME.strip() or not NEW_EMAIL.strip():
        print("Error: Please set NEW_NAME and NEW_EMAIL at the top of this script.")
        sys.exit(1)

    # 1) Check clean working tree
    try:
        status = run(["git", "status", "--porcelain"])
        if status:
            print(
                "Error: You have uncommitted changes. Commit or stash them before running.")
            sys.exit(1)
    except subprocess.CalledProcessError as e:
        print("Error checking git status:", e.stderr)
        sys.exit(1)

    # 2) Create a backup branch (so you can recover if needed)
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_branch = f"backup/pre-rewrite-{timestamp}"
    try:
        # Ensure backup/ namespace exists by just creating the branch name
        current = run(["git", "rev-parse", "--abbrev-ref", "HEAD"])
        run(["git", "branch", backup_branch, current])
        print(f"[i] Created backup branch: {backup_branch}")
    except subprocess.CalledProcessError as e:
        print("Error creating backup branch:", e.stderr)
        sys.exit(1)

    # 3) Perform the rewrite for all branches + tags
    print("[i] Rewriting history for ALL branches and tags...")
    env_filter = f"""
export GIT_AUTHOR_NAME="{NEW_NAME}";
export GIT_AUTHOR_EMAIL="{NEW_EMAIL}";
export GIT_COMMITTER_NAME="{NEW_NAME}";
export GIT_COMMITTER_EMAIL="{NEW_EMAIL}";
"""
    # We use shell=True here because --env-filter is a shell snippet
    cmd = (
        "git filter-branch "
        "--env-filter '"
        + env_filter.replace("\n", " ")
        + "' "
        "--tag-name-filter cat -- --branches --tags"
    )

    try:
        # filter-branch is noisy; let it stream output
        subprocess.run(cmd, shell=True, check=True)
        print("[✓] History rewrite complete.")
    except subprocess.CalledProcessError as e:
        print("\n[!] Rewrite failed. Your backup branch is still available:")
        print(f"    git checkout {backup_branch}")
        print("\nError details:")
        print(e)
        sys.exit(1)

    # 4) Optional cleanup to drop refs/original (created by filter-branch) and aggressively GC
    print("[i] Cleaning up rewritten refs and running GC...")
    try:
        # Delete refs/original created by filter-branch (if present)
        try:
            originals = run(
                ["git", "for-each-ref", "--format=%(refname)", "refs/original"])
            if originals:
                # Use `update-ref --stdin` to delete each
                delete_script = "\n".join(
                    [f"delete {ref}" for ref in originals.splitlines()]) + "\n"
                subprocess.run(["git", "update-ref", "--stdin"],
                               input=delete_script, text=True, check=True)
                print("[i] Deleted refs/original/*")
        except subprocess.CalledProcessError:
            pass  # no originals to delete

        # Expire reflogs and GC
        run(["git", "reflog", "expire", "--expire=now", "--all"])
        run(["git", "gc", "--prune=now", "--aggressive"])
        print("[✓] Cleanup done.")
    except subprocess.CalledProcessError as e:
        print("[!] Cleanup encountered an issue (safe to ignore):")
        print(e)

    # 5) Next steps: force push instructions
    print("\n=== NEXT STEPS ===")
    print("1) Review your commit history locally to confirm the new identity is applied:")
    print("   git log --format='%h %an <%ae> %cn <%ce> %s' --all --decorate")
    print("\n2) Force-push your branches and tags to overwrite remote history:")
    print("   git push --force --tags origin 'refs/heads/*'")
    print("\n3) Any collaborators must re-clone or reset their local clones to the new history.")
    print("\nTip: GitHub may show commits under your profile only if the NEW_EMAIL is verified on your account.")


if __name__ == "__main__":
    main()
