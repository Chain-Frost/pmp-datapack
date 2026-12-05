"""Prepare the observed ARR temporal-pattern archives offline or by explicit download.

Development-only candidate preparation, not source admission or a runtime reader.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import os
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Literal, TypedDict, cast

import pyarrow as pa
import pyarrow.parquet as pq

Family = Literal["Point", "Areal"]
CODES = (
    "Rwest",
    "CS",
    "ECnorth",
    "ECsouth",
    "FLTeast",
    "FLTwest",
    "MB",
    "MN",
    "R",
    "Rwest_FLTwest",
    "Rwest_R",
    "SSmainland",
    "SStas",
    "WT",
    "WT_MN",
    "WT_ECnorth",
)
BASE_URL = "https://data.arr-software.org/static/temporal_patterns"
MAX_ARCHIVE = 64 * 1024**2
MAX_UNCOMPRESSED = 256 * 1024**2


class Pattern(TypedDict):
    family: str
    archive_code: str
    source_member: str
    source_row: int
    event_id: int
    duration_minutes: int
    timestep_minutes: int
    region: str
    aep_category: str | None
    area_km2: float | None
    increments_percent: list[float]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_archive(cache: Path, family: Family, code: str, download: bool) -> tuple[bytes, dict[str, object]]:
    name = f"{family}_{code}.zip"
    url = f"{BASE_URL}/{family}/{name}"
    path = cache / name
    acquisition = "local-input"
    if path.exists():
        if path.stat().st_size > MAX_ARCHIVE:
            raise ValueError(f"Archive exceeds limit: {name}")
        data = path.read_bytes()
    else:
        if not download:
            raise FileNotFoundError(path)
        request = urllib.request.Request(url, headers={"User-Agent": "PMP-Datapack temporal-pattern preparation"})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - fixed HTTPS source
                if response.geturl() != url:
                    raise ValueError(f"Unexpected redirected URL for {name}: {response.geturl()}")
                data = response.read(MAX_ARCHIVE + 1)
        except urllib.error.HTTPError as exc:
            retry_after = exc.headers.get("Retry-After")
            raise RuntimeError(
                f"Stopped acquisition of {name} on HTTP {exc.code}. Retry-After: {retry_after or 'not supplied'}."
            ) from exc
        acquisition = "published-https"
    if len(data) > MAX_ARCHIVE:
        raise ValueError(f"Archive exceeds limit: {name}")
    source: dict[str, object] = {
        "archive": name,
        "url": url,
        "sha256": digest(data),
        "bytes": len(data),
        "acquisition": acquisition,
        "observed_utc": datetime.now(UTC).isoformat(),
    }
    custody_path = path.with_suffix(".zip.intake.json")
    if custody_path.exists():
        custody: object = json.loads(custody_path.read_text(encoding="utf-8"))
        if (
            not isinstance(custody, dict)
            or cast(dict[str, object], custody).get("sha256") != source["sha256"]
            or cast(dict[str, object], custody).get("archive") != name
        ):
            raise ValueError(f"Archive does not match its custody receipt: {name}")
        source["custody"] = custody
    return data, source


def retain_archive(path: Path, data: bytes, source: dict[str, object]) -> None:
    # Finish writing on the same filesystem before publishing the cache entry.
    # The hard link fails if another run has already published this ZIP.
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".partial", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with temporary.open("wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink()
    with path.with_suffix(".zip.intake.json").open("x", encoding="utf-8") as stream:
        json.dump(source, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def csv_rows(data: bytes) -> tuple[list[str], list[list[str]]]:
    reader = csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    header = [field.strip() for field in next(reader)]
    while header and not header[-1]:
        header.pop()
    if not header or any(not field for field in header) or len(header) != len(set(header)):
        raise ValueError("Invalid or duplicate source column names")
    rows = list(reader)
    if not rows:
        raise ValueError("Empty source CSV")
    return header, rows


def parse_increments(data: bytes, family: Family, code: str, member: str) -> list[Pattern]:
    header, rows = csv_rows(data)
    category = "AEP" if family == "Point" else "Area"
    if header != ["EventID", "Duration", "TimeStep", "Region", category, "Increments"]:
        raise ValueError(f"Unrecognised increments header: {member}: {header}")
    result: list[Pattern] = []
    keys: set[tuple[int, int, int, str, str]] = set()
    for source_row, row in enumerate(rows, 2):
        if len(row) < 6:
            raise ValueError(f"Short increments row: {member}:{source_row}")
        event, duration, step = map(int, row[:3])
        region, group = row[3:5]
        if event < 0 or duration <= 0 or step <= 0 or duration % step or not region or not group:
            raise ValueError(f"Invalid pattern axes: {member}:{source_row}")
        tokens = row[5:]
        while tokens and not tokens[-1].strip():
            tokens.pop()
        increments = [float(token) for token in tokens]
        if len(increments) != duration // step or any(not math.isfinite(value) or value < 0 for value in increments):
            raise ValueError(f"Invalid increment population: {member}:{source_row}")
        area = float(group) if family == "Areal" else None
        if area is not None and (not math.isfinite(area) or area <= 0):
            raise ValueError(f"Invalid area: {member}:{source_row}")
        key = event, duration, step, region, group
        if key in keys:
            raise ValueError(f"Duplicate source pattern identity: {member}:{source_row}")
        keys.add(key)
        result.append(
            {
                "family": family,
                "archive_code": code,
                "source_member": member,
                "source_row": source_row,
                "event_id": event,
                "duration_minutes": duration,
                "timestep_minutes": step,
                "region": region,
                "aep_category": group if family == "Point" else None,
                "area_km2": area,
                "increments_percent": increments,
            }
        )
    return result


def parse_stats(data: bytes, family: Family, code: str, member: str) -> list[dict[str, str | int]]:
    header, rows = csv_rows(data)
    # The point and areal AllStats files have different source columns.
    # Preserve the observed header and values; do not infer a join contract.
    result: list[dict[str, str | int]] = []
    for number, row in enumerate(rows, 2):
        if len(row) > len(header) and all(not value.strip() for value in row[len(header) :]):
            row = row[: len(header)]
        if len(row) != len(header):
            raise ValueError(f"Malformed AllStats row: {member}:{number}")
        result.append(
            {
                "family": family,
                "archive_code": code,
                "source_member": member,
                "source_row": number,
                **{f"source_{name}": value for name, value in zip(header, row, strict=True)},
            }
        )
    return result


def unpack(
    data: bytes, family: Family, code: str
) -> tuple[list[Pattern], list[dict[str, str | int]], dict[str, object]]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        infos = archive.infolist()
        names = [entry.filename for entry in infos]
        if len(infos) > 128 or sum(entry.file_size for entry in infos) > MAX_UNCOMPRESSED:
            raise ValueError("Archive exceeds member or uncompressed-size limit")
        if len({name.casefold() for name in names}) != len(names):
            raise ValueError("Duplicate archive members")
        pairs: dict[PurePosixPath, dict[str, str]] = {}
        member_hashes: dict[str, str] = {}
        for entry in infos:
            name = entry.filename
            member = PurePosixPath(name)
            if name.startswith("/") or "\\" in name or ":" in name or ".." in member.parts:
                raise ValueError(f"Unsafe member: {name}")
            if entry.is_dir():
                continue
            contents = archive.read(entry)
            member_hashes[name] = digest(contents)
            if member.suffix.casefold() != ".csv":
                continue
            # Combined regions ship the member tables for each component. Match
            # their file prefixes and retain the original member names as keys.
            prefix, _, kind = member.stem.rstrip().casefold().rpartition("_")
            if kind not in {"increments", "allstats"}:
                raise ValueError(f"Unrecognised CSV member, inspect before conversion: {name}")
            # Standard sources can name the member simply Increments.csv.
            key = member.parent / prefix
            pair = pairs.setdefault(key, {})
            if kind in pair:
                raise ValueError(f"Duplicate {kind} CSV for {family}/{code}: {name}")
            pair[kind] = name
        if not pairs or any(set(pair) != {"increments", "allstats"} for pair in pairs.values()):
            raise ValueError(f"Unpaired Increments and AllStats CSV members: {family}/{code}: {names}")
        patterns: list[Pattern] = []
        metadata: list[dict[str, str | int]] = []
        allstats_columns: dict[str, list[str]] = {}
        for pair in pairs.values():
            increments, stats = pair["increments"], pair["allstats"]
            patterns.extend(parse_increments(archive.read(increments), family, code, increments))
            rows = parse_stats(archive.read(stats), family, code, stats)
            allstats_columns[stats] = [
                key.removeprefix("source_")
                for key in rows[0]
                if key.startswith("source_") and key not in {"source_member", "source_row"}
            ]
            metadata.extend(rows)
    sums = [math.fsum(pattern["increments_percent"]) for pattern in patterns]
    return (
        patterns,
        metadata,
        {
            "members_sha256": member_hashes,
            "patterns": len(patterns),
            "allstats_rows": len(metadata),
            "allstats_columns": list(
                dict.fromkeys(column for fields in allstats_columns.values() for column in fields)
            ),
            "allstats_columns_by_member": allstats_columns,
            "increment_values": sum(len(pattern["increments_percent"]) for pattern in patterns),
            "source_sum_percent_min": min(sums),
            "source_sum_percent_max": max(sums),
        },
    )


def pattern_table(patterns: list[Pattern]) -> pa.Table:
    schema = pa.schema(
        [
            ("family", pa.string()),
            ("archive_code", pa.string()),
            ("source_member", pa.string()),
            ("source_row", pa.int64()),
            ("event_id", pa.int64()),
            ("duration_minutes", pa.int64()),
            ("timestep_minutes", pa.int64()),
            ("region", pa.string()),
            ("aep_category", pa.string()),
            ("area_km2", pa.float64()),
            ("increments_percent", pa.list_(pa.field("element", pa.float64()))),
        ]
    )
    return pa.Table.from_pylist([dict(row) for row in patterns], schema=schema)


def stats_table(rows: list[dict[str, str | int]]) -> pa.Table:
    # AllStats is a separate table: retain every source field without guessing
    # that EventID alone is a globally unique join key.
    fields = sorted({key for row in rows for key in row})
    schema = pa.schema([(name, pa.int64() if name == "source_row" else pa.string()) for name in fields])
    return pa.Table.from_pylist(rows, schema=schema)


def write_checked(table: pa.Table, path: Path) -> dict[str, object]:
    if path.exists():
        raise FileExistsError(path)
    # Third-party stubs leave unrelated optional parameters partially untyped.
    pq.write_table(table, path, compression="zstd")  # pyright: ignore[reportUnknownMemberType]
    restored = pq.read_table(path)  # pyright: ignore[reportUnknownMemberType]
    if not restored.equals(table, check_metadata=True):
        raise ValueError(f"Parquet round-trip mismatch: {path.name}")
    return {
        "path": path.name,
        "rows": table.num_rows,
        "bytes": path.stat().st_size,
        "sha256": digest(path.read_bytes()),
    }


def prepare(
    cache: Path, output: Path, *, download: bool = False, request_interval_seconds: float | None = None
) -> dict[str, object]:
    if download != (request_interval_seconds is not None):
        raise ValueError("Specify --download and an explicit --request-interval-seconds together")
    if request_interval_seconds is not None and (
        not math.isfinite(request_interval_seconds) or request_interval_seconds <= 2
    ):
        raise ValueError("The request interval must be finite and greater than the unsuccessful two-second interval")
    if output.exists():
        raise FileExistsError(output)
    cache.mkdir(parents=True, exist_ok=True)
    patterns: dict[Family, list[Pattern]] = {"Point": [], "Areal": []}
    stats: dict[Family, list[dict[str, str | int]]] = {"Point": [], "Areal": []}
    archives: list[dict[str, object]] = []
    # Pilot the two Rwest archives first. Only after both pass the parser
    # and in-memory Arrow/Parquet readback continue the remaining archives.
    families: tuple[Family, ...] = ("Point", "Areal")
    last_download_completed: float | None = None
    for code in CODES:
        for family in families:
            archive_path = cache / f"{family}_{code}.zip"
            if (
                request_interval_seconds is not None
                and not archive_path.exists()
                and last_download_completed is not None
            ):
                time.sleep(max(0, last_download_completed + request_interval_seconds - time.monotonic()))
            data, source = read_archive(cache, family, code, download)
            if source["acquisition"] == "published-https":
                last_download_completed = time.monotonic()
            rows, metadata, evidence = unpack(data, family, code)
            if source["acquisition"] == "published-https":
                source["request_interval_seconds"] = request_interval_seconds
                retain_archive(archive_path, data, source | evidence)
            if code == CODES[0]:
                for table in (pattern_table(rows), stats_table(metadata)):
                    sink = io.BytesIO()
                    pq.write_table(table, sink, compression="zstd")  # pyright: ignore[reportUnknownMemberType]
                    restored = pq.read_table(io.BytesIO(sink.getvalue()))  # pyright: ignore[reportUnknownMemberType]
                    if not restored.equals(table, check_metadata=True):
                        raise ValueError("Pilot Parquet readback mismatch")
            patterns[family].extend(rows)
            stats[family].extend(metadata)
            archives.append(source | evidence)
            print(json.dumps(source | evidence, sort_keys=True), flush=True)
    output.mkdir(parents=True)
    outputs: list[dict[str, object]] = []
    for family in families:
        outputs.append(write_checked(pattern_table(patterns[family]), output / f"{family.lower()}_patterns.parquet"))
        outputs.append(write_checked(stats_table(stats[family]), output / f"{family.lower()}_allstats.parquet"))
    receipt: dict[str, object] = {
        "status": "prepared-candidate-not-admitted",
        "observed_datahub_layer_version": "2016_v2",
        "observed_region_codes": list(CODES),
        "source_licence_reference": "https://data.arr-software.org/about",
        "archives": archives,
        "outputs": outputs,
        "limitations": [
            "Original source archives retained separately; no changes to source increments.",
            f"Only the {len(CODES)} observed region codes; not proof of exhaustive combined-region coverage.",
            "AllStats fields retained as source strings; no unqualified metadata join.",
            "Source-specific notices and independent verification required before public admission.",
        ],
    }
    with (output / "receipt.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(receipt, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")
    print(json.dumps({"status": receipt["status"], "outputs": outputs}, sort_keys=True), flush=True)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--download", action="store_true", help="Fetch missing published archives sequentially")
    parser.add_argument(
        "--request-interval-seconds", type=float, help="Explicit minimum pause between completed and new downloads"
    )
    args = parser.parse_args()
    prepare(args.cache, args.output, download=args.download, request_interval_seconds=args.request_interval_seconds)


if __name__ == "__main__":
    main()
