"""One page, one day: Friday 4 December 2026.

This program delivers the picture kept beside it (entry.png) to the
grader's output folder. Before it writes anything it proves that the file
is the exact page this repository describes: a whole PNG, 1024 by 1024
pixels, under the one-mebibyte cap, with the expected SHA-256.

Python 3.13, standard library only, no network.

Local run:
    mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
"""

import hashlib
import os
import struct
import sys
import zlib

PAGE_DATE = "Friday 4 December 2026"
PAGE_NAME = "entry.png"
PAGE_SHA256 = "e778c47f75a98a27accb9238fbcfb529f9b40ddf11d024688cb4121b95e6fbc5"
PAGE_SIDE = 1024
PAGE_MAX_BYTES = 1024 * 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"

# What the page carries, kept here so a reader of the source knows the
# picture without opening it.
PAGE_SUMMARY = (
    "A newspaper-style page dated Friday 4 December 2026. "
    "Three lead stories: Bitcoin sinks below $50,000; India's RBI lifts "
    "its repo rate 50bp to 6.00%; a US F-16 goes down off Oman and a "
    "drone boat saves the pilot. Ten more illustrated stories: 23 "
    "migrants die off Tunisia; Lula and Milei clash at the Mercosur "
    "summit; John Bolton sentenced to six months; Sydney hits 41.7C; "
    "Russian missiles hit Kyiv; SpaceX launches Canada's CHORUS; chess "
    "Game 9 drawn; South Africa beat Bangladesh by 123 runs; Norris tops "
    "Abu Dhabi second practice; Gaza tent camps declared disaster zones. "
    "Twenty one-line briefs, a pin map, a UTC time strip, a numbers "
    "strip and a DATE CHECK box listing events of other days left out."
)


class PageRefused(Exception):
    """The picture on disk is not the page this entry promises."""


def read_page(folder):
    path = os.path.join(folder, PAGE_NAME)
    with open(path, "rb") as handle:
        return handle.read()


def png_chunks(blob):
    """Yield (kind, body) for every chunk, checking each CRC on the way."""
    if blob[:8] != PNG_MAGIC:
        raise PageRefused("not a PNG: wrong first eight bytes")
    cursor = 8
    while cursor < len(blob):
        if cursor + 8 > len(blob):
            raise PageRefused("chunk header cut short")
        size, kind = struct.unpack(">I4s", blob[cursor:cursor + 8])
        body_end = cursor + 8 + size
        if body_end + 4 > len(blob):
            raise PageRefused("chunk body cut short")
        body = blob[cursor + 8:body_end]
        (stated,) = struct.unpack(">I", blob[body_end:body_end + 4])
        if zlib.crc32(kind + body) & 0xFFFFFFFF != stated:
            raise PageRefused("bad CRC in chunk " + kind.decode("latin-1"))
        yield kind, body
        cursor = body_end + 4


def inspect(blob):
    """Raise PageRefused unless the bytes are the promised page."""
    if len(blob) > PAGE_MAX_BYTES:
        raise PageRefused("over the 1 MiB cap: %d bytes" % len(blob))
    kinds = []
    for kind, body in png_chunks(blob):
        if not kinds:
            if kind != b"IHDR":
                raise PageRefused("first chunk is not IHDR")
            width, height = struct.unpack(">II", body[:8])
            if (width, height) != (PAGE_SIDE, PAGE_SIDE):
                raise PageRefused("size is %dx%d" % (width, height))
        kinds.append(kind)
    if not kinds or kinds[-1] != b"IEND":
        raise PageRefused("no IEND at the end")
    if kinds.count(b"IHDR") != 1 or kinds.count(b"IEND") != 1:
        raise PageRefused("IHDR and IEND must each appear exactly once")
    if b"IDAT" not in kinds:
        raise PageRefused("no image data")
    digest = hashlib.sha256(blob).hexdigest()
    if digest != PAGE_SHA256:
        raise PageRefused("sha256 differs: " + digest)


def deliver(blob, folder):
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, PAGE_NAME)
    with open(target, "wb") as handle:
        handle.write(blob)
    return target


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        blob = read_page(here)
        inspect(blob)
    except (OSError, PageRefused) as problem:
        print("entry refused: %s" % problem, file=sys.stderr)
        return 1
    target = deliver(blob, out_dir)
    print("%s -> %s (%d bytes)" % (PAGE_DATE, target, len(blob)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
