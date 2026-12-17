"""Resolve PR targets and materialize an isolated, checkout-free object store."""

import json
import os
import re
import subprocess
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from pr_github import REPO, Drift, Problem, oid, repository, require


def git(cwd, *args, access=None, optional=False):
    env = dict(
        PATH=os.environ["PATH"],
        LC_ALL="C",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_ATTR_NOSYSTEM="1",
        GIT_ALLOW_PROTOCOL="",
        GIT_OPTIONAL_LOCKS="0",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_GRAFT_FILE="",
        GIT_NO_LAZY_FETCH="1",
        GIT_TERMINAL_PROMPT="0",
    )
    cmd = ["git", "--no-pager", "-c", "core.hooksPath=" + os.devnull, "-c", "core.fsmonitor=false"]
    if access:
        env["GIT_ALLOW_PROTOCOL"] = "https"
        for key in ("HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "SSL_CERT_FILE", "SSL_CERT_DIR"):
            for name in (key, key.lower()):
                if name in os.environ:
                    env[name] = os.environ[name]
        cmd.extend(
            [
                "-c",
                "fetch.fsckObjects=true",
                "-c",
                "http.followRedirects=false",
                "-c",
                "credential.helper=",
            ]
        )
        if not access.public:
            for name in ("HOME", "XDG_CONFIG_HOME", "GH_CONFIG_DIR", "GH_TOKEN", "GITHUB_TOKEN"):
                if name in os.environ:
                    env[name] = os.environ[name]
            env.update(GH_HOST="github.com", GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1")
            cmd.extend(
                [
                    "-c",
                    'credential.helper=!f() { if test "$1" = get; then gh auth git-credential get; fi; }; f',
                ]
            )
    try:
        result = subprocess.run(
            cmd + list(args),
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            check=False,
            capture_output=True,
            timeout=900,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Problem(f"git {args[0]} unavailable or timed out") from exc
    if optional and result.returncode == 1 and not result.stderr:
        return b""
    if result.returncode or result.stderr:
        raise Problem(f"git {args[0]} failed or emitted diagnostics (exit {result.returncode})")
    return result.stdout


def local():
    raw = git(
        ".",
        "config",
        "--local",
        "--no-includes",
        "--null",
        "--get-regexp",
        r"^(remote\..*\.(url|pushurl|push)|branch\..*\.(remote|merge|pushremote)|remote\.pushdefault|push\.default)$",
        optional=True,
    )
    config, remotes = {}, {}
    for pair in raw.split(b"\0")[:-1]:
        k, v = pair.decode("utf-8").split("\n", 1)
        require(k not in config, "Multiple remote or tracking entries. Specify OWNER/REPO#N")
        if k.startswith("remote.") and k.endswith(".url"):
            match = re.fullmatch(
                r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)" + f"({REPO})/?",
                v,
                re.IGNORECASE,
            )
            if match:
                name = k[7:-4]
                remotes[name] = repository(re.sub(r"\.git$", "", match[1])).lower()
        config[k] = v
    require(remotes, "No unambiguous GitHub remote. Specify OWNER/REPO#N")
    return config, remotes


def branch_target(api, base, config, remotes):
    ref = git(".", "symbolic-ref", "--quiet", "HEAD", optional=True).decode().rstrip("\n")
    require(ref.startswith("refs/heads/"), "Detached HEAD. Specify OWNER/REPO#N")
    branch = ref[11:]
    prefix = "branch." + branch + "."
    tracking = config.get(prefix + "remote")
    remote = config.get(prefix + "pushremote") or config.get("remote.pushdefault") or tracking
    if not remote and len(set(remotes.values())) == 1:
        remote = next(iter(remotes))
    require(
        remote in remotes and not any(f"remote.{remote}.{key}" in config for key in ("pushurl", "push")),
        "Ambiguous branch repository. Specify OWNER/REPO#N",
    )
    source = remotes[remote]
    branches = {branch}
    if tracking == remote and prefix + "merge" in config:
        upstream = config[prefix + "merge"]
        require(upstream.startswith("refs/heads/"), "Unclear tracking branch. Specify OWNER/REPO#N")
        # A topic can track main for pulls and be pushed under its own name.
        push_mode = config.get("push.default", "simple").lower()
        if push_mode in {"upstream", "tracking"}:
            branches = {upstream[11:]}
        elif push_mode not in {"current", "matching"}:
            branches.add(upstream[11:])
    bases = {base} if base else set(remotes.values())
    if not base:
        parent = api.get("repos/" + source).get("parent")
        if parent:
            bases.add(repository(parent["full_name"]).lower())
    candidates = []
    for repo, branch in product(sorted(bases), sorted(branches)):
        params = dict(state="open", head=source.split("/")[0] + ":" + branch)
        for pr in api.pages("repos/" + repo + "/pulls", params=params):
            head = pr["head"]
            if (
                pr["state"] == "open"
                and head["ref"] == branch
                and head["repo"]
                and head["repo"]["full_name"].lower() == source
                and pr["base"]["repo"]["full_name"].lower() == repo.lower()
            ):
                candidates.append((repo, pr["number"], branch))
    if len(candidates) != 1:
        ids = ", ".join(f"{r}#{n}" for r, n, _ in candidates)
        raise Problem("Specify OWNER/REPO#N. Open branch matches: " + (ids or "none"))
    repo, number, branch = candidates[0]
    return (repo, number), (source, branch)


def resolve(api, target, base=None):
    if base:
        base = repository(base)
    if not target:
        return branch_target(api, base, *local())
    if target.startswith("https://"):
        url = urlsplit(target)
        require(url.netloc.lower() == "github.com", "Only https://github.com PRs are supported")
        match = re.fullmatch(
            f"/({REPO})/pull/([1-9][0-9]*)(?:/(?:files|changes|commits|checks))?/?", url.path
        )
    else:
        match = re.fullmatch(f"(?:({REPO})#|#?)([1-9][0-9]*)", target)
    require(match, "Expected a PR URL, OWNER/REPO#N or a positive PR number")
    repo, number = match.groups()
    if repo:
        require(not base or base.lower() == repo.lower(), "Conflicting repositories")
    elif not base:
        repos = set(local()[1].values())
        require(len(repos) == 1, "Several GitHub remotes. Specify OWNER/REPO#N")
        repo = repos.pop()
    return (repository(repo or base), int(number)), None


def fetch(root, name, api, repo, refs, option):
    directory = root / name
    git(root, "init", "--quiet", "--bare", "--template=", "--initial-branch=head", name)
    git(
        directory,
        "fetch",
        "--quiet",
        "--no-tags",
        "--no-write-fetch-head",
        "--no-auto-maintenance",
        "--no-recurse-submodules",
        option,
        "https://github.com/" + repository(repo) + ".git",
        *(f"{ref}:refs/heads/{key}" for key, ref in refs.items()),
        access=api,
    )
    return directory


def check_refs(directory, expected):
    for key, sha in expected.items():
        revision = "refs/heads/" + key + "^{commit}"
        if git(directory, "rev-parse", "--verify", revision).decode().strip() != sha:
            raise Drift(f"Fetched {key} does not match GitHub")


def live_refs(pin):
    refs = {f"refs/pull/{pin['number']}/head": pin["head"]}
    if pin["state"] == "open":
        refs["refs/heads/" + pin["base_ref"]] = pin["tip"]
    return refs


def check_live(api, pin):
    # The PR resource may keep an older base.sha as the target branch advances.
    expected = live_refs(pin)
    raw = git(
        api.cwd,
        "ls-remote",
        "--refs",
        "https://github.com/" + pin["repo"] + ".git",
        *expected,
        access=api,
    )
    actual = {}
    for line in raw.decode().splitlines():
        sha, name = line.split("\t")
        actual[name] = oid(sha)
    if actual != expected:
        raise Drift("Live target branch or PR head changed")


def inventory(repo, start, end):
    raw = git(
        repo,
        "diff",
        "--raw",
        "--no-abbrev",
        "--no-renames",
        "--no-relative",
        "--no-ext-diff",
        "--no-textconv",
        "--ignore-submodules=none",
        "-z",
        start,
        end,
        "--",
    )
    fields = raw.split(b"\0")
    require(fields.pop() == b"" and len(fields) % 2 == 0, "Incomplete Git inventory")
    items = {}
    for i in range(0, len(fields), 2):
        before, after, old, new, status = fields[i][1:].decode().split()
        path = fields[i + 1].decode("utf-8", "surrogateescape")
        require(path and path not in items and status in {"A", "D", "M", "T"}, "Invalid Git path record")
        items[path] = dict(
            id=len(items) + 1, path=path, status=status, modes=[before, after], old=old, new=new
        )
    return items


def reconcile(files, items, *, complete):
    """Expand GitHub moves to the same old/new paths as --no-renames."""
    paths = set()
    for file in files:
        name, status = file["filename"], file["status"]
        expected = {
            "added": "A",
            "removed": "D",
            "modified": "MT",
            "changed": "MT",
            "renamed": "A",
            "copied": "A",
        }.get(status, "")
        require(
            name in items and name not in paths and items[name]["status"] in expected,
            "GitHub and Git disagree on a changed path or type",
        )
        paths.add(name)
        side = "old" if status == "removed" else "new"
        require(file.get("sha") == items[name][side], "GitHub and Git disagree on a file object")
        if status == "renamed":
            old = file.get("previous_filename")
            require(
                old in items and old not in paths and items[old]["status"] == "D",
                "GitHub and Git disagree on a rename",
            )
            paths.add(old)
    if complete:
        require(paths == items.keys(), "PR file list does not cover the Git comparison")


def snapshot(root, api, pin):
    base, head, repo = pin["base"], pin["head"], pin["repo"]
    url = f"repos/{repo}/pulls/{pin['number']}"
    refs = dict(base=base, head=f"refs/pull/{pin['number']}/head")
    if pin["state"] == "open":
        refs["tip"] = "refs/heads/" + pin["base_ref"]
        git(root, "check-ref-format", refs["tip"])
    endpoints = dict(base=base, head=head)
    with TemporaryDirectory(dir=root) as tmp:
        graph = fetch(Path(tmp), "graph", api, repo, refs, "--filter=tree:0")
        check_refs(graph, endpoints)
        if "tip" in refs:
            endpoints["tip"] = oid(
                git(graph, "rev-parse", "--verify", "refs/heads/tip^{commit}").decode().strip()
            )
        pin["tip"] = endpoints.get("tip")
        require(git(graph, "rev-parse", "--is-shallow-repository") == b"false\n", "Incomplete ancestry")
        bases = git(graph, "merge-base", "--all", base, head).decode().splitlines()
        require(len(bases) == 1, "No unique merge base. Obtain the authoritative PR comparison")
        start = oid(bases[0])
        commits = set(git(graph, "rev-list", start + ".." + head).decode().splitlines())
        require(len(commits) == pin["commits"], "PR commit count differs from the Git comparison")
    # A new blob and path alone cannot identify the old blob of a modified file.
    if len(commits) <= 250:
        ids = [c["sha"] for c in api.pages(url + "/commits", key="sha", total=len(commits))]
    else:
        ids = [c["commit"]["oid"] for c in api.connection(pin, "commits", "commit { oid }")]
    require(len(ids) == len(commits) and set(ids) == commits, "PR commit set differs from Git")
    endpoints["start"] = start
    objects = fetch(root, "objects.git", api, repo, endpoints, "--depth=1")
    check_refs(objects, endpoints)
    git(objects, "fsck", "--full", "--no-dangling", "--no-reflogs")
    items = inventory(objects, start, head)
    rows = list(items.values())
    statuses = [row["status"] for row in rows]
    moves = min(statuses.count("A"), statuses.count("D"))
    require(
        len(rows) - moves <= pin["files"] <= len(rows),
        "GitHub changed_files does not fit the Git inventory",
    )
    checks, gaps = ["PR commit set"], []
    if pin["files"] <= 3000:
        files = []
        try:
            for entry in api.pages(url + "/files", key="filename", total=pin["files"]):
                files.append(
                    {k: entry.get(k) for k in ("filename", "status", "sha", "previous_filename")}
                )
        except Problem as exc:
            gaps.append("PR files: " + str(exc))
        else:
            checks.append("PR paths and object IDs")
        reconcile(files, items, complete=not gaps)
    else:
        gaps.append("PR files endpoint capped at 3000. Used full Git inventory")
    with (root / "inventory.jsonl").open("x", encoding="ascii") as out:
        for row in rows:
            print(json.dumps(row), file=out)
    return dict(
        start=start,
        entries=len(rows),
        gitlinks=sum("160000" in row["modes"] for row in rows),
        crosscheck=checks,
        limits=gaps,
    )
