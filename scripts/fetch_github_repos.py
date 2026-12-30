"""公開リポジトリだけを取得。README 本文は公開成果物に含めない。"""

import json
import re
import subprocess
import time
from pathlib import Path

from client import CACHE, DATA, dump, now, read

RULES = read(Path(__file__).with_name("topics.json"))


def tags(s):
    return [k for k, v in RULES.items() if re.search(v, s, flags=re.IGNORECASE)]


def gh(path):
    for attempt in range(3):
        r = subprocess.run(["gh", "api", path], capture_output=True, check=False)
        if not r.returncode:
            return json.loads(r.stdout)
        time.sleep(2**attempt)
    raise SystemExit("GitHub API 取得失敗。キャッシュから再開可能")


def collect():
    import base64

    rows, hits = [], {}
    page = 1
    while True:
        group = gh(
            f"users/shiwaku/repos?type=owner&sort=full_name&per_page=100&page={page}"
        )
        for r in group:
            if r.get("private") is not False or r["owner"]["login"] != "shiwaku":
                continue
            n = r["name"]
            file = CACHE / "github" / (n + ".json")
            item = read(file) if file.exists() else {}
            if item.get("version") != r["pushed_at"]:
                entries = gh(f"repos/shiwaku/{n}/contents") if r["size"] else []
                f = next(
                    (
                        v
                        for v in entries
                        if re.match(r"^readme(\.|$)", v["name"], re.IGNORECASE)
                    ),
                    None,
                )
                body = ""
                if f:
                    raw = gh(f"repos/shiwaku/{n}/git/blobs/{f['sha']}")
                    body = base64.b64decode(raw["content"]).decode("utf8", "replace")
                item = {
                    "version": r["pushed_at"],
                    "hits": tags(body),
                    "length": len(body),
                    "status": "確認" if body else "空" if f else "直下になし",
                }
                dump(file, item)
            hits[n] = item["hits"]
            rows.append(
                [
                    n,
                    r["default_branch"],
                    r["description"],
                    r["fork"],
                    r["pushed_at"],
                    item["status"],
                    item["length"],
                ]
            )
        if len(group) < 100:
            break
        page += 1
    return rows, hits


def main():
    rows, hits = collect()
    out = []
    stamp = now()
    for n, branch, desc, fork, pushed, status, length in sorted(rows):
        out.append(
            {
                "name": n,
                "description": desc,
                "fork": fork,
                "branch": branch,
                "pushed_at": pushed,
                "visibility": "public",
                "url": "https://github.com/shiwaku/" + n,
                "checked_at": stamp,
                "readme": status,
                "readme_length": length,
                "readme_topics": hits.get(n, []),
                "topics": sorted(set(tags(n + " " + (desc or "")) + hits.get(n, []))),
            }
        )
    if not out or len({v["name"] for v in out}) != len(out):
        raise SystemExit("空または重複した一覧")
    dump(DATA / "github_repositories.json", out)
    print(len(out))


if __name__ == "__main__":
    main()
