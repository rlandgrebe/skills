"""Pin, inspect and recheck a GitHub pull request. Never publish or check out."""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit("Unavailable: pr-review requires Python 3.11 or newer")

# With -I, import only the modules beside this trusted entry point.
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pr_context import brief, current, digest, history, issue, platform, read_pr  # noqa: E402
from pr_git import check_live, check_refs, resolve, snapshot  # noqa: E402
from pr_github import Drift, GitHub, Problem, require  # noqa: E402


def now():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def save(path, data, lines=False):
    with tempfile.NamedTemporaryFile(
        mode="w", dir=path.parent, encoding="ascii", delete=False
    ) as output:
        for record in data if lines else [data]:
            print(json.dumps(record), file=output)
    os.replace(output.name, path)


def inventory_digest(root):
    with (root / "review" / "inventory.jsonl").open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare(args):
    root = Path(tempfile.mkdtemp(prefix="pr-review-")).resolve()
    try:
        private = root / "context"
        private.mkdir()
        review = root / "review"
        review.mkdir()
        api = GitHub(private, args.public)
        target, branch = resolve(api, args.target, args.repo)
        pin, data = read_pr(api, *target)
        if branch and (
            pin["state"] != "open" or ((pin["source"] or "").lower(), pin["head_ref"]) != branch
        ):
            raise Drift("PR no longer matches the tracked branch")
        require(
            not api.public or pin["commits"] <= 250,
            "For over 250 PR commits the full commit list requires authenticated GraphQL",
        )
        scope = snapshot(review, api, pin)
        intent = brief(api, pin, data)
        current(api, pin)
        check_live(api, pin)
        save(private / "brief.json", intent)
        save(
            private / "state.json",
            dict(
                directory=str(root),
                pin=pin,
                scope=scope,
                inventory=inventory_digest(root),
                links=None if intent.get("links_gap") else digest(intent["linked"]),
                public=api.public,
                issues={},
            ),
        )
        return dict(
            directory=str(root),
            public=api.public,
            pr=f"https://github.com/{pin['repo']}/pull/{pin['number']}",
            state=pin["state"],
            source=pin["source"],
            base=pin["base"],
            tip=pin["tip"],
            head=pin["head"],
            **scope,
            links_gap=intent.get("links_gap"),
        )
    except BaseException:
        shutil.rmtree(root)
        raise


def load(directory):
    root = Path(directory)
    require(
        root.is_absolute()
        and root.parent == Path(tempfile.gettempdir()).resolve()
        and re.fullmatch(r"pr-review-[a-zA-Z0-9_-]+", root.name)
        and root.resolve() == root,
        "Expected the exact temporary directory returned by prepare",
    )
    info = root.lstat()
    require(
        stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
        "Not a private review directory",
    )
    private = root / "context"
    require(private.resolve() == private, "Unexpected context directory link")
    state = json.loads((private / "state.json").read_text(encoding="ascii"))
    require(state["directory"] == str(root), "Review directory identity mismatch")
    return root, private, state


def discussion(data):
    return [data.get(k) for k in ("updated_at", "comments", "review_comments")]


def operate(args):
    root, private, state = load(args.directory)
    if args.command == "clean":
        require(shutil.rmtree.avoids_symlink_attacks, "Use trusted OS cleanup on this system")
        shutil.rmtree(root)
        return dict(cleaned=True)
    pin = state["pin"]
    api = GitHub(private, state["public"])
    if args.command == "issue":
        item = issue(api, pin, args.number)
        state["issues"][str(args.number)] = {"digest": digest(item), "comments": item["comments"]}
        save(private / "state.json", state)
        save(private / f"issue-{args.number}.json", item)
        return dict(issue=args.number)
    data = current(api, pin)
    if args.command == "history":
        at = now()
        rows, gaps = history(api, pin, data, state["issues"])
        save(private / "history.jsonl", rows, lines=True)
        state.update(
            history_at=at,
            history_gaps=gaps,
            history_digest=digest(rows),
        )
        save(private / "state.json", state)
        return dict(history_at=at, records=len(rows), gaps=gaps)

    if inventory_digest(root) != state["inventory"]:
        raise Drift("Local inventory changed. Prepare a new snapshot")
    evidence_gaps = []
    if state["links"] is not None:
        updated = brief(api, pin, data)
        if updated.get("links_gap"):
            evidence_gaps.append("Linked issue list could not be refreshed")
        elif digest(updated["linked"]) != state["links"]:
            raise Drift("Linked issue list changed. Reconcile acceptance criteria")
    for number, expected in state["issues"].items():
        if digest(issue(api, pin, int(number))) != expected["digest"]:
            raise Drift("Linked issue changed. Reconcile acceptance criteria")
    # Reviews can appear or change without affecting either comment count.
    # Preserve the original file until the coordinator reopens this phase.
    changed = False
    if "history_digest" in state:
        latest, gaps = history(api, pin, data, state["issues"])
        changed = digest(latest) != state["history_digest"] or gaps != state["history_gaps"]
    result, rows = platform(api, pin, data)
    result["gaps"].extend(evidence_gaps)
    expected = dict(base=pin["base"], start=state["scope"]["start"], head=pin["head"])
    if pin["tip"]:
        expected["tip"] = pin["tip"]
    check_refs(root / "review" / "objects.git", expected)
    final = current(api, pin)
    check_live(api, pin)
    if "history_digest" not in state:
        result["gaps"].append("Missing history step")
    elif changed or discussion(data) != discussion(final):
        result["history_changed"] = True
        result["gaps"].append("Discussion contents, visibility or PR metadata changed. Refresh history")
    if any(
        final.get(k) != data.get(k)
        for k in ("merge_commit_sha", "mergeable", "mergeable_state", "draft")
    ):
        result["gaps"].append("Merge status changed during collection. Refresh platform data")
        for key in (
            "test_merge",
            "mergeable",
            "reported_mergeable",
            "merge_state",
            "mergeStateStatus",
            "draft",
        ):
            result.pop(key, None)
        rows = [r for r in rows if r["sha"] == pin["head"]]
    save(private / "checks.jsonl", rows, lines=True)
    return dict(
        snapshot_current=True,
        observed=now(),
        base=pin["base"],
        tip=pin["tip"],
        start=state["scope"]["start"],
        head=pin["head"],
        history_at=state.get("history_at"),
        history_gaps=state.get("history_gaps"),
        **result,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare_cmd = commands.add_parser("prepare", help="create a private PR snapshot")
    prepare_cmd.add_argument("target", nargs="?", help="URL, OWNER/REPO#N, N or omit for tracked branch")
    prepare_cmd.add_argument("--repo", help="explicit base OWNER/REPO")
    prepare_cmd.add_argument(
        "--public", action="store_true", help="use public REST and HTTPS Git without gh"
    )
    for name in ("issue", "history", "finish", "clean"):
        cmd = commands.add_parser(name)
        cmd.add_argument("directory", help="absolute directory returned by prepare")
        if name == "issue":
            cmd.add_argument("number", type=int, help="issue in the base repository")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        print(json.dumps(prepare(args) if args.command == "prepare" else operate(args)))
    except Drift as exc:
        sys.exit("STALE: " + str(exc))
    except Problem as exc:
        sys.exit("Unavailable: " + str(exc))
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as exc:
        sys.exit(f"Unavailable: malformed response or local I/O error ({type(exc).__name__})")


if __name__ == "__main__":
    main()
