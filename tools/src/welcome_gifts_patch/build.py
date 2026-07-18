"""Build the mod-welcome-gifts client patch: merge custom rows into a stock
``Item.dbc`` and package the result as an MPQ the 3.3.5a client can load.

Usage (from the ``tools/`` dir)::

    uv run welcome-gifts-patch --base-dbc /path/to/stock/Item.dbc

Outputs (default ``./dist``): the merged loose ``Item.dbc`` and ``patch-4.mpq``
(containing ``DBFilesClient\\Item.dbc``). Drop the MPQ into the client's ``Data/``
folder; clear the client's ``Cache/`` and relog.
"""

from __future__ import annotations

import argparse
import glob
import os
import sys

from . import dbc, itemsql, mpq

DBC_INTERNAL_PATH = "DBFilesClient\\Item.dbc"
DEFAULT_PATCH_NAME = "patch-4.mpq"


def _module_root() -> str:
    # build.py -> welcome_gifts_patch -> src -> tools -> <module root>
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, "..", "..", ".."))


def default_sql_files() -> list[str]:
    sql_dir = os.path.join(_module_root(), "data", "sql", "db-world")
    return sorted(glob.glob(os.path.join(sql_dir, "*.sql")))


def merge(base: dbc.Dbc, rows: list[itemsql.ItemRow]) -> tuple[dbc.Dbc, list[int], list[int]]:
    """Append custom rows to ``base`` (in place). Returns (dbc, added_ids, skipped_ids)."""
    added: list[int] = []
    skipped: list[int] = []
    for row in rows:
        if base.has_id(row.entry):
            skipped.append(row.entry)
            continue
        base.add_record(row.to_dbc_record())
        added.append(row.entry)
    return base, added, skipped


def build_patch(base_dbc_path: str, sql_files: list[str], out_dir: str, patch_name: str) -> dict:
    if not sql_files:
        raise SystemExit("no SQL files found; pass --sql or run from the module tree")

    rows = itemsql.parse_item_rows_from_files(sql_files)
    if not rows:
        raise SystemExit("no item_template rows parsed from the SQL")

    base = dbc.read(base_dbc_path)
    if base.record_size != 32 or base.field_count != 8:
        raise SystemExit(
            f"unexpected Item.dbc layout (fields={base.field_count}, record_size={base.record_size}); "
            "this tool targets 3.3.5a Item.dbc (8 fields, 32 bytes)"
        )

    merged, added, skipped = merge(base, rows)
    merged_bytes = merged.to_bytes()

    os.makedirs(out_dir, exist_ok=True)
    dbc_out = os.path.join(out_dir, "Item.dbc")
    with open(dbc_out, "wb") as fh:
        fh.write(merged_bytes)

    builder = mpq.MpqBuilder()
    builder.add_file(DBC_INTERNAL_PATH, merged_bytes)
    mpq_bytes = builder.to_bytes()
    mpq_out = os.path.join(out_dir, patch_name)
    with open(mpq_out, "wb") as fh:
        fh.write(mpq_bytes)

    # Self-verify: the archive must round-trip and expose every custom row.
    reader = mpq.MpqReader(mpq_bytes)
    extracted = reader.read_file(DBC_INTERNAL_PATH)
    if extracted != merged_bytes:
        raise SystemExit("self-check failed: MPQ round-trip does not match merged Item.dbc")
    verify = dbc.read_bytes(extracted)
    missing = [r.entry for r in rows if not verify.has_id(r.entry)]
    if missing:
        raise SystemExit(f"self-check failed: entries missing from patch: {missing}")

    return {
        "dbc": dbc_out,
        "mpq": mpq_out,
        "added": added,
        "skipped": skipped,
        "base_records": len(base.records) - len(added),
        "total_records": len(merged.records),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the mod-welcome-gifts client Item.dbc patch MPQ.")
    parser.add_argument(
        "--base-dbc",
        required=True,
        help="stock client Item.dbc to merge into (e.g. the server's data/dbc/Item.dbc)",
    )
    parser.add_argument(
        "--sql",
        nargs="*",
        default=None,
        help="item_template SQL file(s); defaults to the module's data/sql/db-world/*.sql",
    )
    parser.add_argument("--out-dir", default="dist", help="output directory (default: ./dist)")
    parser.add_argument(
        "--patch-name", default=DEFAULT_PATCH_NAME, help=f"MPQ filename (default: {DEFAULT_PATCH_NAME})"
    )
    args = parser.parse_args(argv)

    sql_files = args.sql if args.sql is not None else default_sql_files()
    result = build_patch(args.base_dbc, sql_files, args.out_dir, args.patch_name)

    print(f"base rows:  {result['base_records']}")
    print(f"added:      {len(result['added'])} {result['added']}")
    if result["skipped"]:
        print(f"skipped (already present): {result['skipped']}")
    print(f"total rows: {result['total_records']}")
    print(f"wrote:      {result['dbc']}")
    print(f"wrote:      {result['mpq']}  (contains {DBC_INTERNAL_PATH})")
    print("Install: copy the .mpq into the client's Data/ folder, clear Cache/, relog.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
