"""A minimal MPQ (v1) writer/reader, pure standard library.

Only what a DBC patch needs: one or more files stored **uncompressed** in a
format-version-0 archive, with the standard encrypted hash and block tables.
That is exactly the shape of every hand-made 3.3.5a ``patch-*.mpq``. The reader
exists so the build can round-trip and self-verify its own output.

Crypt/hash follow StormLib. Sanity anchors: ``hash_string("(hash table)", 3)``
== ``0xC3AF3770`` and ``hash_string("(block table)", 3)`` == ``0xEC83B3A3``.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

MASK = 0xFFFFFFFF

MPQ_MAGIC = b"MPQ\x1a"
# magic, hdr_size, archive_size, fmt_ver, block_size, hashpos, blockpos, hashn, blockn
HEADER = struct.Struct("<4s2I2H4I")

HASH_ENTRY = struct.Struct("<IIHHI")  # name1, name2, locale, platform, block_index
BLOCK_ENTRY = struct.Struct("<IIII")  # file_pos, compressed_size, file_size, flags

HASH_ENTRY_EMPTY = 0xFFFFFFFF
HASH_ENTRY_DELETED = 0xFFFFFFFE

MPQ_FILE_EXISTS = 0x80000000
MPQ_FILE_SINGLE_UNIT = 0x01000000
MPQ_FILE_COMPRESS = 0x00000200
MPQ_FILE_IMPLODE = 0x00000100

# Store each file as one uncompressed unit: no sector-offset table, read verbatim.
# Supported by StormLib, the 3.3.5a client, and MPQ editors alike.
_FILE_FLAGS = MPQ_FILE_EXISTS | MPQ_FILE_SINGLE_UNIT

# Hash types (first arg of hash_string).
HASH_TABLE_INDEX = 0
HASH_NAME_A = 1
HASH_NAME_B = 2
HASH_FILE_KEY = 3

_SECTOR_SIZE_SHIFT = 3  # sector size = 512 << 3 = 4096, Blizzard's usual value


def _build_crypt_table() -> list[int]:
    table = [0] * 0x500
    seed = 0x00100001
    for index1 in range(0x100):
        index2 = index1
        for _ in range(5):
            seed = (seed * 125 + 3) % 0x2AAAAB
            temp1 = (seed & 0xFFFF) << 0x10
            seed = (seed * 125 + 3) % 0x2AAAAB
            temp2 = seed & 0xFFFF
            table[index2] = (temp1 | temp2) & MASK
            index2 += 0x100
    return table


_CRYPT_TABLE = _build_crypt_table()


def hash_string(name: str, hash_type: int) -> int:
    """StormLib string hash. Names are upper-cased and ``/`` becomes ``\\``."""
    seed1 = 0x7FED7FED
    seed2 = 0xEEEEEEEE
    for ch in name.upper().replace("/", "\\"):
        value = ord(ch)
        seed1 = _CRYPT_TABLE[(hash_type << 8) + value] ^ ((seed1 + seed2) & MASK)
        seed1 &= MASK
        seed2 = (value + seed1 + seed2 + (seed2 << 5) + 3) & MASK
    return seed1


def _crypt(data: bytes, key: int, *, encrypt: bool) -> bytes:
    """Encrypt/decrypt a block whose length is a multiple of 4 bytes."""
    if len(data) % 4 != 0:
        raise ValueError("crypt block length must be a multiple of 4")
    words = list(struct.unpack(f"<{len(data) // 4}I", data))
    key1 = key & MASK
    seed = 0xEEEEEEEE
    out: list[int] = []
    for word in words:
        seed = (seed + _CRYPT_TABLE[0x400 + (key1 & 0xFF)]) & MASK
        result = (word ^ ((key1 + seed) & MASK)) & MASK
        out.append(result)
        # seed update uses the *plaintext* word in both directions.
        plain = word if encrypt else result
        key1 = (((~key1 << 0x15) & MASK) + 0x11111111 | (key1 >> 0x0B)) & MASK
        seed = (plain + seed + (seed << 5) + 3) & MASK
    return struct.pack(f"<{len(out)}I", *out)


def encrypt_block(data: bytes, key: int) -> bytes:
    return _crypt(data, key, encrypt=True)


def decrypt_block(data: bytes, key: int) -> bytes:
    return _crypt(data, key, encrypt=False)


def _next_pow2(n: int) -> int:
    size = 1
    while size < n:
        size <<= 1
    return size


@dataclass
class _Entry:
    name: str
    data: bytes


class MpqBuilder:
    """Accumulate files and emit an uncompressed MPQ v1 archive."""

    def __init__(self, *, include_listfile: bool = True) -> None:
        self._entries: list[_Entry] = []
        self._include_listfile = include_listfile

    def add_file(self, name: str, data: bytes) -> None:
        self._entries.append(_Entry(name=name.replace("/", "\\"), data=data))

    def to_bytes(self) -> bytes:
        if not self._entries:
            raise ValueError("no files added")

        entries = list(self._entries)
        if self._include_listfile:
            # A "(listfile)" is optional for the WoW client but expected by MPQ editors.
            listing = "\r\n".join(e.name for e in entries) + "\r\n"
            entries.append(_Entry(name="(listfile)", data=listing.encode("ascii")))

        hash_size = _next_pow2(max(4, len(entries) * 2))

        # File data laid out right after the header.
        data_blob = bytearray()
        block_entries: list[tuple[int, int, int, int]] = []
        file_offsets: list[int] = []
        for entry in entries:
            file_offsets.append(HEADER.size + len(data_blob))
            block_entries.append((file_offsets[-1], len(entry.data), len(entry.data), _FILE_FLAGS))
            data_blob += entry.data

        # Hash table: place each file by hash(name, 0) & (size-1), linear-probe on collision.
        hash_table = [[HASH_ENTRY_EMPTY, HASH_ENTRY_EMPTY, 0, 0, HASH_ENTRY_EMPTY] for _ in range(hash_size)]
        for block_index, entry in enumerate(entries):
            start = hash_string(entry.name, HASH_TABLE_INDEX) & (hash_size - 1)
            name1 = hash_string(entry.name, HASH_NAME_A)
            name2 = hash_string(entry.name, HASH_NAME_B)
            slot = start
            while hash_table[slot][4] != HASH_ENTRY_EMPTY:
                slot = (slot + 1) & (hash_size - 1)
                if slot == start:
                    raise ValueError("hash table full")
            hash_table[slot] = [name1, name2, 0, 0, block_index]

        hash_bytes = b"".join(HASH_ENTRY.pack(*row) for row in hash_table)
        block_bytes = b"".join(BLOCK_ENTRY.pack(*row) for row in block_entries)

        hash_offset = HEADER.size + len(data_blob)
        block_offset = hash_offset + len(hash_bytes)
        archive_size = block_offset + len(block_bytes)

        hash_enc = encrypt_block(hash_bytes, hash_string("(hash table)", HASH_FILE_KEY))
        block_enc = encrypt_block(block_bytes, hash_string("(block table)", HASH_FILE_KEY))

        header = HEADER.pack(
            MPQ_MAGIC,
            HEADER.size,
            archive_size,
            0,  # format version
            _SECTOR_SIZE_SHIFT,
            hash_offset,
            block_offset,
            hash_size,
            len(block_entries),
        )
        return bytes(header + data_blob + hash_enc + block_enc)

    def write(self, path: str) -> None:
        with open(path, "wb") as fh:
            fh.write(self.to_bytes())


class MpqReader:
    """Read files back out of an uncompressed MPQ built by :class:`MpqBuilder`."""

    def __init__(self, data: bytes) -> None:
        self._data = data
        if data[:4] != MPQ_MAGIC:
            raise ValueError("not an MPQ archive")
        (_magic, _hdr, _arch, fmt, self._block_shift, hashpos, blockpos, hashn, blockn) = HEADER.unpack_from(data, 0)
        if fmt != 0:
            raise ValueError(f"unsupported MPQ format version {fmt}")
        hash_raw = decrypt_block(data[hashpos : hashpos + hashn * HASH_ENTRY.size], hash_string("(hash table)", 3))
        block_raw = decrypt_block(
            data[blockpos : blockpos + blockn * BLOCK_ENTRY.size], hash_string("(block table)", 3)
        )
        self._hash = [HASH_ENTRY.unpack_from(hash_raw, i * HASH_ENTRY.size) for i in range(hashn)]
        self._block = [BLOCK_ENTRY.unpack_from(block_raw, i * BLOCK_ENTRY.size) for i in range(blockn)]

    def read_file(self, name: str) -> bytes:
        name = name.replace("/", "\\")
        size = len(self._hash)
        start = hash_string(name, HASH_TABLE_INDEX) & (size - 1)
        name1 = hash_string(name, HASH_NAME_A)
        name2 = hash_string(name, HASH_NAME_B)
        slot = start
        for _ in range(size):
            entry = self._hash[slot]
            if entry[4] == HASH_ENTRY_EMPTY:
                break
            if entry[0] == name1 and entry[1] == name2 and entry[4] not in (HASH_ENTRY_EMPTY, HASH_ENTRY_DELETED):
                file_pos, comp_size, file_size, flags = self._block[entry[4]]
                if flags & (MPQ_FILE_COMPRESS | MPQ_FILE_IMPLODE):
                    raise ValueError("compressed files are not supported by this minimal reader")
                return self._data[file_pos : file_pos + file_size]
            slot = (slot + 1) & (size - 1)
        raise KeyError(name)
