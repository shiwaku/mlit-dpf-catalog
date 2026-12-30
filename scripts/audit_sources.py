"""別経路で取得済みの標本だけを確認。DPF の取得率には含めない。"""

import csv
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq
from client import DATA, dump, now


def inspect(root):
    result = {}

    def add(key, repo, files, fields, example):
        result[key] = {
            "repo": repo,
            "files": len(files),
            "bytes": sum(f.stat().st_size for f in files),
            "first_file": files[0].name,
            "fields": fields,
            "example": example,
            "at": now(),
        }

    repo = "mlit-hokonavi"
    paths = sorted((root / repo / "input/hokonavi").glob("*/link.csv"))
    counts = Counter()
    for f in paths:
        with f.open(encoding="utf-8-sig", errors="replace") as stream:
            row = next(csv.DictReader(stream))
            counts.update(row.keys())
    add(
        "hokoukukan",
        repo,
        paths,
        sorted(k for k in counts if k),
        {k: row.get(k) for k in ["width", "lev_diff", "vtcl_slope"]},
    )
    result["hokoukukan"]["example_file"] = paths[-1].parent.name
    repo = "ksj-route-search-api"
    paths = sorted((root / repo / "input/geoparquet").glob("N13-24_*.parquet"))
    schema = pq.ParquetFile(paths[0])
    part = next(schema.iter_batches(3, columns=["N13_003", "N13_006"]))
    add("nlni_ksj-n13", repo, paths, schema.schema.names, part.to_pylist())
    repo = "japan-gtfs-frequency-converter"
    paths = sorted((root / repo / "data/feeds").glob("*.zip"))
    with zipfile.ZipFile(paths[0]) as archive:
        fields = (
            archive.read("stops.txt").decode("utf-8-sig").splitlines()[0].split(",")
        )
    add("gtfs", repo, paths, fields, "stops.txt")
    repo = "mlit-road-traffic-census-converter"
    for key, year in [("rtc_2021", "r03"), ("rtc_2015", "h27")]:
        paths = sorted(
            (root / repo / "data" / year / "geojson_tiles").rglob("*.geojson")
        )
        for f in paths:
            rows = json.loads(f.read_text(encoding="utf-8-sig"))["features"]
            if rows:
                break
        add(key, repo, paths, list(rows[0]["properties"]), rows[0]["geometry"]["type"])
        result[key]["example_file"] = f.name
    dump(DATA / "source_audit.json", result)


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
