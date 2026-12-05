"""Synthetic Parquet profile transport; no acquired ARR payloads."""

from pathlib import Path

import pyarrow.parquet as pq
import pytest

from tools.contract import PackError, file_digest, json_bytes, parse_index, parse_manifest
from tools.preparation.arr_patterns import parse_increments, pattern_table, write_checked
from tools.preparation.build_pack import build_pack
from tools.verification.demo_pack import TOOLKIT_VERSION, stage_synthetic
from tools.verification.reference_install import install, verify_installed

VERSION = "0.1.0-synthetic.1"


def test_parquet_profile_round_trip(tmp_path: Path) -> None:
    staged = tmp_path / "staged"
    stage_synthetic(staged, VERSION)
    manifest_path = staged / "manifest.json"
    manifest = parse_manifest(manifest_path.read_bytes())
    manifest["profile"] = "temporal-patterns"
    item = manifest["resources"][0]
    previous = item["path"]
    del manifest["files"][previous]
    (staged / previous).unlink()
    item.update(path="resources/patterns.parquet", format="parquet", schema="synthetic.patterns-v1")
    source = b"EventID,Duration,TimeStep,Region,AEP,Increments\n1,10,5,Fictional,frequent,40,60\n"
    table = pattern_table(parse_increments(source, "Point", "CS", "Increments.csv"))
    path = staged / item["path"]
    write_checked(table, path)
    manifest["files"][item["path"]] = file_digest(path)
    manifest_path.write_bytes(json_bytes(manifest))

    archive, index_path = build_pack(staged, tmp_path / "release")
    installed = install(index_path, archive, tmp_path / "data", TOOLKIT_VERSION)
    index = parse_index(index_path.read_bytes())
    assert verify_installed(installed, index, TOOLKIT_VERSION) == manifest
    assert file_digest(installed / item["path"]) == file_digest(path)
    restored = pq.read_table(installed / item["path"])  # pyright: ignore[reportUnknownMemberType]
    assert restored.equals(table, check_metadata=True)

    item["path"] = "resources/patterns.json"
    with pytest.raises(PackError, match="does not match the resource format"):
        parse_manifest(json_bytes(manifest))
    item["path"] = "resources/patterns.parquet"
    item["layer"] = "invented"
    with pytest.raises(PackError, match="Only a GeoPackage"):
        parse_manifest(json_bytes(manifest))
    del item["layer"]
    item.update(path="resources/patterns.tif", format="geotiff")
    with pytest.raises(PackError, match="Missing CRS"):
        parse_manifest(json_bytes(manifest))
