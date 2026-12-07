"""Build reproducible 24-hour satellite mean-motion forecast pairs."""

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import duckdb
import pyarrow.parquet as pq
from tqdm import tqdm

SOURCE = Path(
    "/lab/datasets/orbital/space_track_tle_2025_canonical_v1/observations.parquet"
)

DEFAULT_OUTPUT = Path("/lab/results/forecasting/forecast_pairs_2025_v1")

# UTC, start-inclusive and end-exclusive.
SPLITS = {
    "train": (
        datetime(2025, 1, 1, tzinfo=UTC),
        datetime(2025, 9, 1, tzinfo=UTC),
    ),
    "validation": (
        datetime(2025, 9, 1, tzinfo=UTC),
        datetime(2025, 11, 1, tzinfo=UTC),
    ),
    "test": (
        datetime(2025, 11, 1, tzinfo=UTC),
        datetime(2026, 1, 1, tzinfo=UTC),
    ),
}


def sql_string(value):
    """Escape a string for SQL literals."""
    return str(value).replace("'", "''")


def sql_time(value):
    return value.strftime("%Y-%m-%d %H:%M:%S+00:00")


def month_boundaries(month):
    start = datetime(2025, month, 1, tzinfo=UTC)
    end = (
        datetime(2026, 1, 1, tzinfo=UTC)
        if month == 12
        else datetime(2025, month + 1, 1, tzinfo=UTC)
    )
    return start, end


def split_for(month):
    if month <= 8:
        return "train"
    if month <= 10:
        return "validation"
    return "test"


def build_month(con, month, output_dir):
    start, end = month_boundaries(month)
    split = split_for(month)
    _, split_end = SPLITS[split]

    # Target search can extend into the following month, but must not cross a train/validation/test
    # boundary.
    target_start = start + timedelta(hours=23)
    target_end = min(end + timedelta(hours=25), split_end)

    source = sql_string(SOURCE)

    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE anchors AS SELECT
            norad_id, source_pair_no, epoch_utc, mean_motion_rev_day, eccentricity, inclination_deg,
            bstar
        FROM (
            SELECT
                norad_id, source_pair_no, epoch_utc, mean_motion_rev_day, eccentricity,
                inclination_deg, bstar, ROW_NUMBER() OVER (
                    PARTITION BY
                        norad_id, DATE_TRUNC('hour', epoch_utc)
                    ORDER BY epoch_utc, source_pair_no
                ) AS rn
            FROM read_parquet('{source}') WHERE orbital_parse_ok
              AND mean_motion_rev_day > 0 AND epoch_utc >= TIMESTAMPTZ '{sql_time(start)}' AND
              epoch_utc < TIMESTAMPTZ '{sql_time(end)}'
        ) ranked WHERE rn = 1
    """)

    anchor_count = con.execute("SELECT COUNT(*) FROM anchors").fetchone()[0]

    con.execute(f"""
        CREATE OR REPLACE TEMP VIEW targets AS SELECT
            norad_id, source_pair_no, epoch_utc, mean_motion_rev_day
        FROM read_parquet('{source}') WHERE orbital_parse_ok
          AND mean_motion_rev_day > 0 AND epoch_utc >= TIMESTAMPTZ '{sql_time(target_start)}' AND
          epoch_utc < TIMESTAMPTZ '{sql_time(target_end)}'
    """)

    output = output_dir / f"part_{month:02d}.parquet"

    con.execute(f"""
        COPY (
            SELECT
                '{split}' AS split, a.norad_id, a.source_pair_no AS input_source_pair_no,
                t.source_pair_no AS target_source_pair_no, a.epoch_utc AS input_epoch, t.epoch_utc
                AS target_epoch, a.mean_motion_rev_day, a.eccentricity, a.inclination_deg, a.bstar,
                t.mean_motion_rev_day AS target_mean_motion, t.mean_motion_rev_day
                    - a.mean_motion_rev_day AS delta_mean_motion,
                DATE_DIFF(
                    'microsecond', a.epoch_utc, t.epoch_utc
                ) / 3600000000.0 AS actual_horizon_hours
            FROM anchors a JOIN targets t
              ON a.norad_id = t.norad_id
             AND t.epoch_utc BETWEEN
                 a.epoch_utc + INTERVAL '23 hours' AND a.epoch_utc + INTERVAL '25 hours'
            QUALIFY ROW_NUMBER() OVER (
                PARTITION BY a.norad_id, a.epoch_utc ORDER BY
                    ABS(DATE_DIFF(
                        'microsecond', a.epoch_utc + INTERVAL '24 hours', t.epoch_utc
                    )), t.epoch_utc, t.source_pair_no
            ) = 1
        ) TO '{sql_string(output)}' (FORMAT PARQUET, COMPRESSION ZSTD)
    """)

    pair_count = pq.read_metadata(output).num_rows

    return {
        "month": f"2025-{month:02d}",
        "split": split,
        "anchors": anchor_count,
        "pairs": pair_count,
        "coverage_percent": round(100 * pair_count / anchor_count, 2)
        if anchor_count
        else 0,
        "file": output.name,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--months",
        type=int,
        nargs="+",
        default=list(range(1, 13)),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
    )
    args = parser.parse_args()

    months = sorted(set(args.months))
    if not months or any(m < 1 or m > 12 for m in months):
        parser.error("Months must be integers from 1 to 12.")

    if not SOURCE.is_file():
        raise FileNotFoundError(SOURCE)

    output_dir = args.output.resolve()

    # Never silently overwrite published experiment outputs.
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(f"Output directory is not empty: {output_dir}")

    output_dir.mkdir(parents=True, exist_ok=True)

    temp_dir = output_dir.parent / "_duckdb_tmp"
    temp_dir.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    con.execute("SET TimeZone = 'UTC'")
    con.execute("SET threads = 8")
    con.execute("SET memory_limit = '16GB'")
    con.execute(f"SET temp_directory = '{sql_string(temp_dir)}'")

    manifest = {
        "dataset_version": output_dir.name,
        "source_version": "space_track_tle_2025_canonical_v1",
        "source_file": str(SOURCE),
        "created_at_utc": datetime.now(UTC).isoformat(),
        "forecast_horizon_hours": 24,
        "target_tolerance_hours": 1,
        "input_sampling": "first valid TLE per satellite/UTC hour",
        "target_selection": "nearest valid TLE to 24h",
        "chronological_splits": {
            name: {
                "start": start.isoformat(),
                "end_exclusive": end.isoformat(),
            }
            for name, (start, end) in SPLITS.items()
        },
        "months": months,
        "files": [],
        "note": (
            "Retrospective epoch-aligned pairs. "
            "Operational publication times are unverified."
        ),
    }

    try:
        for month in tqdm(months, desc="Forecast pairing", unit="month"):
            record = build_month(con, month, output_dir)
            manifest["files"].append(record)

            tqdm.write(
                f"{record['month']} [{record['split']}]: "
                f"{record['pairs']:,} / "
                f"{record['anchors']:,} anchors matched "
                f"({record['coverage_percent']:.2f}%)"
            )
    finally:
        con.close()

    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"\nSaved forecast dataset: {output_dir}")
    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
