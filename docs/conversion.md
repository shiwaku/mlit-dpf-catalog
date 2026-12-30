○ は想定原典を入手すれば適した形式、△ は結合・派生・表示用の投影などが必要、ー は主目的では非推奨、？は判断保留。変換の実行実績ではない。profile は技術評価のために置いた仮定で、観測した形状は別列 geometry。例としてMMSの評価対象は走行経路で、契約対象の点群は cloud の処理を参照する。

|出力|推奨ツールと処理|検査項目|
|---|---|---|
|GeoJSON|GDAL ogr2ogrで経緯度へ変換しlon,lat順で出力|CRS不明時は変換保留。座標範囲と飛び地を確認|
|GeoParquet|GeoPandas・PyArrowでWKBとgeoメタデータを記録。地域・版で分割|bbox、行グループ統計、CRSとnull形状。今回の目録Parquetは非空間表|
|FlatGeobuf|GDALのFlatGeobufドライバで空間索引を作成|単一形状型に揃えRange応答と部分読込を検査|
|PMTiles MVT|tippecanoeで表示用属性を限定しズーム別簡略化。PMTiles CLIで検査|小縮尺の点脱落、境界の分断、最大タイル長。原本は別保持|
|PMTiles MLT|既存plateau-mlt-pipeline等でMLT符号化。対応する書込・描画版を固定|単なる拡張子変更は不可。MVTとのID・Z・描画・容量の差を比較|
|COG|gdalwarpで画素格子を揃えgdal_translate -of COG。カテゴリは最近傍|NoData、内部タイル、概観画像、Range。降水を標高として扱わない|
|Terrain-RGB|DEMをmに直し round((h+10000)×10) を24bit RGBに分解|欠測マスクと逆変換誤差を検査。非可逆圧縮禁止|
|Terrarium|round((h+32768)×256) を24bit化。標高と水深の正負を統一|鉛直基準・負標高・上限と補間継ぎ目を確認|
|3D Tiles|点群はpy3dtiles、都市面は三角形化・法線生成後glTFに変換し空間分割|地心座標とローカル原点、幾何誤差、上下方向、LODを検査|
|COPC|PDAL writers.copcでXYZの尺度・オフセット・分類を保持|点数と境界、VLR、鉛直基準、属性精度。単なる施設点には過剰|
|Zarr|xarrayで時刻・空間または時刻・局の次元を定めチャンク化|UTC/JST、欠測、単位、部分取得に要する読込数|
|GeoPackage|ogr2ogrで地物型ごとに格納しRTreeを作成|主キーと日本語列、QGISで位置照合|
|PostGIS|COPY後にSRID確認、ST_IsValid、GiST索引。距離は適切な投影系で算出|重複ID、幾何修正前後の面積、近接誤結合率|

地盤の孔口だけから連続地層面を生成しない。点群を地形に変換する場合は地表分類と密度を先に検証し、DSMとDEMを区別する。オルソ画像を伴わない斜め写真は撮影方向付きの索引に留める。
