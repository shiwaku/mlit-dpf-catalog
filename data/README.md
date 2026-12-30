# 取得データはローカル専用

`fetch_catalogs.py` は catalogs.json、provenance.json、last_attempt.json を出力します。`fetch_samples.py` はサンプルと sample_state.json を保存します。成功・失敗・未試行を区別してください。保存日時と取得元も記録されます。時刻は原則UTCです。

`analyze_datasets.py` は datasets.json、datasets.csv、datasets.parquet を出力します。Parquetは非空間の目録表です。全件検索は `generate_report.py` が生成する local-reports/index.html を開きます。

|区分|判定|
|---|---|
|A|地物または実質属性を確認|
|B|本体のダウンロードURLを確認|
|C|メタデータ・位置のみ|
|D|外部サイトの案内のみ|
|E|別契約や申請・認証が必要|
|F|取得不可または未確認|

B候補はURL発行までで内容未確認です。Fは非公開を意味しません。標本の中身を確認した後、ローカルの `data/reviews.json` にデータセットIDをキーにして判定と根拠を記録できます。例えば次の形にします。

```json
{"example_dataset":{"access":"F","evidence":"調査日・照会範囲・判断理由を記録"}}
```

分類の更新時は取得経路と日付を記録してください。認証情報や署名URLを保存しないでください。