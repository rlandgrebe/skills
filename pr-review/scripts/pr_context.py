"""Coordinator-only evidence. No mutation, reviewer prompts or review verdicts."""

import hashlib
import json
from collections import Counter

from pr_github import Drift, Problem, count, oid, repository, require

# Treat incomplete optional records as gaps. Identity drift always propagates.
OPTIONAL_ERRORS = (Problem, KeyError, TypeError, AttributeError)


def reason(exc):
    return str(exc) if isinstance(exc, Problem) else "malformed GitHub response"


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def attribution(item):
    return {
        "author": (item.get("user") or {}).get("login"),
        "association": item.get("author_association"),
    }


def read_pr(api, repo, number):
    data = api.get(f"repos/{repository(repo)}/pulls/{number}")
    base, head = data["base"], data["head"]
    canonical = repository(base["repo"]["full_name"])
    require(
        canonical.lower() == repo.lower() and data["number"] == number and number > 0,
        "GitHub returned a different PR. Verify the canonical URL",
    )
    require(data["node_id"] and data["state"] in ("open", "closed") and base["ref"] and head["ref"])
    source = head["repo"]
    pin = dict(
        repo=canonical,
        repo_id=base["repo"]["id"],
        number=number,
        node=data["node_id"],
        base_ref=base["ref"],
        base=oid(base["sha"]),
        head_ref=head["ref"],
        head=oid(head["sha"]),
        source=repository(source["full_name"]) if source else None,
        source_id=source["id"] if source else None,
        state=data["state"],
        merged=data["merged"],
        files=count(data["changed_files"]),
        commits=count(data["commits"]),
        intent=digest([data["title"], data["body"]]),
    )
    return pin, data


def current(api, pin):
    new, data = read_pr(api, pin["repo"], pin["number"])
    changes = ", ".join(k for k in new if pin[k] != new[k])
    if changes:
        raise Drift(f"PR changed ({changes}). Latest base {new['base']}, head {new['head']}")
    return data


def brief(api, pin, data):
    result = dict(title=data["title"], body=data["body"], linked=[], **attribution(data))
    if not api.public:
        try:
            for node in api.connection(
                pin, "closingIssuesReferences", "number title repository { nameWithOwner }"
            ):
                result["linked"].append(
                    dict(
                        repo=node["repository"]["nameWithOwner"],
                        number=node["number"],
                        title=node["title"],
                        id=node["id"],
                    )
                )
            result["linked"].sort(key=lambda row: row["id"])
        except OPTIONAL_ERRORS as exc:
            result["links_gap"] = reason(exc)
    else:
        result["links_gap"] = "Automatic issue links unavailable. Inspect explicit references"
    return result


def issue(api, pin, number):
    require(number > 0)
    item = api.get(f"repos/{pin['repo']}/issues/{number}")
    require(
        item["number"] == number and "pull_request" not in item, "Expected an issue in the base repo"
    )
    return dict(
        id=item["node_id"],
        number=number,
        title=item["title"],
        body=item["body"],
        state=item["state"],
        updated=item.get("updated_at"),
        comments=count(item["comments"]),
        **attribution(item),
    )


def history(api, pin, data, issues=None):
    """Match GraphQL thread state via first comment. REST supplies all replies."""
    prefix = f"repos/{pin['repo']}"
    number = pin["number"]
    root = f"{prefix}/pulls/{number}"
    rows, gaps, threads = [], [], {}
    sources = {
        "review": (root + "/reviews", None),
        "discussion": (f"{prefix}/issues/{number}/comments", count(data["comments"])),
        "inline": (root + "/comments", count(data["review_comments"])),
    }
    for issue_number, details in (issues or {}).items():
        sources["issue-" + issue_number] = (
            f"{prefix}/issues/{int(issue_number)}/comments",
            details["comments"],
        )
    for kind, (path, total) in sources.items():
        try:
            for entry in api.pages(path, total=total):
                row = dict(
                    kind=kind,
                    id=entry["id"],
                    text=entry["body"],
                    at=entry.get("updated_at") or entry.get("submitted_at"),
                    **attribution(entry),
                )
                if kind in ("inline", "review"):
                    row.update(commit=entry.get("commit_id"), state=entry.get("state"))
                if kind == "inline":
                    row.update(
                        root=entry.get("in_reply_to_id") or entry["id"],
                        path=entry["path"],
                        review=entry.get("pull_request_review_id"),
                        subject=entry.get("subject_type"),
                        side=entry.get("side"),
                        start_side=entry.get("start_side"),
                        start_line=entry.get("start_line"),
                        line=entry.get("line"),
                        original=entry.get("original_commit_id"),
                        old_start=entry.get("original_start_line"),
                        old_line=entry.get("original_line"),
                    )
                    if row["root"] == row["id"]:
                        threads[row["id"]] = entry["node_id"]
                rows.append(row)
        except OPTIONAL_ERRORS as exc:
            gaps.append(kind + ": " + reason(exc))
    states = {}
    if threads or data["review_comments"]:
        try:
            query = "isResolved isOutdated comments(first:1) { nodes { id } }"
            for thread in api.connection(pin, "reviewThreads", query):
                nodes = thread["comments"]["nodes"]
                require(len(nodes) == 1 and nodes[0]["id"] not in states, "Unmapped thread root")
                states[nodes[0]["id"]] = dict(
                    resolved=thread["isResolved"], outdated=thread["isOutdated"]
                )
            require(set(threads.values()) == states.keys(), "Thread and comment lists differ")
        except OPTIONAL_ERRORS as exc:
            gaps.append("thread states: " + reason(exc))
    for row in rows:
        if row["kind"] == "inline":
            row.update(states.get(threads.get(row["root"]), dict(resolved=None, outdated=None)))
    return rows, gaps


CHECKS = """
    __typename
    ... on CheckRun {
      name status conclusion isRequired(pullRequestNumber:$number)
      checkSuite { commit { oid } app { slug } workflowRun { event workflow { name } } }
    }
    ... on StatusContext {
      context state commit { oid } isRequired(pullRequestNumber:$number)
    }
"""


def run_result(item):
    status = item["status"].upper()
    if status != "COMPLETED":
        return status
    return (item["conclusion"] or "UNKNOWN").upper()


def graph_checks(api, pin, sha):
    for item in api.connection(pin, "contexts", CHECKS, commit=sha):
        if item["__typename"] == "CheckRun":
            suite = item["checkSuite"]
            workflow = suite["workflowRun"] or {}
            row = dict(
                kind="run",
                name=item["name"],
                app=(suite["app"] or {}).get("slug"),
                event=workflow.get("event"),
                workflow=(workflow.get("workflow") or {}).get("name"),
                result=run_result(item),
            )
            actual = suite["commit"]["oid"]
        else:
            require(item["__typename"] == "StatusContext")
            row = dict(kind="status", name=item["context"], result=item["state"].upper())
            actual = (item["commit"] or {}).get("oid")
        require(actual == sha, "Stale check context")
        yield dict(row, id=item["id"], sha=sha, required=item["isRequired"])


def rest_checks(api, pin, sha, gaps):
    prefix = f"repos/{pin['repo']}/commits/{sha}"
    try:
        for run in api.pages(prefix + "/check-runs", field="check_runs", params={"filter": "latest"}):
            if run.get("head_sha") != sha:
                gaps.append("Excluded stale check")
                continue
            yield dict(
                sha=sha,
                kind="run",
                name=run["name"],
                id=run["id"],
                required=None,
                app=(run.get("app") or {}).get("slug"),
                result=run_result(run),
            )
    except OPTIONAL_ERRORS as exc:
        gaps.append("check runs: " + reason(exc))
    try:
        for status in api.pages(prefix + "/status", field="statuses", sha=sha):
            yield dict(
                sha=sha,
                kind="status",
                name=status["context"],
                id=status["id"],
                required=None,
                result=status["state"].upper(),
            )
    except OPTIONAL_ERRORS as exc:
        gaps.append("statuses: " + reason(exc))


def checks(api, pin, sha):
    gaps = []
    try:
        rows = list(graph_checks(api, pin, sha))
        source = "rollup"
    except OPTIONAL_ERRORS as exc:
        if not api.public:
            gaps.append("Rollup: " + reason(exc))
        source = "REST latest, requirements unknown"
        rows = list(rest_checks(api, pin, sha, gaps))
    return dict(
        sha=sha,
        source=source,
        counts=dict(Counter(r["result"] for r in rows)),
        required=dict(Counter(r["result"] for r in rows if r["required"])),
        gaps=sorted(set(gaps)),
    ), rows


def merge_sha(api, pin, data):
    if pin["state"] != "open" or data.get("mergeable") is not True:
        return None
    sha = oid(data.get("merge_commit_sha"))
    merge = api.get(f"repos/{pin['repo']}/git/commits/{sha}")
    require(
        merge["sha"] == sha and [p["sha"] for p in merge["parents"]] == [pin["tip"], pin["head"]],
        "Test merge has different parents",
    )
    return sha


def platform(api, pin, data):
    result = dict(
        state=pin["state"],
        merged=pin["merged"],
        draft=data.get("draft"),
        mergeable=data.get("mergeable"),
        merge_state=data.get("mergeable_state"),
        gaps=[],
    )
    if api.public:
        result["gaps"].append("Review decision and queue not queried (public REST)")
    else:
        try:
            keys = ("mergeStateStatus", "reviewDecision", "isInMergeQueue", "isMergeQueueEnabled")
            values = api.graph(pin, " ".join(keys))
            result.update({k: values[k] for k in keys})
        except OPTIONAL_ERRORS as exc:
            result["gaps"].append("Policy: " + reason(exc))
    result["head_checks"], rows = checks(api, pin, pin["head"])
    try:
        sha = merge_sha(api, pin, data)
        if sha:
            result["test_merge"], merge_rows = checks(api, pin, sha)
            rows.extend(merge_rows)
    except OPTIONAL_ERRORS as exc:
        result["gaps"].append("Test merge: " + reason(exc))
        result["reported_mergeable"] = result["mergeable"]
        result["mergeable"] = None
    return result, rows
