import os

from welcome_gifts_patch import build, itemsql

# A trimmed sample mirroring the real SQL: comments, escaped '' quotes, multi-row
# INSERTs, and INSERTs whose column sets differ (the tome has no `sheath` column).
SAMPLE = """
-- a comment with -- dashes inside it
DELETE FROM `item_template` WHERE `entry` BETWEEN 900100 AND 900111;

INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `InventoryType`, `Material`, `sheath`) VALUES
    (900100, 1, 0, 'Adventurer''s Satchel', 34780, 18, 7, 0);

INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `InventoryType`, `Material`, `sheath`, `dmg_min1`) VALUES
    (900104, 2, 7, 'Recruit''s Blade', 52784, 13, 1, 3, 20),
    (900110, 15, 0, 'Box of Welcome Gifts', 12331, 0, 0, 0, 0);

-- tome: no sheath column at all -> defaults to 0
INSERT INTO `item_template`
    (`entry`, `class`, `subclass`, `name`, `displayid`, `InventoryType`, `Material`) VALUES
    (900111, 4, 0, 'Welcome Tome', 31805, 23, 0);
"""


def _by_entry(rows):
    return {r.entry: r for r in rows}


def test_parses_expected_fields_and_dbc_records():
    rows = _by_entry(itemsql.parse_item_rows(SAMPLE))
    assert set(rows) == {900100, 900104, 900110, 900111}

    assert rows[900100].to_dbc_record() == (900100, 1, 0, -1, 7, 34780, 18, 0)
    assert rows[900104].to_dbc_record() == (900104, 2, 7, -1, 1, 52784, 13, 3)
    assert rows[900110].to_dbc_record() == (900110, 15, 0, -1, 0, 12331, 0, 0)
    # sheath column absent -> default 0
    assert rows[900111].to_dbc_record() == (900111, 4, 0, -1, 0, 31805, 23, 0)


def test_escaped_quote_does_not_break_parsing():
    rows = _by_entry(itemsql.parse_item_rows(SAMPLE))
    # the apostrophe in "Recruit''s" must not desync the value/column count
    assert rows[900104].display_id == 52784


def test_real_module_sql_yields_all_twelve_items():
    sql_files = build.default_sql_files()
    assert sql_files, "module SQL files should be discoverable from the tool"
    rows = itemsql.parse_item_rows_from_files(sql_files)
    entries = sorted(r.entry for r in rows)
    assert entries == list(range(900100, 900112))
    # every custom row carries the fixed -1 sound override
    assert all(r.to_dbc_record()[3] == -1 for r in rows)


def test_real_sql_files_live_next_to_the_tool():
    # guard the default path resolution used by the CLI
    for path in build.default_sql_files():
        assert os.path.isfile(path)
