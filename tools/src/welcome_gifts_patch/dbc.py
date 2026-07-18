"""Minimal reader/writer for the WDBC (WoW 3.3.5a client DBC) format.

Layout: a 20-byte header (``WDBC`` magic, record count, field count, record size,
string-block size) followed by the fixed-size records and then the string block.
``Item.dbc`` has 8 signed-int32 fields per 32-byte record and an empty string
block, but this reader is generic for any all-int32 DBC.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

MAGIC = b"WDBC"
_HEADER = struct.Struct("<4s4I")  # magic, records, fields, record_size, string_block_size


@dataclass
class Dbc:
    """An in-memory DBC whose records are tuples of signed 32-bit integers."""

    field_count: int
    record_size: int
    records: list[tuple[int, ...]] = field(default_factory=list)
    string_block: bytes = b"\x00"

    @property
    def ints_per_record(self) -> int:
        return self.record_size // 4

    def add_record(self, values: tuple[int, ...]) -> None:
        if len(values) * 4 != self.record_size:
            raise ValueError(
                f"record has {len(values)} ints ({len(values) * 4} bytes); expected {self.record_size} bytes"
            )
        self.records.append(tuple(int(v) for v in values))

    def has_id(self, entry: int) -> bool:
        """True if any record's first field equals ``entry`` (DBC id column)."""
        return any(r[0] == entry for r in self.records)

    def to_bytes(self) -> bytes:
        header = _HEADER.pack(MAGIC, len(self.records), self.field_count, self.record_size, len(self.string_block))
        body = bytearray(header)
        packer = struct.Struct(f"<{self.ints_per_record}i")
        for rec in self.records:
            body += packer.pack(*rec)
        body += self.string_block
        return bytes(body)


def read_bytes(data: bytes) -> Dbc:
    if data[:4] != MAGIC:
        raise ValueError("not a WDBC file (bad magic)")
    _magic, record_count, field_count, record_size, string_block_size = _HEADER.unpack_from(data, 0)
    if record_size % 4 != 0:
        raise ValueError(f"record size {record_size} is not a multiple of 4 (non-int32 DBCs unsupported)")
    ints = record_size // 4
    packer = struct.Struct(f"<{ints}i")
    records: list[tuple[int, ...]] = []
    off = _HEADER.size
    for _ in range(record_count):
        records.append(packer.unpack_from(data, off))
        off += record_size
    string_block = data[off : off + string_block_size]
    return Dbc(field_count=field_count, record_size=record_size, records=records, string_block=string_block)


def read(path: str) -> Dbc:
    with open(path, "rb") as fh:
        return read_bytes(fh.read())


def write(dbc: Dbc, path: str) -> None:
    with open(path, "wb") as fh:
        fh.write(dbc.to_bytes())
