import os

from welcome_gifts_patch import build, dbc, itemsql, mpq


def _write_stub_base(path, extra_records=()):
    d = dbc.Dbc(field_count=8, record_size=32, records=[], string_block=b"\x00")
    # a couple of plausible stock rows
    d.add_record((17, 4, 4, -1, 6, 7016, 4, 3))
    d.add_record((25, 2, 7, -1, 1, 1542, 21, 3))
    for r in extra_records:
        d.add_record(r)
    dbc.write(d, path)
    return d


def test_build_patch_merges_and_round_trips(tmp_path):
    base = tmp_path / "Item.dbc"
    _write_stub_base(str(base))
    out = tmp_path / "dist"

    result = build.build_patch(str(base), build.default_sql_files(), str(out), "patch-4.mpq")

    # 12 custom entries appended on top of the 2 stub rows
    assert len(result["added"]) == 12
    assert result["base_records"] == 2
    assert result["total_records"] == 14
    assert not result["skipped"]

    dbc_out = out / "Item.dbc"
    mpq_out = out / "patch-4.mpq"
    assert dbc_out.is_file() and mpq_out.is_file()

    # MPQ contains the merged DBC verbatim
    reader = mpq.MpqReader(mpq_out.read_bytes())
    extracted = reader.read_file(build.DBC_INTERNAL_PATH)
    assert extracted == dbc_out.read_bytes()

    merged = dbc.read_bytes(extracted)
    for entry in range(900100, 900112):
        assert merged.has_id(entry)
    # stock rows are preserved
    assert merged.has_id(17)
    assert merged.has_id(25)


def test_build_is_idempotent_when_rows_already_present(tmp_path):
    rows = itemsql.parse_item_rows_from_files(build.default_sql_files())
    base = tmp_path / "Item.dbc"
    # seed the base with the custom rows already present
    _write_stub_base(str(base), extra_records=[r.to_dbc_record() for r in rows])
    out = tmp_path / "dist"

    result = build.build_patch(str(base), build.default_sql_files(), str(out), "patch-4.mpq")
    assert result["added"] == []
    assert sorted(result["skipped"]) == list(range(900100, 900112))


def test_build_rejects_wrong_dbc_layout(tmp_path):
    bad = dbc.Dbc(field_count=4, record_size=16, records=[(1, 2, 3, 4)])
    base = tmp_path / "Item.dbc"
    dbc.write(bad, str(base))
    try:
        build.build_patch(str(base), build.default_sql_files(), str(tmp_path / "dist"), "patch-4.mpq")
    except SystemExit:
        return
    raise AssertionError("expected SystemExit for non-Item.dbc layout")


REAL_BASE = "/home/andelf/.local/share/containers/storage/volumes/azerothcore-wotlk_ac-client-data/_data/dbc/Item.dbc"


def test_build_against_real_stock_dbc_if_available(tmp_path):
    if not os.path.isfile(REAL_BASE):
        return  # environment without the extracted client data; covered by the stub test
    out = tmp_path / "dist"
    result = build.build_patch(REAL_BASE, build.default_sql_files(), str(out), "patch-4.mpq")
    assert len(result["added"]) == 12
    assert result["base_records"] == 46096
    reader = mpq.MpqReader((out / "patch-4.mpq").read_bytes())
    merged = dbc.read_bytes(reader.read_file(build.DBC_INTERNAL_PATH))
    assert len(merged.records) == 46108
    assert merged.has_id(900104)
