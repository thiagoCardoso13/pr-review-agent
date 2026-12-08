"""Read a pull request diff and post one review. The review never approves or blocks."""

import json
import urllib.request

API = "https://api.github.com"
MARKER = "<!-- prreview -->"


def request(path: str, token: str, accept="application/vnd.github+json", payload=None, api=API):
    data = None if payload is None else json.dumps(payload).encode()
    headers = {"Accept": accept, "Authorization": f"Bearer {token}", "User-Agent": "prreview"}
    with urllib.request.urlopen(
        urllib.request.Request(api + path, data, headers), timeout=60
    ) as response:
        return response.read().decode()


def fetch_diff(repo: str, number: int, token: str, api=API) -> str:
    return request(f"/repos/{repo}/pulls/{number}", token, "application/vnd.github.diff", api=api)


def already_posted(repo: str, number: int, token: str, api=API) -> set[tuple[str, int]]:
    found, page = set(), 1
    while True:
        items = json.loads(
            request(f"/repos/{repo}/pulls/{number}/comments?per_page=100&page={page}", token, api=api)
        )
        found |= {(c["path"], c["line"]) for c in items if MARKER in c.get("body", "")}
        if len(items) < 100:
            return found
        page += 1


def post_review(repo: str, number: int, comments, token: str, api=API) -> int:
    old = already_posted(repo, number, token, api)
    new = [c for c in comments if (c.path, c.line) not in old]
    if not new:
        return 0
    payload = {
        "event": "COMMENT",
        "body": f"Automated review by an LLM: {len(new)} comment(s). It can be wrong.",
        "comments": [
            {
                "path": c.path,
                "line": c.line,
                "side": "RIGHT",
                "body": f"**{c.severity}**: {c.message}\n{MARKER}",
            }
            for c in new
        ],
    }
    request(f"/repos/{repo}/pulls/{number}/reviews", token, payload=payload, api=api)
    return len(new)
