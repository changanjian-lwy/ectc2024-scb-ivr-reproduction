"""scripts/fetch_records.place: each manifest path is written from the archive member that fits it, never from
another experiment's member with the same file name (no network)."""
from __future__ import annotations

import importlib.util
import io
import tarfile
import tempfile
import unittest
from pathlib import Path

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
            got, unclear = self.place(order, [p138, p139])
            self.assertEqual(got, {p138, p139})
            self.assertEqual(unclear, set())
            self.assertEqual((self.root / p138).read_bytes(), b"a138")
            self.assertEqual((self.root / p139).read_bytes(), b"a139")

    def test_nested_members_go_to_their_own_folder(self):
        # records-a206: cosim/ and cosim_r1/ of one experiment share names
        a = make_tar(self.d / "A206_zvs_cosim_records.tar.gz",
                     {"A206_zvs/cosim/run_n.json": b"c0", "A206_zvs/cosim_r1/run_n.json": b"r1"})
        p0, p1 = "e/A206_zvs/cosim/run_n.json", "e/A206_zvs/cosim_r1/run_n.json"
        got, unclear = self.place([a], [p0, p1])
        self.assertEqual((got, unclear), ({p0, p1}, set()))
        self.assertEqual((self.root / p0).read_bytes(), b"c0")
        self.assertEqual((self.root / p1).read_bytes(), b"r1")

    def test_undecidable_member_is_reported(self):
        a = make_tar(self.d / "records.tar.gz", {"run_c.json": b"x"})
        p0, p1 = "e/A1_a/cosim/run_c.json", "e/A2_b/cosim/run_c.json"
        got, unclear = self.place([a], [p0, p1])
        self.assertEqual(unclear, {p0, p1})

    def test_missing_member_leaves_the_path_unwritten(self):
        a = make_tar(self.d / "A1_a_cosim_records.tar.gz", {"cosim/run_c.json": b"x"})
        p0, p1 = "e/A1_a/cosim/run_c.json", "e/A2_b/cosim/run_c.json"
        got, unclear = self.place([a], [p0, p1])
        self.assertEqual((got, unclear), ({p0}, set()))
        self.assertFalse((self.root / p1).exists())


if __name__ == "__main__":
    unittest.main()
