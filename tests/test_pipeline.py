import csv
import io
import json
import os
import sys
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from tempfile import TemporaryDirectory

import analyze_datasets as analysis
import generate_report as report
import pyarrow.parquet as pq
from analyze_datasets import CRITERIA, FORMATS, PROFILES, RANKING, observed
from build_showcase import build
from client import DOC, Client, Failure, dump, read
from fetch_catalogs import validate
from fetch_samples import fetch


class Pipeline(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.sandbox = Path(temp.name)
        data = self.sandbox / "data"
        self.data = data
        self.enterContext(patch.object(analysis, "DATA", data))
        self.enterContext(patch.object(report, "DATA", data))
        self.enterContext(patch.object(report, "OUT", self.sandbox / "reports"))
        dump(
            data / "catalogs.json",
            [
                {
                    "id": "example",
                    "title": "テスト専用",
                    "datasets": [
                        {"id": "sample_a", "title": "仮想", "data_count": "42"}
                    ],
                }
            ],
        )
        dump(
            data / "provenance.json",
            {
                "source": "test",
                "endpoint": "test",
                "datasets": 1,
                "total": 42,
                "at": "2026-10-15T00:00:00Z",
            },
        )
        analysis.main()
        self.rows = read(data / "datasets.json")

    def test_showcase(self):
        payload = build()
        self.assertEqual(payload, (DOC / "catalog.js").read_text(encoding="utf8"))
        self.assertNotIn("仮想", payload)
        self.assertNotIn('"example":', payload)
        self.assertNotIn('"attributes":', payload)

    def test_local_report(self):
        report.render()
        self.assertTrue((report.OUT / "index.html").exists())
        self.assertIn("仮想", (report.OUT / "catalog.js").read_text(encoding="utf8"))
        self.assertNotIn("仮想", (DOC / "catalog.js").read_text(encoding="utf8"))

    def test_inventory(self):
        p = read(self.data / "provenance.json")
        self.assertEqual(validate(read(self.data / "catalogs.json")), len(self.rows))
        self.assertEqual(sum(r["data_count"] or 0 for r in self.rows), p["total"])
        self.assertEqual(len(self.rows), p["datasets"])

    def test_duplicates(self):
        with self.assertRaises(Failure):
            validate([{"id": "c", "datasets": [{"id": "k"}] * 2}])

    def test_cross_format(self):
        path = self.data / "datasets.csv"
        self.assertTrue(path.read_bytes().startswith(b"\xef\xbb\xbf"))
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(
            [r["dataset_id"] for r in rows], [r["dataset_id"] for r in self.rows]
        )
        self.assertEqual(
            pq.read_table(self.data / "datasets.parquet").to_pylist(), self.rows
        )

    def test_mapping(self):
        for key in RANKING:
            row = next(
                r
                for r in json.loads(
                    build().removeprefix("window.CATALOG=").strip()[:-1]
                )["rows"]
                if r["dataset_id"] == key
            )
            self.assertNotEqual(row["repository"], "-")
            self.assertTrue(all(row[k] in "○△ー" for k in FORMATS))
        self.assertTrue(all(len(codes) == 13 for _, codes, _ in PROFILES.values()))

    def test_ranking(self):
        self.assertEqual(len(RANKING), 30)
        for r in RANKING.values():
            self.assertEqual(r["total"], sum(r[k] for k in CRITERIA))
            for k, limit in zip(CRITERIA, [25, 20, 15, 10, 10, 10, 10]):
                self.assertTrue(0 <= r[k] <= limit)

    @patch.dict(os.environ, {"MLIT_API_KEY": ""})
    def test_no_key(self):
        with self.assertRaises(Failure):
            Client()

    @patch.dict(os.environ, {"MLIT_API_KEY": "fake-test-key"})
    @patch("client.time.sleep")
    def test_retry(self, sleep):
        c = Client()
        c.opener = Mock()
        c.opener.open.side_effect = [
            HTTPError("", 429, "", {"Retry-After": "13"}, None),
            io.BytesIO(b'{"data":{"count":1}}'),
        ]
        self.assertEqual(c.query("query { count }", cache=False)["data"]["count"], 1)
        sleep.assert_any_call(13)

    @patch.dict(os.environ, {"MLIT_API_KEY": "fake-test-key"})
    def test_graphql_errors(self):
        c = Client()
        c.opener = Mock()
        c.opener.open.return_value = io.BytesIO(
            b'{"data":{},"errors":[{"message":"fake-test-key"}]}'
        )
        with self.assertRaisesRegex(Failure, "^GraphQL "):
            c.query("test", cache=False)

    def test_sample(self):
        c = Mock()
        c.query.side_effect = [
            {
                "at": "t",
                "data": {
                    "search": {
                        "totalNumber": 1,
                        "searchResults": [
                            {"id": "z", "dataset_id": "k", "lat": 0, "lon": 1}
                        ],
                    }
                },
            },
            {
                "at": "t",
                "data": {
                    "data": {
                        "getDataResults": [
                            {
                                "id": "z",
                                "metadata": '{"field":2}',
                                "files": [{"id": "f", "original_path": "sample.zip"}],
                            }
                        ]
                    }
                },
            },
            {"data": {"fileDownloadURLs": [{"URL": "temporary"}]}},
        ]
        saved = fetch(c, "k", 3, True)
        self.assertNotIn("temporary", str(saved))
        self.assertEqual(observed(saved)["access"], "B候補")
        self.assertEqual(observed(saved)["attributes"], "field")

    @patch.dict(os.environ, {"MLIT_API_KEY": "fake-test-key"})
    def test_pages(self):
        c = Client()
        c.query = Mock(
            side_effect=[
                {"data": {"getAllData": {"data": [1], "nextDataRequestToken": "more"}}},
                {"data": {"getAllData": {"data": [2], "nextDataRequestToken": None}}},
            ]
        )
        self.assertEqual(list(c.pages("k")), [[1], [2]])
        self.assertNotIn("attributeFilter", c.query.call_args.args[0])
