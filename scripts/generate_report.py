import json
from collections import Counter

from analyze_datasets import CATEGORIES, CRITERIA, FORMATS, PROFILES, RANKING
from client import DATA, DOC, ROOT, read

OUT = ROOT / "local-reports"


def save(name, s):
    (OUT / name).write_text(s.rstrip() + "\n", encoding="utf8")


def table(headers, rows):
    def row(vals):
        return (
            "|"
            + "|".join(str(x).replace("|", "／").replace("\n", " ") for x in vals)
            + "|\n"
        )

    return (
        row(headers)
        + row(["---"] * len(headers))
        + "".join(row(r) for r in rows)
        + "\n"
    )


def render():
    OUT.mkdir(exist_ok=True)
    for name in ("index.html", "app.js", "focus.md", "license-review.md"):
        save(name, (DOC / name).read_text(encoding="utf8"))
    d = read(DATA / "datasets.json")
    gh_file = DATA / "github_repositories.json"
    gh = read(gh_file) if gh_file.is_file() else []
    info = read(DATA / "provenance.json")
    audit = (
        read(DATA / "ngi_audit.json") if (DATA / "ngi_audit.json").exists() else None
    )
    linked = {r["name"]: "[" + r["name"] + "](" + r["url"] + ")" for r in gh}
    cats = read(DATA / "catalogs.json")
    intro = f"""カタログの基準時刻 {info["at"]}（{info["source"]}）。{len(cats)}カタログ、{len(d)}データセット。data_count の単純合計 {info["total"]:,} 件。地域パッケージ、施設、調査、時系列等が混在し、重複排除した地物数ではない。

"""
    n = sum(r["sample_count"] > 0 for r in d)
    status = Counter(r["attempt"] for r in d)
    s = (
        "# 全データセット一覧\n\n"
        + intro
        + f"""全行を目録・資料ベースで評価。DPF標本あり {n}、標本なし {len(d) - n}。個別照会の状態は {dict(status)}。カタログ照会自体の結果は data/last_attempt.json（実行済みの場合）。個別未試行と失敗を分離する。対象地域や利用条件の空欄相当は未確認。[全列CSV](../data/datasets.csv)・[検索画面](index.html)・[重点分野](focus.md)・[出典と権利](license-review.md)。

A は地物または実質属性、B は目的ファイルのURL、C は位置・メタデータのみ、D は外部案内だけ、E は別契約等、F は取得不可または未確認。B候補はURLの発行だけを確認した暫定状態。C・Dは「のみ」を実証できた場合に限る。Fを非公開件数と解釈しない。EはMMS本体についての判定。

"""
    )
    s += table(["区分", "件数"], sorted(Counter(r["access"] for r in d).items()))
    if audit:
        a = audit["counts"]
        s += "## 保存応答の実測値（ngi）\n\n"
        s += f"NDJSON {audit['bytes']:,} B、異なるID {audit['unique_ids']:,}。都道府県コード {audit['prefecture_codes']} 種。座標は非nullの検査であり測量精度の検証は行っていない。\n\n"
        s += table(
            ["非null項目・リンクフラグ", "件数", "比率"],
            [(k, f"{v:,}", f"{v / a['rows']:.2%}") for k, v in a.items()],
        )
        s += "孔内水位は観測時の値で、連続観測でも同一季節の面でもない。[全属性のキー出現数と標本3件](../data/ngi_audit.json)を参照。キーが存在しても値がnullの場合がある。\n\n"
        if "by_prefecture" in audit:
            regions = sorted(
                audit["by_prefecture"].items(),
                key=lambda x: -x[1].get("both", 0) / x[1]["rows"],
            )
            s += "### 都道府県別の孔口標高・孔内水位の同時収録率\n\n"
            s += "both は2項目が同じレコードで非nullの件数。水位の単位・符号・観測時点・無効値は未監査。地域の地下水量や水位差を表す順位ではない。DPF:year は調査年と同一とは限らず、古い資料の一括登録にも注意。\n\n"
            s += table(
                ["都道府県", "保存行", "両項目あり", "同時収録率"],
                [
                    (
                        k,
                        r["rows"],
                        r.get("both", 0),
                        f"{r.get('both', 0) / r['rows']:.1%}",
                    )
                    for k, r in regions
                ],
            )
            s += table(["DPF:year", "行数"], audit["years"].items())
    s += "## カタログ別内訳\n\n"
    for c in cats:
        group = [r for r in d if r["catalog_id"] == c["id"]]
        s += f"### {c['title']}（{c['id']}）\n\n"
        if not group:
            continue
        a = group[0]
        s += f"管理機関 {a['provider']} ／ 連携周期 {a['sync_frequency']} ／ {len(group)}件のデータセット。{a['alternative']}。\n\n"
        s += table(
            ["ID", "名称", "登録件数", "区分", "根拠"],
            [
                (
                    r["dataset_id"],
                    r["dataset"],
                    r["data_count"],
                    r["access"],
                    r["evidence"],
                )
                for r in group
            ],
        )
    save("dataset-catalog.md", s)
    s = (
        "# 推奨30件\n\n"
        + intro
        + """これは次に検証する優先順位。確認済みの原典を含む実現性と、DPFから取得できる確度を分ける。同点は編集上の掲載順。API点は、実応答や全件保存がある場合を高く、目録だけなら原則1〜3点、公式にDL案内がある場合は最大5点とした。再配布点0は根拠不足も含む。GIS点は原典を含む条件付き評価。テーマ重複の多い年次版は代表年を選んだ。確度は高が保存実応答、中が公式原典・既存取得等による裏付け、低が主に目録からの仮説。

**最初の試作** は大規模盛土造成地と地盤調査の分布比較。次に樋門・樋管と排水ポンプの位置関係、特定道路土工構造物と迂回路を試す。公開成果では収録密度や対応候補を示し、安全性の判定は行わない。

"""
    )
    ids = {r["dataset_id"]: r for r in d}
    ranked = sorted(
        (k for k in RANKING if k in ids), key=lambda k: -RANKING[k]["total"]
    )
    s += table(
        ["順位", "名称 / ID", "合計", *CRITERIA, "確度", "根拠"],
        [
            (
                i,
                ids[k]["dataset"] + " / " + k,
                RANKING[k]["total"],
                *[RANKING[k][j] for j in CRITERIA],
                RANKING[k]["confidence"],
                RANKING[k]["reason"],
            )
            for i, k in enumerate(ranked, 1)
        ],
    )
    s += "配点上限は順に25、20、15、10、10、10、10。合計100点。点数・コメントは2026年12月の編集評価であり、自動更新時も再審査が必要。権利の裏付けは[利用条件](license-review.md)参照。\n"
    save("recommendations.md", s)
    count = Counter(t for g in gh for t in g["topics"])
    rm = Counter(g["readme"] for g in gh)
    s = f"""# 公開リポジトリとの対応

公開 {len(gh)} 件（fork {sum(bool(g["fork"]) for g in gh)} 件を含む）。ルートREADMEの状態は {dict(rm)}。説明なしは {sum(not g["description"] for g in gh)} 件。名称・説明・本文の語の出現を集計した。複数計上あり。依存ライブラリとしての採用数や稼働状況を表す値ではない。本文取得済みのものは全文を走査し、重点候補は実装・入出力も確認。公開版では非公開の情報を除外した。

"""
    s += table(
        ["主題", "名称・説明・READMEのいずれか", "README本文"],
        [
            (k, v, sum(k in g["readme_topics"] for g in gh))
            for k, v in count.most_common()
        ],
    )
    s += (DOC / "development.md").read_text(encoding="utf8") + "\n\n"
    s += "## 主な用途で1分類した対応表\n\n同種の原典でも版・地物ID・収録範囲の完全一致は未確認。新規開拓では接続先に近い技術を持つ既存実装を示す。改善・追加・分析は仮説。\n\n"
    counts = Counter(r["category"] for r in d)
    s += table(["分類", "件数"], [(k, counts[k]) for k in CATEGORIES[1:]])
    s += table(
        ["ID", "分類", "公開実装", "照合方針", "原典を使う理由・検証先"],
        [
            (
                r["dataset_id"],
                r["category"],
                linked.get(r["repository"], r["repository"]),
                r["analysis"],
                r["alternative"],
            )
            for r in d
        ],
    )
    s += "## 公開リポジトリ全件\n\n" + table(
        ["リポジトリ", "説明", "README", "主題"],
        [
            (
                linked[g["name"]],
                g["description"] or "登録なし",
                g["readme"],
                "・".join(g["topics"]),
            )
            for g in gh
        ],
    )
    save("repository-mapping.md", s)
    s = (
        "# GIS形式ごとの評価\n\n"
        + (DOC / "conversion.md").read_text(encoding="utf8")
        + "\n\n"
    )
    s += table(
        ["記号", "入力の想定", "前処理"], [(k, v[0], v[2]) for k, v in PROFILES.items()]
    )
    s += table(
        ["ID", "入力", *FORMATS],
        [(r["dataset_id"], r["profile"], *[r[x] for x in FORMATS]) for r in d],
    )
    save("gis-compatibility.md", s)
    if not gh:
        text = (OUT / "repository-mapping.md").read_text(encoding="utf8")
        save(
            "repository-mapping.md",
            "# リポジトリ対応の仮説\n\nGitHubは未取得。別途 fetch_github_repos.py を実行する。\n\n## 主な用途"
            + text.split("## 主な用途", 1)[1].split("## 公開リポジトリ全件", 1)[0],
        )
    for rank, key in enumerate(ranked, 1):
        ids[key].update(rank=rank, reason=RANKING[key]["reason"])
    payload = json.dumps(
        {"info": info, "rows": d, "formats": FORMATS},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    save("catalog.js", "window.CATALOG=" + payload.replace("<", "\\u003c") + ";")


if __name__ == "__main__":
    render()
