"""Tests for the Space-Track ZIP-to-Parquet exporter."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export_tle as tle

LINE1 = "1 53714U 22107Q   25001.00717115  .07656503  12199-4  77600-3 0   523"
LINE2 = "2 53714  53.1947 349.0621 0004642 190.2532 274.5489 16.37188990129300"


def checksum(line: str) -> str:
    digits = sum(int(char) for char in line[:68] if char.isdigit())
    return line[:68] + str((digits + line[:68].count("-")) % 10)


def fixture_zip(tmp_path: Path, pairs: list[tuple[str, str]]) -> tuple[Path, dict]:
    raw = "".join(f"{a}\n{b}\n" for a, b in pairs).encode("ascii")
    path = tmp_path / "2025.zip"

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data/exports/tle2025.txt", raw)

    return path, {
        "archive_path": path,
        "output_root": tmp_path / "output",
        "year": 2025,
        "version": "space_track_tle_2025_test",
        "expected_zip_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "expected_member_sha256": hashlib.sha256(raw).hexdigest(),
        "expected_pairs": len(pairs),
    }


def test_sample_fields_and_epoch():
    row = tle.parse_pair(LINE1.encode(), LINE2.encode(), 1)

    assert row["norad_id"] == 53714
    assert row["epoch_utc"].year == 2025
    assert row["epoch_utc"].tzinfo is not None
    assert row["source_pair_no"] == 1
    assert row["available_at_utc"] is None
    assert row["eccentricity"] == pytest.approx(0.0004642)
    assert row["mean_motion_rev_day"] == pytest.approx(16.37188990)
    assert row["bstar"] == pytest.approx(0.000776)
    assert row["orbital_parse_ok"]
    assert row["orbital_physical_ok"]
    assert row["checksum_flags"] == 0
    assert row["ephemeris_type"] == 0
    assert row["element_set_number"] == 52
    assert row["rev_number_at_epoch"] == 12930


def test_quality_flags_and_alpha5():
    first = checksum(LINE1[:2] + "A0000" + LINE1[7:])
    second = checksum(LINE2[:2] + "A0000" + LINE2[7:])

    assert tle.parse_pair(first.encode(), second.encode(), 1)["norad_id"] == 100000
    assert (
        tle.parse_pair(LINE1[:-1].encode(), LINE2[:-1].encode(), 2)["checksum_flags"]
        == 3
    )

    mismatch = LINE1[:-1] + ("0" if LINE1[-1] != "0" else "1")
    assert tle.parse_pair(mismatch.encode(), LINE2.encode(), 3)["checksum_flags"] == 4


def test_preserve_unparseable_fields():
    corrupt = checksum(LINE2[:26] + "???????" + LINE2[33:])
    row = tle.parse_pair(LINE1.encode(), corrupt.encode(), 1)

    assert not row["orbital_parse_ok"]
    assert not row["orbital_physical_ok"]
    assert row["eccentricity"] is None
    assert row["line2"] == corrupt
    assert "eccentricity" in row["orbital_parse_error"]


def test_reject_mismatched_ids():
    other = checksum(LINE2[:2] + "00029" + LINE2[7:])

    with pytest.raises(ValueError, match="disagree"):
        tle.parse_pair(LINE1.encode(), other.encode(), 1)


def test_export_preserves_duplicates_and_manifest(tmp_path):
    altered = LINE1[:-1] + "0"
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1, LINE2),
            (LINE1, LINE2),
            (altered, LINE2),
            (LINE1[:-1], LINE2[:-1]),
        ],
    )

    result = tle.export(**params)

    assert result["row_count"] == 4
    assert result["unique_norad_ids"] == 1
    assert result["missing_checksum_lines"] == 2
    assert result["mismatched_checksum_lines"] == 1
    assert result["valid_checksum_lines"] == 5

    dest = params["output_root"] / params["version"]
    assert (dest / "observations.parquet").is_file()

    manifest = json.loads((dest / "manifest.json").read_text())
    assert manifest == result
    assert tle.pq.read_metadata(dest / "observations.parquet").num_rows == 4

    with pytest.raises(FileExistsError, match="overwrite"):
        tle.export(**params)


def test_failed_archive_does_not_publish(tmp_path):
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])
    params["expected_member_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="Member SHA-256 mismatch"):
        tle.export(**params)

    assert not (params["output_root"] / params["version"]).exists()


def test_range_warning_without_dropping_record():
    impossible = checksum(LINE2[:52] + " 0.00000000" + LINE2[63:])
    row = tle.parse_pair(LINE1.encode(), impossible.encode(), 1)

    assert row["orbital_parse_ok"]
    assert not row["orbital_physical_ok"]
    assert row["mean_motion_rev_day"] == 0
    assert row["line2"] == impossible


def test_archive_hash_mismatch_before_publication(tmp_path):
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])
    params["expected_zip_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="ZIP SHA-256 mismatch"):
        tle.export(**params)

    assert not params["output_root"].exists()


def test_orphan_line_refuses_publication(tmp_path):
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])
    raw = (LINE1 + "\n" + LINE2 + "\n" + LINE1 + "\n").encode("ascii")

    with zipfile.ZipFile(params["archive_path"], "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data/exports/tle2025.txt", raw)

    params["expected_zip_sha256"] = hashlib.sha256(
        params["archive_path"].read_bytes()
    ).hexdigest()
    params["expected_member_sha256"] = hashlib.sha256(raw).hexdigest()

    with pytest.raises(ValueError, match="Orphaned/oversized"):
        tle.export(**params)

    assert not (params["output_root"] / params["version"]).exists()


def test_negative_scientific_notation():
    assert tle.parse_exponent("-12345-4", "BSTAR") == pytest.approx(-0.000012345)


def test_reject_wrong_line_numbers():
    incorrect_line2 = "1" + LINE2[1:]

    with pytest.raises(ValueError, match="line numbers"):
        tle.parse_pair(
            LINE1.encode(),
            incorrect_line2.encode(),
            1,
        )


def test_cli_accepts_member_checksum(tmp_path, monkeypatch, capsys):
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_tle.py",
            "--archive",
            str(params["archive_path"]),
            "--output-root",
            str(params["output_root"]),
            "--year",
            str(params["year"]),
            "--version",
            params["version"],
            "--expected-zip-sha256",
            params["expected_zip_sha256"],
            "--expected-member-sha256",
            params["expected_member_sha256"],
            "--expected-pairs",
            str(params["expected_pairs"]),
        ],
    )

    tle.main()

    output = json.loads(capsys.readouterr().out)
    assert output["row_count"] == 1
