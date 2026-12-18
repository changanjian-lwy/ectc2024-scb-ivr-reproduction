"""scripts/fetch_records: each manifest path is written from the archive member that fits it, never from another
experiment's member with the same file name; every case it cannot decide is reported (no network)."""
from __future__ import annotations

import importlib.util
import io
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("fetch_records", ROOT / "scripts" / "fetch_records.py")
fetch_records = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fetch_records)


def make_tar(path, files):
    with tarfile.open(path, "w:gz") as t:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, io.BytesIO(data))
    return path


class PlaceTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.d = Path(self._tmp.name)
        self.root = self.d / "root"

    def tearDown(self):
        self._tmp.cleanup()

    def place(self, assets, paths):
        names = {}
        for p in paths:
            names.setdefault(Path(p).name, []).append(p)
        return fetch_records.place(assets, names, self.root)

    def test_bare_members_go_to_the_asset_named_experiment(self):
        # records-a138-a139: two archives of bare cosim/run_*.json with names in common
        a = make_tar(self.d / "A138_map_cosim_records.tar.gz", {"cosim/run_v.json": b"a138"})
        b = make_tar(self.d / "A139_floor_cosim_records.tar.gz", {"cosim/run_v.json": b"a139"})
        p138, p139 = "e/A138_map/cosim/run_v.json", "e/A139_floor/cosim/run_v.json"
        for order in ([a, b], [b, a]):
            self.assertEqual(self.place(order, [p138, p139]), ({p138, p139}, set(), set()))
            self.assertEqual((self.root / p138).read_bytes(), b"a138")
            self.assertEqual((self.root / p139).read_bytes(), b"a139")

    def test_nested_members_go_to_their_own_folder(self):
        # records-a206: cosim/ and cosim_r1/ of one experiment share names
        a = make_tar(self.d / "A206_zvs_cosim_records.tar.gz",
                     {"A206_zvs/cosim/run_n.json": b"c0", "A206_zvs/cosim_r1/run_n.json": b"r1"})
        p0, p1 = "e/A206_zvs/cosim/run_n.json", "e/A206_zvs/cosim_r1/run_n.json"
        self.assertEqual(self.place([a], [p0, p1]), ({p0, p1}, set(), set()))
        self.assertEqual((self.root / p0).read_bytes(), b"c0")
        self.assertEqual((self.root / p1).read_bytes(), b"r1")

    def test_member_that_fits_two_paths_is_reported(self):
        a = make_tar(self.d / "records.tar.gz", {"run_c.json": b"x"})
        p0, p1 = "e/A1_a/cosim/run_c.json", "e/A2_b/cosim/run_c.json"
        self.assertEqual(self.place([a], [p0, p1]), ({p0, p1}, set(), {p0, p1}))

    def test_tie_between_different_contents_is_reported_in_any_order(self):
        # neither asset is named after the experiment, so the members tie; K3: d1, d2, d1 must stay reported
        p = "e/A1_a/cosim/run_c.json"
        for contents in ([b"d1", b"d2"], [b"d1", b"d2", b"d1"], [b"d2", b"d1", b"d1"]):
            assets = [make_tar(self.d / f"r{k}.tar.gz", {"cosim/run_c.json": c}) for k, c in enumerate(contents)]
            self.assertEqual(self.place(assets, [p]), ({p}, {p}, set()), contents)

    def test_tie_between_equal_contents_is_not_reported(self):
        p = "e/A1_a/cosim/run_c.json"
        assets = [make_tar(self.d / f"r{k}.tar.gz", {"cosim/run_c.json": b"same"}) for k in range(2)]
        self.assertEqual(self.place(assets, [p]), ({p}, set(), set()))

    def test_path_listed_twice_in_one_release_is_one_path(self):
        a = make_tar(self.d / "A1_a_cosim_records.tar.gz", {"cosim/run_c.json": b"x"})
        p = "e/A1_a/cosim/run_c.json"
        self.assertEqual(fetch_records.place([a], {"run_c.json": [p, p]}, self.root), ({p}, set(), set()))

    def test_missing_member_leaves_the_path_unwritten(self):
        a = make_tar(self.d / "A1_a_cosim_records.tar.gz", {"cosim/run_c.json": b"x"})
        p0, p1 = "e/A1_a/cosim/run_c.json", "e/A2_b/cosim/run_c.json"
        self.assertEqual(self.place([a], [p0, p1]), ({p0}, set(), set()))
        self.assertFalse((self.root / p1).exists())

    def test_zip_reads_regular_files_only_like_tar(self):
        z = self.d / "A1_a_runs.zip"
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("cosim/run_a.json", b"real")
            link = zipfile.ZipInfo("cosim/run_b.json")
            link.external_attr = (0o120777 << 16)
            f.writestr(link, b"run_a.json")
            f.writestr("cosim/run_c.json/", b"")             # a directory by its name
            folder = zipfile.ZipInfo("cosim/run_d.json")     # a directory by its unix type only
            folder.external_attr = (0o040755 << 16)
            f.writestr(folder, b"")
        self.assertEqual(list(fetch_records.members(z)), [("cosim/run_a.json", b"real")])


class PlanTest(unittest.TestCase):
    def test_path_under_two_releases_is_held_back(self):
        p, q = "e/A1_a/cosim/run_c.json", "e/A1_a/cosim/run_d.json"
        by_tag, multi, n = fetch_records.plan([(p, "t1"), (p, "t2"), (q, "t1"), (q, "t1")], ["a1"], False)
        self.assertEqual((by_tag, multi, n), ({"t1": {"run_d.json": [q]}}, [p], 2))

    def test_no_ids_and_no_all_is_an_error(self):
        with mock.patch.object(sys, "argv", ["fetch_records.py"]), mock.patch("sys.stderr", io.StringIO()):
            with self.assertRaises(SystemExit) as e:
                fetch_records.main()
        self.assertEqual(e.exception.code, 2)

    def test_bad_manifest_line_names_its_line(self):
        with tempfile.TemporaryDirectory() as d:
            m = Path(d) / "RECORDS_MANIFEST.tsv"
            m.write_text("path\ttag\ne/A1_a/cosim/run_a.json\tt1\n\ne/A1_a/cosim/run_b.json\tt1\n")
            with mock.patch.object(sys, "argv", ["fetch_records.py", "A1"]), \
                    mock.patch.object(fetch_records, "MANIFEST", m):
                with self.assertRaises(SystemExit) as e:
                    fetch_records.main()
        self.assertIn("line 3", str(e.exception.code))


if __name__ == "__main__":
    unittest.main()
