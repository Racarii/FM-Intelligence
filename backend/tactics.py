"""FM27 Tactic extraction from fmsave + built-in tactical presets & custom storage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Bit index -> FM position code (verified against FM27 fmsave tactics)
TACTIC_BIT_TO_POS: dict[int, str] = {
    0: "GK",
    1: "SW",
    2: "DR",
    3: "DL",
    4: "DC",
    5: "WBR",
    6: "WBL",
    7: "DM",
    8: "MR",
    9: "ML",
    10: "MC",
    11: "AMR",
    12: "AML",
    13: "AMC",
    14: "ST",
}

# Pitch coordinates (x: 0=left..100=right, y: 0=top/attack..100=bottom/GK)
BASE_COORDS: dict[str, tuple[float, float]] = {
    "GK": (50.0, 91.0),
    "SW": (50.0, 82.0),
    "DL": (14.0, 75.0),
    "DC": (50.0, 77.0),
    "DR": (86.0, 75.0),
    "WBL": (13.0, 62.0),
    "DM": (50.0, 63.0),
    "WBR": (87.0, 62.0),
    "ML": (14.0, 48.0),
    "MC": (50.0, 48.0),
    "MR": (86.0, 48.0),
    "AML": (16.0, 30.0),
    "AMC": (50.0, 31.0),
    "AMR": (84.0, 30.0),
    "ST": (50.0, 15.0),
}


def _side_from_mask(mask: int) -> str:
    """Decode FM column flags: 0x100000 = Left slot, 0x200000 = Right slot."""
    if mask & 0x100000:
        return "L"
    if mask & 0x200000:
        return "R"
    return "C"


def _pos_from_coded(coded_list: tuple[Any, ...]) -> str:
    if not coded_list:
        return "MC"
    raw = coded_list[0].raw
    return TACTIC_BIT_TO_POS.get(raw, "MC")


def _coords_for_pos(pos: str, side: str) -> tuple[float, float]:
    x, y = BASE_COORDS.get(pos, (50.0, 50.0))
    if pos in ("DC", "DM", "MC", "AMC", "ST"):
        if side == "L":
            x = 29.0 if pos == "DC" else 32.0
        elif side == "R":
            x = 71.0 if pos == "DC" else 68.0
    return x, y


def _infer_role_profile(
    ip_pos: str,
    ip_side: str,
    ip_role: str | None,
    oop_pos: str,
    oop_role: str | None,
    dc_count: int,
    tactic_name: str,
) -> str:
    """Map an extracted FM27 slot (IP + OOP positions & roles) to a scoring Role Profile."""
    role_l = (ip_role or "").lower()
    oop_l = (oop_role or "").lower()
    tname_l = tactic_name.lower()

    if ip_pos == "GK":
        if "ball-playing" in role_l:
            return "BPGK"
        if "no-nonsense" in role_l:
            return "NNGK"
        return "GK"

    if ip_pos == "DC":
        if "ball-playing" in role_l:
            return "BPD"
        if "advanced" in role_l:
            return "ACB"
        if "no-nonsense" in role_l:
            return "NCB"
        if dc_count >= 3 and ip_side in ("L", "R"):
            return "OCB"
        if dc_count >= 3 and ip_side == "C":
            return "BPD"
        return "CB"

    if ip_pos in ("DL", "DR", "WBL", "WBR"):
        if "inverted" in role_l:
            return "IWB"
        if "playmaking" in role_l:
            return "PWB"
        if "advanced" in role_l:
            return "AWB"
        if "wing-back" in role_l or ip_pos in ("WBL", "WBR"):
            return "WB"
        return "FB"

    if ip_pos in ("ML", "MR"):
        if oop_pos in ("DL", "DR", "WBL", "WBR") or "full-back" in oop_l:
            return "W_HYBRID"
        return "W_ATT"

    if ip_pos == "DM":
        if "playmaker" in role_l:
            return "DLP"
        if "anchor" in role_l:
            return "ANC"
        if "ball-winning" in role_l:
            return "BWM"
        if "box-to-box" in role_l or "bbm" in tname_l:
            return "BBM"
        return "DM"

    if ip_pos == "MC":
        if "playmaker" in role_l:
            return "MPM"
        if "box-to-box" in role_l:
            return "BBM"
        if "wide" in role_l:
            return "WCM"
        if "ball-winning" in role_l:
            return "BWM"
        return "CM"

    if ip_pos in ("AML", "AMR"):
        if "inside forward" in role_l:
            return "IF"
        if "inverted" in role_l:
            return "IW"
        if "wide forward" in role_l:
            return "WF"
        return "W_ATT"

    if ip_pos == "AMC":
        if "playmaker" in role_l:
            return "AP"
        if "shadow" in role_l:
            return "SS"
        return "AM"

    if ip_pos == "ST":
        if "channel" in role_l:
            return "ChF"
        if "poacher" in role_l:
            return "POA"
        if "target" in role_l:
            return "TF"
        if "deep-lying" in role_l:
            return "DLF"
        return "CF"

    return "CM"


def _compute_formation_label(slots: list[dict[str, Any]], phase: str = "ip") -> str:
    key = "ip_pos" if phase == "ip" else "oop_pos"
    def_n = sum(1 for s in slots if s[key] in ("DL", "DC", "DR", "SW"))
    dm_n = sum(1 for s in slots if s[key] in ("DM", "WBL", "WBR"))
    mid_n = sum(1 for s in slots if s[key] in ("ML", "MC", "MR"))
    am_n = sum(1 for s in slots if s[key] in ("AML", "AMC", "AMR"))
    st_n = sum(1 for s in slots if s[key] == "ST")
    parts = [str(n) for n in (def_n, dm_n, mid_n, am_n, st_n) if n > 0]
    return "-".join(parts)


def convert_fmsave_tactic(tactic: Any) -> dict[str, Any]:
    """Convert an `fmsave.models.tactics.Tactic` into our normalized tactic dict."""
    raw_slots = list(tactic.slots)
    dc_count = sum(1 for s in raw_slots if _pos_from_coded(s.in_possession_positions) == "DC")

    # Detect paired central slots without explicit mask side flags (fallback spreading)
    slots: list[dict[str, Any]] = []
    for s in raw_slots:
        ip_pos = _pos_from_coded(s.in_possession_positions)
        ip_side = _side_from_mask(s.in_possession_mask)
        oop_idx = s.out_of_possession_position_index
        oop_slot = (
            raw_slots[oop_idx]
            if oop_idx is not None and 0 <= oop_idx < len(raw_slots)
            else s
        )
        oop_pos = _pos_from_coded(oop_slot.out_of_possession_positions)
        oop_side = _side_from_mask(oop_slot.out_of_possession_mask)

        role_profile = _infer_role_profile(
            ip_pos,
            ip_side,
            s.in_possession_role,
            oop_pos,
            oop_slot.out_of_possession_role,
            dc_count,
            tactic.name,
        )

        side_suffix = f" ({ip_side})" if ip_pos in ("DC", "DM", "MC", "AMC", "ST") and ip_side != "C" else ""
        slot_label = f"{ip_pos}{side_suffix}"
        if oop_pos != ip_pos:
            slot_label = f"{slot_label} / {oop_pos}"

        ip_x, ip_y = _coords_for_pos(ip_pos, ip_side)
        oop_x, oop_y = _coords_for_pos(oop_pos, oop_side)

        slots.append(
            {
                "number": s.number,
                "slot_label": slot_label,
                "ip_pos": ip_pos,
                "ip_side": ip_side,
                "ip_role": s.in_possession_role or role_profile,
                "oop_pos": oop_pos,
                "oop_side": oop_side,
                "oop_role": oop_slot.out_of_possession_role or oop_pos,
                "role_profile": role_profile,
                "ip_x": ip_x,
                "ip_y": ip_y,
                "oop_x": oop_x,
                "oop_y": oop_y,
            }
        )

    # Spread overlapping coordinates if multiple slots share same (x, y)
    _spread_overlapping_coords(slots, "ip_x", "ip_y")
    _spread_overlapping_coords(slots, "oop_x", "oop_y")

    ip_form = _compute_formation_label(slots, "ip")
    oop_form = _compute_formation_label(slots, "oop")

    return {
        "id": f"save_{tactic.index}",
        "source": "save",
        "name": tactic.name.strip() or f"Tactic #{tactic.index + 1}",
        "style": tactic.style_name,
        "mentality": tactic.mentality.label.name.replace("_", " ").title(),
        "formation_ip": ip_form,
        "formation_oop": oop_form,
        "slots": slots,
    }


def _spread_overlapping_coords(slots: list[dict[str, Any]], xk: str, yk: str) -> None:
    """Distribute slots cleanly within each horizontal pitch band so cards never overlap."""
    outfield = [s for s in slots if s.get("ip_pos" if xk == "ip_x" else "oop_pos") != "GK"]
    if not outfield:
        return
    # Group outfield slots into horizontal bands (within 7% vertical distance)
    ordered = sorted(outfield, key=lambda s: (s[yk], s[xk], s.get("number", 0)))
    bands: list[list[dict[str, Any]]] = []
    for s in ordered:
        if bands and abs(s[yk] - bands[-1][0][yk]) <= 7.0:
            bands[-1].append(s)
        else:
            bands.append([s])

    for members in bands:
        members.sort(key=lambda s: (s[xk], s.get("number", 0)))
        n = len(members)
        if n == 1:
            continue
        avg_y = sum(m[yk] for m in members) / n
        if n == 2:
            x0, x1 = members[0][xk], members[1][xk]
            if x0 <= 20.0 and x1 >= 80.0:
                members[0][xk], members[1][xk] = 14.0, 86.0
            elif abs(x1 - x0) < 30.0:
                mid = (x0 + x1) / 2.0
                if abs(mid - 50.0) <= 12.0:
                    members[0][xk], members[1][xk] = 32.0, 68.0
                else:
                    members[0][xk] = max(14.0, mid - 16.0)
                    members[1][xk] = min(86.0, mid + 16.0)
        elif n == 3:
            xs = (17.5, 50.0, 82.5)
            for m, nx in zip(members, xs):
                m[xk] = nx
                m[yk] = round(avg_y, 1)
        elif n == 4:
            # 4-man line (e.g. DL, DC, DC, DR or flat 4 midfield): even X + slight wingback arch
            xs = (12.5, 37.5, 62.5, 87.5)
            ys = (avg_y - 3.5, avg_y + 2.2, avg_y + 2.2, avg_y - 3.5)
            for m, nx, ny in zip(members, xs, ys):
                m[xk] = nx
                m[yk] = round(max(10.0, min(85.0, ny)), 1)
        else:
            # 5-man line (e.g. 5-back OOP): arched wingbacks + evenly spaced inner 3
            if n == 5:
                xs = (12.0, 22.0, 50.0, 78.0, 88.0)
                ys = (avg_y - 6.0, avg_y + 2.8, avg_y + 2.8, avg_y + 2.8, avg_y - 6.0)
                for m, nx, ny in zip(members, xs, ys):
                    m[xk] = nx
                    m[yk] = round(max(10.0, min(85.0, ny)), 1)
            else:
                step = 76.0 / max(1, n - 1)
                for i, m in enumerate(members):
                    m[xk] = round(12.0 + i * step, 1)
                    m[yk] = round(avg_y + (-3.0 if i % 2 == 0 else 3.0), 1)


def _make_slot(
    number: int,
    ip_pos: str,
    role_profile: str,
    ip_side: str = "C",
    oop_pos: str | None = None,
    oop_side: str | None = None,
    ip_role: str | None = None,
    oop_role: str | None = None,
) -> dict[str, Any]:
    oop_p = oop_pos or ip_pos
    oop_s = oop_side or ip_side
    side_suffix = f" ({ip_side})" if ip_pos in ("DC", "DM", "MC", "AMC", "ST") and ip_side != "C" else ""
    slot_label = f"{ip_pos}{side_suffix}"
    if oop_p != ip_pos:
        slot_label = f"{slot_label} / {oop_p}"
    ip_x, ip_y = _coords_for_pos(ip_pos, ip_side)
    oop_x, oop_y = _coords_for_pos(oop_p, oop_s)
    return {
        "number": number,
        "slot_label": slot_label,
        "ip_pos": ip_pos,
        "ip_side": ip_side,
        "ip_role": ip_role or role_profile,
        "oop_pos": oop_p,
        "oop_side": oop_s,
        "oop_role": oop_role or oop_p,
        "role_profile": role_profile,
        "ip_x": ip_x,
        "ip_y": ip_y,
        "oop_x": oop_x,
        "oop_y": oop_y,
    }


def _preset(pid: str, name: str, mentality: str, slots: list[dict[str, Any]]) -> dict[str, Any]:
    _spread_overlapping_coords(slots, "ip_x", "ip_y")
    _spread_overlapping_coords(slots, "oop_x", "oop_y")
    return {
        "id": pid,
        "source": "preset",
        "name": name,
        "style": "Preset",
        "mentality": mentality,
        "formation_ip": _compute_formation_label(slots, "ip"),
        "formation_oop": _compute_formation_label(slots, "oop"),
        "slots": slots,
    }


BUILTIN_PRESETS: list[dict[str, Any]] = [
    _preset(
        "preset_trinity_3133",
        "Trinity 3-1-3-3 v1.5 (FM-Arena Study)",
        "Attacking",
        [
            _make_slot(0, "GK", "GK", ip_role="Ball-Playing GK", oop_role="Sweeper Keeper"),
            _make_slot(1, "DC", "OCB", "L", ip_role="Overlapping CB", oop_role="Centre-Back"),
            _make_slot(2, "DC", "BPD", "C", ip_role="Ball-Playing CB", oop_role="Centre-Back"),
            _make_slot(3, "DC", "OCB", "R", ip_role="Overlapping CB", oop_role="Centre-Back"),
            _make_slot(4, "DM", "DM", "C", ip_role="Defensive Midfielder", oop_role="Defensive Midfielder"),
            _make_slot(5, "ML", "W_HYBRID", "C", oop_pos="DL", ip_role="Winger", oop_role="Full-Back"),
            _make_slot(6, "MC", "CM", "C", oop_pos="DM", ip_role="Channel Midfielder", oop_role="Defensive Midfielder"),
            _make_slot(7, "MR", "W_HYBRID", "C", oop_pos="DR", ip_role="Winger", oop_role="Full-Back"),
            _make_slot(8, "ST", "CF", "L", oop_pos="AMC", oop_side="L", ip_role="Centre Forward", oop_role="Attacking Midfielder"),
            _make_slot(9, "ST", "CF", "C", oop_pos="AMC", oop_side="C", ip_role="Centre Forward", oop_role="Attacking Midfielder"),
            _make_slot(10, "ST", "ChF", "R", oop_pos="AMC", oop_side="R", ip_role="Channel Forward", oop_role="Attacking Midfielder"),
        ],
    ),
    _preset(
        "preset_4231_highpress",
        "4-2-3-1 High Press (2 DM / WB)",
        "Attacking",
        [
            _make_slot(0, "GK", "GK", ip_role="Ball-Playing GK", oop_role="Sweeper Keeper"),
            _make_slot(1, "DL", "FB", ip_role="Wing-Back", oop_role="Full-Back"),
            _make_slot(2, "DC", "BPD", "L", ip_role="Ball-Playing CB", oop_role="Centre-Back"),
            _make_slot(3, "DC", "CB", "R", ip_role="Centre-Back", oop_role="Centre-Back"),
            _make_slot(4, "DR", "FB", ip_role="Wing-Back", oop_role="Full-Back"),
            _make_slot(5, "DM", "BBM", "L", ip_role="Box-to-Box Midfielder", oop_role="Defensive Midfielder"),
            _make_slot(6, "DM", "DM", "R", ip_role="Defensive Midfielder", oop_role="Defensive Midfielder"),
            _make_slot(7, "AML", "W_ATT", oop_pos="ML", ip_role="Inside Forward", oop_role="Wide Midfielder"),
            _make_slot(8, "AMC", "AM", ip_role="Attacking Midfielder", oop_role="Attacking Midfielder"),
            _make_slot(9, "AMR", "W_ATT", oop_pos="MR", ip_role="Inverted Winger", oop_role="Wide Midfielder"),
            _make_slot(10, "ST", "CF", ip_role="Centre Forward", oop_role="Centre Forward"),
        ],
    ),
    _preset(
        "preset_424_stormbringer",
        "4-2-4 Attacking (BBM + IW)",
        "Attacking",
        [
            _make_slot(0, "GK", "GK"),
            _make_slot(1, "DL", "FB"),
            _make_slot(2, "DC", "BPD", "L"),
            _make_slot(3, "DC", "CB", "R"),
            _make_slot(4, "DR", "FB"),
            _make_slot(5, "DM", "BBM", "L"),
            _make_slot(6, "DM", "DM", "R"),
            _make_slot(7, "AML", "W_ATT"),
            _make_slot(8, "AMR", "W_ATT"),
            _make_slot(9, "ST", "CF", "L"),
            _make_slot(10, "ST", "ChF", "R"),
        ],
    ),
    _preset(
        "preset_442_warrior",
        "4-4-2 Direct Meta",
        "Attacking",
        [
            _make_slot(0, "GK", "GK"),
            _make_slot(1, "DL", "FB"),
            _make_slot(2, "DC", "CB", "L"),
            _make_slot(3, "DC", "CB", "R"),
            _make_slot(4, "DR", "FB"),
            _make_slot(5, "ML", "W_HYBRID", oop_pos="ML"),
            _make_slot(6, "MC", "BBM", "L"),
            _make_slot(7, "MC", "DM", "R"),
            _make_slot(8, "MR", "W_HYBRID", oop_pos="MR"),
            _make_slot(9, "ST", "CF", "L"),
            _make_slot(10, "ST", "ChF", "R"),
        ],
    ),
    _preset(
        "preset_3421_counter",
        "3-4-2-1 Counter Surge",
        "Positive",
        [
            _make_slot(0, "GK", "GK"),
            _make_slot(1, "DC", "OCB", "L"),
            _make_slot(2, "DC", "BPD", "C"),
            _make_slot(3, "DC", "OCB", "R"),
            _make_slot(4, "WBL", "FB", oop_pos="DL"),
            _make_slot(5, "DM", "DM", "L"),
            _make_slot(6, "DM", "BBM", "R"),
            _make_slot(7, "WBR", "FB", oop_pos="DR"),
            _make_slot(8, "AMC", "AM", "L"),
            _make_slot(9, "AMC", "AM", "R"),
            _make_slot(10, "ST", "CF"),
        ],
    ),
]


def load_custom_tactics(storage_path: Path) -> list[dict[str, Any]]:
    if not storage_path.exists():
        return []
    try:
        data = json.loads(storage_path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_custom_tactic(storage_path: Path, tactic: dict[str, Any]) -> list[dict[str, Any]]:
    existing = load_custom_tactics(storage_path)
    tid = tactic.get("id") or f"custom_{len(existing) + 1}"
    tactic = dict(tactic)
    tactic["id"] = tid
    tactic["source"] = "custom"
    # Recompute coords & formations
    for s in tactic.get("slots", []):
        ip_x, ip_y = _coords_for_pos(s["ip_pos"], s.get("ip_side", "C"))
        oop_x, oop_y = _coords_for_pos(s.get("oop_pos", s["ip_pos"]), s.get("oop_side", s.get("ip_side", "C")))
        s["ip_x"], s["ip_y"] = ip_x, ip_y
        s["oop_x"], s["oop_y"] = oop_x, oop_y
    _spread_overlapping_coords(tactic.get("slots", []), "ip_x", "ip_y")
    _spread_overlapping_coords(tactic.get("slots", []), "oop_x", "oop_y")
    tactic["formation_ip"] = _compute_formation_label(tactic.get("slots", []), "ip")
    tactic["formation_oop"] = _compute_formation_label(tactic.get("slots", []), "oop")

    existing = [t for t in existing if t.get("id") != tid]
    existing.append(tactic)
    storage_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    return existing


def describe_tactic_style(tactic: dict[str, Any]) -> dict[str, Any]:
    """Generate a cohesive tactical style & inter-line interaction analysis from the tactic's roles and IP->OOP shape."""
    slots = tactic.get("slots") or []
    f_ip = tactic.get("formation_ip") or "-"
    f_oop = tactic.get("formation_oop") or f_ip
    mentality = tactic.get("mentality") or ""

    role_counts: dict[str, int] = {}
    ip_pos_counts: dict[str, int] = {}
    oop_pos_counts: dict[str, int] = {}
    shifts: list[str] = []

    pos_ru = {
        "GK": "ВР", "SW": "ЛБ", "DC": "ЗЦ", "DL": "ЗЛ", "DR": "ЗП",
        "WBL": "КЗЛ", "WBR": "КЗП", "DM": "ОП", "ML": "ПЛ", "MC": "ПЦ",
        "MR": "ПП", "AML": "АПЛ", "AMC": "АПЦ", "AMR": "АПП", "ST": "НП", "STC": "НП",
    }

    for s in slots:
        r = s.get("role_profile", "CM")
        role_counts[r] = role_counts.get(r, 0) + 1
        ip = s.get("ip_pos", "")
        oop = s.get("oop_pos", ip)
        ip_pos_counts[ip] = ip_pos_counts.get(ip, 0) + 1
        oop_pos_counts[oop] = oop_pos_counts.get(oop, 0) + 1
        if oop and oop != ip:
            shifts.append(f"{pos_ru.get(ip, ip)}→{pos_ru.get(oop, oop)}")

    def cnt(*keys: str) -> int:
        return sum(role_counts.get(k, 0) for k in keys)

    n_cb = ip_pos_counts.get("DC", 0)
    n_st = ip_pos_counts.get("ST", 0) + ip_pos_counts.get("STC", 0)
    n_dm = ip_pos_counts.get("DM", 0)
    n_mc = ip_pos_counts.get("MC", 0)
    n_amc = ip_pos_counts.get("AMC", 0)
    n_wingers = sum(ip_pos_counts.get(p, 0) for p in ("AML", "AMR"))
    n_wide_mid = sum(ip_pos_counts.get(p, 0) for p in ("ML", "MR"))
    n_wb = sum(ip_pos_counts.get(p, 0) for p in ("WBL", "WBR"))
    n_fb = sum(ip_pos_counts.get(p, 0) for p in ("DL", "DR"))
    n_oop_def = sum(oop_pos_counts.get(p, 0) for p in ("DC", "DL", "DR", "WBL", "WBR"))

    has_bpgk = cnt("BPGK") > 0
    has_nngk = cnt("NNGK") > 0
    has_bpd = cnt("BPD", "ACB") > 0
    has_ocb = cnt("OCB") > 0
    has_ncb = cnt("NCB") > 0
    has_hybrid_wide = cnt("W_HYBRID") > 0
    has_att_wb = cnt("WB", "AWB", "PWB") > 0
    has_iwb = cnt("IWB") > 0
    has_playmaker = cnt("DLP", "AP", "MPM", "PWB") > 0
    has_bbm = cnt("BBM") > 0
    has_dm_anchor = cnt("DM", "ANC", "BWM") > 0
    has_chf = cnt("ChF") > 0
    has_cf_poa = cnt("CF", "POA") > 0
    has_tf_dlf = cnt("TF", "DLF") > 0
    has_inside_wing = cnt("IF", "IW", "WF") > 0
    has_wide_wing = cnt("W_ATT") > 0
    has_am = cnt("AM", "AP", "SS") > 0

    badges: list[str] = []
    if f_ip != f_oop:
        badges.append(f"Трансформация {f_ip} → {f_oop}")
    else:
        badges.append(f"База {f_ip}")

    if n_st >= 3:
        badges.append("Тройка форвардов / перегруз штрафной")
    elif n_st == 2:
        badges.append("Связка 2 нападающих")
    elif n_st == 1 and (n_wingers >= 2 or n_amc >= 1):
        badges.append("Атака через полуфланги и вингеров")

    if has_bpgk or has_bpd:
        badges.append("Билд-ап низом")
    if has_hybrid_wide:
        badges.append("Гибридные фланги (атака ↔ оборона)")
    elif has_att_wb:
        badges.append("Активные вингбэки")
    elif has_iwb:
        badges.append("Инвертированные фланги в центр")
    if has_playmaker:
        badges.append("Контроль через плеймейкера")
    elif has_bbm or n_st >= 3:
        badges.append("Высокий темп и вертикальность")

    # Archetype title
    if n_cb >= 3 and n_st >= 3:
        title = f"Агрессивная вертикальная {f_ip} с перегрузом штрафной"
    elif n_cb >= 3 and has_att_wb:
        title = f"Широкая {f_ip} с латералями и контролем флангов"
    elif n_st == 1 and n_wingers >= 2 and n_amc >= 1:
        title = f"Комбинационная {f_ip} с мобильной тройкой под форвардом"
    elif n_st >= 2 and n_wingers >= 2:
        title = f"Ультра-атакующая {f_ip} с давлением на все зоны обороны"
    elif n_st == 2 and n_wide_mid >= 2:
        title = f"Динамичная {f_ip} с быстрыми переходами и прострелами"
    else:
        title = f"Сбалансированная {f_ip} (без мяча {f_oop})"

    if f_ip != f_oop and n_oop_def >= 5:
        title += f" (в обороне {f_oop})"

    # Summary paragraph
    summary_parts: list[str] = []
    if n_cb >= 3:
        summary_parts.append(
            f"Команда строит игру от тройки центральных защитников ({f_ip} с мячом), что даёт численное преимущество в первой фазе розыгрыша и надёжную подстраховку при быстрых атаках."
        )
    else:
        summary_parts.append(
            f"Классическая структура с четвёркой обороны ({f_ip} с мячом) позволяет равномерно закрывать всю ширину поля и поддерживать высокий ритм атак."
        )

    if n_st >= 3:
        summary_parts.append(
            "Тройка нападающих впереди сковывает всю линию защиты соперника и создаёт постоянный перегруз в штрафной под низкие прострелы и передачи в разрез."
        )
    elif n_amc >= 1 and n_wingers >= 2:
        summary_parts.append(
            "Основная острота рождается за счёт треугольников между крайними защитниками, вингерами и «десяткой», которые растягивают опорную зону соперника."
        )
    elif n_st == 2:
        summary_parts.append(
            "Два форварда постоянно нагружают обоих центральных защитников соперника, вынуждая их ошибаться при открываниях за спину и подборах."
        )

    if f_ip != f_oop:
        unique_shifts = []
        for sh in shifts:
            if sh not in unique_shifts:
                unique_shifts.append(sh)
        summary_parts.append(
            f"При потере мяча схема гибко перестраивается в {f_oop} ({', '.join(unique_shifts[:4])}), закрывая опасные зоны без потери компактности."
        )

    # In-possession build-up description
    ip_lines: list[str] = []
    if has_bpgk and has_bpd:
        ip_lines.append("Начало атаки идёт коротко через играющего ногами вратаря (ВР-П) и созидающих ЦЗ (СЗ/ПЦЗ), которые выманивают прессинг и режут первую линию пасом.")
    elif has_bpd:
        ip_lines.append("Выход из обороны строится через созидающего ЦЗ (СЗ/ПЦЗ), способного доставлять мяч в полуфланги и между линиями.")
    elif has_nngk or has_ncb:
        ip_lines.append("Оборона играет максимально просто и надёжно, быстро переводя мяч вперёд без лишнего риска у своей штрафной.")
    else:
        ip_lines.append("Розыгрыш сбалансированный: защитники надёжно доводят мяч до опорной зоны или на фланги.")

    if has_hybrid_wide:
        ip_lines.append("Всю бровку закрывают гибридные фланговые игроки (ГФ) - они растягивают блок соперника и снабжают штрафную прострелами и навесами.")
    elif has_att_wb:
        ip_lines.append("Вингбэки (ФЗ/АФЗ/СФЗ) поднимаются высоко по бровкам, обеспечивая ширину атаки и создавая численное преимущество 2-в-1 на краях.")
    elif has_iwb:
        ip_lines.append("Инвертированные вингбэки (ИФЗ) смещаются в опорную зону, создавая перегруз в центре и освобождая фланги вингерам.")
    elif n_fb >= 2:
        ip_lines.append("Крайние защитники (КЗ) подключаются по эпизоду, поддерживая вингеров и сохраняя баланс на случай контратаки.")

    # Out-of-possession description
    if n_oop_def >= 5:
        oop_text = f"Без мяча команда садится в компактный блок с пятёркой сзади ({f_oop}): фланги опускаются в линию обороны, закрывая кроссы и забегания, а верхняя линия давит на розыгрыш соперника."
    elif n_dm >= 2:
        oop_text = f"В обороне ({f_oop}) двойная опорная зона плотно перекрывает центральный коридор, вытесняя соперника на фланги и запуская быстрые переходы после отбора."
    elif n_dm == 1:
        oop_text = f"В фазе без мяча ({f_oop}) ключевую роль играет опорный полузащитник, страхующий зону перед защитой, пока атакующие игроки прессингуют защитников соперника."
    else:
        oop_text = f"Без мяча ({f_oop}) команда защищается за счёт высокой компактности между линиями и активного отбора в средней трети."

    # Concrete inter-player interactions based on actual role pairs
    interactions: list[str] = []
    if has_ocb and (has_hybrid_wide or has_att_wb):
        wide_lbl = "ГФ" if has_hybrid_wide else "ФЗ/АФЗ"
        interactions.append(
            f"Фланговые ЦЗ (ФЦЗ) ↔ Крайние ({wide_lbl}): пока фланги уходят высоко в атаку, ФЦЗ смещаются шире и страхуют свободные коридоры за их спинами, а при позиционной атаке поддерживают край передачами в полуфланг."
        )
    if has_bpgk and has_bpd:
        interactions.append(
            "Вратарь (ВР-П) ↔ Созидающий ЦЗ (СЗ): формируют лишнего игрока в розыгрыше, позволяя выходить из-под прессинга через центр и сразу переводить мяч на свободный фланг."
        )
    if has_cf_poa and has_chf:
        interactions.append(
            "Центрфорвард (ЦФ) ↔ Форвард в коридоры (КФ): КФ уходит в полуфланг и вытягивает за собой ЦЗ соперника, открывая центральную зону и дальнюю штангу для рывков ЦФ."
        )
    elif has_tf_dlf and (has_cf_poa or has_inside_wing or cnt("SS") > 0):
        interactions.append(
            "Таргетмен / Оттянутый форвард (ТМ/ОФ) ↔ Завершители: принимает мяч спиной к воротам или опускается в глубину, сбрасывая мяч на рывки партнёров за спины защитников."
        )
    if has_dm_anchor and (cnt("CM", "BBM", "MPM", "WCM") > 0):
        mid_lbl = "БТБ" if has_bbm else "ЦП"
        interactions.append(
            f"Опорник (ОП/ЯОП) ↔ Центр поля ({mid_lbl}): опорник держит позицию и гасит контратаки, давая партнёру свободу для подключений вторым темпом и давления на штрафную."
        )
    if has_bbm and n_dm >= 2:
        interactions.append(
            "Пара опорных / БТБ: работают «качелями» - когда один уходит вперёд поддерживать атаку или прессинг, второй страхует центр и подбирает отскоки."
        )
    if has_am and (has_cf_poa or has_tf_dlf or has_chf):
        interactions.append(
            "Атакующий полузащитник (АП/ВПЛ/ТФ) ↔ Форвард: работает в карманах между линиями обороны и полузащиты соперника, либо отдавая последний пас в разрез, либо врываясь в штрафную вслед за нападающим."
        )
    if (has_wide_wing or has_inside_wing) and (has_att_wb or n_fb >= 2 or has_iwb):
        if has_inside_wing and (has_att_wb or n_fb >= 2):
            interactions.append(
                "Инсайд (ИНС/ИКП) ↔ Защитник на фланге: вингер смещается в центр под удар, освобождая бровку для скоростного забегания защитника."
            )
        elif has_wide_wing and has_iwb:
            interactions.append(
                "Вингер (КП) ↔ Инвертированный вингбэк (ИФЗ): вингер держит максимальную ширину 1-в-1, пока ИФЗ смещается в полуфланг для подстраховки и контроля мяча."
            )
        else:
            interactions.append(
                "Фланговая связка (Защитник ↔ Вингер): создают двойное давление на краю поля, комбинируя забегания по бровке и смещения в штрафную."
            )
    if not interactions:
        interactions.append(
            "Линии работают компактно: защитники обеспечивают надёжный тыл, полузащита связывает фазы, а группа атаки нагружает штрафную за счёт движения без мяча."
        )

    # Tactical risks / watch-outs
    risks: list[str] = []
    if has_hybrid_wide:
        risks.append("Высокая беговая нагрузка на гибридные фланги (ГФ): нужны сильные Выносливость, Скорость и Природные данные, иначе к концовке матча края начнут проседать.")
    elif has_att_wb and n_cb == 2:
        risks.append("При одновременном подключении обоих вингбэков за их спинами остаются зоны под быстрые контратаки - критична скорость ЦЗ и дисциплина опорников.")
    if n_cb >= 3 and n_dm <= 1 and n_mc <= 1:
        risks.append("В центре поля всего 2 центральных полузащитника - против схем с тройкой в центре критичны Скорость, Работоспособность и Интуиция опорника и ЦП.")
    if n_st >= 3 and not has_am:
        risks.append("Нет классической «десятки» - доставка мяча форвардам сильно зависит от качества прострелов с флангов и первых пасов ЦЗ/полузащиты.")
    if not risks:
        risks.append("Главный риск схемы - потеря компактности между линиями при усталости; следите за Выносливостью и Скоростью ключевых позиций.")

    # --- Quantitative tactical profile estimates ---
    m_low = (mentality or "").strip().lower()
    mentality_ru_map = {
        "very_defensive": "Очень защитный",
        "very defensive": "Очень защитный",
        "defensive": "Защитный",
        "cautious": "Осторожный",
        "balanced": "Сбалансированный",
        "positive": "Позитивный",
        "attacking": "Атакующий",
        "very_attacking": "Очень атакующий",
        "very attacking": "Очень атакующий",
    }
    mentality_ru = mentality_ru_map.get(m_low, mentality)
    mentality_orient_map = {
        "very_defensive": 14,
        "very defensive": 14,
        "defensive": 26,
        "cautious": 40,
        "balanced": 52,
        "positive": 68,
        "attacking": 82,
        "very_attacking": 94,
        "very attacking": 94,
    }
    orient_score = float(mentality_orient_map.get(m_low, 54))
    orient_score += max(0, n_st - 1) * 7.5
    orient_score += cnt("AWB", "W_HYBRID", "IF", "WF", "SS", "POA", "ChF") * 3.0
    orient_score += cnt("WB", "W_ATT", "IW", "AM", "AP", "BBM", "MPM") * 1.5
    orient_score -= cnt("NCB", "ANC", "NNGK") * 5.0
    orient_score -= cnt("CB", "DM", "FB") * 2.0
    if n_oop_def >= 5:
        orient_score -= 4.0
    orient_idx = int(round(max(10.0, min(98.0, orient_score))))
    if orient_idx >= 78:
        orient_label, orient_level = "Атакующая", "high"
    elif orient_idx >= 60:
        orient_label, orient_level = "Позитивно-атакующая", "mid-high"
    elif orient_idx >= 42:
        orient_label, orient_level = "Сбалансированная", "mid"
    else:
        orient_label, orient_level = "Защитная", "low"
    orient_note_parts = []
    if mentality_ru:
        orient_note_parts.append(f"настрой: {mentality_ru}")
    if n_st >= 2:
        orient_note_parts.append(f"{n_st} форв.")
    if n_oop_def >= 5:
        orient_note_parts.append(f"откат в {n_oop_def} защ. без мяча")
    orient_note = " · ".join(orient_note_parts) if orient_note_parts else "оценивается по ролям и позициям"

    # Approximate ball possession (%)
    poss = 50.0
    if m_low in ("positive", "balanced"):
        poss += 2.0
    elif m_low in ("attacking",):
        poss += 1.0
    elif m_low in ("very_attacking", "very attacking"):
        poss -= 1.5
    elif m_low in ("cautious",):
        poss -= 3.5
    elif m_low in ("defensive", "very_defensive", "very defensive"):
        poss -= 8.0
    poss += cnt("BPGK") * 2.5
    poss += cnt("BPD", "ACB") * 2.0
    poss += cnt("DLP", "AP", "MPM", "PWB") * 3.5
    poss += cnt("IWB") * 2.5
    poss += cnt("DLF", "CM", "AM", "IW") * 1.2
    poss -= cnt("NNGK") * 2.5
    poss -= cnt("NCB") * 2.5
    poss -= cnt("TF") * 2.5
    poss -= cnt("POA", "ChF") * 1.2
    if n_st >= 3:
        poss -= 3.0
    if not has_playmaker:
        poss -= 1.5
    if n_dm + n_mc >= 3:
        poss += 2.5
    poss_mid = int(round(max(36.0, min(66.0, poss))))
    poss_lo, poss_hi = max(32, poss_mid - 3), min(70, poss_mid + 3)
    if poss_mid >= 57:
        poss_label, poss_level = "Контроль мяча", "high"
    elif poss_mid >= 49:
        poss_label, poss_level = "Сбалансированное", "mid"
    else:
        poss_label, poss_level = "Прямой / на переходах", "low"
    poss_reasons = []
    if has_bpgk or has_bpd:
        poss_reasons.append("розыгрыш от вратаря/ЦЗ")
    if has_playmaker:
        poss_reasons.append("есть плеймейкер")
    elif n_st >= 3:
        poss_reasons.append("быстрый вертикальный довод на 3 форв.")
    elif cnt("TF", "NCB") > 0:
        poss_reasons.append("прямолинейные роли")
    poss_note = " · ".join(poss_reasons) if poss_reasons else "по балансу созидательных и прямых ролей"

    # Physicality / Tackling intensity & foul risk (role + structure estimate)
    rough = 42.0
    if m_low in ("attacking",):
        rough += 11.0
    elif m_low in ("very_attacking", "very attacking"):
        rough += 16.0
    elif m_low in ("positive",):
        rough += 6.0
    elif m_low in ("cautious", "defensive"):
        rough -= 4.0
    rough += cnt("BWM") * 16.0
    rough += cnt("BBM") * 8.0
    rough += cnt("W_HYBRID", "AWB") * 5.0
    rough += cnt("NCB", "OCB") * 4.5
    rough += cnt("DM", "ANC", "CB", "WF") * 3.0
    rough -= cnt("DLP", "AP", "MPM", "PWB") * 4.0
    if n_dm + n_mc <= 2 and orient_idx >= 65:
        rough += 8.0  # tactical fouls in midfield transitions
    rough_idx = int(round(max(18.0, min(95.0, rough))))
    if rough_idx >= 78:
        rough_label, rough_level = "Очень жёсткая (высокий риск ЖК)", "high"
    elif rough_idx >= 60:
        rough_label, rough_level = "Жёсткая / агрессивный отбор", "mid-high"
    elif rough_idx >= 42:
        rough_label, rough_level = "Умеренно жёсткая", "mid"
    else:
        rough_label, rough_level = "Аккуратная / мягкая", "low"
    rough_reasons = []
    if cnt("BWM") > 0:
        rough_reasons.append("разрушитель ОП-Р")
    if cnt("BBM") > 0:
        rough_reasons.append("объём отборов БТБ")
    if orient_idx >= 75:
        rough_reasons.append("высокая линия и срывы контратак")
    if has_hybrid_wide or has_ocb:
        rough_reasons.append("единоборства на флангах ФЦЗ/ГФ")
    if not rough_reasons:
        rough_reasons.append("умеренная нагрузка на отбор")
    rough_note = " · ".join(rough_reasons) + " · оценивается по ролям"

    return {
        "title": title,
        "mentality": mentality,
        "formation_ip": f_ip,
        "formation_oop": f_oop,
        "badges": badges[:5],
        "metrics": {
            "orientation": {
                "score": orient_idx,
                "label": orient_label,
                "level": orient_level,
                "note": orient_note,
            },
            "possession": {
                "mid": poss_mid,
                "range": f"~{poss_lo}–{poss_hi}%",
                "label": poss_label,
                "level": poss_level,
                "note": poss_note,
            },
            "aggression": {
                "score": rough_idx,
                "label": rough_label,
                "level": rough_level,
                "note": rough_note,
            },
        },
        "summary": " ".join(summary_parts),
        "in_possession": " ".join(ip_lines),
        "out_of_possession": oop_text,
        "interactions": interactions[:4],
        "risks": risks[:2],
    }
