"""Fetch cosim records back from the GitHub release assets (records-*) into their places in the project.

Local records that a release holds are not kept in the working copy; experiments/RECORDS_MANIFEST.tsv lists each one
(path relative to the project, release tag). For each named experiment this downloads its releases and writes each
manifest path from the archive member that fits it best: the most trailing path parts in common, then an asset named
after one of the path's experiment folders (records-a138-a139 holds two archives of bare cosim/run_*.json with 110
names in common). Listed at the end, with exit status 1: paths that no member fits, paths that members with
different contents fit equally well, paths whose best member fits another path equally well, and paths the manifest
lists under more than one release (not fetched). Release copies have the home path replaced by ~ (provenance only).
Needs the gh CLI.
  python3 scripts/fetch_records.py A259 A258        # experiments by id
  python3 scripts/fetch_records.py --all
  python3 scripts/fetch_records.py A259 --root /some/dir   # write under another root (to check a copy)"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
MANIFEST = PROJECT / "experiments" / "RECORDS_MANIFEST.tsv"
REPO = "changanjian-lwy/ectc2024-scb-ivr-reproduction"
RUN = re.compile(r"run_[^/]*\.json$")


def members(asset):
    """(member path, bytes) of every regular-file run_*.json in a release asset, read in memory (links and directories skipped)."""
    if asset.name.endswith((".tar.xz", ".tar.gz", ".tgz", ".tar")):
        with tarfile.open(asset, "r:*") as t:
            for m in t:
                if m.isfile() and RUN.search(m.name):
                    yield m.name, t.extractfile(m).read()
    elif asset.name.endswith(".zip"):
        with zipfile.ZipFile(asset) as z:
            for info in z.infolist():
                kind = (info.external_attr >> 16) & 0o170000      # unix file type; 0 when the archiver wrote none
                if kind in (0, 0o100000) and not info.is_dir() and RUN.search(info.filename):
                    yield info.filename, z.read(info)


def fit(asset_name, member, path):
    """How well an archive member fits a manifest path: (trailing path parts in common, 1 if the asset's name
    starts with one of the path's experiment folders)."""
    m, p = Path(member).parts, Path(path).parts
    k = 0
    while k < min(len(m), len(p)) and m[-1 - k] == p[-1 - k]:
        k += 1
    named = any(re.match(r"[A-D]\d+_", c) and asset_name.startswith(c + "_") for c in p[:-1])
    return k, int(named)


def place(assets, names, root):
    """Write the manifest paths in names (basename -> paths) under root from the asset files, each from the
    member that fits it best. Returns (paths written, paths that members with different contents fit equally well,
    paths whose best member fits another path equally well)."""
    best = {}  # path -> [fit, sha256 of every member at that fit, a member at that fit fits another path as well]
    for asset in sorted(assets):
        for member, data in members(asset):
            paths = set(names.get(Path(member).name, ()))
            if not paths:
                continue
            score = {p: fit(asset.name, member, p) for p in paths}
            top = max(score.values())
            tops = {p for p in paths if score[p] == top}
            digest = hashlib.sha256(data).digest()
            for p in tops:
                old = best.get(p)
                if old is None or top > old[0]:
                    out = root / p
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(data)
                    best[p] = [top, {digest}, len(tops) > 1]
                elif top == old[0]:
                    old[1].add(digest)
                    old[2] = old[2] or len(tops) > 1
    return set(best), {p for p, v in best.items() if len(v[1]) > 1}, {p for p, v in best.items() if v[2]}


def plan(rows, ids, every):
    """The manifest rows (path, release tag) of the named experiments (or every row): {tag: {basename: [paths]}}
    for the paths listed under one release, the paths listed under more than one, and the number of paths."""
    want = {i.upper() for i in ids}
    tags = {}
    for p, tag in rows:
        if every or any(re.match(rf"^{i}_", part) for part in Path(p).parts for i in want):
            tags.setdefault(p, set()).add(tag)
    by_tag = {}
    for p, ts in tags.items():
        if len(ts) == 1:
            by_tag.setdefault(next(iter(ts)), {}).setdefault(Path(p).name, []).append(p)
    return by_tag, sorted(p for p, ts in tags.items() if len(ts) > 1), len(tags)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ids", nargs="*", help="experiment ids, e.g. A259 C13")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--root", type=Path, default=PROJECT)
    a = ap.parse_args()
    if not a.ids and not a.all:
        ap.error("name experiment ids or --all")
    rows = []
    for k, line in enumerate(MANIFEST.read_text().splitlines()[1:], 2):
        f = line.split("\t")
        if len(f) != 2:
            raise SystemExit(f"{MANIFEST.name} line {k}: expected path<TAB>release tag, got {line!r}")
        rows.append(f)
    by_tag, multi, n = plan(rows, a.ids, a.all)
    written, missing, unclear, shared = 0, [], [], []
    for tag, names in sorted(by_tag.items()):
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["gh", "release", "download", tag, "-R", REPO, "-D", d], check=True)
            got, amb, sh = place(list(Path(d).iterdir()), names, a.root)
        written += len(got)
        missing += sorted(p for ps in names.values() for p in ps if p not in got)
        unclear += sorted(amb)
        shared += sorted(sh)
        print(tag, "done")
    print(f"{written} of {n - len(multi)} records written under {a.root}")
    for p in multi:
        print("listed under more than one release, not fetched:", p)
    for p in missing:
        print("no member for", p)
    for p in unclear:
        print("members with different contents fit equally well:", p)
    for p in shared:
        print("its best member fits another path equally well:", p)
    raise SystemExit(1 if multi or missing or unclear or shared else 0)


if __name__ == "__main__":
    main()
