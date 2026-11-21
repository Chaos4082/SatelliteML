"""
Build a deterministic one-row-per-satellite-epoch TLE dataset.

Reads the immutable source Parquet and writes a separately versioned derived dataset.  Source order
is a tie-breaker, NOT publication order.
"""

import hashlib
import json
import shutil
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import duckdb

SOURCE_ROOT = Path("/lab/datasets/orbital/spce_track_tle_2025_v1")
OUTPUT_ROOT = Path("/lab/results/orbital")
VERSION = "space_track_tle_2025_canonical_v1"

EXPECTED_ROWS = 17_644_640
EXPECTED_EXCESS = 3_134_961


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1014 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    source = SOURCE_ROOT / "observations.parquet"
    source_manifest = json.loads((SOURCE_ROOT / "manifest.json").read_text())

    if sha256_file(source) != source_manifest["parquet_sha256"]:
        raise ValueError("Source Parquet SHA-256 mismatch")

    OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
    destination = OUTPUT_ROOT / VERSION

    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite {destination}")

    staging = Path(tempfile.mkdtemp(prefix=f".{VERSION}-", dir=OUTPUT_ROOT))

    try:
        output = staging / "observations.parquet"
        con = duckdb.connect()
        con.execute("SET threads = 4")
        con.execute("SET memory_limit = '12GB'")
        con.execute("SET temp_directory = '/lab/results/tle_duckdb_tmp'")

        # Only exact timestamp collisions are canonicalized. The source_pair_no tie-breaker is
        # reproducible but does not imply publication order or orbital accuracy.
        con.execute(f"""
            COPY (
                WITH ranked AS (
                    SELECT
                        *,
                        COUNT(*) OVER (
                            PARTITION BY norad_id, epoch_utc
                        ) AS source_records_at_epoch,

                        MAX(mean_motion_rev_day) OVER (
                            PARTITION BY norad_id, epoch_utc
                        )
                        -
                        MIN(mean_motion_rev_day) OVER (
                            PARTITION BY norad_id, epoch_utc
                        ) AS mean_motion_spread_rev_day,

                        ROW_NUMBER() OVER (
                            PARTITION BY norad_id, epoch_utc
                            ORDER BY
                                CASE
                                    WHEN orbital_parse_ok THEN 0
                                    ELSE 1
                                END,
                                CASE
                                    WHEN checksum_flags = 0 THEN 0
                                    ELSE 1
                                END,
                                source_pair_no
                        ) AS representative_rank

                    FROM read_parquet('{source}')
                )

                SELECT * EXCLUDE (representative_rank)
                FROM ranked
                WHERE representative_rank = 1
            )
            TO '{output}'
            (FORMAT PARQUET, COMPRESSION ZSTD)
        """)

        stats = con.execute(
            """
            SELECT
                COUNT(*) AS rows,
                COUNT(DISTINCT norad_id) AS satellites,
                COALESCE(
                    SUM(source_records_at_epoch - 1), 0
                ) AS excess_source_records,
                COUNT(*) FILTER (
                    WHERE mean_motion_spread_rev_day >= 0.001
                ) AS large_mean_motion_conflicts,
                COUNT(*) FILTER (
                    WHERE NOT orbital_parse_ok
                ) AS unresolved_orbital_rows
            FROM read_parquet(?)
        """,
            [str(output)],
        ).fetchone()

        if stats is None:
            raise RuntimeError("Canonical dataset statistics query returned no rows")

        (rows, satellites, excess, large_conflicts, unresolved) = stats

        if rows != EXPECTED_ROWS:
            raise ValueError(f"Unexpected row count: {rows}")
        if excess != EXPECTED_EXCESS:
            raise ValueError(f"Unexpected collection excess: {satellites}")
        if satellites != 31_711:
            raise ValueError(f"Unexpected satellite count: {satellites}")

        manifest = {
            "dataset": "space_tracK_tle_canonical",
            "version": VERSION,
            "created_at_utc": datetime.now(UTC).isoformat(),
            "source_version": source_manifest["version"],
            "source_parquet_sha256": source_manifest["parquet_sha256"],
            "rows": rows,
            "satellites": satellites,
            "excess_source_records": excess,
            "large_mean_motion_conflicts": large_conflicts,
            "unresolved_orbital_rows": unresolved,
            "selection_policy": (
                "One row per exact NORAD ID and epoch; "
                "prefer orbital_parse_ok, then checksum_flags=0, "
                "then minimum source_pair_no. "
                "No claim of publication order."
            ),
            "near_coincident_epochs_collapsed": False,
            "parquet_sha256": sha256_file(output),
        }

        (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n"
        )

        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite {destination}")

        staging.rename(destination)

        print(json.dumps(manifest, indent=2, sort_keys=True))
        print(f"\nPublished: {destination}")

    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


if __name__ == "__main__":
    main()
