"""公開用に編集した30テーマだけから検索用ファイルを再生成。data/ は参照しない。"""

import json

from analyze_datasets import (
    CATEGORIES,
    CRITERIA,
    FORMATS,
    PROFILES,
    PROVIDERS,
    RANKING,
    mapping,
    table,
)
from client import DOC, UNKNOWN

DIRECT = {"rtc_2021", "hokoukukan", "gtfs"}
ORIGINS = {
    "nlni_ksj-a54": "https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-A54-2023.html",
    "rtc_2021": "https://www.mlit.go.jp/road/census/r3/index.html",
}
EVIDENCE = {
    "ngi": ("A", "保存応答で孔口の位置・標高等を確認。柱状図XMLは別途検証。"),
    "mms_mms": ("E", "経路の概要と点群本体は異なる。点群・画像は使用許諾契約が必要。"),
    "hokoukukan": (
        "F",
        "原典のリンク・ノードを別経路で確認。DPFでのファイル取得は未確認。",
    ),
    "od_ar": ("F", "国交省の連携資料で閲覧を確認。ダウンロード欄は横線。"),
}


def build():
    rows = []
    used = set()
    for item in table("shortlist.tsv"):
        cid, key, theme, title = item.split("\t")
        if key in used:
            raise ValueError("ID重複")
        used.add(key)
        prof, cat, repo, analysis = mapping(cid, key)
        _, codes, process = PROFILES[prof]
        provider, frequency, source, direct = PROVIDERS.get(cid, ["-"] * 4)
        rating = RANKING[key]
        access, evidence = EVIDENCE.get(
            key, ("F", "保存目録で掲載を確認。DPFでの実体取得は未確認。")
        )
        if key in DIRECT and key not in EVIDENCE:
            evidence = "別経路で原典を確認。DPF版との一致・実体取得は未確認。"
        record = {
            "catalog_id": cid,
            "catalog": theme,
            "dataset_id": key,
            "dataset": title,
            "provider": provider if provider != "-" else UNKNOWN,
            "sync_frequency": frequency if frequency != "-" else UNKNOWN,
            "source_url": ORIGINS.get(key, source if source != "-" else UNKNOWN),
            "alternative": direct if direct != "-" else UNKNOWN,
            "access": access,
            "evidence": evidence,
            "sample_count": int(key == "ngi"),
            "other_sample": "別経路で原典標本を確認" if key in DIRECT else UNKNOWN,
            "category": CATEGORIES[int(cat)],
            "repository": repo,
            "analysis": analysis,
            "processing": process,
            "score": rating["total"],
            "confidence": rating["confidence"],
            "reason": rating["reason"],
            "points": "　".join(f"{k} {rating[k]}" for k in CRITERIA),
            **dict(zip(FORMATS, codes, strict=True)),
        }
        rows.append(record)
    if used != set(RANKING):
        raise ValueError("推薦表と公開テーマの不一致")
    order = list(RANKING)
    rows.sort(key=lambda r: (-r["score"], order.index(r["dataset_id"])))
    for index, row in enumerate(rows, 1):
        row["rank"] = index
    info = {
        "at": "2026-09-26T08:19:06+09:00",
        "source": "保存目録をもとにした独自評価",
        "datasets": len(rows),
        "showcase": True,
    }
    payload = json.dumps(
        {"rows": rows, "info": info, "formats": FORMATS},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return "window.CATALOG=" + payload.replace("<", "\\u003c") + ";\n"


if __name__ == "__main__":
    (DOC / "catalog.js").write_text(build(), encoding="utf8", newline="\n")
