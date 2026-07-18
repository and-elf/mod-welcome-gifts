from welcome_gifts_patch import mpq


def test_hash_string_matches_stormlib_key_constants():
    # Well-known StormLib constants; validate the crypt table + hash together.
    assert mpq.hash_string("(hash table)", mpq.HASH_FILE_KEY) == 0xC3AF3770
    assert mpq.hash_string("(block table)", mpq.HASH_FILE_KEY) == 0xEC83B3A3


def test_hash_string_is_case_and_slash_insensitive():
    assert mpq.hash_string("DBFilesClient\\Item.dbc", 0) == mpq.hash_string("dbfilesclient/item.dbc", 0)


def test_crypt_round_trips():
    key = mpq.hash_string("(block table)", 3)
    data = bytes(range(64))
    enc = mpq.encrypt_block(data, key)
    assert enc != data
    assert mpq.decrypt_block(enc, key) == data


def test_builder_reader_round_trip_single_file():
    payload = b"WDBC" + bytes(range(200))
    builder = mpq.MpqBuilder()
    builder.add_file("DBFilesClient\\Item.dbc", payload)
    archive = builder.to_bytes()

    assert archive[:4] == mpq.MPQ_MAGIC
    reader = mpq.MpqReader(archive)
    assert reader.read_file("DBFilesClient\\Item.dbc") == payload
    # path normalisation: forward slashes and case resolve to the same file
    assert reader.read_file("dbfilesclient/item.dbc") == payload


def test_builder_multiple_files():
    builder = mpq.MpqBuilder()
    builder.add_file("a\\one.dbc", b"one")
    builder.add_file("a\\two.dbc", b"two-longer-payload")
    reader = mpq.MpqReader(builder.to_bytes())
    assert reader.read_file("a\\one.dbc") == b"one"
    assert reader.read_file("a\\two.dbc") == b"two-longer-payload"


def test_archive_is_readable_by_stormlib_compatible_reader():
    # mpyq reads real Blizzard MPQs, so it is our external compatibility oracle.
    # If unavailable in this environment, the built-in round-trip tests still cover us.
    try:
        from mpyq import MPQArchive
    except ImportError:
        return
    import io

    payload = b"WDBC" + bytes((i * 7) % 256 for i in range(5000))
    builder = mpq.MpqBuilder()
    builder.add_file("DBFilesClient\\Item.dbc", payload)

    archive = MPQArchive(io.BytesIO(builder.to_bytes()))
    # mpyq lists names as bytes; the listfile must advertise our file
    assert b"DBFilesClient\\Item.dbc" in archive.files
    # the extracted bytes must match exactly (proves header/tables/single-unit read)
    assert archive.read_file("DBFilesClient\\Item.dbc") == payload


def test_reader_raises_on_missing_file():
    builder = mpq.MpqBuilder()
    builder.add_file("present.dbc", b"x")
    reader = mpq.MpqReader(builder.to_bytes())
    try:
        reader.read_file("absent.dbc")
    except KeyError:
        return
    raise AssertionError("expected KeyError for missing file")
