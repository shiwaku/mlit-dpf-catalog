import csv
import json
import re
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from client import DATA, ROOT, dump, read
from client import UNKNOWN as U
from fetch_samples import SAFE, metadata

FORMATS = [
    "GeoJSON",
    "GeoParquet",
    "FlatGeobuf",
    "PMTiles_MVT",
    "PMTiles_MLT",
    "COG",
    "Terrain-RGB",
    "Terrarium",
    "3D_Tiles",
    "COPC",
    "Zarr",
    "GeoPackage",
    "PostGIS",
]
PROFILES = {
    "point": ("位置・属性", "○○○○△△ーー△ーー○○", "代表点の意味・重複・測地系を確認"),
    "line": (
        "線・ネットワーク",
        "○○○○△△ーー△ーー○○",
        "頂点順・方向・階層・接続性を検証",
    ),
    "area": (
        "区域・統計",
        "○○○○△△ーーーー△○○",
        "境界版を固定し自己交差を修正。統計は地域コード結合",
    ),
    "series": (
        "観測時系列",
        "△○△△△△ーーーー○○○",
        "局マスタと観測表を分離。時刻・欠測符号・単位を統一",
    ),
    "city": (
        "都市モデル",
        "△△△△△△△△○ーー△△",
        "CityGMLのLOD別に面を抽出。2Dは投影、標高化には地表面が必要",
    ),
    "cloud": (
        "点群",
        "△○△△△△△△○○△△△",
        "原点群取得後に点分類・鉛直基準・密度を検査。ベクトルタイルは範囲図用",
    ),
    "event": (
        "災害報告",
        "△○△△△△ーーーー△○○",
        "報告時刻と発生時刻を区別。地点と被災面を混ぜない",
    ),
    "photo": (
        "写真",
        "△△△△△△ーー△ー△△△",
        "撮影索引と画像を分離。正射化は標定・重複画像・DEMが必要",
    ),
    "doc": (
        "文書・案件",
        "△△△△△△ーーーーー△△",
        "案件IDと位置を抽出。図面は原点・縮尺と基準点が必要",
    ),
    "od": (
        "地域間流動",
        "△○△○△△ーーーー△○○",
        "発着コードを境界に結合し代表点間を結ぶ。推定経路と区別",
    ),
    "feed": (
        "交通フィード",
        "○○○○△ーーーーー△○○",
        "運行日を展開し停留所とshapesを分離。24時超を保持",
    ),
    "grid": (
        "格子",
        "△△△△△○ーーーー○△△",
        "原格子の範囲・画素位置と時刻を復元。等値線化は派生物",
    ),
    "unknown": (U, "？" * 13, U),
}
CATEGORIES = [
    U,
    "DPF利用済み",
    "別経路で同種データ取得",
    "取得処理改善",
    "機能追加",
    "組合せ分析",
    "新規開拓",
    "関連低",
]
CRITERIA = ["関心", "新規", "全国", "API", "GIS", "相乗", "再配布"]
HERE = ROOT / "scripts"


def table(name):
    return [
        r
        for r in (HERE / name).read_text(encoding="utf-8-sig").splitlines()
        if r and not r.startswith("#")
    ]


def rules(name):
    return {k: rest for k, *rest in (line.split("\t") for line in table(name + ".tsv"))}


PROVIDERS = rules("providers")
MAPPING = rules("mapping") | rules("ksj")
RANKING = {}
for line in table("ranking.tsv"):
    key, *vals = line.split(" ", 9)
    scores = list(map(int, vals[:7]))
    RANKING[key] = dict(
        zip(CRITERIA, scores), total=sum(scores), confidence=vals[7], reason=vals[8]
    )


def mapping(c, k):
    for test in (
        k,
        k.split("_", 2)[0] + "_" + k.split("_", 2)[1]
        if k.startswith("nlni_ksj-")
        else k,
        c,
    ):
        if test in MAPPING:
            return MAPPING[test]
    return "unknown", "0", "-", U


def observed(s):
    rows = s.get("records", [])
    if not rows:
        return {}
    metas = [metadata(row) for row in rows]
    keys = sorted(set().union(*(m.keys() for m in metas)))
    xy = any(
        (row.get("lat") is not None and row.get("lon") is not None)
        or (m.get("DPF:latitude") is not None and m.get("DPF:longitude") is not None)
        for row, m in zip(rows, metas)
    )
    files = [f["original_path"] for r in rows for f in (r.get("files") or [])]
    exts = sorted({Path(f).suffix.lower() for f in files if Path(f).suffix})
    issued = any(r.get("url_issued") for r in rows)
    return {
        "sample_count": len(rows),
        "sample_at": s["at"],
        "sample_source": s["origin"],
        "attributes": " / ".join(keys) or U,
        "lat_lon": "あり（標本）" if xy else U,
        "example": json.dumps(
            [{k: m[k] for k in sorted(SAFE & m.keys())} for m in metas[:3]],
            ensure_ascii=False,
        )
        if SAFE.intersection(keys)
        else U,
        "format": "添付拡張子 " + ",".join(exts) if exts else U,
        "download_url": "発行確認・内容未確認"
        if issued
        else "外部URLあり・到達未確認"
        if any(m.get("DPF:downloadURLs") for m in metas)
        else U,
        "access": "B候補" if issued else "F",
        "evidence": "非metadata添付のURL発行。実ファイルは要確認"
        if issued
        else "標本あり。属性の意味と本体取得は要確認",
    }


def analyze(c, d, prov, audit, alt, states):
    cid, k = c["id"], d["id"]
    title = d["title"].strip()
    profile, group, repo, join = mapping(cid, k)
    provider, freq, url, direct = [
        x if x != "-" else U for x in PROVIDERS.get(cid, ["-"] * 4)
    ]
    typ, codes, process = PROFILES[profile]
    fields = "area year last_update attributes example lat_lon z_depth crs geometry resolution format download_url actual_data bulk size license redistribution commercial sample_at sample_source"
    r = dict.fromkeys(fields.split(), U)
    r.update(
        catalog_id=cid,
        catalog=c["title"],
        dataset_id=k,
        dataset=title,
        provider=provider,
        overview=c["title"] + "／" + title + "（名称に基づく分類案 " + typ + "）",
        data_count=int(d["data_count"]) if d.get("data_count") is not None else None,
        sync_frequency=freq,
        source_url=url,
        alternative=direct,
        access="F",
        evidence="一覧のみ・実体未確認",
        sample_count=0,
        attempt=states.get(k, {}).get("status", "未実施"),
        source=prov["endpoint"],
        catalog_at=prov["at"],
        category=CATEGORIES[int(group)],
        repository=repo,
        analysis=join,
        profile=profile,
        processing=process,
        score=RANKING.get(k, {}).get("total"),
        confidence=RANKING.get(k, {}).get("confidence", U),
        other_sample="原典標本あり（版・収録範囲の一致未確認）" if k in alt else U,
    )
    r.update(zip(FORMATS, codes, strict=True))
    if cid in (
        "ffd",
        "rtc",
        "mlit_plateau",
        "lpfs",
        "ptpf",
        "rdpf",
        "dpf_statistical_data",
    ):
        y = re.search(r"(19|20)\d\d", k + " " + title)
        r["year"] = (
            y.group()
            if y
            else {"rdpf": "2021", "dpf_statistical_data": "2020"}.get(cid, U)
        )
    r["area"] = {
        "alpc": "静岡県",
        "kkd": "熊本県",
        "tcd": "東京都",
        "dobox": "広島県",
        "cals_fukushima": "福島県",
        "lpfs": "全国",
        "rtc": "全国",
        "rsdb": "全国",
        "sip3rd": "全国自治体",
        "rdpf": "都道府県",
        "ndm": "全国（原典）",
    }.get(cid, U)
    if cid == "ntrack":
        r["area"] = title.split("周辺")[0] + "周辺"
    if cid == "ptpf":
        r["area"] = title.split("PT")[0]
    if cid == "dimaps" and re.match(r"^20[0-9]{6}", title):
        r["year"] = title[:4] + "（事象）"
    if cid == "psc":
        r["year"] = k[4:8] + "（事象）"
    if cid == "dimaps" and ("地震" in title or "大雪" in title):
        r.update(
            repository="jma-bosai-xml-converter",
            analysis="発報・観測時刻と被害報告の時間差を比較。速報と確定を分ける",
        )
    if cid == "lpfs" and "_year" not in k:
        r["analysis"] += "。平日と休日の集計日を区別"
    if cid == "mlit_plateau":
        r.update(format="原典 CityGML", license="都市ごとの配布条件を確認（DPF未確認）")
    if cid == "rtc":
        r.update(
            format="原典 GeoJSON・CSV",
            attributes="別経路 " + ", ".join(alt[k]["fields"]) if k in alt else U,
            geometry="別経路標本 " + str(alt[k]["example"]) if k in alt else U,
        )
    if re.fullmatch(r"[\w-]+", k):
        path = DATA / "samples" / (k + ".json")
        if path.exists():
            r.update(observed(read(path)))
    if k == "ngi" and audit and r["sample_source"] != "API":
        r.update(
            area="47都道府県コード（保存分）",
            year="2018〜2025（保存分 DPF:year）",
            last_update="保存分DPF:dpf_update_dateは2025-08-28。現行は未確認",
            access="A",
            actual_data="孔口座標・属性。柱状XMLは別",
            lat_lon="あり",
            geometry="経緯度からPoint生成",
            z_depth="孔口標高・掘進長・孔内水位（一部）",
            attributes=" / ".join(audit["fields"]),
            example=json.dumps(audit["examples"], ensure_ascii=False),
            size=str(audit["bytes"]) + " B（保存NDJSON）",
            bulk="保存分はgetAllDataの分割取得",
            format="JSON。標本の添付はmetadata.json",
            evidence="2026-09保存分で検証。外部XML 1件は403、現況未確認",
            download_url="外部XMLリンクあり。添付発行未確認",
        )
        if not r["sample_count"]:
            r.update(
                sample_source="保存応答の集計",
                sample_at=audit["at"],
                sample_count=len(audit["examples"]),
            )
    if k == "mms_mms":
        r.update(
            access="E",
            actual_data="点群・画像は契約対象",
            evidence="XROADの点群利用条件。DPF項目は走行経路概要のみ",
        )
    if k == "nlni_ksj-a54":
        r.update(
            source_url="https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-A54-2023.html",
            area="全国（原典）",
            format="原典2023 GeoJSON・SHP・GML",
            geometry="原典 概略面",
            crs="原典2023 JGD2011（B,L）",
            attributes="原典 A54_001〜006（区分・都道府県コードと名称・市区町村コードと名称・盛土番号）",
            license="原典2023 CC BY 4.0。DPF版未確認",
            redistribution="原典2023 条件付可",
            commercial="原典2023 条件付可",
        )
    if k == "ndm":
        r.update(
            geometry="原典 碑の位置（点）",
            lat_lon="原典あり",
            attributes="原典 碑名・建立年・所在地・災害名・災害種別・伝承内容・位置等",
            bulk="原典 全国単一ファイル",
            format="原典 GeoJSON・CSV",
            license="原典 地理院規約・伝承碑個別注意事項",
        )
    if k == "hokoukukan":
        r.update(
            format="原典 link.csv / node.csv",
            example="別経路 " + json.dumps(alt[k]["example"]) if k in alt else U,
            geometry="原典 ノード・リンク",
            attributes="別経路 link_id・start_id・end_id・width・vtcl_slope・lev_diff等。全列はsource_audit.json",
            evidence="公式資料にDL可の記載。APIの発行は未確認",
        )
    if k == "gtfs":
        r.update(
            format="原典 GTFS ZIP",
            attributes="別経路 stops.txt " + ", ".join(alt[k]["fields"])
            if k in alt
            else U,
            license="原典 フィード別",
        )
    if k == "nlni_ksj-n13":
        if k in alt:
            r.update(
                attributes="別経路 " + ", ".join(alt[k]["fields"]),
                example="別経路 " + json.dumps(alt[k]["example"]),
            )
        r["source_url"] = (
            "https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N13-2024.html"
        )
    if r["sample_source"] == "API":
        # 原典側の説明がDPFの標本情報を上書きしないようにする
        live = observed(read(path))
        for field in ("attributes", "format", "example", "lat_lon", "download_url"):
            if live.get(field, U) != U:
                r[field] = live[field]
        if k != "mms_mms":
            r["evidence"] = live["evidence"]
    return r


def optional(name):
    p = DATA / (name + ".json")
    return read(p) if p.exists() else {}


def main():
    catalogs = read(DATA / "catalogs.json")
    args = [
        read(DATA / "provenance.json"),
        optional("ngi_audit"),
        optional("source_audit"),
        optional("sample_state"),
    ]
    rows = [analyze(c, d, *args) for c in catalogs for d in c["datasets"] or []]
    reviews = optional("reviews")
    for row in rows:
        key = row["dataset_id"]
        if key in reviews:
            verdict = reviews[key]
            if verdict.get("access") not in list("ABCDEF") or not verdict.get(
                "evidence"
            ):
                raise ValueError("区分と根拠が必要")
            for field in (
                "access",
                "evidence",
                "actual_data",
                "download_url",
                "license",
                "commercial",
                "redistribution",
                "crs",
                "geometry",
                "resolution",
                "size",
                "bulk",
                "example",
            ):
                if field in verdict:
                    row[field] = verdict[field]
    dump(DATA / "datasets.json", rows)
    with (DATA / "datasets.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    k: (
                        "'" + v
                        if isinstance(v, str)
                        and v.startswith(("=", "+", "-", "@"))
                        and v != "-"
                        else v
                    )
                    for k, v in row.items()
                }
            )
    pq.write_table(
        pa.Table.from_pylist(rows), DATA / "datasets.parquet", compression="zstd"
    )
    print(len(rows), sum(r["sample_count"] > 0 for r in rows))


if __name__ == "__main__":
    main()
