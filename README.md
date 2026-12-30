# mlit-dpf-catalog

国土交通データプラットフォーム（国交DPF）のデータを、全国規模のWeb地図や空間分析に活用するための非公式な調査と取得ツールです。[shiwakuの公開リポジトリ](https://github.com/shiwaku?tab=repositories)と照合し、原典を直接使う方がよいケースも整理しました。

**[おすすめ30件](docs/recommendations.md) · [分野別の調査結果](docs/focus.md) · [開発企画10件](docs/project-ideas.md) · [調査Issue](https://github.com/shiwaku/mlit-dpf-catalog/issues)**

## 最初の候補

|テーマ|試したいこと|先に確認すること|
|---|---|---|
|大規模盛土造成地 × ボーリング|造成地の内外の孔口密度を比較し、CS立体図に重ねる|概略面と孔口の位置精度、調査時期、未収録域|
|樋門・樋管 × ポンプ場|管理系統をまたぐ施設を照合し、浸水履歴と比較する|水系と管理者。近接だけで排水方向を決めない|
|道路土工構造物 × 橋梁|通行不能を仮定し、代替経路と追加時間を調べる|点検年度と道路への対応。交差道路や上下線への誤接続|

[大規模盛土造成地の原典](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-A54-2023.html)は2023年版の利用条件が明示されています。原典を使う場合も概略範囲を個別の危険判定に使わないでください。

## 調査の範囲

調査日 2026年12月30日。2026年9月26日付の保存済みAPI応答で38カタログ、190データセットを確認しました。登録件数の単純合計は3,228,069件です。調査パッケージ、施設、配布単位などを含みます。

- [190件の変換適性](docs/gis-compatibility.md)は13形式を対象にした条件付き評価です。原典や形状が取得できる場合を想定しています。
- [既存実装との対応](docs/repository-mapping.md)は公開216件の名称・説明・READMEの確認結果に基づきます。重点候補ではソースコードと入出力も確認しました。
- [地盤情報の保存分](docs/dataset-catalog.md)262,284件のうち孔口標高と孔内水位が両方入っているのは152,893件（58.29%）。値の単位・基準・測定時点を確認してから解析に進む必要があります。
- 現行APIは接続できず、一覧照会と代表標本1件の照会が通信失敗。新規の個別取得は成功0、失敗1、未試行189です。保存済みのDPF標本で確認したのは地盤情報の1データセット。別経路の原典5件は別集計です。

## 検索画面と検証

ダウンロードしたリポジトリで [docs/index.html](docs/index.html) をブラウザーで開くと、推奨30テーマの検索、絞り込み、点数順や確度順の並べ替えができます。配布版は編集した見出し、評価、方法、原典へのリンクを使います。GitHub Pagesには docs を使用できます。

Python 3.12以上、uvを使用します。APIキーを使わずに公開画面を再生成して検査できます。Node.jsは画面のテストに使用します。

```sh
uv sync --locked
uv run python scripts/build_showcase.py
uv run python -m unittest discover -s tests -v
node tests/web.cjs
```

## 自分の環境で全件を調べる

[APIの仕様と検証範囲](docs/api-reference.md)と[出典・利用条件](docs/license-review.md)を確認し、プロセスの環境変数 `MLIT_API_KEY` に利用者のキーを設定します。キーをコマンド履歴やIssueに貼らないでください。.env.exampleは変数名の例です。

```sh
uv run python scripts/fetch_catalogs.py --refresh
uv run python scripts/fetch_samples.py --id ngi --size 3
uv run python scripts/fetch_samples.py --size 3
uv run python scripts/analyze_datasets.py
uv run python scripts/generate_report.py
```

最初の2つが成功してから全対象の標本照会に進んでください。1データセットあたり先頭1〜5件、標準3件です。取得済みのデータセットを飛ばして途中再開します。再取得には各コマンドに `--refresh` を指定します。`--probe-files` は添付の一時URL発行だけを試します。実体・権利は確認してから判定します。GitHub一覧の更新には認証済みのghで `uv run python scripts/fetch_github_repos.py` を実行した後、レポートを再生成します。

|保存先|内容|
|---|---|
|`docs/`|編集版の調査記録と検索画面|
|`data/`|ローカルの一覧・原応答・CSV（UTF-8 BOM）・Parquet・標本・取得状態|
|`local-reports/`|ローカルの全件レポートと検索画面|
|`.cache/`|途中再開用のローカルキャッシュ|

取得データと生成した全件レポートはGit管理から除外します。取得区分は [データの扱い](data/README.md) を参照してください。

## 出典

[国土交通データプラットフォーム](https://data-platform.mlit.go.jp/)の保存済み目録を基に集計・加工しました。[国交省の連携資料](https://www.mlit.go.jp/report/press/content/001989654.pdf)、[公式MCP実装](https://github.com/MLIT-DATA-PLATFORM/mlit-dpf-mcp)、[boring-data-converter](https://github.com/shiwaku/boring-data-converter)も参照しました。採点、見出し、企画、変換適性は独自評価です。元データの利用には提供元の条件が適用されます。