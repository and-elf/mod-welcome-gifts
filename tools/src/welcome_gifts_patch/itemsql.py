"""Parse ``item_template`` INSERT statements into ``Item.dbc`` rows.

The module's ``data/sql/db-world/*.sql`` files are the single source of truth for
the custom items: the same ``INSERT``s that populate ``item_template`` are parsed
here to build the client ``Item.dbc`` rows, so the server data and the client
patch can never drift. Only the six columns the client needs are read
(``class``, ``subclass``, ``Material``, ``displayid``, ``InventoryType``,
``sheath``); everything else in the row is ignored.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# soundOverrideSubclassId is -1 ("derive from subclass") for every custom item.
SOUND_OVERRIDE = -1

# item_template column -> default when the INSERT omits it.
_DEFAULTS = {"material": 0, "sheath": 0}
_REQUIRED = ("entry", "class", "subclass", "displayid", "inventorytype")

_INSERT_RE = re.compile(
    r"INSERT\s+INTO\s+`?item_template`?\s*\((?P<cols>[^)]*)\)\s*VALUES\s*(?P<rows>.*)",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True)
class ItemRow:
    """One custom item, as the fields the client ``Item.dbc`` needs."""

    entry: int
    item_class: int
    subclass: int
    material: int
    display_id: int
    inventory_type: int
    sheathe_type: int

    def to_dbc_record(self) -> tuple[int, int, int, int, int, int, int, int]:
        """The 8 signed-int32 ``Item.dbc`` fields in on-disk order."""
        return (
            self.entry,
            self.item_class,
            self.subclass,
            SOUND_OVERRIDE,
            self.material,
            self.display_id,
            self.inventory_type,
            self.sheathe_type,
        )


def _strip_comments(sql: str) -> str:
    """Remove ``-- ...`` line comments that fall outside single-quoted strings."""
    out: list[str] = []
    in_str = False
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        if in_str:
            out.append(ch)
            if ch == "'":
                if i + 1 < n and sql[i + 1] == "'":  # '' escaped quote
                    out.append(sql[i + 1])
                    i += 2
                    continue
                in_str = False
            i += 1
            continue
        if ch == "'":
            in_str = True
            out.append(ch)
            i += 1
            continue
        if ch == "-" and i + 1 < n and sql[i + 1] == "-":
            while i < n and sql[i] != "\n":
                i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _split_statements(sql: str) -> list[str]:
    """Split on ``;`` that fall outside single-quoted strings."""
    stmts: list[str] = []
    buf: list[str] = []
    in_str = False
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        buf.append(ch)
        if ch == "'":
            if in_str and i + 1 < n and sql[i + 1] == "'":
                buf.append(sql[i + 1])
                i += 2
                continue
            in_str = not in_str
        elif ch == ";" and not in_str:
            stmts.append("".join(buf))
            buf = []
        i += 1
    if "".join(buf).strip():
        stmts.append("".join(buf))
    return stmts


def _split_top_level(text: str) -> list[str]:
    """Split a comma-separated list, ignoring commas inside quotes or parentheses."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    in_str = False
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if in_str:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and text[i + 1] == "'":
                    buf.append(text[i + 1])
                    i += 2
                    continue
                in_str = False
            i += 1
            continue
        if ch == "'":
            in_str = True
            buf.append(ch)
        elif ch == "(":
            depth += 1
            buf.append(ch)
        elif ch == ")":
            depth -= 1
            buf.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    if "".join(buf).strip():
        parts.append("".join(buf))
    return parts


def _iter_value_tuples(rows_part: str) -> list[str]:
    """Yield the inner text of each ``( ... )`` value tuple, top level only."""
    tuples: list[str] = []
    buf: list[str] = []
    depth = 0
    in_str = False
    i, n = 0, len(rows_part)
    while i < n:
        ch = rows_part[i]
        if in_str:
            buf.append(ch)
            if ch == "'":
                if i + 1 < n and rows_part[i + 1] == "'":
                    buf.append(rows_part[i + 1])
                    i += 2
                    continue
                in_str = False
            i += 1
            continue
        if ch == "'":
            in_str = True
            buf.append(ch)
        elif ch == "(":
            if depth == 0:
                buf = []
            else:
                buf.append(ch)
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                tuples.append("".join(buf))
            else:
                buf.append(ch)
        else:
            if depth > 0:
                buf.append(ch)
        i += 1
    return tuples


def _to_int(raw: str) -> int:
    return int(raw.strip())


def parse_item_rows(sql: str) -> list[ItemRow]:
    """Parse every ``INSERT INTO item_template`` row in ``sql`` into :class:`ItemRow`."""
    sql = _strip_comments(sql)
    rows: list[ItemRow] = []
    for stmt in _split_statements(sql):
        m = _INSERT_RE.search(stmt)
        if not m:
            continue
        cols = [c.strip().strip("`").lower() for c in _split_top_level(m.group("cols"))]
        for tup in _iter_value_tuples(m.group("rows")):
            values = _split_top_level(tup)
            if len(values) != len(cols):
                raise ValueError(f"row has {len(values)} values but {len(cols)} columns:\n{tup}")
            record = dict(zip(cols, values, strict=True))
            missing = [c for c in _REQUIRED if c not in record]
            if missing:
                raise ValueError(f"INSERT missing required column(s) {missing}")
            rows.append(
                ItemRow(
                    entry=_to_int(record["entry"]),
                    item_class=_to_int(record["class"]),
                    subclass=_to_int(record["subclass"]),
                    material=_to_int(record.get("material", str(_DEFAULTS["material"]))),
                    display_id=_to_int(record["displayid"]),
                    inventory_type=_to_int(record["inventorytype"]),
                    sheathe_type=_to_int(record.get("sheath", str(_DEFAULTS["sheath"]))),
                )
            )
    return rows


def parse_item_rows_from_files(paths: list[str]) -> list[ItemRow]:
    rows: list[ItemRow] = []
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            rows.extend(parse_item_rows(fh.read()))
    return rows
