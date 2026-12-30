## 実装で判断が変わる点

- **地形を測れる形で配る**。[japan-lakebed-tiles](https://github.com/shiwaku/japan-lakebed-tiles/blob/main/lakebed.py) は符号付きcm単位の湖水深と基準水面を復号し、差をTerrariumに変換する。ダム堤高、港湾の水深、堰の高さでは代替できない。標高基準の明示が検索機能以上に重要。[pointcloud-parquet-lab](https://github.com/shiwaku/pointcloud-parquet-lab) の範囲検索ベンチマークを点群の公開設計に使える。
- **図形と集計表を分離する**。[センサス変換](https://github.com/shiwaku/mlit-road-traffic-census-converter) は箇所別CSVと道路線を結合し、時間帯別表を別出力する。別経路で確認した先頭の非空タイルは2015がLineString、2021がMultiLineString。共通スキーマへの正規化が先。DPFへ全面移行する価値は現段階で確認できない。
- **道路網は接続性が本体**。[ksj-route-search-api](https://github.com/shiwaku/ksj-route-search-api) はN13の道路種別・幅員で選別し固定速度を設定する。橋梁位置を最近傍の道路に割り当てると上下線や交差道路を誤る。橋梁名・路線・管理者・方向で候補を絞り、棄却した組も残す。
- [ほこナビの取得実装](https://github.com/shiwaku/mlit-hokonavi/blob/main/preprocess/fetch_hokonavi.py) はCKAN検索からnwd_を選ぶ。別経路のlink.csvが28地区で目録件数と一致しても同一版とは言えない。width、lev_diff、vtcl_slopeはコード表で解読する。GTFSも[既存実装](https://github.com/shiwaku/japan-gtfs-frequency-converter)の複数配信元・営業日処理を残す。
- [ボーリング](https://github.com/shiwaku/boring-data-converter/blob/main/scripts/dpp_points.py) は属性をcm化しXYをPointにする。DPFのIDをKuniJibanの番号として扱わず、位置、調査名、深度の組で照合する。水位は測定日と基準の取得が次の課題。
- **変換後の検証と小容量配信**。[PLATEAU](https://github.com/shiwaku/plateau-mlt-pipeline) はLOD2屋根面をMLTへ変換。MVT互換性・高さ・地物IDを回帰試験にする。Actionsの言及にはPagesだけのデプロイも含まれる。データ更新は原典の版差分を検出してから分割実行する。R2等ではRangeとCORS、版別オブジェクト、最終マニフェストの順で更新する。
- **追加の関心**。航空機の気圧高度と騒音局、日陰と歩行支援、買い物の距離格差、CAD図面の記号復元、時系列アーカイブ、オフライン配信。単体ビューアを増やすより、観測の基準・未収録域・誤結合率を見せる機能が既存資産を活かす。

別経路の標本検査（[集計コード](../scripts/audit_sources.py)）ではN13の既存GeoParquet 160ファイル、GTFS 545 ZIP、歩行リンク28 CSV、道路センサス2年度のファイル総量と列名を記録した。全ファイルの内容検査ではなく、歩行リンクは各ファイルの先頭行、他は代表ファイルの検査。DPFからの取得成功に加算しない。
