"""A tiny legacy Excel (.xls, BIFF8 in an OLE2 compound file) built in memory for the tests (D-RS-XLS-01): no private file, no
writer library. make_xls({"Sheet": [[cell, ...], ...]}) -> bytes; a cell is a str, a float/int, a bool, None (empty), or
("date", serial) for a number in a date format."""

from __future__ import annotations

import struct


def _rec(rid: int, body: bytes) -> bytes:
    return struct.pack("<HH", rid, len(body)) + body


def _ustr(s: str, cch_bytes: int = 2) -> bytes:
    """XLUnicodeString (BIFF8), always stored as UTF-16LE (flag 1)."""
    return struct.pack("<H" if cch_bytes == 2 else "<B", len(s)) + b"\x01" + s.encode("utf-16-le")


def _bof(dt: int) -> bytes:
    return _rec(0x0809, struct.pack("<HHHHII", 0x0600, dt, 0x0DBB, 0x07CC, 0, 0x06))


def _xf(fmt: int, style: bool) -> bytes:
    # font 0, format fmt, type/protection (0xFFF5 for a style XF, 0x0001 cell XF parent 0), then alignment / borders / colors
    prot = 0xFFF5 if style else 0x0001
    return _rec(0x00E0, struct.pack("<HHHHHHIIH", 0, fmt, prot, 0x0020, 0, 0, 0, 0x20C0, 0))


def _sheet(rows: list[list]) -> bytes:
    nrows = len(rows)
    ncols = max((len(r) for r in rows), default=0)
    out = _bof(0x0010) + _rec(0x0200, struct.pack("<IIHHH", 0, nrows, 0, ncols, 0))
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v is None:
                continue
            if isinstance(v, tuple) and v[0] == "date":
                out += _rec(0x0203, struct.pack("<HHHd", r, c, 16, float(v[1])))
            elif isinstance(v, bool):
                out += _rec(0x0205, struct.pack("<HHHBB", r, c, 15, int(v), 0))
            elif isinstance(v, (int, float)):
                out += _rec(0x0203, struct.pack("<HHHd", r, c, 15, float(v)))
            else:
                out += _rec(0x0204, struct.pack("<HHH", r, c, 15) + _ustr(str(v)))
    return out + _rec(0x000A, b"")


def _workbook(sheets: dict[str, list[list]]) -> bytes:
    font = _rec(0x0031, struct.pack("<HHHHHBBBB", 200, 0, 0x7FFF, 400, 0, 0, 0, 0, 0) + _ustr("Arial", 1))
    xfs = b"".join(_xf(0, True) for _ in range(15)) + _xf(0, False) + _xf(14, False)  # 15: General cell; 16: date (fmt 14)
    head = _bof(0x0005) + _rec(0x0042, struct.pack("<H", 1200)) + font * 5 + xfs
    names = list(sheets)
    bodies = [_sheet(sheets[n]) for n in names]
    bound_len = sum(len(_rec(0x0085, struct.pack("<IBB", 0, 0, 0) + _ustr(n, 1))) for n in names)
    pos = len(head) + bound_len + len(_rec(0x000A, b""))
    bounds = b""
    for n, b in zip(names, bodies):
        bounds += _rec(0x0085, struct.pack("<IBB", pos, 0, 0) + _ustr(n, 1))
        pos += len(b)
    return head + bounds + _rec(0x000A, b"") + b"".join(bodies)


def _cfb(stream: bytes, name: str = "Workbook") -> bytes:
    """An OLE2 compound file (version 3, 512-byte sectors) holding one stream, padded to the 4096-byte mini-stream cutoff."""
    SECT, END, FREE, FATSECT, NOSTREAM = 512, 0xFFFFFFFE, 0xFFFFFFFF, 0xFFFFFFFD, 0xFFFFFFFF
    stream = stream + b"\x00" * (max(4096, -(-len(stream) // SECT) * SECT) - len(stream))
    n = len(stream) // SECT
    assert n + 2 <= 128
    fat = [FATSECT, END] + [3 + i for i in range(n - 1)] + [END]
    fat += [FREE] * (128 - len(fat))
    header = (
        b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
        + b"\x00" * 16
        + struct.pack("<HHHHH", 0x3E, 3, 0xFFFE, 9, 6)
        + b"\x00" * 6
        + struct.pack("<IIIIIIIII", 0, 1, 1, 0, 4096, END, 0, END, 0)
        + struct.pack("<I", 0)
        + struct.pack("<I", FREE) * 108
    )

    def entry(nm: str, typ: int, child: int, start: int, size: int) -> bytes:
        raw = (nm.encode("utf-16-le") + b"\x00\x00") if nm else b""
        return (
            raw.ljust(64, b"\x00")
            + struct.pack("<HBBIII", len(raw), typ, 1, NOSTREAM, NOSTREAM, child)
            + b"\x00" * 16
            + struct.pack("<I", 0)
            + b"\x00" * 16
            + struct.pack("<III", start, size, 0)
        )

    dirs = entry("Root Entry", 5, 1, END, 0) + entry(name, 2, NOSTREAM, 2, len(stream)) + entry("", 0, NOSTREAM, 0, 0) * 2
    return header + struct.pack("<128I", *fat) + dirs + stream


def make_xls(sheets: dict[str, list[list]]) -> bytes:
    return _cfb(_workbook(sheets))
