"""DPF の読み取り専用クライアント。キー・エラー本文・署名URLは保存しない。"""

import hashlib
import json
import os
import time
import urllib.request as http
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CACHE = ROOT / ".cache"
DOC = ROOT / "docs"
ENDPOINT = "https://data-platform.mlit.go.jp/api/v1/"
UNKNOWN = "未確認"


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )
    tmp.replace(path)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def quote(value):
    return json.dumps(str(value), ensure_ascii=False)


class NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Failure(RuntimeError):
    pass


class Client:
    def __init__(self, refresh=False):
        self.refresh = refresh
        self.last = 0
        self.opener = http.build_opener(NoRedirect())
        self.key = os.environ.get("MLIT_API_KEY", "").strip()
        if not self.key or not self.key.isascii() or not self.key.isprintable():
            raise Failure("MLIT_API_KEY 未設定")

    def query(self, query, cache=True):
        cache = cache and not any(
            k in query for k in ("DownloadURL", "thumbnailURLs", "getAllData")
        )
        path = (
            CACHE / "queries" / (hashlib.sha256(query.encode()).hexdigest() + ".json")
        )
        if cache and not self.refresh and path.exists():
            return read(path)
        req = http.Request(
            ENDPOINT,
            json.dumps({"query": query}).encode(),
            {"apikey": self.key, "Content-Type": "application/json"},
        )
        for i in range(4):
            time.sleep(max(0, 1.1 - (time.monotonic() - self.last)))
            self.last = time.monotonic()
            delay = 2**i
            try:
                with self.opener.open(req, timeout=45) as response:
                    raw = response.read()
                obj = json.loads(raw)
                if obj.get("errors") or obj.get("data") is None:
                    raise Failure("GraphQL エラー")
                if self.key.encode() in raw:
                    raise Failure("機密情報を含む応答")
                result = {"at": now(), "data": obj["data"]}
                if cache and b"signature=" not in raw.lower():
                    dump(path, result)
                return result
            except HTTPError as e:
                error = f"HTTP {e.code}"
                if e.code not in (429, 500, 502, 503, 504):
                    raise Failure(error) from None
                retry = e.headers.get("Retry-After")
                if retry:
                    try:
                        seconds = (
                            int(retry)
                            if retry.isdigit()
                            else parsedate_to_datetime(retry).timestamp() - time.time()
                        )
                        delay = max(delay, seconds)
                    except ValueError:
                        delay = max(60, delay)
            except OSError:
                error = "通信失敗"
            except ValueError:
                raise Failure("JSON解析失敗") from None
            if i < 3:
                time.sleep(delay)
        raise Failure(error)

    def pages(self, dataset):
        token = None
        while True:
            spec = (
                "nextDataRequestToken:" + quote(token)
                if token
                else 'term:"",attributeFilter:{attributeName:"DPF:dataset_id",is:'
                + quote(dataset)
                + "}"
            )
            page = self.query(
                "query {getAllData(size:500,"
                + spec
                + "){nextDataRequestToken data{id title metadata}}}"
            )["data"]["getAllData"]
            if not page.get("data"):
                break
            yield page["data"]
            next_token = page.get("nextDataRequestToken")
            if not next_token:
                break
            if next_token == token:
                raise Failure("継続トークン重複")
            token = next_token
