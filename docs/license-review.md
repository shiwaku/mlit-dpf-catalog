# 権利と出典の確認記録

確認日 2026-12-30。コード公開、データ複製、変換物配布、商用利用、画像転載を別に審査する。以下は確認できた範囲の記録。配布許可を確認できない行は未確認のままにした。

|対象・資料|確認できた範囲|実装上の扱い|
|---|---|---|
|[国交DPF](https://data-platform.mlit.go.jp/)・[API](https://data-platform.mlit.go.jp/api_docs/)|現行利用規約本文・利用上限・目録の一括再配布条件は未確認|API利用と転載を分け、公開前に各データの条件を確認。公開版には原応答と個別標本を同梱しない|
|[国交省公開の利用規約資料（第11・12条）](https://www.mlit.go.jp/common/001389742.pdf#page=9)|CC BY 4.0が原則。関連法規・提供元などの上位規約があるコンテンツでは当該条件が優先する|このPDFと現行条件の一致は未確認。出典を示し、個別ファイルや属性値の再配布権を一律に推定しない|
|[公式MCP](https://github.com/MLIT-DATA-PLATFORM/mlit-dpf-mcp)|コードのMIT表示|データ利用条件へは適用しない|
|[国交省の連携資料 pp.4–5](https://www.mlit.go.jp/report/press/content/001989654.pdf)|管理者と連携更新頻度の根拠|providerは当該管理者、sync_frequencyは連携周期の資料値。個別の観測周期や最新日ではない。記載なしは未確認。掲載先URLは探索の入口を含む|
|[A54 2023年版](https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-A54-2023.html)・[国土数値情報利用規約](https://nlftp.mlit.go.jp/ksj/other/agreement_01.html)|原典はCC BY 4.0。[条件](https://creativecommons.org/licenses/by/4.0/deed.ja)に従い商用を含む加工・共有が可能|出典・版・URL・ライセンス・変更点を表示。概略範囲であり個別の危険判定や重要事項説明の根拠にしない。他のKSJやDPF収録版に一括適用しない|
|[地理院 伝承碑](https://www.gsi.go.jp/bousaichiri/denshouhi_datainfo.html)|GeoJSON、CSVを提供。利用時に注意事項と地理院規約への同意を要求。写真のDL提供は対象外|災害名の揺れ、位置と移設を注記。写真は別途権利確認|
|[MMSの利用案内](https://www.xroad.mlit.go.jp/database/438/)|点群・画像は使用許諾契約が必要|走行経路の概要と分離。契約があっても再配布範囲は別確認|
|[KuniJiban利用規約](https://www.kunijiban.pwri.go.jp/jp/terms.html)|規約条件下で複製・頒布・販売等を許諾。第三者提供時の出所表示、取得情報への著作権設定禁止等|NGI由来属性と出典を分離する。KuniJibanの条項をDPFへ転用しない|
|[PLATEAU](https://www.mlit.go.jp/plateau/start-guide/)・[GTFS](https://gtfs-data.jp/)|都市・配布物・フィードごとの確認が必要|ライセンスURIと版を保存。背景図やテクスチャ、別提供元も記録|
|[道路施設](https://www.xroad.mlit.go.jp/dxsystem/222/)・[道路センサス](https://www.mlit.go.jp/road/census/r3/index.html)|点検結果、写真、道路線形、集計表の一括許諾は未確認|確認できるまで処理コード・合成例を中心にし、第三者の線形を再配布しない|
|その他の提供者|一括利用の根拠は未確認|権利者・取得日・原典・対象範囲・変更・表示位置を管理する|

## 公開前の検査

1. data/catalogs.json、目録と属性例、GitHubの説明文、Web用catalog.jsも確認対象にする。公開画面は編集した評価と原典リンクを中心に構成し、全件の生成結果は local-reports に保存する。原典の表示条件が変わった場合は配布物を再生成する。
2. data/samples の原応答、.cache、認証ヘッダー、トークン、署名URLを公開対象から外す。公開判定がない図面・画像や詳細位置は掲載しない。
3. 出典例「国土交通省 国土数値情報 大規模盛土造成地データ（2023年、CC BY 4.0）を加工。市区町村別に集計し簡略化」。原典とライセンスにリンクする。実際に採用した版と処理へ合わせる。
