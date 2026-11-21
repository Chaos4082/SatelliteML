"""Stream a verified Space-Track annual 2LE ZIP directly into versioned Parquet."""

import argparse
import hashlib
import json
import math
import re
import shutil
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zipfile import ZipFile

import pyarrow as pa
import pyarrow.parquet as pq

ALPHA5 = "ABCDEFGHJKLMNPQRSTUVWXYZ"
MAX_LINE_BYTES = 128
MAX_MEMBER_BYTES = 8 * 1024**3
BATCH_SIZE = 50_000

NUMERIC_FIELDS = (
    "mean_motion_dot_half_rev_day2",
    "mean_motion_ddot_sixth_rev_day3",
    "bstar",
    "ephemeris_type",
    "element_set_number",
    "inclination_deg",
    "raan_deg",
    "eccentricity",
    "arg_perigee_deg",
    "mean_anomaly_deg",
    "mean_motion_rev_day",
    "rev_number_at_epoch",
)

SCHEMA = pa.schema(
    [
        ("source_pair_no", pa.uint64()),
        ("norad_id", pa.uint32()),
        ("epoch_utc", pa.timestamp("us", tz="UTC")),
        ("available_at_utc", pa.timestamp("us", tz="UTC")),
        ("classification", pa.string()),
        ("international_designator", pa.string()),
        ("mean_motion_dot_half_rev_day2", pa.float64()),
        ("mean_motion_ddot_sixth_rev_day3", pa.float64()),
        ("bstar", pa.float64()),
        ("ephemeris_type", pa.uint8()),
        ("element_set_number", pa.uint16()),
        ("inclination_deg", pa.float64()),
        ("raan_deg", pa.float64()),
        ("eccentricity", pa.float64()),
        ("arg_perigee_deg", pa.float64()),
        ("mean_anomaly_deg", pa.float64()),
        ("mean_motion_rev_day", pa.float64()),
        ("rev_number_at_epoch", pa.uint32()),
        ("orbital_parse_ok", pa.bool_()),
        ("orbital_physical_ok", pa.bool_()),
        ("orbital_parse_error", pa.string()),
        ("checksum_flags", pa.uint8()),
        ("line1", pa.string()),
        ("line2", pa.string()),
    ]
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_signature(path: Path) -> tuple[int, int, int, int]:
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def decode_id(field: str) -> int:
    if len(field) != 5:
        raise ValueError("Invalid catalog number width")
    if re.fullmatch(r" *[0-9]+", field):
        result = int(field)
    elif field[0] in ALPHA5 and re.fullmatch(r"[0-9]{4}", field[1:]):
        result = (10 + ALPHA5.index(field[0])) * 10_000 + int(field[1:])
    else:
        raise ValueError(f"Invalid catalog number {field!r}")
    if result <= 0:
        raise ValueError("Catalog number must be positive")
    return result


def checksum_status(line: str) -> str:
    if len(line) == 68:
        return "missing"
    if len(line) != 69 or not line[-1].isdigit():
        raise ValueError("TLE line must be 68 characters plus optional checksum")
    computed = (
        sum(int(char) for char in line[:68] if char.isdigit()) + line[:68].count("-")
    ) % 10
    return "valid" if computed == int(line[-1]) else "mismatch"


def parse_epoch(first: str) -> datetime:
    year_field, day_field = first[18:20], first[20:32]
    if not re.fullmatch(r"[0-9]{2}", year_field) or not re.fullmatch(
        r"[0-9]{3}\.[0-9]{8}", day_field
    ):
        raise ValueError("Invalid TLE epoch")

    short_year = int(year_field)
    year = (2000 if short_year <= 56 else 1900) + short_year
    day = int(day_field[:3])
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)

    if not 1 <= day <= (366 if leap else 365):
        raise ValueError("Epoch day outside calendar year")

    fraction = int(day_field[4:])
    micros = fraction * 864

    return datetime(year, 1, 1, tzinfo=UTC) + timedelta(
        days=day - 1, microseconds=micros
    )


def parse_float(field: str, name: str) -> float:
    if not field.strip():
        raise ValueError(f"Missing {name}")
    try:
        value = float(field)
    except ValueError as error:
        raise ValueError(f"Invalid {name}: {field!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"Non-finite {name}")
    return value


def parse_int(field: str, name: str) -> int:
    if not re.fullmatch(r" *[0-9]+", field):
        raise ValueError(f"Invalid {name}: {field!r}")
    return int(field)


def parse_exponent(field: str, name: str) -> float:
    match = re.fullmatch(r"([ +\-])([0-9]{5})([+\-])([0-9])", field)
    if match is None:
        raise ValueError(f"Invalid: {name}: {field!r}")

    sign, digits, exp_sign, exp = match.groups()

    exponent = int(exp) * (-1 if exp_sign == "-" else 1)

    return (-1 if sign == "-" else 1) * (int(digits) / 100_000) * (10.0**exponent)


def parse_orbital_fields(a: str, b: str) -> dict:
    ecc = b[26:33]
    if not re.fullmatch(r"[0-9]{7}", ecc):
        raise ValueError(f"Invalid eccentricity: {ecc!r}")

    return {
        "mean_motion_dot_half_rev_day2": parse_float(a[33:43], "mean motion dot"),
        "mean_motion_ddot_sixth_rev_day3": parse_exponent(a[44:52], "mean motion ddot"),
        "bstar": parse_exponent(a[53:61], "BSTAR"),
        "ephemeris_type": parse_int(a[62:63], "ephemeris type"),
        "element_set_number": parse_int(a[64:68], "element set number"),
        "inclination_deg": parse_float(b[8:16], "inclination"),
        "raan_deg": parse_float(b[17:25], "RAAN"),
        "eccentricity": int(ecc) / 10_000_000,
        "arg_perigee_deg": parse_float(b[34:42], "argument of perigee"),
        "mean_anomaly_deg": parse_float(b[43:51], "mean anomaly"),
        "mean_motion_rev_day": parse_float(b[52:63], "mean motion"),
        "rev_number_at_epoch": parse_int(b[63:68], "revolution number"),
    }


def physical_ok(data: dict) -> bool:
    """Check basic orbital ranges; this is not SGP4 propagation validation."""
    return (
        0 <= data["inclination_deg"] <= 180
        and 0 <= data["raan_deg"] <= 360
        and 0 <= data["eccentricity"] < 1
        and 0 <= data["arg_perigee_deg"] <= 360
        and 0 <= data["mean_anomaly_deg"] <= 360
        and data["mean_motion_rev_day"] > 0
    )


def parse_pair(first: bytes, second: bytes, pair_no: int) -> dict:
    try:
        a = first.removesuffix(b"\n").removesuffix(b"\r").decode("ascii")
        b = second.removesuffix(b"\n").removesuffix(b"\r").decode("ascii")
    except UnicodeError as exc:
        raise ValueError(f"Non-ASCII TLE pair {pair_no}") from exc

    if not a.startswith("1 ") or not b.startswith("2 "):
        raise ValueError(f"Unexpected line numbers at pair {pair_no}")

    flag_a, flag_b = checksum_status(a), checksum_status(b)
    flags = (
        (1 if flag_a == "missing" else 0)
        | (2 if flag_b == "missing" else 0)
        | (4 if flag_a == "mismatch" else 0)
        | (8 if flag_b == "mismatch" else 0)
    )

    sat = decode_id(a[2:7])
    if decode_id(b[2:7]) != sat:
        raise ValueError(f"Catalog IDs disagree at pair {pair_no}")

    epoch = parse_epoch(a)

    try:
        orbital = parse_orbital_fields(a, b)
        parsed_ok, is_physical, error = True, physical_ok(orbital), None
    except ValueError as exc:
        orbital = dict.fromkeys(NUMERIC_FIELDS)
        parsed_ok, is_physical, error = False, False, str(exc)

    return {
        "source_pair_no": pair_no,
        "norad_id": sat,
        "epoch_utc": epoch,
        "available_at_utc": None,
        "classification": a[7:8],
        "international_designator": a[9:17].strip(),
        **orbital,
        "orbital_parse_ok": parsed_ok,
        "orbital_physical_ok": is_physical,
        "orbital_parse_error": error,
        "checksum_flags": flags,
        "line1": a,
        "line2": b,
    }


def export(
    *,
    archive_path: Path,
    output_root: Path,
    year: int,
    version: str,
    expected_zip_sha256: str,
    expected_member_sha256: str,
    expected_pairs: int,
) -> dict:
    if not 1957 <= year <= 2056:
        raise ValueError("Year outside supported two-digit TLE epoch range")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", version):
        raise ValueError("Invalid dataset version")

    for name, digest in (
        ("zip", expected_zip_sha256),
        ("member", expected_member_sha256),
    ):
        if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise ValueError(f"Invalid expected {name} SHA-256")

    if not 1 <= expected_pairs <= 2**32 - 1:
        raise ValueError("Expected pair count out of range.")

    archive_path = archive_path.resolve(strict=True)
    if not archive_path.is_file():
        raise ValueError("Source must be a regular ZIP file.")

    before = file_signature(archive_path)
    zip_sha256 = sha256_file(archive_path)

    if zip_sha256 != expected_zip_sha256.lower():
        raise ValueError(f"ZIP SHA-256 mismatch: {zip_sha256}")
    if file_signature(archive_path) != before:
        raise ValueError("ZIP changed while hashing.")

    member_name = f"data/exports/tle{year}.txt"
    with ZipFile(archive_path) as archive:
        entries = archive.infolist()
        if len(entries) != 1 or entries[0].filename != member_name:
            raise ValueError("Unexpected ZIP member listing")
        info = entries[0]
        if not 0 < info.file_size <= MAX_MEMBER_BYTES or info.is_dir():
            raise ValueError("ZIP member is empty or too large")

    output_root.mkdir(parents=True, exist_ok=True)
    destination = output_root / version
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite {destination}")

    staging = Path(tempfile.mkdtemp(prefix=f".{version}-", dir=output_root))

    try:
        parquet_path = staging / "observations.parquet"
        row_count = 0
        byte_count = 0
        missing_checksums = 0
        mismatched_checksums = 0
        parse_failures = 0
        unphysical = 0
        min_epoch = max_epoch = None

        satellite_ids: set[int] = set()
        epoch_years: Counter[int] = Counter()
        member_digest = hashlib.sha256()
        rows: list[dict] = []

        with (
            ZipFile(archive_path) as archive,
            archive.open(member_name) as stream,
            pq.ParquetWriter(parquet_path, SCHEMA, compression="zstd") as writer,
        ):
            while True:
                first = stream.readline(MAX_LINE_BYTES + 1)
                if not first:
                    break

                second = stream.readline(MAX_LINE_BYTES + 1)
                if (
                    not second
                    or len(first) > MAX_LINE_BYTES
                    or len(second) > MAX_LINE_BYTES
                ):
                    raise ValueError(
                        f"Orphaned/oversized TLE near pair {row_count + 1}"
                    )

                row = parse_pair(first, second, row_count + 1)

                member_digest.update(first)
                member_digest.update(second)
                byte_count += len(first) + len(second)
                row_count += 1

                if row_count > expected_pairs:
                    raise ValueError("More source pairs than expected")

                flags = row["checksum_flags"]
                missing_checksums += int(bool(flags & 1)) + int(bool(flags & 2))
                mismatched_checksums += int(bool(flags & 4)) + int(bool(flags & 8))
                parse_failures += not row["orbital_parse_ok"]
                unphysical += row["orbital_parse_ok"] and not row["orbital_physical_ok"]

                satellite_ids.add(row["norad_id"])
                epoch = row["epoch_utc"]
                epoch_years[epoch.year] += 1

                min_epoch = (
                    epoch if min_epoch is None or epoch < min_epoch else min_epoch
                )
                max_epoch = (
                    epoch if max_epoch is None or epoch > max_epoch else max_epoch
                )

                rows.append(row)

                if len(rows) >= BATCH_SIZE:
                    writer.write_table(pa.Table.from_pylist(rows, schema=SCHEMA))
                    rows.clear()

                if row_count % 1_000_000 == 0:
                    print(f"Converted {row_count:,} TLE pairs", file=sys.stderr)

            if rows:
                writer.write_table(pa.Table.from_pylist(rows, schema=SCHEMA))

        actual_member_sha256 = member_digest.hexdigest()

        if actual_member_sha256 != expected_member_sha256.lower():
            raise ValueError(f"Member SHA-256 mismatch: {actual_member_sha256}")
        if byte_count != info.file_size:
            raise ValueError(
                f"ZIP member size mismatch: {byte_count} != {info.file_size}"
            )
        if row_count != expected_pairs:
            raise ValueError(f"Pair count mismatch: {row_count} != {expected_pairs}")
        if min_epoch is None or max_epoch is None:
            raise ValueError("No valid TLE epochs found")
        if file_signature(archive_path) != before:
            raise ValueError("ZIP source changed during conversion")
        if pq.read_metadata(parquet_path).num_rows != row_count:
            raise ValueError("Parquet row count mismatch")

        manifest = {
            "dataset": "space_track_tle",
            "version": version,
            "exported_at_utc": datetime.now(UTC).isoformat(),
            "source": "Space-Track annual GP-history 2LE ZIP",
            "archive_year": year,
            "source_archive": archive_path.name,
            "source_archive_sha256": zip_sha256,
            "source_archive_bytes": before[2],
            "source_member": member_name,
            "source_member_sha256": actual_member_sha256,
            "source_member_bytes": byte_count,
            "source_member_zip_crc32": f"{info.CRC:08x}",
            "row_count": row_count,
            "unique_norad_ids": len(satellite_ids),
            "earliest_epoch_utc": min_epoch.isoformat(),
            "latest_epoch_utc": max_epoch.isoformat(),
            "epoch_year_counts": {str(k): v for k, v in sorted(epoch_years.items())},
            "missing_checksum_lines": missing_checksums,
            "mismatched_checksum_lines": mismatched_checksums,
            "valid_checksum_lines": (
                2 * row_count - missing_checksums - mismatched_checksums
            ),
            "orbital_parse_failures": parse_failures,
            "orbital_physical_warnings": unphysical,
            "availability_policy": "Publication time unknown; TLE epoch is not availability time",
            "validation": (
                "ZIP SHA-256 and member SHA-256, ZIP CRC, fixed-width TLE "
                "pairs, catalog ID and epoch, checksums, orbital field flags, "
                "Parquet row count"
            ),
            "parquet_sha256": sha256_file(parquet_path),
            "exporter_script_sha256": sha256_file(Path(__file__)),
        }

        (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite {destination}")

        staging.chmod(0o750)
        staging.rename(destination)
        return manifest

    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=Path("/exports/orbital"))
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--expected-zip-sha256", required=True)
    parser.add_argument("--expected-member-sha256", required=True)
    parser.add_argument("--expected-pairs", type=int, required=True)

    args = parser.parse_args()
    manifest = export(
        archive_path=args.archive,
        output_root=args.output_root,
        year=args.year,
        version=args.version,
        expected_zip_sha256=args.expected_zip_sha256,
        expected_member_sha256=args.expected_member_sha256,
        expected_pairs=args.expected_pairs,
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
