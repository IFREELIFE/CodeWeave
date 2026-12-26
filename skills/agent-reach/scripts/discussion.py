"""Read public threads in bounded pages, retaining evidence of incomplete data."""
import json
import time

from agent_reach.channels import github, v2ex
from agent_reach.runtime.result import make_item, classify, RATE_LIMITED


def pages(get_page, expected, limit, deadline):
    rows, seen = [], set()
    reason = "page_limit"
    count = 0
    for number in range(1, limit + 1):
        if expected == 0:
            reason = None
            break
        if time.monotonic() >= deadline:
            reason = "timeout"
            break
        try:
            page = get_page(number)
        except Exception as exc:
            error = classify(exc)
            if error.code == RATE_LIMITED:
                # Let the upstream dispatcher save its platform cooldown.
                raise error
            reason = error.code
            break
        if not isinstance(page, list) or any(not isinstance(r, dict) for r in page):
            reason = "invalid_page"
            break
        count += 1
        before = len(rows)
        for row in page:
            key = row.get("id")
            if key is not None and key not in seen:
                seen.add(key)
                rows.append(row)
        if expected is None:
            reason = "unknown_total"
            break
        if len(rows) == expected:
            reason = None
            break
        if len(rows) > expected:
            reason = "count_changed"
            break
        if before == len(rows):
            reason = "no_progress"
            break
    return rows, {"expected": expected, "received": len(rows), "pages": count,
                  "complete": reason is None, "reason": reason}


def reader(channel, max_pages):
    def read(*, target, timeout):
        deadline = time.monotonic() + timeout - 0.5
        if channel == "github":
            owner, repo, issue = github._parse_target(target)
            path = f"/repos/{owner}/{repo}"
            if issue is None:
                # Reuse the original mapper but report its README limit explicitly.
                info = {"scope": "readme", "complete": False, "reason": "unavailable"}

                def get(url, seconds, *args):
                    value = github._api_get(url, seconds, *args)
                    if url.endswith("/readme"):
                        size = len(value.decode("utf8", errors="replace"))
                        used = min(size, github._README_MAX_CHARS)
                        info.update(expected=size, received=used, complete=size == used,
                                    reason=None if size == used else "character_limit")
                    return value
                item = github.GitHubChannel._read(get, target, timeout)[0]
                item["coverage"] = info
                return [item]
            path += f"/issues/{issue}"
            topic = json.loads(github._api_get(path, timeout / 2))
            total = topic.get("comments")
            body = topic.get("body") or ""
            def fetch(n):
                url = f"{path}/comments?per_page=100&page={n}"
                return json.loads(github._api_get(url, max(0.1, deadline - time.monotonic())))
        else:
            tid = v2ex._parse_topic_id(target)
            result = v2ex._get_json(v2ex._v2ex_url("/api/topics/show.json", id=tid))
            topic = result[0] if isinstance(result, list) and result else result
            if not isinstance(topic, dict) or not topic.get("id"):
                raise v2ex.ReachError(v2ex.NOT_FOUND, "V2EX topic not found")
            total = topic.get("replies")
            body = topic.get("content") or ""
            def fetch(n):
                return v2ex._get_json(v2ex._v2ex_url("/api/replies/show.json", topic_id=tid, page=n))
        if type(total) is not int or total < 0:
            total = None
        rows, info = pages(fetch, total, max_pages, deadline)
        if channel == "github":
            info["scope"] = "issue_comments"
            lines = [f"@{(r.get('user') or {}).get('login', '')}: {r.get('body') or ''}" for r in rows]
            item = make_item(title=topic.get("title"), url=topic.get("html_url"),
                             author=(topic.get("user") or {}).get("login"),
                             published_at=topic.get("created_at"), text="\n".join([body, *lines]),
                             raw={"comments": total, "state": topic.get("state"),
                                  "labels": [x.get("name") for x in topic.get("labels", [])],
                                  "is_pull_request": "pull_request" in topic})
        else:
            info["scope"] = "topic_replies"
            lines = [f"@{(r.get('member') or {}).get('username', '')}: {r.get('content') or ''}" for r in rows]
            item = v2ex._topic_item(topic, text="\n".join([body, *lines]), raw={"topic": topic, "replies": rows})
        item["coverage"] = info
        return [item]
    return read
