"""Convert a verified NASA OMNI2 annual source file to Parquet."""

import argparse
import hashlib
import json
import math
import re
import shutil
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

# The third value is NASA's missing-data marker.
FIELDS = (
    ("bt_nt", 10, 999.9),
    ("bz_gsm_nt", 17, 999.9),
    ("proton_density_cm3", 24, 999.9),
    ("solar_wind_speed_kms", 25, 9999.0),
    ("kp", 39, 99.0),
    ("dst_nt", 41, 99999.0),
    ("ap", 50, 999.0),
    ("f107_sfu", 51, 999.9),
)

FEATURES = tuple(name for name, _, _ in FIELDS)

SOURCE_BASE = "https://cdaweb.gsfc.nasa.gov/pub/data/omni/low_res_omni/"

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_LINE_BYTES = 1024
BATCH_SIZE = 1024

SCHEMA = pa.schema(
    [
        ("weather_row_id", pa.string()),
        ("time_utc", pa.timestamp("us", tz="UTC")),
        ("source", pa.string()),
        ("available_at_utc", pa.timestamp("us", tz="UTC")),
        *[(name, pa.float64()) for name in FEATURES],
        ("missing_feature_count", pa.uint8()),
    ]
)


def sha256_file(path: Path) -> str:
    """Calculate the SHA-256 digest of a file."""
    digest = hashlib.sha256()

    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def parse_hour(
    raw: bytes,
    year: int,
) -> tuple[datetime, dict[str, float | None]]:
    """Parse one NASA OMNI2 record into a UTC timestamp and features."""
    words = raw.decode("ascii").split()

    if len(words) not in (55, 57):
        raise ValueError(f"Unexpected OMNI2 field count: {len(words)}")

    record_year, day, hour = map(int, words[:3])

    if record_year != year or not 1 <= day <= 366 or not 0 <= hour <= 23:
        raise ValueError("Invalid year, day-of-year, or hour")

    stamp = datetime(year, 1, 1, tzinfo=UTC) + timedelta(days=day - 1, hours=hour)

    if stamp.year != year:
        raise ValueError("Day-of-year exceeds the year")

    values = {}

    for name, position, missing_code in FIELDS:
        value = float(words[position - 1])

        if not math.isfinite(value):
            raise ValueError(f"Non-finite value for {name}")

        values[name] = (
            None if value == missing_code else value / 10 if name == "kp" else value
        )

    return stamp, values


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--expected-sha256", required=True)

    args = parser.parse_args()

    if not 1963 <= args.year <= 9998:
        parser.error("Year outside supported range")

    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", args.version):
        parser.error("Version must use lowercase letters, digits, _ or -")

    if not re.fullmatch(r"[0-9a-fA-F]{64}", args.expected_sha256):
        parser.error("Expected SHA-256 must be 64 hexadecimal characters.")

    expected_sha256 = args.expected_sha256.lower()

    start = datetime(args.year, 1, 1, tzinfo=UTC)
    end = datetime(args.year + 1, 1, 1, tzinfo=UTC)

    expected_hours = int((end - start) / timedelta(hours=1))

    source_path = Path(f"/sources/omni2_{args.year}.dat")

    if not source_path.is_file():
        raise FileNotFoundError(source_path)

    source_bytes = source_path.stat().st_size

    if not 0 < source_bytes <= MAX_FILE_BYTES:
        raise ValueError("Source file is empty or exceeds 8 MiB")

    parent = Path("/exports/environmental")
    target = parent / args.version

    parent.mkdir(parents=True, exist_ok=True)

    if target.exists():
        raise FileExistsError(f"Refusing to replace existing version: {target}")

    staging = Path(tempfile.mkdtemp(prefix=f".{args.version}-", dir=parent))

    try:
        output_file = staging / "observations.parquet"

        digest = hashlib.sha256()
        missing = {name: 0 for name in FEATURES}

        row_count = 0
        complete_rows = 0
        rows = []

        with (
            source_path.open("rb") as stream,
            pq.ParquetWriter(
                output_file,
                SCHEMA,
                compression="zstd",
            ) as writer,
        ):
            for line_number, raw in enumerate(stream, start=1):
                if len(raw) > MAX_LINE_BYTES:
                    raise ValueError(f"Line {line_number} exceeds 1024 bytes")

                digest.update(raw)

                try:
                    stamp, values = parse_hour(raw, args.year)
                except (UnicodeError, ValueError) as error:
                    raise ValueError(f"Invalid line {line_number}: {error}") from error

                expected_stamp = start + timedelta(hours=line_number - 1)

                if stamp != expected_stamp or stamp >= end:
                    raise ValueError(
                        f"Missing, repeated or unordered hour at line {line_number}"
                    )

                missing_count = sum(value is None for value in values.values())

                for name, value in values.items():
                    if value is None:
                        missing[name] += 1

                if missing_count == 0:
                    complete_rows += 1

                rows.append(
                    {
                        "weather_row_id": (
                            f"omni2:{expected_sha256}:{stamp:%Y%m%dT%H%M%SZ}"
                        ),
                        "time_utc": stamp,
                        "source": "nasa_omni2",
                        "available_at_utc": None,
                        **values,
                        "missing_feature_count": missing_count,
                    }
                )

                row_count += 1

                if len(rows) >= BATCH_SIZE:
                    writer.write_table(pa.Table.from_pylist(rows, schema=SCHEMA))
                    rows.clear()

            if rows:
                writer.write_table(pa.Table.from_pylist(rows, schema=SCHEMA))

        actual_sha256 = digest.hexdigest()

        if actual_sha256 != expected_sha256:
            raise ValueError(f"Source SHA-256 mismatch: {actual_sha256}")

        if row_count != expected_hours:
            raise ValueError(f"Expected {expected_hours} hours, found {row_count}")

        if pq.read_metadata(output_file).num_rows != row_count:
            raise ValueError("Parquet row-count mismatch")

        manifest = {
            "dataset": "omni2_hourly",
            "version": args.version,
            "exported_at_utc": datetime.now(UTC).isoformat(),
            "source_file": source_path.name,
            "source_url": SOURCE_BASE + source_path.name,
            "source_sha256": actual_sha256,
            "source_bytes": source_bytes,
            "year": args.year,
            "start_utc": start.isoformat(),
            "end_exclusive_utc": end.isoformat(),
            "row_count": row_count,
            "complete_rows": complete_rows,
            "missing_by_feature": missing,
            "feature_names": list(FEATURES),
            "availability_policy": ("Unknown; retrospective data only"),
            "validation": (
                "Source SHA-256, hourly continuity, "
                "55/57 fields, finite values, Parquet row count"
            ),
            "parquet_sha256": sha256_file(output_file),
            "exporter_script_sha256": sha256_file(Path(__file__)),
        }

        (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

        if target.exists():
            raise FileExistsError(f"Refusing to replace existing version: {target}")

        # Allow authorized collaborators to read the published dataset:
        staging.chmod(0o750)

        staging.rename(target)

        print(f"Published {row_count} rows to {target}")

    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


if __name__ == "__main__":
    main()
