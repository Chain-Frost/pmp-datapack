"""Prepare reviewed scenario table transcriptions; no embedded source values."""

import argparse
import csv
import hashlib
import io
import math
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Literal, cast

from tools.contract import PackError, json_bytes, read_limited, require_regular

Kind = Literal["rates", "projections", "monthly", "loss-rates"]
RATE_NODES_S = (3600, 5400, 7200, 10800, 16200, 21600, 32400, 43200, 64800, 86400)
SSPS = ("SSP1-2.6", "SSP2-4.5", "SSP3-7.0", "SSP5-8.5")
HORIZONS = ((2021, 2040), (2041, 2060), (2081, 2100))
LOSS_REGION_GROUPS = (
    "East Flatlands; West Flatlands; Rangelands; Rangelands West",
    "Murray Basin",
    "Southern Slopes Mainland; Southern Slopes Tasmania",
    "East Coast North; East Coast South",
    "Central Slopes",
    "Wet Tropics",
    "Monsoonal North",
)
HEADERS: dict[Kind, tuple[str, ...]] = {
    "rates": ("duration_s", "lower", "central", "upper"),
    "projections": ("ssp", "start_year", "end_year", "lower_c", "central_c", "upper_c"),
    "monthly": ("month", "moisture_percent"),
    "loss-rates": (
        "published_region_names",
        "il_central_percent_per_deg_c",
        "il_likely_lower_percent_per_deg_c",
        "il_likely_upper_percent_per_deg_c",
        "cl_central_percent_per_deg_c",
        "cl_likely_lower_percent_per_deg_c",
        "cl_likely_upper_percent_per_deg_c",
        "baseline",
        "source_table",
    ),
}
MAX_TRANSCRIPTION = 64 * 1024


def _integer(token: str) -> int:
    if not re.fullmatch(r"[0-9]{1,9}", token):
        raise PackError("Expected an unsigned integer source token")
    return int(token)


def _decimal(token: str, *, signed: bool = False) -> float:
    # Only loss-rate tables allow negative rates. Preserve source precision.
    pattern = r"-?[0-9]+(?:\.[0-9]+)?" if signed else r"[0-9]+(?:\.[0-9]+)?"
    if not re.fullmatch(pattern, token):
        raise PackError("Expected a decimal source token" if signed else "Expected a nonnegative decimal source token")
    try:
        value = Decimal(token)
        result = float(value)
    except (InvalidOperation, OverflowError) as error:
        raise PackError("Invalid decimal source token") from error
    if not math.isfinite(result) or Decimal(str(result)) != value:
        raise PackError("Source precision is not representable by the JSON binary64 contract")
    return result


def _bounds(tokens: list[str], *, signed: bool = False) -> tuple[float, float, float]:
    lower, central, upper = (_decimal(token, signed=signed) for token in tokens)
    if not lower <= central <= upper:
        raise PackError("Source bounds must be ordered")
    return lower, central, upper


def prepare_table(kind: Kind, transcription: bytes) -> dict[str, object]:
    """Serialize exact reviewed source cells; do not infer or interpolate values."""
    if kind not in HEADERS:
        raise PackError("Unsupported scenario table kind")
    try:
        reader = csv.reader(io.StringIO(transcription.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, None)
        if header is None or tuple(header) != HEADERS[kind]:
            raise PackError("Unexpected scenario source columns")
        rows = list(reader)
    except (UnicodeDecodeError, csv.Error) as error:
        raise PackError("Invalid scenario CSV") from error
    if not rows or any(len(row) != len(HEADERS[kind]) for row in rows):
        raise PackError("Incomplete or malformed scenario source rows")

    output: list[dict[str, object]] = []
    if kind == "rates":
        durations = tuple(_integer(row[0]) for row in rows)
        if durations != RATE_NODES_S:
            raise PackError("Expected the ten ordered ARR duration classes")
        for duration, row in zip(durations, rows, strict=True):
            lower, central, upper = _bounds(row[1:])
            output.append({"duration_s": duration, "lower": lower, "central": central, "upper": upper})
    elif kind == "projections":
        keys = [(row[0], _integer(row[1]), _integer(row[2])) for row in rows]
        expected = {(ssp, start, end) for ssp in SSPS for start, end in HORIZONS}
        if len(keys) != len(expected) or set(keys) != expected:
            raise PackError("Expected the complete unique ARR SSP/horizon grid")
        for (ssp, start, end), row in sorted(zip(keys, rows, strict=True)):
            lower, central, upper = _bounds(row[3:])
            output.append(
                {
                    "ssp": ssp,
                    "horizon": {"start_year": start, "end_year": end},
                    "lower_c": lower,
                    "central_c": central,
                    "upper_c": upper,
                }
            )
        return {"reference_period": {"start_year": 1961, "end_year": 1990}, "rows": output}
    elif kind == "loss-rates":
        groups = tuple(row[0] for row in rows)
        if groups != LOSS_REGION_GROUPS:
            raise PackError("Expected the seven ordered ARR loss-rate region groups")
        for row in rows:
            if row[7:] != ["1961-1990", "1.6.3"]:
                raise PackError("Expected ARR Table 1.6.3 and its 1961-1990 reference")
            il_lower, il_central, il_upper = _bounds([row[2], row[1], row[3]], signed=True)
            cl_lower, cl_central, cl_upper = _bounds([row[5], row[4], row[6]], signed=True)
            output.append(
                {
                    "regions": row[0].split("; "),
                    "il": {"lower": il_lower, "central": il_central, "upper": il_upper},
                    "cl": {"lower": cl_lower, "central": cl_central, "upper": cl_upper},
                }
            )
        return {"reference_period": {"start_year": 1961, "end_year": 1990}, "rows": output}
    else:
        months = tuple(_integer(row[0]) for row in rows)
        if months != tuple(range(4, 12)):
            raise PackError("Expected the eight ordered Figure 7 months")
        for month, row in zip(months, rows, strict=True):
            percent = _decimal(row[1])
            if not 0 < percent <= 100:
                raise PackError("Monthly percentage must be in (0, 100]")
            output.append({"month": month, "moisture_percent": percent})
    return {"rows": output}


def _verify_digest(data: bytes, expected: str, name: str) -> str:
    if re.fullmatch(r"[0-9a-f]{64}", expected) is None:
        raise PackError(f"Expected lowercase SHA-256 for {name}")
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        raise PackError(f"SHA-256 mismatch for {name}")
    return actual


def prepare_file(
    kind: Kind,
    source: Path,
    source_sha256: str,
    transcription: Path,
    transcription_sha256: str,
    output: Path,
) -> str:
    """Verify both input identities and exclusively create a canonical JSON file.

    Digest matching does not prove that the transcription matches the original;
    the separate independent source-cell review remains mandatory.
    """
    require_regular(source)
    require_regular(transcription)
    _verify_digest(read_limited(source, 128 * 1024**2), source_sha256, "original source")
    cells = read_limited(transcription, MAX_TRANSCRIPTION)
    _verify_digest(cells, transcription_sha256, "reviewed transcription")
    payload = json_bytes(prepare_table(kind, cells))
    require_regular(output.parent, directory=True)
    with output.open("xb") as stream:
        stream.write(payload)
    return hashlib.sha256(payload).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=tuple(HEADERS))
    parser.add_argument("source", type=Path)
    parser.add_argument("source_sha256")
    parser.add_argument("transcription", type=Path)
    parser.add_argument("transcription_sha256")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    digest = prepare_file(
        cast(Kind, args.kind),
        cast(Path, args.source),
        cast(str, args.source_sha256),
        cast(Path, args.transcription),
        cast(str, args.transcription_sha256),
        cast(Path, args.output),
    )
    print(f"Prepared {args.kind}: SHA-256 {digest}; not source admission or scientific approval")


if __name__ == "__main__":
    main()
