"""データセットごとの小標本と NGI 保存応答の監査。"""

import argparse
import json
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

from client import DATA, UNKNOWN, Client, Failure, dump, now, quote, read

SAMPLES = DATA / "samples"
SAFE = {
    "NGI:boring_length",
    "NGI:boring_elevation",
    "NGI:lv_depth",
    "DPF:year",
    "DPF:prefecture_name",
}


def metadata(row):
    val = row.get("metadata") or {}
    return json.loads(val) if isinstance(val, str) else val


def audit(root):
    path = root / "data/metadata_ngi.ndjson"
    fields, values, pref, ids = Counter(), [], set(), set()
    counts = Counter()
    by_pref, years, updates = {}, Counter(), Counter()
    examples = []
    with path.open(encoding="utf8") as f:
        for line in f:
            r = json.loads(line)
            m = metadata(r)
            counts["rows"] += 1
            fields.update(m.keys())
            ids.add(r["id"])
            if m.get("DPF:prefecture_code") is not None:
                code = m["DPF:prefecture_code"]
                pref.update(code if isinstance(code, list) else [code])
            years[str(m.get("DPF:year"))] += 1
            updates[str(m.get("DPF:dpf_update_date"))[:10]] += 1
            regions = m.get("DPF:prefecture_name") or []
            region = (
                regions[0]
                if isinstance(regions, list) and len(regions) == 1
                else UNKNOWN
            )
            group = by_pref.setdefault(region, Counter())
            group["rows"] += 1
            if (
                m.get("NGI:boring_elevation") is not None
                and m.get("NGI:boring_waterlevel") is not None
            ):
                group["both"] += 1
                counts["both"] += 1
            if m.get("NGI:latitude") is not None and m.get("NGI:longitude") is not None:
                counts["xy"] += 1
            for k in (
                "NGI:boring_length",
                "NGI:boring_elevation",
                "NGI:boring_waterlevel",
            ):
                if m.get(k) is not None:
                    counts[k] += 1
            if m.get("NGI:link_boring_xml"):
                counts["link_xml"] += 1
            if len(examples) < 3:
                examples.append(r)
                values.append({k: m[k] for k in sorted(SAFE & m.keys())})
    detail = read(root / "explore/sample_ngi.json")
    examples.append(detail)
    at = datetime.fromtimestamp(path.stat().st_mtime, UTC).isoformat()
    dump(SAMPLES / "ngi.json", {"at": at, "records": examples, "origin": "保存応答"})
    dump(
        DATA / "ngi_audit.json",
        {
            "at": at,
            "source": "boring-data-converter / getAllData(ngi)",
            "counts": counts,
            "unique_ids": len(ids),
            "bytes": path.stat().st_size,
            "prefecture_codes": len(pref),
            "by_prefecture": by_pref,
            "years": dict(sorted(years.items())),
            "update_days": dict(sorted(updates.items())),
            "fields": dict(sorted(fields.items())),
            "examples": values,
            "files": [x["original_path"] for x in detail["files"]],
            "xml_403": b"403 Forbidden"
            in (root / "explore/sample_355740.xml").read_bytes(),
        },
    )
    print(counts, len(ids), len(pref))


def fetch(client, dataset, size, probe=False):
    ds = quote(dataset)
    res = client.query(
        "query {search(first:0,size:"
        + str(size)
        + ',term:"",attributeFilter:{attributeName:"DPF:dataset_id",is:'
        + ds
        + "}){totalNumber searchResults{id title lat lon year dataset_id catalog_id}}}"
    )
    search = res["data"]["search"]
    out = []
    for row in search["searchResults"] or []:
        if row["dataset_id"] != dataset:
            raise Failure("別データセットの混入")
        detail = client.query(
            "query {data(dataSetID:"
            + ds
            + ",dataID:"
            + quote(row["id"])
            + "){getDataResults{id title metadata files{id original_path}}}}"
        )
        records = detail["data"]["data"]["getDataResults"]
        if not records:
            raise Failure("詳細なし")
        if records[0].get("id") != row["id"]:
            raise Failure("詳細ID不一致")
        item = {**row, **records[0], "detail_at": detail["at"]}
        item["metadata"] = metadata(item)
        if probe:
            for f in item.get("files") or []:
                if not f.get("original_path") or f["original_path"].lower().endswith(
                    "metadata.json"
                ):
                    continue
                query = (
                    "query {fileDownloadURLs(files:[{id:"
                    + quote(f["id"])
                    + ",original_path:"
                    + quote(f["original_path"])
                    + "}]){ID URL}}"
                )
                item["url_issued"] = any(
                    t.get("URL")
                    for t in client.query(query, cache=False)["data"][
                        "fileDownloadURLs"
                    ]
                    or []
                )
                break
        out.append(item)
    return {
        "at": res["at"],
        "records": out,
        "total": search["totalNumber"],
        "origin": "API",
        "probe": probe,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archive", type=Path)
    p.add_argument("--id", action="append")
    p.add_argument("--size", type=int, default=3, choices=range(1, 6))
    p.add_argument("--probe-files", action="store_true")
    p.add_argument("--refresh", action="store_true")
    a = p.parse_args()
    if a.archive:
        return audit(a.archive)
    try:
        client = Client(a.refresh)
    except Failure as exc:
        raise SystemExit(str(exc)) from None
    state_file = DATA / "sample_state.json"
    state = read(state_file) if state_file.exists() else {}
    for c in read(DATA / "catalogs.json"):
        for d in c["datasets"] or []:
            key = d["id"]
            if a.id and key not in a.id:
                continue
            if not re.fullmatch(r"[\w-]+", key):
                raise Failure("ID形式")
            path = SAMPLES / (key + ".json")
            options = [a.size, a.probe_files, d["data_count"]]
            if (
                not a.refresh
                and path.exists()
                and state.get(key, {}).get("options") == options
            ):
                continue
            try:
                result = fetch(client, key, a.size, a.probe_files)
                dump(path, result)
                state[key] = {
                    "at": result["at"],
                    "count": len(result["records"]),
                    "options": options,
                    "status": "成功" if result["records"] else "空",
                }
            except (Failure, KeyError, ValueError, TypeError) as e:
                state[key] = {
                    "at": now(),
                    "status": "失敗",
                    "reason": str(e) if isinstance(e, Failure) else "形式",
                }
                if str(e) in (
                    "HTTP 401",
                    "HTTP 403",
                    "HTTP 429",
                    "通信失敗",
                    "JSON解析失敗",
                ):
                    dump(state_file, state)
                    raise SystemExit(str(e)) from None
            dump(state_file, state)
    print(Counter(r["status"] for r in state.values()))


if __name__ == "__main__":
    main()
