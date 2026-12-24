"""Writer for SFF v2 sprite files (raw 8-bit indexed sprites)."""
import struct


class SffWriter:
    def __init__(self):
        self.palettes = []  # (group, item, [(r,g,b)])
        self.sprites = []   # (group, image, w, h, ax, ay, palidx, bytes)

    def add_palette(self, colors, group=1, item=None):
        item = len(self.palettes) + 1 if item is None else item
        cols = list(colors)[:256]
        self.palettes.append((group, item, cols))
        return len(self.palettes) - 1

    def add(self, group, image, pixels, ax, ay, palidx=0):
        h, w = pixels.shape
        self.sprites.append((group, image, w, h, ax, ay, palidx, pixels.tobytes()))

    def save(self, path):
        HDR = 512
        spr_off = HDR
        pal_off = spr_off + 28 * len(self.sprites)
        ldata_off = pal_off + 16 * len(self.palettes)
        ldata = bytearray()
        palh = bytearray()
        for group, item, cols in self.palettes:
            n = 256 if len(cols) > 16 else 16
            blob = bytearray()
            for i in range(n):
                r, g, b = cols[i] if i < len(cols) else (0, 0, 0)
                blob += bytes((r, g, b, 0 if i == 0 else 255))
            palh += struct.pack("<HHHHII", group, item, n, 0, len(ldata), len(blob))
            ldata += blob
        sprh = bytearray()
        for group, image, w, h, ax, ay, pi, data in self.sprites:
            # fmt 0 = raw, colour depth 8, flags 0 = data lives in ldata
            sprh += struct.pack("<HHHHhhHBBIIHH", group, image, w, h, ax, ay, 0, 0, 8,
                                len(ldata), len(data), pi, 0)
            ldata += data
        head = bytearray(HDR)
        head[0:12] = b"ElecbyteSpr\0"
        head[12:16] = bytes((0, 1, 0, 2))  # version 2.0.1.0
        struct.pack_into("<IIIIIIIIIIII", head, 0x1C,
                         0, 0, spr_off, len(self.sprites), pal_off, len(self.palettes),
                         ldata_off, len(ldata), ldata_off + len(ldata), 0, 0, 0)
        with open(path, "wb") as f:
            f.write(head + sprh + palh + ldata)
