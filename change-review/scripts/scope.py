#!/usr/bin/env python3
"""Read-only Git scope inventory. Emit a summary followed by JSON Lines."""

import argparse
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path


def git(*args, data=None, allowed=(0,)):
    """Use only the local object store. Do not refresh the index on disk."""
    env = dict(
        os.environ,
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_LAZY_FETCH="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_TERMINAL_PROMPT="0",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_GRAFT_FILE="",
        REVIEW_EMPTY="",
        REVIEW_FALSE="false",
    )
    # GIT_CONFIG redirects "git config" alone, hiding drivers used by status.
    env.pop("GIT_CONFIG", None)
    result = subprocess.run(
        [
            "git",
            "--no-pager",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.untrackedCache=false",
            *args,
        ],
        env=env,
        input=data,
        capture_output=True,
        check=False,
    )
    # Status can exit successfully after skipping unreadable directories.
    if result.stderr:
        sys.stderr.buffer.write(result.stderr)
        raise ValueError("Check Git diagnostics before relying on an inventory")
    if result.returncode not in allowed:
        result.check_returncode()
    return result.stdout


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def records(raw):
    if raw and not raw.endswith(b"\0"):
        raise ValueError("Incomplete Git output")
    return raw.split(b"\0")[:-1]


def comparisons(mode, refs, summary):
    first, head = map(commit, refs)
    base = first
    if mode == "branch":
        bases = git("merge-base", "--all", first, head).decode().splitlines()
        if len(bases) != 1:
            raise ValueError("Specify the intended comparison base explicitly")
        base = bases[0]
        summary["upstream"] = first
        if git("rev-parse", "--is-shallow-repository").strip() == b"true":
            summary["shallow"] = True
    summary.update(base=base, head=head)
    raw = git(
        "diff",
        "--no-ext-diff",
        "--no-textconv",
        "--no-renames",
        "--no-relative",
        "--ignore-submodules=none",
        "--raw",
        "--no-abbrev",
        "-z",
        base,
        head,
        "--",
    )
    fields = iter(records(raw))
    for header in fields:
        old, new, _, _, status = header[1:].decode().split()
        yield {"path": os.fsdecode(next(fields)), "status": status, "modes": [old, new]}


def fingerprint(path, digest):
    # lstat protects only the leaf. An index flag can hide a replaced parent.
    for parent in reversed(Path(path).parents):
        if not stat.S_ISDIR(os.lstat(parent).st_mode):
            return False
    info = os.lstat(path)
    digest.update(str(info.st_mode).encode() + b"\0")
    content = hashlib.sha256()
    if stat.S_ISLNK(info.st_mode):
        content.update(os.fsencode(os.readlink(path)))
    elif stat.S_ISREG(info.st_mode):
        with open(path, "rb") as stream:
            for part in iter(lambda: stream.read(1024 * 1024), b""):
                content.update(part)
    else:
        return False
    digest.update(content.digest())
    return True


def filter_overrides(summary):
    """Even status may call a clean filter when updating a tracked entry."""
    keys = records(git("config", "--null", "--name-only", "--list"))
    drivers = {
        key.rsplit(b".", 1)[0]
        for key in keys
        if key.startswith(b"filter.") and key.endswith((b".clean", b".process"))
    }
    if drivers:
        summary["filters_disabled"] = len(drivers)
    options = []
    for driver in sorted(drivers):
        # Unlike -c, --config-env accepts an equals sign in the driver's name.
        for override in (".clean=REVIEW_EMPTY", ".process=REVIEW_EMPTY", ".required=REVIEW_FALSE"):
            options.append("--config-env=" + os.fsdecode(driver) + override)
    return options


def case_gaps(raw):
    """A copied checkout may fold names even on a case-sensitive filesystem."""
    folded = git("config", "--type=bool", "--default=false", "--get", "core.ignoreCase")
    if folded.strip() != b"true":
        return
    try:
        if os.path.samestat(os.lstat(".git"), os.lstat(".GIT")):
            return
    except FileNotFoundError:
        pass  # Case-sensitive root or an external Git directory.
    # Keep the repository's original ignore rules, including negations.
    known = {row[2:] for row in records(raw) if row.startswith(b"? ")}
    others = git("-c", "core.ignoreCase=false", "ls-files", "-z", "--others")
    extra = [b"./" + p for p in records(others) if p not in known]
    if not extra:
        return
    ignored = git(
        "check-ignore",
        "--no-index",
        "-z",
        "--stdin",
        data=b"\0".join(extra) + b"\0",
        allowed=(0, 1),
    )
    excluded = set(records(ignored))
    for path in extra:
        if path not in excluded:
            yield {
                "path": os.fsdecode(path[2:]),
                "status": "??",
                "gap": "check case and ignore rules",
            }


def local(summary, digest):
    os.chdir(os.fsdecode(git("rev-parse", "--show-toplevel")[:-1]))
    raw = git(
        *filter_overrides(summary),
        "-c",
        "core.trustctime=true",
        "-c",
        "core.checkStat=default",
        "status",
        "--porcelain=v2",
        "-z",
        "--branch",
        "--no-ahead-behind",
        "--untracked-files=all",
        "--ignore-submodules=dirty",
        "--no-renames",
    )
    digest.update(raw)
    for field in records(raw):
        if field.startswith(b"# branch.oid "):
            summary["base"] = field.split()[-1].decode()
        if field.startswith(b"# "):
            continue
        if field.startswith(b"? "):
            item = {"path": os.fsdecode(field[2:]), "status": "??"}
        elif field.startswith(b"1 "):
            _, xy, sub, old, index, work, _, _, path = field.split(b" ", 8)
            item = {
                "path": os.fsdecode(path),
                "status": xy.decode(),
                "modes": [m.decode() for m in (old, index, work)],
            }
            if sub.startswith(b"S"):
                item["submodule"] = sub.decode()
        elif field.startswith(b"u "):
            item = {"path": os.fsdecode(field.split(b" ", 10)[10]), "status": "unmerged"}
        else:
            raise ValueError("Unexpected Git status record")
        if item["status"] == "unmerged":
            item["gap"] = "resolve index conflict"
        # A staged blob can match Git's normalized contents but differ on disk.
        elif (item["status"] == "??" or item["modes"][-1] != "000000") and not fingerprint(
            item["path"], digest
        ):
            item["gap"] = "inspect parent links, nested or special entry separately"
        yield item
    yield from case_gaps(raw)
    for line in records(git("ls-files", "--stage", "-v", "-z")):
        if line[:1].islower() or line.startswith(b"S "):
            summary["skip_or_assume"] = summary.get("skip_or_assume", 0) + 1
            digest.update(line + b"\0")
        if line[2:].startswith(b"160000 "):
            summary["gitlinks"] = summary.get("gitlinks", 0) + 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="omit per-path rows")
    parser.add_argument("mode", choices=["local", "range", "branch"])
    parser.add_argument("refs", nargs="*", help="range BASE HEAD, branch UPSTREAM [HEAD]")
    args = parser.parse_args()
    if args.mode == "branch" and len(args.refs) == 1:
        args.refs.append("HEAD")
    if len(args.refs) != (0 if args.mode == "local" else 2):
        parser.error("use local, range BASE HEAD or branch UPSTREAM [HEAD]")
    summary = {"mode": args.mode}
    digest = hashlib.sha256()
    rows = list(
        local(summary, digest)
        if args.mode == "local"
        else comparisons(args.mode, args.refs, summary)
    )
    summary["entries"] = len(rows)
    summary["gaps"] = sum("gap" in row for row in rows)
    digest.update(json.dumps(summary).encode())
    for i, row in enumerate(rows, start=1):
        row["id"] = i
        digest.update(json.dumps(row).encode())
    summary["fingerprint"] = digest.hexdigest()
    print(json.dumps(summary))
    if not args.summary:
        for row in rows:
            print(json.dumps(row))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Scope unavailable: {error}")
