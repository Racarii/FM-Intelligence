"""Fast O(1) reader for Football Manager 27 pre-save player career history (pl_hist_*.dat).

FM27 keeps pre-save league career history in the game's local database directory
(`shared/data/database/db/<ver>/<ver>_fm/pl_hist_{index,id,dt}.dat`) instead of
duplicating all 250 MB inside every `.fm` save file.

The files are standard unencrypted Zstandard Seekable Format archives:
  - `pl_hist_index.dat`: single zstd frame (at offset 12) holding u32 count followed by
    `count` sorted `(player_unique_id: u32, slot_index: u32)` pairs.
  - `pl_hist_id.dat`: seekable zstd frames (at offset 8) holding `(first_off: u32, last_off: u32)`
    byte offsets into `pl_hist_dt.dat` for each `slot_index`.
  - `pl_hist_dt.dat`: seekable zstd frames (at offset 8) holding a singly-linked list of
    44-byte career records per player (league apps, league goals, club unique_id, loan/youth
    flags, transfer fee in GBP, next record offset).
"""

from __future__ import annotations

import bisect
import os
import re
import struct
import sys
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any

if sys.version_info >= (3, 14):
    from compression import zstd
else:
    from backports import zstd

_SEEK_MAGIC = 0x8F92EAB1
_REC_SIZE = 44
_REC_STRUCT = struct.Struct("<HHBBBiiiiiB12sI")
_ABSENT_OFFSET = 0xFFFFFFFF


def _steam_library_roots() -> list[Path]:
    """Return candidate FM27 `shared/data/database/db` directories from common install locations."""
    roots: list[Path] = []
    env_dir = os.environ.get("FM27_DB_DIR")
    if env_dir:
        roots.append(Path(env_dir))

    steam_bases = [
        Path(r"C:\Program Files (x86)\Steam"),
        Path(r"C:\Program Files\Steam"),
        Path(r"D:\SteamLibrary"),
        Path(r"E:\SteamLibrary"),
        Path(r"F:\SteamLibrary"),
    ]
    # Also inspect Steam's libraryfolders.vdf if available
    for sb in list(steam_bases):
        vdf = sb / "steamapps" / "libraryfolders.vdf"
        if vdf.is_file():
            try:
                txt = vdf.read_text(encoding="utf-8", errors="ignore")
                for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                    p = Path(m.group(1).replace("\\\\", "\\"))
                    if p not in steam_bases:
                        steam_bases.append(p)
            except OSError:
                pass

    for sb in steam_bases:
        roots.append(sb / "steamapps" / "common" / "Football Manager 27" / "shared" / "data" / "database" / "db")

    # Xbox / Epic fallbacks
    roots.extend(
        [
            Path(r"C:\XboxGames\Football Manager 27\Content\shared\data\database\db"),
            Path(r"D:\XboxGames\Football Manager 27\Content\shared\data\database\db"),
            Path(r"C:\Program Files\Epic Games\FootballManager27\shared\data\database\db"),
            Path(r"D:\Epic Games\FootballManager27\shared\data\database\db"),
        ]
    )

    seen: set[str] = set()
    uniq: list[Path] = []
    for r in roots:
        k = str(r).lower()
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    return uniq


def _db_version_code(db_version: str | None) -> str | None:
    """Convert save db_version like '27.0.0+0' or '27.3.0+0' to folder code '2700' / '2730'."""
    if not db_version:
        return None
    m = re.match(r"(\d+)\.(\d+)\.(\d+)", db_version.strip())
    if not m:
        return None
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"{major}{minor}{patch}"


def find_pl_hist_dir(db_version: str | None = None) -> Path | None:
    """Locate the FM27 `<ver>_fm` directory containing `pl_hist_{index,id,dt}.dat`."""
    required = ("pl_hist_index.dat", "pl_hist_id.dat", "pl_hist_dt.dat")
    want_code = _db_version_code(db_version)

    def _has_files(d: Path) -> bool:
        return d.is_dir() and all((d / fn).is_file() for fn in required)

    for root in _steam_library_roots():
        if _has_files(root):
            return root
        if not root.is_dir():
            continue
        # 1. Exact version match (e.g. db/2700/2700_fm)
        if want_code:
            exact = root / want_code / f"{want_code}_fm"
            if _has_files(exact):
                return exact
        # 2. Best 27xx fallback, then any numeric db folder
        candidates: list[tuple[int, int, Path]] = []
        try:
            for child in root.iterdir():
                if not child.is_dir() or not child.name.isdigit():
                    continue
                ver_num = int(child.name)
                sub = child / f"{child.name}_fm"
                if _has_files(sub):
                    is_fm27 = 1 if 2700 <= ver_num < 2800 else 0
                    candidates.append((is_fm27, ver_num, sub))
        except OSError:
            continue
        if candidates:
            candidates.sort(reverse=True)
            return candidates[0][2]
    return None


class _ZstdSeekableReader:
    """Thread-safe random-access reader for Zstandard Seekable Format files."""

    def __init__(self, path: Path, data_start: int = 8, cache_frames: int = 256) -> None:
        self.path = path
        self.data_start = data_start
        self._lock = threading.Lock()
        self._cache: OrderedDict[int, bytes] = OrderedDict()
        self._cache_cap = cache_frames

        with open(path, "rb") as f:
            f.seek(-9, os.SEEK_END)
            num_frames, desc, magic = struct.unpack("<IBI", f.read(9))
            if magic != _SEEK_MAGIC:
                raise ValueError(f"Invalid Zstd seekable magic in {path.name}: {magic:#x}")
            has_checksum = bool(desc & 0x80)
            entry_size = 12 if has_checksum else 8
            table_bytes = num_frames * entry_size
            f.seek(-(9 + table_bytes), os.SEEK_END)
            raw_table = f.read(table_bytes)

        comp_offsets: list[int] = []
        comp_sizes: list[int] = []
        decomp_offsets: list[int] = []
        co = data_start
        do = 0
        fmt = "<III" if has_checksum else "<II"
        for i in range(num_frames):
            vals = struct.unpack_from(fmt, raw_table, i * entry_size)
            cs, ds = vals[0], vals[1]
            comp_offsets.append(co)
            comp_sizes.append(cs)
            decomp_offsets.append(do)
            co += cs
            do += ds

        self.comp_offsets = comp_offsets
        self.comp_sizes = comp_sizes
        self.decomp_offsets = decomp_offsets
        self.total_decomp = do
        self.num_frames = num_frames

    def _get_frame(self, frame_idx: int) -> bytes:
        with self._lock:
            cached = self._cache.get(frame_idx)
            if cached is not None:
                self._cache.move_to_end(frame_idx)
                return cached
        with open(self.path, "rb") as f:
            f.seek(self.comp_offsets[frame_idx])
            comp = f.read(self.comp_sizes[frame_idx])
        decomp = zstd.decompress(comp)
        with self._lock:
            self._cache[frame_idx] = decomp
            self._cache.move_to_end(frame_idx)
            while len(self._cache) > self._cache_cap:
                self._cache.popitem(last=False)
        return decomp

    def read_range(self, start: int, length: int) -> bytes:
        if length <= 0 or start < 0 or start >= self.total_decomp:
            return b""
        end = min(start + length, self.total_decomp)
        fi = bisect.bisect_right(self.decomp_offsets, start) - 1
        if fi < 0:
            return b""
        out = bytearray()
        while fi < self.num_frames and self.decomp_offsets[fi] < end:
            decomp = self._get_frame(fi)
            f_start = self.decomp_offsets[fi]
            s0 = max(0, start - f_start)
            s1 = min(len(decomp), end - f_start)
            out.extend(decomp[s0:s1])
            fi += 1
        return bytes(out)


class PreSaveHistoryReader:
    """Lookup FM27 pre-save league career records by `player.unique_id`."""

    def __init__(self, db_dir: Path) -> None:
        self.db_dir = db_dir
        idx_path = db_dir / "pl_hist_index.dat"
        with open(idx_path, "rb") as f:
            f.seek(12)
            idx_data = zstd.decompress(f.read())
        count = struct.unpack_from("<I", idx_data, 0)[0]
        if 4 + count * 8 != len(idx_data):
            raise ValueError(f"Unexpected pl_hist_index size: {len(idx_data)} vs {4 + count * 8}")
        self._idx_data = idx_data
        self._idx_count = count
        self._id_file = _ZstdSeekableReader(db_dir / "pl_hist_id.dat", data_start=8, cache_frames=64)
        self._dt_file = _ZstdSeekableReader(db_dir / "pl_hist_dt.dat", data_start=8, cache_frames=256)

    @classmethod
    def open_for_db_version(cls, db_version: str | None = None) -> PreSaveHistoryReader | None:
        db_dir = find_pl_hist_dir(db_version)
        if db_dir is None:
            return None
        try:
            return cls(db_dir)
        except Exception:
            return None

    def _lookup_slot(self, player_unique_id: int) -> int | None:
        lo = 0
        hi = self._idx_count - 1
        buf = self._idx_data
        while lo <= hi:
            mid = (lo + hi) // 2
            uid, slot = struct.unpack_from("<II", buf, 4 + mid * 8)
            if uid == player_unique_id:
                return slot
            if uid < player_unique_id:
                lo = mid + 1
            else:
                hi = mid - 1
        return None

    def get_player_records(self, player_unique_id: int | None) -> list[dict[str, Any]]:
        """Return chronological list of pre-save league season records for `player_unique_id`."""
        if not player_unique_id or player_unique_id <= 0:
            return []
        slot = self._lookup_slot(int(player_unique_id))
        if slot is None:
            return []
        pair = self._id_file.read_range(slot * 8, 8)
        if len(pair) != 8:
            return []
        first_off, _last_off = struct.unpack("<II", pair)
        if first_off == _ABSENT_OFFSET or first_off >= self._dt_file.total_decomp:
            return []

        records: list[dict[str, Any]] = []
        visited: set[int] = set()
        off = first_off
        while off != _ABSENT_OFFSET and off not in visited and len(records) < 80:
            visited.add(off)
            raw = self._dt_file.read_range(off, _REC_SIZE)
            if len(raw) != _REC_SIZE:
                break
            (
                year_start,
                year_end,
                flags,
                apps_raw,
                goals_raw,
                fee_gbp,
                club_uniq,
                _club_uniq2,
                comp_uniq,
                _comp_uniq2,
                order_in_year,
                _dates_raw,
                next_off,
            ) = _REC_STRUCT.unpack(raw)

            apps = None if apps_raw == 255 else int(apps_raw)
            goals = None if goals_raw == 255 else int(goals_raw)
            records.append(
                {
                    "season_year": int(year_start),
                    "year_end": int(year_end),
                    "order_in_year": int(order_in_year),
                    "club_unique_id": int(club_uniq),
                    "comp_unique_id": int(comp_uniq),
                    "is_loan": bool(flags & 0x01),
                    "is_youth": bool(flags & 0x02),
                    "league_apps": apps,
                    "league_goals": goals,
                    "fee_gbp": int(fee_gbp) if fee_gbp >= 0 else None,
                }
            )
            off = next_off
        return records
