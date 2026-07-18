import struct

from welcome_gifts_patch import dbc


def _make_item_dbc(records):
    d = dbc.Dbc(field_count=8, record_size=32, records=[], string_block=b"\x00")
    for r in records:
        d.add_record(r)
    return d


def test_round_trip_preserves_records_and_header():
    recs = [
        (17, 4, 4, -1, 6, 7016, 4, 3),
        (900104, 2, 7, -1, 1, 52784, 13, 3),
    ]
    d = _make_item_dbc(recs)
    raw = d.to_bytes()

    magic, count, fields, recsize, strsize = struct.unpack_from("<4s4I", raw, 0)
    assert magic == b"WDBC"
    assert count == 2
    assert fields == 8
    assert recsize == 32
    assert strsize == 1

    back = dbc.read_bytes(raw)
    assert back.records == recs
    assert back.field_count == 8
    assert back.record_size == 32


def test_negative_field_is_signed_int32():
    d = _make_item_dbc([(900110, 15, 0, -1, 0, 12331, 0, 0)])
    back = dbc.read_bytes(d.to_bytes())
    assert back.records[0][3] == -1


def test_add_record_rejects_wrong_width():
    d = dbc.Dbc(field_count=8, record_size=32)
    try:
        d.add_record((1, 2, 3))
    except ValueError:
        return
    raise AssertionError("expected ValueError for wrong record width")


def test_has_id():
    d = _make_item_dbc([(900104, 2, 7, -1, 1, 52784, 13, 3)])
    assert d.has_id(900104)
    assert not d.has_id(900105)
