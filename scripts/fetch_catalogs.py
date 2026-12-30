import argparse
from datetime import UTC, datetime
from pathlib import Path

from client import DATA, ENDPOINT, Client, Failure, dump, now, read

QUERY = "query { dataCatalog(IDs: null) { id title datasets { id title data_count } } }"


def validate(rows):
    keys = [(c["id"], d["id"]) for c in rows for d in c["datasets"] or []]
    if not keys or len(keys) != len(set(keys)):
        raise Failure("空または重複カタログ")
    return len(keys)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--snapshot", type=Path)
    p.add_argument("--refresh", action="store_true")
    p.add_argument("--schema", action="store_true")
    a = p.parse_args()
    if a.snapshot:
        rows = read(a.snapshot)
        at = datetime.fromtimestamp(a.snapshot.stat().st_mtime, UTC).isoformat()
        source = "過去応答（ファイル更新日時）"
    else:
        try:
            client = Client(a.refresh)
            res = client.query(QUERY)
            rows, at, source = res["data"]["dataCatalog"], res["at"], "API"
        except Failure as exc:
            dump(
                DATA / "last_attempt.json",
                {"at": now(), "query": "dataCatalog", "result": str(exc)},
            )
            raise SystemExit(str(exc)) from None
    count = validate(rows)
    info = {
        "source": source,
        "endpoint": ENDPOINT,
        "query": QUERY,
        "at": at,
        "imported": now(),
        "catalogs": len(rows),
        "datasets": count,
        "total": sum(
            int(d["data_count"] or 0) for c in rows for d in c["datasets"] or []
        ),
    }
    dump(DATA / "catalogs.json", rows)
    dump(DATA / "provenance.json", info)
    if not a.snapshot:
        dump(
            DATA / "last_attempt.json",
            {"at": at, "query": "dataCatalog", "result": "成功"},
        )
        if a.schema:
            schema = client.query(
                "query {__schema{queryType{fields{name args{name type{kind name ofType{kind name ofType{name kind}}}} type{kind name ofType{kind name}}}}}}"
            )
            dump(DATA / "query_schema.json", schema)
    print(info)


if __name__ == "__main__":
    main()
