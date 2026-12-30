# 国交DPF API 実装調査

2026-12-30 調査。[ポータル](https://data-platform.mlit.go.jp/)と[公式リファレンス](https://data-platform.mlit.go.jp/api_docs/)はこの環境から本文を取得できなかった。以下は[公式MCPのクライアント](https://github.com/MLIT-DATA-PLATFORM/mlit-dpf-mcp/blob/6ff7f1004b63b4076905f08469ab6c6f1da84db3/src/client.py)が組み立てる12種類のルートフィールド。スキーマ全体、型の必須性、追加Queryの有無は未確認。MCPのツール名とGraphQL名は異なる。

`POST https://data-platform.mlit.go.jp/api/v1/` にJSONの query を送る。Content-Type は application/json、ヘッダー apikey の値は環境変数 MLIT_API_KEY。ブラウザーから呼ばず、リダイレクトしない。HTTP 200でも errors があれば失敗とする。

|Query|実装で指定する引数|選択する戻り値・用途|
|---|---|---|
|dataCatalog|IDs（null またはID一覧）|id, title, datasets { id title data_count }。ネストを展開して一覧化|
|search|first, size, term, phraseMatch, sortAttributeName, sortOrder, locationFilter, attributeFilter|totalNumber, searchResults { id title lat lon year theme metadata dataset_id catalog_id hasThumbnail }|
|data|dataSetID, dataID|totalNumber, getDataResults { id title metadata files {id original_path} thumbnails {id original_path} hasThumbnail tileset {url altitude_offset_meters} }|
|getAllData|size、初回 term, phraseMatch, locationFilter, attributeFilter、継続 nextDataRequestToken|nextDataRequestToken, data {id title metadata}|
|countData|term, phraseMatch, locationFilter, attributeFilter, sliceSetting|dataCount, slices {attributeName attributeValue dataCount slices}。集計と内訳|
|suggest|term, phraseMatch, locationFilter, attributeFilter|totalNumber, suggestions {name cnt}|
|mesh|dataSetID, dataID, meshID, meshCode|選択子なしの値。内部形式未確認。既知データのメッシュ参照で、任意のデータセットを網羅する空間フィルタとは区別|
|prefecture|なし|code, name|
|municipalities|prefCodes, muniCodes の少なくとも一方をMCPが要求|code_as_string, prefecture_code, name|
|fileDownloadURLs|files の各要素に id と original_path|ID, URL の列|
|zipfileDownloadURL|files（同上）|単一URL|
|thumbnailURLs|thumbnails の各要素に id と original_path|ID, URL の列|

## 実行例

```graphql
query {
  dataCatalog(IDs:null) { id title datasets { id title data_count } }
}
```

```graphql
query {
  search(first:0, size:3, term:"",
    attributeFilter:{attributeName:"DPF:dataset_id",is:"ngi"},
    locationFilter:{rectangle:{topLeft:{lat:36,lon:139},bottomRight:{lat:35,lon:140}}}) {
      totalNumber searchResults { id title lat lon year dataset_id catalog_id }
  }
}
```

円検索では locationFilter の値を `{geoDistance:{lat:35.68,lon:139.76,distance:1500}}` に置換する。距離はm。矩形は北西と南東。MCPでは交差検索。代表点だけを選ぶ場合は取得後に再判定する。DSの全域標本は位置条件を外す。属性名の例は DPF:catalog_id、DPF:prefecture_code、DPF:municipality_code。コードの文字列化・数値化がMCP関数間で違うため先頭ゼロを保持して照合する。

search は first=0 から取得数を加算し、空または totalNumber 到達で停止。深いページの上限と更新中の整合性は未確認。全件には次の方式を使う。

```graphql
query {
  getAllData(size:500,term:"",attributeFilter:{attributeName:"DPF:dataset_id",is:"ngi"}){
    nextDataRequestToken data {id title metadata}
  }
}
```

次回は size と nextDataRequestToken だけを渡し、トークンなしまたは空で終了。client.py の pages は逐次処理用。標本取得は getAllData を呼ばない。全件保存を実装する場合は [02_fetch_metadata.py](https://github.com/shiwaku/boring-data-converter/blob/main/scripts/02_fetch_metadata.py) の書き出し後の状態保存に加え、再開時にIDで冪等化する。トークン寿命は未確認。

## 添付と負荷制御

[公式README](https://github.com/MLIT-DATA-PLATFORM/mlit-dpf-mcp)の一時URLは3種とも60秒。data の files と thumbnails を使い分け、URLはディスクに残さない。--probe-files は metadata.json を除く最初の添付について発行の可否だけを記録する。B確定には権利を確認したうえで、有効期限内に応答の形式・サイズ・内容が目的物と一致するか確認する必要がある。外部サイトURLやHTMLを返すリンクだけではBにならない。

[公式MCP設定](https://github.com/MLIT-DATA-PLATFORM/mlit-dpf-mcp/blob/main/src/config.py)は4 req/s、max_size=500、距離50 km。getAllData の組立側は1〜1000に制限する。[既存クライアント](https://github.com/shiwaku/boring-data-converter/blob/main/scripts/dpp_client.py)は標準2 req/s。これらは実装値。サービスの契約上限・日次枠・データごとの制限は未確認。本実装は逐次、開始間隔1.1秒以上、429・一時的な5xxと通信障害に最大3回再試行、Retry-Afterを尊重。規約でさらに低い上限が示されれば間隔を延ばす。並列起動は想定しない。

## 検証記録

- [01_explore.py](https://github.com/shiwaku/boring-data-converter/blob/main/scripts/01_explore.py)と同じ一覧クエリを実行。2026-12-30は接続失敗、HTTP応答なし。キーの有効性と現行件数は判定できない。
- 保存された一覧では data_count は文字列（例 "262284"）。datasets.json では整数に正規化。API仕様違反とは断定しない。
- 保存済み ngi 詳細は metadata がオブジェクトで、都道府県コードは配列の例あり。既存処理はJSON文字列にも対応する。詳細1件の files は metadata.json のみ。DPF:downloadURLs に別ホストがあり、保存したXML取得応答の1件は403のHTML。これは外部の結果で、GraphQL自体のエラーとは区別する。
- [国交省2026年3月資料 pp.2–8](https://www.mlit.go.jp/report/press/content/001989654.pdf)の国直轄電子納品、J-LandXML、橋梁の土砂化リスクは9月の保存一覧で同名独立項目を特定できない。一方、保存分にはFF-Data 2024もある。時点・利用範囲・表示単位が異なる可能性があり、理由は未確認。
- 現行仕様と現行応答の差異は未判定。--schema は標準introspectionを別途1回試し、許可されている場合だけ data/query_schema.json に残す。
