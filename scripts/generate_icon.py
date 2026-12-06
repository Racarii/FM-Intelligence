"""Generate a crisp multi-resolution Windows .ico (16..256px) for FM27 Intelligence."""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def _encode_png(w: int, h: int, rgba: bytes) -> bytes:
    raw = bytearray()
    stride = w * 4
    for y in range(h):
        raw.append(0)
        raw.extend(rgba[y * stride : (y + 1) * stride])
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 9)
    return b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", idat) + _png_chunk(b"IEND", b"")


def _blend(dst: bytearray, idx: int, r: int, g: int, b: int, a: float) -> None:
    if a <= 0.0:
        return
    a = min(1.0, a)
    dr, dg, db, da = dst[idx], dst[idx + 1], dst[idx + 2], dst[idx + 3] / 255.0
    out_a = a + da * (1.0 - a)
    if out_a <= 1e-6:
        return
    dst[idx] = int(round((r * a + dr * da * (1.0 - a)) / out_a))
    dst[idx + 1] = int(round((g * a + dg * da * (1.0 - a)) / out_a))
    dst[idx + 2] = int(round((b * a + db * da * (1.0 - a)) / out_a))
    dst[idx + 3] = int(round(out_a * 255.0))


def _render_icon_rgba(size: int) -> bytes:
    buf = bytearray(size * size * 4)
    # 2x2 supersampling for crisp anti-aliased edges
    for py in range(size):
        for px in range(size):
            r_acc = g_acc = b_acc = a_acc = 0.0
            for sy in (0.25, 0.75):
                for sx in (0.25, 0.75):
                    u = (px + sx) / size  # 0..1
                    v = (py + sy) / size  # 0..1
                    # Rounded square background (#141729 -> #2091f6 subtle gradient)
                    rad = 0.22
                    dx = max(abs(u - 0.5) - (0.48 - rad), 0.0)
                    dy = max(abs(v - 0.5) - (0.48 - rad), 0.0)
                    dist_box = math.hypot(dx, dy) - rad
                    if dist_box <= 0.0:
                        # Termius deep blue-indigo rounded badge
                        t = max(0.0, min(1.0, (u * 0.45 + v * 0.55)))
                        br = int(20 + t * 18)
                        bg = int(26 + t * 24)
                        bb = int(52 + t * 40)
                        # Outer Termius blue border ring
                        if dist_box > -0.045:
                            br, bg, bb = 32, 145, 246
                        # Shield silhouette (matches sidebar SVG)
                        cx = abs(u - 0.5)
                        shield_w = 0.31 if v < 0.52 else max(0.0, 0.31 * (1.0 - ((v - 0.52) / 0.34) ** 1.35))
                        in_shield = (0.16 <= v <= 0.86) and (cx <= shield_w)
                        if in_shield:
                            # Soft blue fill + bright cyan-blue stroke
                            edge_d = min(shield_w - cx, v - 0.16, 0.86 - v)
                            if edge_d < 0.055:
                                br, bg, bb = 58, 170, 255
                            else:
                                br, bg, bb = 26, 72, 134
                        # Center tactical circle + green dot (Termius green #21b568)
                        d_center = math.hypot(u - 0.5, v - 0.49)
                        if 0.095 <= d_center <= 0.145:
                            br, bg, bb = 240, 246, 255
                        elif d_center < 0.065:
                            br, bg, bb = 33, 181, 104
                        r_acc += br
                        g_acc += bg
                        b_acc += bb
                        a_acc += 255.0
            idx = (py * size + px) * 4
            if a_acc > 0:
                buf[idx] = int(r_acc / 4)
                buf[idx + 1] = int(g_acc / 4)
                buf[idx + 2] = int(b_acc / 4)
                buf[idx + 3] = int(a_acc / 4)
    return bytes(buf)


def build_ico(out_path: Path) -> None:
    sizes = [16, 32, 48, 64, 128, 256]
    pngs = [_encode_png(s, s, _render_icon_rgba(s)) for s in sizes]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack("<HHH", 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries = bytearray()
    for s, data in zip(sizes, pngs):
        dim = 0 if s >= 256 else s
        entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    out_path.write_bytes(header + bytes(entries) + b"".join(pngs))


if __name__ == "__main__":
    target = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
    build_ico(target)
    print(f"Generated {target} ({target.stat().st_size} bytes)")
