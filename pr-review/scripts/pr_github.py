"""Read-only GitHub.com transport. Keep raw responses out of prompts and errors."""

import http.client
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from email.parser import BytesHeaderParser


class Problem(Exception):
    """Safe diagnostic for the operator."""


class Drift(Exception):
    """A pinned input no longer matches."""


def require(ok, message="Missing or inconsistent GitHub data"):
    if not ok:
        raise Problem(message)


REPO = r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+"
SHA = r"[0-9a-f]{40}"


def repository(name):
    require(
        isinstance(name, str) and re.fullmatch(REPO, name) and name.split("/")[1] not in {".", ".."},
        "Expected OWNER/REPO on github.com",
    )
    return name


def oid(value):
    require(isinstance(value, str) and re.fullmatch(SHA, value), "Expected a full GitHub commit ID")
    return value


def count(value):
    require(type(value) is int and value >= 0, "Invalid GitHub count")
    return value


def unique(seen, value):
    require(
        isinstance(value, (str, int)) and value and value not in seen,
        "Missing or duplicate identifier in paged GitHub data",
    )
    seen.add(value)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class GitHub:
    def __init__(self, cwd, public=False):
        self.cwd = cwd
        self.public = public or not shutil.which("gh")

    def _request(self, path, payload=None):
        require(path.startswith("repos/") or path == "graphql")
        if not self.public:
            args = [
                "gh",
                "api",
                "--hostname",
                "github.com",
                "--include",
                "--method",
                "POST" if payload else "GET",
                path,
            ]
            if payload:
                args.extend(["--input", "-"])
            env = dict(
                os.environ,
                GH_HOST="github.com",
                GH_PROMPT_DISABLED="1",
                GH_NO_UPDATE_NOTIFIER="1",
                GH_PAGER="cat",
                NO_COLOR="1",
            )
            for key in ("GH_REPO", "GH_DEBUG", "DEBUG", "GH_FORCE_TTY"):
                env.pop(key, None)
            try:
                proc = subprocess.run(
                    args,
                    cwd=self.cwd,
                    env=env,
                    timeout=90,
                    check=False,
                    input=json.dumps(payload).encode() if payload else b"",
                    capture_output=True,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise Problem("GitHub CLI unavailable or timed out") from exc
            parts = re.split(rb"\r?\n\r?\n", proc.stdout, maxsplit=1)
            status = re.match(rb"HTTP/\S+ (\d+)", parts[0])
            code = int(status[1]) if status else None
            if proc.returncode == 0 and code == 200 and len(parts) == 2:
                headers = BytesHeaderParser().parsebytes(parts[0].split(b"\n", 1)[-1])
                return headers.get("Link", ""), parts[1]
            if not payload and (code == 401 or (not code and b"gh auth login" in proc.stderr)):
                self.public = True
            else:
                raise Problem(f"gh api failed (HTTP {code or 'unknown'})")
        if payload:
            raise Problem("GraphQL requires authenticated gh")
        request = urllib.request.Request(
            "https://api.github.com/" + path,
            headers={"User-Agent": "pr-review", "Accept": "application/vnd.github+json"},
        )
        try:
            with urllib.request.build_opener(NoRedirect).open(request, timeout=90) as response:
                require(response.status == 200, "Unexpected GitHub response")
                return response.headers.get("Link", ""), response.read()
        except urllib.error.HTTPError as exc:
            with exc:
                exc.read()
            raise Problem(f"Public GitHub API failed (HTTP {exc.code})") from exc
        except (OSError, http.client.HTTPException) as exc:
            raise Problem("Public GitHub API unavailable") from exc

    def request(self, path, payload=None):
        link, raw = self._request(path, payload)
        try:
            data = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise Problem("Incomplete GitHub JSON") from exc
        if isinstance(data, dict):
            require(
                not any(data.get(k) for k in ("errors", "incomplete_results", "truncated")),
                "Partial GitHub response or GraphQL errors",
            )
        return link, data

    def get(self, path):
        data = self.request(path)[1]
        require(isinstance(data, dict))
        return data

    def pages(self, path, *, key="id", field=None, total=None, params=None, sha=None):
        """Rebuild page URLs locally. Never follow links from response bodies."""
        seen = set()
        page = 1
        while True:
            query = urllib.parse.urlencode(dict(params or {}, per_page=100, page=page))
            link, data = self.request(path + "?" + query)
            if field:
                require(isinstance(data, dict))
                reported = count(data.get("total_count"))
                require(total in (None, reported), "GitHub page totals changed")
                total = reported
                if sha:
                    require(data.get("sha") == sha, "Status belongs to a different commit")
                data = data.get(field)
            require(isinstance(data, list) and len(data) <= 100, "Invalid REST page")
            for item in data:
                require(isinstance(item, dict))
                unique(seen, item.get(key))
                yield item
            more = bool(re.search(r'\brel\s*=\s*"?next\b', link, re.IGNORECASE))
            if not more:
                require(total is None or total == len(seen), "Incomplete REST collection")
                if len(data) < 100 or total is not None:
                    return
            require(data and (total is None or len(seen) < total), "Inconsistent REST pagination")
            page += 1

    def graph(self, pin, fields, cursor=None):
        paged = "$cursor" in fields
        query = """query($owner:String!, $name:String!, $number:Int!%s) {
          repository(owner:$owner, name:$name) {
            pullRequest(number:$number) { id baseRefOid headRefOid %s }
          }
        }""" % (", $cursor:String" if paged else "", fields)
        owner, name = pin["repo"].split("/")
        variables = dict(owner=owner, name=name, number=pin["number"])
        if paged:
            variables["cursor"] = cursor
        result = self.request("graphql", {"query": query, "variables": variables})[1]
        try:
            pr = result["data"]["repository"]["pullRequest"]
            if (
                pr["id"] != pin["node"]
                or pr["headRefOid"] != pin["head"]
                or pr["baseRefOid"] not in (pin["base"], pin.get("tip") or pin["base"])
            ):
                raise Drift("GraphQL PR identity or endpoints changed")
            return pr
        except (TypeError, KeyError) as exc:
            raise Problem("Missing GraphQL PR data") from exc

    def connection(self, pin, field, selection, *, commit=None):
        fields = (
            field
            + """(first:100, after:$cursor) {
            totalCount pageInfo { endCursor hasNextPage } nodes { ... on Node { id } %s }
        }"""
            % selection
        )
        if commit:
            fields = "statusCheckRollup { commit { oid } " + fields + " }"
            if commit != pin["head"]:
                fields = "potentialMergeCommit { " + fields + " }"
        cursors, seen = set(), set()
        cursor = total = None
        while True:
            parent = self.graph(pin, fields, cursor)
            if commit:
                if commit != pin["head"]:
                    parent = parent.get("potentialMergeCommit") or {}
                parent = parent.get("statusCheckRollup") or {}
                require((parent.get("commit") or {}).get("oid") == commit, "No matching check rollup")
            page = parent.get(field)
            require(isinstance(page, dict), "GraphQL connection unavailable")
            reported = count(page.get("totalCount"))
            require(total in (None, reported), "GraphQL total changed")
            total = reported
            nodes, info = page.get("nodes"), page.get("pageInfo")
            require(isinstance(nodes, list) and isinstance(info, dict))
            for node in nodes:
                require(isinstance(node, dict))
                unique(seen, node.get("id"))
                yield node
            if info.get("hasNextPage") is False:
                require(len(seen) == total, "Incomplete GraphQL collection")
                return
            require(info.get("hasNextPage") is True and nodes and len(seen) < total)
            cursor = info.get("endCursor")
            unique(cursors, cursor)
