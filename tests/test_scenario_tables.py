"""Synthetic scenario producer checks; no publisher source values."""

from hashlib import sha256
from pathlib import Path

import pytest

from tools.contract import PackError, json_bytes
from tools.preparation.scenario_tables import (
    HEADERS,
    HORIZONS,
    LOSS_REGION_GROUPS,
    RATE_NODES_S,
    SSPS,
    prepare_file,
    prepare_table,
)


def rate_cells() -> bytes:
    return ("duration_s,lower,central,upper\n" + "".join(f"{d},1.25,2.5,3.75\n" for d in RATE_NODES_S)).encode()


def projection_cells() -> bytes:
    return (
        "ssp,start_year,end_year,lower_c,central_c,upper_c\n"
        + "".join(f"{ssp},{a},{b},0.5,1.25,3.0\n" for a, b in reversed(HORIZONS) for ssp in reversed(SSPS))
    ).encode()


def monthly_cells() -> bytes:
    return ("month,moisture_percent\n" + "".join(f"{m},55.0123\n" for m in range(4, 12))).encode()


def loss_rate_cells() -> bytes:
    return (
        ",".join(HEADERS["loss-rates"])
        + "\n"
        + "".join(f"{group},1.5,-0.25,2.75,2.25,-0.5,4.25,1961-1990,1.6.3\n" for group in LOSS_REGION_GROUPS)
    ).encode()


def test_loss_rates_preserve_signed_bounds_and_region_groups() -> None:
    assert prepare_table("loss-rates", loss_rate_cells()) == {
        "reference_period": {"start_year": 1961, "end_year": 1990},
        "rows": [
            {
                "regions": group.split("; "),
                "il": {"lower": -0.25, "central": 1.5, "upper": 2.75},
                "cl": {"lower": -0.5, "central": 2.25, "upper": 4.25},
            }
            for group in LOSS_REGION_GROUPS
        ],
    }


@pytest.mark.parametrize(
    ("original", "replacement"),
    [
        (b"Murray Basin,", b"Monsoonal North,"),
        (b"1961-1990", b"2021-2040"),
        (b"1.6.3", b"1.6.5"),
        (b"-0.25", b"3"),
        (b"-0.5", b"NaN"),
        (b"-0.25", b"-0.250000000000000001"),
        (b"-0.5", b"-5e-1"),
        (b"4.25", b""),
    ],
)
def test_invalid_loss_rate_cells(original: bytes, replacement: bytes) -> None:
    with pytest.raises(PackError):
        prepare_table("loss-rates", loss_rate_cells().replace(original, replacement, 1))


def test_incomplete_loss_rate_groups() -> None:
    cells = loss_rate_cells().splitlines(keepends=True)
    with pytest.raises(PackError):
        prepare_table("loss-rates", b"".join(cells[:-1]))
    with pytest.raises(PackError):
        prepare_table("loss-rates", b"".join([cells[0], cells[2], cells[1], *cells[3:]]))


def test_complete_tables_preserve_source_values() -> None:
    assert prepare_table("rates", rate_cells()) == {
        "rows": [{"duration_s": d, "lower": 1.25, "central": 2.5, "upper": 3.75} for d in RATE_NODES_S]
    }
    assert prepare_table("projections", projection_cells()) == {
        "reference_period": {"start_year": 1961, "end_year": 1990},
        "rows": [
            {
                "ssp": ssp,
                "horizon": {"start_year": a, "end_year": b},
                "lower_c": 0.5,
                "central_c": 1.25,
                "upper_c": 3.0,
            }
            for ssp in SSPS
            for a, b in HORIZONS
        ],
    }
    assert prepare_table("monthly", monthly_cells()) == {
        "rows": [{"month": m, "moisture_percent": 55.0123} for m in range(4, 12)]
    }


@pytest.mark.parametrize(
    "replacement",
    [b"NaN", b"-1", b"4", b"1.250000000000000001", b"1e0", b"", b"true"],
)
def test_invalid_rate_cells(replacement: bytes) -> None:
    with pytest.raises(PackError):
        prepare_table("rates", rate_cells().replace(b"1.25", replacement, 1))


def test_incomplete_duplicate_and_wrong_axes() -> None:
    with pytest.raises(PackError):
        prepare_table("rates", rate_cells().replace(b"3600,", b"5400,", 1))
    with pytest.raises(PackError):
        prepare_table("projections", projection_cells().replace(b"SSP5-8.5", b"SSP3-7.0", 1))
    with pytest.raises(PackError):
        prepare_table("monthly", monthly_cells().replace(b"11,", b"12,"))
    with pytest.raises(PackError):
        prepare_table("monthly", monthly_cells().replace(b"55.0123", b"100.01", 1))
    with pytest.raises(PackError):
        prepare_table("monthly", monthly_cells() + b"\n")


def test_pinned_inputs_and_exclusive_output(tmp_path: Path) -> None:
    original = tmp_path / "original.txt"
    source = tmp_path / "reviewed.csv"
    output = tmp_path / "prepared.json"
    original.write_bytes(b"fictional original")
    source.write_bytes(rate_cells())
    a = sha256(original.read_bytes()).hexdigest()
    b = sha256(source.read_bytes()).hexdigest()
    with pytest.raises(PackError, match="original source"):
        prepare_file("rates", original, "0" * 64, source, b, output)
    with pytest.raises(PackError, match="reviewed transcription"):
        prepare_file("rates", original, a, source, "0" * 64, output)
    assert not output.exists()
    digest = prepare_file("rates", original, a, source, b, output)
    expected = json_bytes(prepare_table("rates", rate_cells()))
    assert output.read_bytes() == expected
    assert digest == sha256(expected).hexdigest()
    with pytest.raises(FileExistsError):
        prepare_file("rates", original, a, source, b, output)
    assert original.read_bytes() == b"fictional original"
    assert source.read_bytes() == rate_cells()
    assert output.read_bytes() == expected
