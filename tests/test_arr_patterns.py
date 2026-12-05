"""Synthetic source and lossless Parquet checks for ARR pattern intake."""

import io
import urllib.error
import urllib.request
import zipfile
from email.message import Message
from pathlib import Path

import pytest

from tools.preparation import arr_patterns
from tools.preparation.arr_patterns import (
    parse_increments,
    parse_stats,
    pattern_table,
    stats_table,
    unpack,
    write_checked,
)


def test_source_columns_and_parquet_roundtrip(tmp_path: Path) -> None:
    source = b"EventID, Duration, TimeStep, Region, AEP, Increments,,,,\n1,10,5,Fictional,frequent,45.25,54.74,,,\n"
    rows = parse_increments(source, "Point", "CS", "Point_CS_Increments.csv")
    assert rows[0]["increments_percent"] == [45.25, 54.74]
    assert rows[0]["aep_category"] == "frequent"
    assert rows[0]["area_km2"] is None
    result = write_checked(pattern_table(rows), tmp_path / "patterns.parquet")
    assert result["rows"] == 1


def test_areal_archive_and_metadata(tmp_path: Path) -> None:
    source = io.BytesIO()
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("Increments.csv", "EventID,Duration,TimeStep,Region,Area,Increments\n1,10,5,X,100,20,80\n")
        archive.writestr(
            "AllStats.csv", "EventID,Duration,TimeStep,Region,Area,Original Burst Depth (mm)\n1,10,5,X,100,5.5\n"
        )
    rows, metadata, evidence = unpack(source.getvalue(), "Areal", "CS")
    assert rows[0]["area_km2"] == 100
    assert evidence["increment_values"] == 2
    assert metadata[0]["source_Original Burst Depth (mm)"] == "5.5"
    assert write_checked(stats_table(metadata), tmp_path / "stats.parquet")["rows"] == 1


def test_stats_retains_source_specific_columns() -> None:
    rows = parse_stats(b"Event ID, Burst duration, Category,,\n123,60,frequent,,\n", "Point", "CS", "AllStats.csv")
    assert rows[0]["source_Event ID"] == "123"
    assert rows[0]["source_Burst duration"] == "60"
    assert rows[0]["source_Category"] == "frequent"


@pytest.mark.parametrize("increments", ["100", "50,,50", "NaN,50", "-1,101"])
def test_reject_invalid_cardinality_or_values(increments: str) -> None:
    source = f"EventID,Duration,TimeStep,Region,AEP,Increments\n1,10,5,X,frequent,{increments}\n".encode()
    with pytest.raises(ValueError):
        parse_increments(source, "Point", "CS", "Increments.csv")


def test_reject_unexpected_archive_member() -> None:
    source = io.BytesIO()
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("../Increments.csv", "fictional")
    with pytest.raises(ValueError, match="Unsafe member"):
        unpack(source.getvalue(), "Point", "CS")


@pytest.mark.parametrize("interval", [None, 2.0, float("nan"), float("inf")])
def test_download_requires_usable_explicit_interval(tmp_path: Path, interval: float | None) -> None:
    with pytest.raises(ValueError, match="interval"):
        arr_patterns.prepare(tmp_path / "cache", tmp_path / "out", download=True, request_interval_seconds=interval)
    assert not (tmp_path / "cache").exists()


def test_download_paces_requests_and_retains_validated_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[str] = []
    waits: list[float] = []

    class Response(io.BytesIO):
        def __init__(self, data: bytes, url: str) -> None:
            super().__init__(data)
            self.url = url

        def geturl(self) -> str:
            return self.url

    def fake_open(request: urllib.request.Request, *, timeout: float) -> Response:
        assert timeout == 30
        url = request.full_url
        requests.append(url)
        areal = "/Areal/" in url
        group, token = ("Area", "100") if areal else ("AEP", "frequent")
        source = io.BytesIO()
        with zipfile.ZipFile(source, "w") as archive:
            archive.writestr(
                "Increments.csv", f"EventID,Duration,TimeStep,Region,{group},Increments\n1,10,5,X,{token},20,80\n"
            )
            archive.writestr("AllStats.csv", "EventID,Region,Depth\n1,X,5.5\n2,X,6.25\n")
        return Response(source.getvalue(), url)

    monkeypatch.setattr(arr_patterns, "CODES", ("Rwest",))
    monkeypatch.setattr(arr_patterns.urllib.request, "urlopen", fake_open)
    monkeypatch.setattr(arr_patterns.time, "monotonic", lambda: 0)
    monkeypatch.setattr(arr_patterns.time, "sleep", waits.append)
    cache = tmp_path / "cache"
    arr_patterns.prepare(cache, tmp_path / "live", download=True, request_interval_seconds=10)
    assert len(requests) == 2
    assert waits == [10]
    receipt_path = cache / "Point_Rwest.zip.intake.json"
    assert receipt_path.exists()
    arr_patterns.prepare(cache, tmp_path / "offline")
    assert len(requests) == 2
    archive = cache / "Point_Rwest.zip"
    archive.write_bytes(archive.read_bytes() + b"tampered")
    with pytest.raises(ValueError, match="custody receipt"):
        arr_patterns.prepare(cache, tmp_path / "invalid")


@pytest.mark.parametrize(
    ("combined_code", "component_codes"),
    [("Rwest_R", ("Rwest", "R")), ("WT_ECnorth", ("WT", "ECnorth"))],
)
def test_combined_archive_keeps_each_component_and_unmatched_metadata(
    combined_code: str, component_codes: tuple[str, str]
) -> None:
    assert combined_code in arr_patterns.CODES
    source = io.BytesIO()
    with zipfile.ZipFile(source, "w") as archive:
        for code in component_codes:
            archive.writestr(
                f"{code}_Increments.csv",
                f"EventID,Duration,TimeStep,Region,AEP,Increments\n1,10,5,{code},frequent,20,80\n",
            )
            archive.writestr(f"{code}_AllStats .csv", f"Event ID,Region,Depth\n1,{code},5.5\n2,{code},6.25\n")
    rows, metadata, evidence = unpack(source.getvalue(), "Point", combined_code)
    assert {row["source_member"] for row in rows} == {f"{code}_Increments.csv" for code in component_codes}
    assert {row["archive_code"] for row in rows} == {combined_code}
    assert len(rows) == 2
    assert len(metadata) == 4
    assert evidence["allstats_rows"] == 4


def test_rate_limit_ends_acquisition_without_retry(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    requests: list[str] = []

    def rate_limited(request: urllib.request.Request, *, timeout: float) -> None:
        assert timeout == 30
        requests.append(request.full_url)
        headers = Message()
        headers["Retry-After"] = "120"
        raise urllib.error.HTTPError(request.full_url, 429, "Too Many Requests", headers, None)

    monkeypatch.setattr(arr_patterns.urllib.request, "urlopen", rate_limited)
    cache = tmp_path / "cache"
    with pytest.raises(RuntimeError, match="HTTP 429.*Retry-After: 120"):
        arr_patterns.prepare(cache, tmp_path / "out", download=True, request_interval_seconds=10)
    assert len(requests) == 1
    assert list(cache.iterdir()) == []
    assert not (tmp_path / "out").exists()
