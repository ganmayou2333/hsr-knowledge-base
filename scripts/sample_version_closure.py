#!/usr/bin/env python3
"""Reproducible sample list for the version-closure fact check (ROADMAP E4, issue #32).

Scope and method (all determined from Git history and the tracked tree):

1. Version scope: Markdown entries under data/zh_cn/ at REV that were added (A) or
   content-changed (M, or R with similarity < 100%) between BASE and REV. Pure path
   moves (R100, e.g. the zh_cn/ -> data/zh_cn/ migration) are excluded because their
   content did not change. Rename detection is forced on with diff.renameLimit raised,
   so the result does not depend on the local Git configuration.
2. Old-entry sample: the remaining tracked data/zh_cn/**/*.md entries at REV (excluding
   the version scope) are ordered by SHA-256 of (seed + NUL + repository-relative path)
   and the first K are taken. This is a reproducible pseudo-random order, not a
   cryptographic audit sample, and it is uniform over entries: no traffic or risk
   weighting is applied.

Entries are not verified by this script. It only fixes the list to be checked.
Output paths are repository-relative, UTF-8, and use Git -z output so that non-ASCII
names are not quoted.

Usage (from the repository root):
    python -X utf8 scripts/sample_version_closure.py
    python -X utf8 scripts/sample_version_closure.py --rev HEAD --base c2b0d4491^ --k 10
"""
import argparse
import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BASE = "c2b0d4491^"  # parent of "4.7 版本同步调研基线"; changes after it form this version's scope
DEFAULT_SEED = "issue-32-closure-2026-11-28"
DEFAULT_K = 10
SCOPE_PATHS = ["zh_cn", "data/zh_cn"]  # zh_cn/ is the pre-migration path, data/zh_cn/ the current one
CURRENT_PREFIX = "data/zh_cn/"


def git(*args):
    result = subprocess.run(
        ["git", "-c", "diff.renameLimit=50000", "-c", "core.quotePath=false", *args],
        cwd=ROOT, check=True, capture_output=True,
    )
    return result.stdout.decode("utf-8")


def resolve(rev):
    return git("rev-parse", "--verify", f"{rev}^{{commit}}").strip()


def is_entry(path):
    return path.startswith(CURRENT_PREFIX) and path.endswith(".md")


def version_scope(base, rev):
    """Return (sorted list of (status, path) at REV, count of deleted paths)."""
    raw = git("diff", "-M", "--name-status", "-z", base, rev, "--", *SCOPE_PATHS)
    tokens = raw.split("\0")
    scope, deleted, i = {}, 0, 0
    while i < len(tokens) and tokens[i]:
        status = tokens[i]
        if status.startswith("R") or status.startswith("C"):
            new_path = tokens[i + 2]
            i += 3
            if status == "R100":
                continue  # pure move, content unchanged
            if is_entry(new_path):
                scope[new_path] = "R-changed"
        else:
            path = tokens[i + 1]
            i += 2
            if status == "D":
                deleted += 1
            elif status in ("A", "M") and is_entry(path):
                scope[path] = "A" if status == "A" else "M"
    return sorted(scope.items()), deleted


def tracked_entries(rev):
    raw = git("ls-tree", "-r", "-z", "--name-only", rev, "--", CURRENT_PREFIX)
    return sorted(p for p in raw.split("\0") if p and is_entry(p))


def sample_old(pool, seed, k):
    def key(path):
        return hashlib.sha256((seed + "\0" + path).encode("utf-8")).digest()
    return sorted(pool, key=key)[:k]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--rev", default="HEAD", help="revision whose tree is sampled")
    parser.add_argument("--base", default=DEFAULT_BASE, help="start of this version's scope")
    parser.add_argument("--seed", default=DEFAULT_SEED, help="fixed seed string")
    parser.add_argument("--k", type=int, default=DEFAULT_K, help="number of old entries")
    args = parser.parse_args()

    rev = resolve(args.rev)
    base = resolve(args.base)
    scope, deleted = version_scope(base, rev)
    scope_paths = {p for p, _ in scope}
    pool = [p for p in tracked_entries(rev) if p not in scope_paths]
    old = sample_old(pool, args.seed, args.k)

    print(f"# rev\t{rev}")
    print(f"# base\t{base}")
    print(f"# seed\t{args.seed}")
    print(f"# version_scope\t{len(scope)}\t(deleted_paths_not_listed={deleted})")
    print(f"# old_pool\t{len(pool)}")
    print(f"# old_sample\t{len(old)}\t(k={args.k})")
    print("section\tstatus\tpath")
    for path, status in scope:
        print(f"version\t{status}\t{path}")
    for path in old:
        print(f"old\tsample\t{path}")


if __name__ == "__main__":
    main()
