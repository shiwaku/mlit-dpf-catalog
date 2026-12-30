# 新規リポジトリ企画 10案

以下は開発仮説。容量は主成果物の非圧縮概算で、1行当たりの仮定と行数を明記した。添付・背景図・配信複製を含まない。DPFの実体が未確認の案件は最初の3件で必要列を調べ、得られない場合は原典の取得条件を確認する。全案でActionsはデータ取得・検査までとし、キーはSecretsから環境変数に渡す。権利未確認の場合は公開用出力に含めない。

## 1. japan-fill-ground-coverage

**大規模盛土造成地と地盤調査の重なりを測り、調査分布の偏りを地図で示す。**

- 大規模盛土造成地 nlni_ksj-a54 は国土数値情報2023原典、地盤情報 ngi はDPFの孔口。最初は1県に限定し地盤レコードの年度をそろえる。
- GeoPandas・DuckDB Spatialで面を修復し、内側・周辺100mの孔口数、標高あり率、最近傍距離を算出。GeoParquetとMVT PMTilesを出力。MapLibreでCS背景と比較し、boring-data-converterのビューアへ移動する。
- Actionsは毎月原典版と件数を比較し変更県だけを再集計。52,530面×2KBで約105MB。難易度は中。境界精度と重複調査に注意。原典A54は帰属表示、NGIは集計の配布条件を確認する。空白域は調査未実施や危険の証明には使わない。

## 2. river-gate-drainage-atlas

**樋門・水門・下水ポンプ場の近接候補を管理区分を越えて探す。**

- 河川 樋門・樋管 ipf_river_sluice_gate、水門 ipf_river_water_gate、下水道ポンプ場 nlni_ksj-p22_gesuiponpu を検索。座標がなければ施設台帳とKSJを照合する。
- PostGISで流域別に距離と比高を付けた候補を作り、GeoPackageとPMTilesに出力。MapLibreで候補線を破線表示しnaisui-risk-verificationの浸水域と比較する。
- Actionsは四半期に差分を確認。約1.2万施設×1KBで約12MB。難易度は高。逆流防止設備と排水方向は近さだけで決められない。公開範囲は管理者ごとに確認。水路調査の優先地点を選べる。

## 3. road-structure-detour-lab

**橋梁やトンネルを通れないと仮定して、代替経路の有無と追加時間を計算する。**

- 橋梁 rsdb_bridge、トンネル rsdb_tunnel、緊急輸送道路 nlni_ksj-n10 の標本で路線キーを検査。道路網はksj-route-search-apiの前処理を再利用。
- Python・PostGIS・pgRoutingで対応道路を1施設ずつ除外し、連結成分と追加分数をParquet、切断候補をMVTに保存。MapLibreで前後経路を比較する。
- Actionsは月次で変更施設を特定し、重い計算は県別ジョブ。約75万施設×500Bで約375MB。難易度は高。立体交差の誤接続を標本監査し、実際の通行止め情報と明確に区別。権利確認まで路線形状の配布は保留する。

## 4. sabo-terrain-transects

**砂防施設ごとの地形断面を作り、指定区域と施設の位置関係を可視化する。**

- 河川 砂防 ipf_river_sand_barrier、砂防指定地 nlni_ksj-a52、熊本県砂防施設 kkd_sabo をDPFで探索し、原典区域と既存DEMを別取得。
- Rasterio・Shapelyで谷線候補への直交測線を作成。GeoParquetと断面JSONを出力し、csmap-tilesを背景にMapLibreと断面グラフを同期する。
- Actionsは月に1回、施設とDEM版の変更を検査。8千施設×201点×16Bで約26MB。難易度は高。堰堤軸の方位が不明な測線は仮想断面と表示。地形原典の表示条件と施設台帳の利用範囲を確認し、現地確認の下図にする。

## 5. dam-reservoir-crosswalk

**三つのダム目録の別名や未対応を整理し、湖底図がある貯水池を探せるようにする。**

- ダム便覧 dhb、社会資本のダム ipf_river_dam、国土数値情報ダム nlni_ksj-w01 を個別照会し、原典ID・名称・水系を抽出する。
- RapidFuzzとDuckDBで名称正規化、位置・河川による照合と候補棄却を行う。CSV対応表、FlatGeobuf、MVTを生成。MapLibreでjapan-lakebed-tilesの対象湖を強調し、異名候補を比較する。
- Actionsは四半期に新設・改称の差分を抽出。5,759行×1KBで約6MB。難易度は中。同一ダムの再開発を版管理し、便覧写真の転載を避ける。研究者が収録対象の違いを調べられる。

## 6. japan-disaster-memory-index

**災害名の表記揺れを解消し、伝承碑・痕跡・災害記録を時代別にたどる。**

- 自然災害伝承碑 ndm は地理院GeoJSONを優先。DiMAPS 2022年台風第14号は保存ID dimaps_a4960496-7db5-4a16-84b6-0e7fe02f042d を利用。時代が一致する場合のみ対応させる。
- Python・SQLite FTS5で災害の異名辞書と多対多表を作成し、GeoJSONと検索索引を出力。tsunami-trace-map-on-maplibreに年代スライダーと原典リンクを追加する。
- Actionsは毎月ファイル更新日と差分を確認。約2,500碑×2KBで約5MB。難易度は中。移設・複数災害を保持し、写真を含めず地理院個別条件を確認する。地域学習に使える引用先を残す。

## 7. airport-noise-flight-context

**空港周辺の騒音観測と航跡の時間分布を同じ尺度で比較する。**

- 東京国際空港周辺騒音 ntrack_rjtt と空港 ipf_airport を照会。測定局位置・時間粒度・指標が取れる場合のみjapan-airport-liveの航跡集計と接続する。
- PolarsとxarrayでJSTの共通時間窓に整え、局GeoJSONと時系列Zarrを生成。MapLibre・deck.glで局ごとの変化と高空通過回数を表示する。
- Actionsは月次に公表分を確認。仮に10局×8,760時間×64Bなら年間約5.6MB。難易度は高。デシベルの単純平均を避け、単機への帰属を行わない。航跡の保存・再配信条件を確認し、観測の偏りも伝える。

## 8. pedestrian-overpass-audit

**歩道橋と歩行者グラフの接続漏れを車いす利用の観点で検査する。**

- 横断歩道橋 rsdb_pedestrian_deck を検索し、歩行空間ネットワーク hokoukukan はほこナビCKANからlink/nodeを取得。収録地区の共通部分だけを扱う。
- NetworkXで上下階の接続と段差回避時の迂回率を比較。GeoPackageとMLT PMTilesを出力。mlit-hokonaviのMapLibreに未接続候補と代替経路を色分けする。
- Actionsは月次に変更地区だけ再検査。12,243件×1KBで候補表約12MB。難易度は中。未整備地区は分母外。写真・台帳の転載条件を確認し、安全な通行を保証しない。自治体のデータ修正を支援する。

## 9. port-hinterland-access

**港と係留施設を区別し、港から陸上輸送網への接続を比較する。**

- 係留施設 berth、港湾 msil_harbor、物流拠点 nlni_ksj-p31 のIDと位置を照会。港湾の原典を海しるAPIで照合する。
- PostGIS・Pythonで港名を正規化し、公道接続点を検証して物流拠点までの時間をGeoParquetとMVTへ。msil-api-geojson-getとksj-route-search-apiをつなぎ、MapLibreの港別パネルで表示する。
- Actionsは半年ごとに再照合。1,525施設×候補5×500Bで約4MB。難易度は高。制限区域を経路に使わない。位置精度・公開可否を確認し、港単位の集計で公開する。陸海の交通計画を比較できる。

## 10. construction-cloud-change-lab

**同じ区域で施工前後の点群が揃うかを検査し、測量差と地表変化を分ける。**

- 東京都ICT活用工事3D点群 tcd と工事・業務基本情報 mcc はDPFで範囲・時期・添付を確認。二時期の原点群を取得できる案件のみで試作する。
- PDAL・GDALで基準系と解像度をそろえ、安定地物の残差を検査。COPC、差分COG、3D Tilesを出力。pointcloud2dsmとpointcloud-parquet-labの処理を使い、MapLibreと点群ビューを同期する。
- Actionsは月次に目録を検査し大規模変換は別実行。2時期×1億点×20Bなら非圧縮約4GB。難易度は高。鉛直基準不明なら差分を停止。成果品の公開許諾を案件別に確認し、許諾前は処理手順と合成テストのみを公開候補とする。
