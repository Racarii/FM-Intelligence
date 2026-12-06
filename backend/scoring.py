"""FM27 Meta & Role-Specific Non-Linear Scoring Engine + Transfer Intelligence.

Combines:
- FM-Arena 200,000-match empirical non-linear 1->20 curves and Trinity role weights
- harvestgreen22 (#78219 Sortitoutsi) FM27 universal weights, Natural Fitness, and GK calibration
- Custom role profiles with min/max thresholds
- Transfer Interest heuristic, Financial Affordability, and Composite Transfer Score
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from backend.roles_catalog import BUILTIN_ROLE_PROFILES

# Hidden attributes that can be toggled off for "honest" scouting
HIDDEN_ATTRS: frozenset[str] = frozenset(
    {
        "pressure",
        "important_matches",
        "dirtiness",
        "professionalism",
        "ambition",
        "consistency",
        "injury_proneness",
        "versatility",
        "adaptability",
        "loyalty",
        "sportsmanship",
        "temperament",
    }
)

ATTR_LABELS_RU: dict[str, str] = {
    "pace": "Скорость",
    "acceleration": "Ускорение",
    "stamina": "Выносливость",
    "jumping_reach": "Прыгучесть",
    "anticipation": "Интуиция",
    "pressure": "Давление (скр.)",
    "strength": "Сила",
    "concentration": "Концентрация",
    "work_rate": "Работоспособность",
    "balance": "Баланс",
    "determination": "Решительность",
    "important_matches": "Важные матчи (скр.)",
    "dribbling": "Дриблинг",
    "finishing": "Завершение",
    "agility": "Ловкость",
    "heading": "Игра головой",
    "composure": "Хладнокровие",
    "vision": "Видение поля",
    "dirtiness": "Грязная игра (скр.)",
    "decisions": "Принятие решений",
    "aggression": "Агрессивность",
    "professionalism": "Профессионализм (скр.)",
    "ambition": "Амбиции (скр.)",
    "left_foot": "Левая нога",
    "right_foot": "Правая нога",
    "passing": "Пас",
    "leadership": "Лидерство",
    "long_shots": "Дальние удары",
    "crossing": "Навесы",
    "tackling": "Отбор",
    "marking": "Опека",
    "positioning": "Выбор позиции",
    "first_touch": "Первое касание",
    "technique": "Техника",
    "off_the_ball": "Игра без мяча",
    "consistency": "Стабильность (скр.)",
    "natural_fitness": "Природные данные",
    "reflexes": "Реакция",
    "one_on_ones": "Выходы 1-на-1",
    "aerial_reach": "Игра на выходах (возд.)",
    "command_of_area": "Контроль штрафной",
    "handling": "Игра руками",
    "communication": "Общение",
    "throwing": "Ввод руками",
    "rushing_out": "Склонность к выходам",
    "kicking": "Вынос мяча",
    "punching": "Игра кулаками",
}

ATTR_SHORT: dict[str, str] = {
    "pace": "Pac",
    "acceleration": "Acc",
    "stamina": "Sta",
    "jumping_reach": "Jmp",
    "anticipation": "Ant",
    "pressure": "Prs",
    "strength": "Str",
    "concentration": "Cnt",
    "work_rate": "Wrk",
    "balance": "Bal",
    "determination": "Det",
    "important_matches": "Imp",
    "dribbling": "Dri",
    "finishing": "Fin",
    "agility": "Agi",
    "heading": "Hea",
    "composure": "Cmp",
    "vision": "Vis",
    "dirtiness": "Drt",
    "decisions": "Dec",
    "aggression": "Agr",
    "passing": "Pas",
    "leadership": "Ldr",
    "long_shots": "Lon",
    "consistency": "Con",
    "natural_fitness": "Nat",
    "reflexes": "Ref",
    "one_on_ones": "1v1",
    "aerial_reach": "Aer",
    "command_of_area": "Cmd",
    "handling": "Han",
    "positioning": "Pos",
}

# Exact 4-knot isotonic-fitted FM27 curves (values at 1, 6, 12, 18) from harvestgreen22
# via ElectroHugin/FM-Player-Analyzer (docs/dwrs/harvestgreen-comparison.md, ~51k matches, cutoff > 4 pp).
HARVESTGREEN_FM27_KNOTS: dict[str, tuple[float, float, float, float]] = {
    "pace": (0.0, 13.2, 40.0, 59.4),
    "acceleration": (0.0, 12.6, 34.0, 48.1),
    "stamina": (0.0, 11.8, 29.4, 43.4),
    "jumping_reach": (0.0, 5.8, 18.0, 33.4),
    "anticipation": (0.0, 11.0, 19.8, 24.6),
    "strength": (0.0, 10.0, 18.8, 23.4),
    "work_rate": (0.0, 15.8, 22.0, 22.0),
    "pressure": (0.0, 13.6, 15.6, 20.8),
    "concentration": (0.0, 7.8, 13.4, 17.8),
    "natural_fitness": (0.0, 8.6, 12.6, 15.4),
    "balance": (0.0, 6.0, 14.2, 14.2),
    "dribbling": (0.0, 3.0, 6.8, 10.4),
    "finishing": (0.0, 3.0, 7.8, 10.0),
    "long_shots": (0.0, 5.2, 9.8, 9.8),
    "determination": (0.0, 6.0, 6.0, 8.8),
    "important_matches": (0.0, 3.8, 8.8, 8.8),
    "agility": (0.0, 5.2, 8.4, 8.6),
    "consistency": (0.0, 4.4, 6.4, 7.6),
    "heading": (0.0, 5.2, 6.8, 6.8),
    "vision": (0.0, 0.0, 5.6, 5.6),
    "crossing": (0.0, 0.6, 4.6, 5.2),
}

# ElectroHugin FM27 Goalkeeper empirical weights (goals prevented per shot on target, sum = 100)
DWRS_FM27_GK_BASE: dict[str, float] = {
    "reflexes": 12.0,
    "anticipation": 12.0,
    "handling": 12.0,
    "positioning": 12.0,
    "concentration": 8.0,
    "communication": 8.0,
    "one_on_ones": 8.0,
    "agility": 8.0,
    "aerial_reach": 4.0,
    "command_of_area": 4.0,
    "composure": 4.0,
    "kicking": 2.0,
    "throwing": 2.0,
    "bravery": 2.0,
    "decisions": 2.0,
}

# Distinguishing attributes for the 20% GK role share in DWRS FM27
DWRS_FM27_GK_ROLE_ATTRS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "GK": (
        ("reflexes", "handling", "positioning", "anticipation"),
        ("concentration", "communication", "one_on_ones", "aerial_reach"),
    ),
    "BPGK": (
        ("composure", "kicking", "passing", "anticipation", "one_on_ones"),
        ("vision", "first_touch", "decisions", "throwing"),
    ),
    "NNGK": (
        ("reflexes", "handling", "positioning", "aerial_reach", "command_of_area"),
        ("concentration", "communication", "bravery"),
    ),
}

CURVE_NOTES_RU: dict[str, tuple[str, str]] = {
    "pace": ("floor", "Нужно от 13+ (сильный рост на 6–18)"),
    "acceleration": ("floor", "Нужно от 12+ (сильный рост вплоть до 18)"),
    "stamina": ("linear", "Важна вплоть до 18 (в FM27 выросла вдвое)"),
    "jumping_reach": ("explosive", "Топ-эффект на 12–18 (сильнее всего наверху)"),
    "anticipation": ("ceiling", "Сильнее всего до 12 (дальше рост мягче)"),
    "pressure": ("floor", "Критично не провалить (главное от 6–12+)"),
    "strength": ("ceiling", "Сильнее всего до 12 (выше 12 рост мягче)"),
    "concentration": ("linear", "Равномерно важна (до 18)"),
    "work_rate": ("floor", "Нужно хотя бы 12 (выше 12 прироста нет)"),
    "balance": ("ceiling", "Хватает 12 (выше 12 плато)"),
    "determination": ("floor", "Важно от 6+ и доп. бонус на 12–18"),
    "important_matches": ("ceiling", "Хватает 12 (выше 12 плато)"),
    "dribbling": ("linear", "Равномерно важен (1–18)"),
    "finishing": ("linear", "Равномерно (основной вклад на 6–12)"),
    "long_shots": ("ceiling", "Хватает 12 (выше 12 плато)"),
    "agility": ("ceiling", "Хватает 12 (для полевых выше 12 плато)"),
    "heading": ("ceiling", "Хватает 12 (выше 12 плато)"),
    "composure": ("linear", "Равномерно важен (роль и билд-ап)"),
    "vision": ("ceiling", "Главный шаг на 6–12"),
    "crossing": ("ceiling", "Главный шаг на 6–12"),
    "consistency": ("linear", "Равномерно важна (скрытый)"),
    "natural_fitness": ("ceiling", "Сильнее всего до 12 (выносливость сезона)"),
    "dirtiness": ("negative", "Вредно (лишние фолы и карточки)"),
    "aggression": ("negative", "Риск при переборе (лишние фолы)"),
}


def _build_dwrs_shape(knots: tuple[float, float, float, float]) -> tuple[float, ...]:
    """Exact ElectroHugin RatingCurve shape[0..20] (index 1..20 -> 0.0..1.0, plateau 18..20)."""
    v1, v6, v12, v18 = knots
    total = v18 - v1
    if total <= 1e-9:
        return tuple(0.0 for _ in range(26))
    xs = (1, 6, 12, 18)
    ys = (v1, v6, v12, v18)
    shape = [0.0] * 26
    for x in range(1, 26):
        if x >= 18:
            shape[x] = 1.0
        else:
            seg = 0
            while x > xs[seg + 1]:
                seg += 1
            frac = (x - xs[seg]) / (xs[seg + 1] - xs[seg])
            val = ys[seg] + (ys[seg + 1] - ys[seg]) * frac
            shape[x] = max(0.0, min(1.0, (val - v1) / total))
    return tuple(shape)


def _build_normalized_knot_table(
    knots: tuple[float, float, float, float]
) -> tuple[float, ...]:
    """Convert 4-knot FM27 isotonic curve (1/6/12/18) into GD-compatible table centered at 10."""
    v1, v6, v12, v18 = knots
    total = v18 - v1
    if total <= 1e-9:
        return tuple(float(v - 10) for v in range(26))
    xs = (1, 6, 12, 18)
    ys = (v1, v6, v12, v18)
    # Tail 18->20: flat if 12->18 already plateaued, gentle 35% continuation if still climbing
    slope_12_18 = (v18 - v12) / 6.0
    tail_slope = slope_12_18 * 0.35 if slope_12_18 > 1e-6 else 0.0
    raw = [0.0] * 26
    for x in range(1, 26):
        if x <= 18:
            seg = 0
            while seg < 2 and x > xs[seg + 1]:
                seg += 1
            frac = (x - xs[seg]) / (xs[seg + 1] - xs[seg])
            raw[x] = ys[seg] + (ys[seg + 1] - ys[seg]) * frac
        else:
            raw[x] = v18 + tail_slope * (x - 18)
    # Normalize so average slope over 1..20 equals 1.0 and value at 10 equals 0.0
    span_1_20 = raw[20] - raw[1]
    scale = 19.0 / span_1_20 if span_1_20 > 1e-9 else 1.0
    base_10 = raw[10]
    return tuple((raw[x] - base_10) * scale for x in range(26))


_DWRS_SHAPES: dict[str, tuple[float, ...]] = {
    attr: _build_dwrs_shape(knots) for attr, knots in HARVESTGREEN_FM27_KNOTS.items()
}
_CURVE_TABLES: dict[str, tuple[float, ...]] = {
    attr: _build_normalized_knot_table(knots) for attr, knots in HARVESTGREEN_FM27_KNOTS.items()
}
_LINEAR_TABLE: tuple[float, ...] = tuple(float(v - 10) for v in range(26))

# Active runtime dictionary (built-ins from roles_catalog + loaded custom profiles)
ROLE_PROFILES: dict[str, dict[str, Any]] = {
    k: json.loads(json.dumps(v)) for k, v in BUILTIN_ROLE_PROFILES.items()
}

# Universal FM27 match-engine weights from harvestgreen22 (#78219 Sortitoutsi, isotonic > 4 pp)
HARVESTGREEN_BASE_OUTFIELD: dict[str, float] = {
    "pace": 0.594,
    "acceleration": 0.481,
    "stamina": 0.434,
    "jumping_reach": 0.334,
    "anticipation": 0.246,
    "strength": 0.234,
    "work_rate": 0.220,
    "pressure": 0.208,
    "concentration": 0.178,
    "natural_fitness": 0.154,
    "balance": 0.142,
    "dribbling": 0.104,
    "finishing": 0.100,
    "long_shots": 0.098,
    "important_matches": 0.088,
    "determination": 0.088,
    "agility": 0.086,
    "consistency": 0.076,
    "heading": 0.068,
    "vision": 0.056,
    "crossing": 0.052,
}

_HG_ROLE_MULT: dict[str, dict[str, float]] = {
    "OCB": {"jumping_reach": 1.35, "finishing": 0.3, "dribbling": 0.2, "dirtiness": 1.6},
    "BPD": {"jumping_reach": 1.15, "acceleration": 1.10, "anticipation": 1.15, "concentration": 1.15, "finishing": 0.2, "dribbling": 0.2},
    "CB": {"jumping_reach": 1.40, "concentration": 1.15, "finishing": 0.2, "dribbling": 0.2, "dirtiness": 1.4},
    "ACB": {"jumping_reach": 1.20, "pace": 1.06, "composure": 1.4, "vision": 1.5, "finishing": 0.3, "dribbling": 0.6},
    "NCB": {"jumping_reach": 1.50, "strength": 1.25, "concentration": 1.15, "finishing": 0.15, "dribbling": 0.15, "vision": 0.3, "dirtiness": 1.5},
    "W_HYBRID": {"pace": 1.08, "stamina": 1.15, "jumping_reach": 1.05, "natural_fitness": 1.15},
    "FB": {"pace": 1.05, "stamina": 1.12, "jumping_reach": 1.00, "natural_fitness": 1.15},
    "WB": {"pace": 1.10, "acceleration": 1.06, "stamina": 1.18, "natural_fitness": 1.15, "dribbling": 1.25},
    "AWB": {"pace": 1.14, "acceleration": 1.10, "stamina": 1.18, "jumping_reach": 0.85, "dribbling": 1.5, "finishing": 1.15},
    "PWB": {"pace": 1.04, "stamina": 1.14, "vision": 1.7, "composure": 1.4, "jumping_reach": 0.75},
    "IWB": {"stamina": 1.12, "anticipation": 1.10, "composure": 1.4, "vision": 1.4, "jumping_reach": 0.85},
    "DM": {"jumping_reach": 0.55, "stamina": 1.05, "anticipation": 1.05, "finishing": 0.4},
    "ANC": {"jumping_reach": 0.85, "concentration": 1.20, "anticipation": 1.15, "strength": 1.15, "finishing": 0.2, "dribbling": 0.3},
    "BWM": {"stamina": 1.16, "work_rate": 1.15, "strength": 1.15, "anticipation": 1.10, "jumping_reach": 0.70, "finishing": 0.4},
    "DLP": {"jumping_reach": 0.50, "vision": 1.8, "composure": 1.5, "finishing": 0.4},
    "CM": {"jumping_reach": 0.65, "stamina": 1.05, "finishing": 1.5},
    "BBM": {"jumping_reach": 0.70, "stamina": 1.12, "natural_fitness": 1.15, "finishing": 1.3},
    "MPM": {"stamina": 1.12, "pace": 1.06, "vision": 1.6, "dribbling": 1.5, "jumping_reach": 0.60},
    "WCM": {"pace": 1.06, "stamina": 1.14, "dribbling": 1.3, "vision": 1.4, "jumping_reach": 0.65},
    "W_ATT": {"pace": 1.10, "acceleration": 1.08, "jumping_reach": 0.65, "dribbling": 1.8, "finishing": 1.6},
    "IW": {"pace": 1.08, "acceleration": 1.08, "jumping_reach": 0.60, "dribbling": 1.8, "vision": 1.6, "finishing": 1.5},
    "IF": {"pace": 1.10, "acceleration": 1.10, "jumping_reach": 0.75, "dribbling": 1.8, "finishing": 2.0, "composure": 1.5},
    "WF": {"pace": 1.08, "jumping_reach": 1.15, "strength": 1.15, "dribbling": 1.6, "finishing": 1.9},
    "AM": {"jumping_reach": 0.55, "dribbling": 1.7, "finishing": 1.6, "vision": 1.8, "composure": 1.5},
    "AP": {"jumping_reach": 0.45, "vision": 2.0, "composure": 1.6, "dribbling": 1.6, "finishing": 1.1},
    "SS": {"pace": 1.08, "acceleration": 1.08, "jumping_reach": 0.70, "finishing": 1.9, "anticipation": 1.15, "dribbling": 1.6},
    "CF": {"pace": 1.06, "jumping_reach": 1.10, "strength": 1.10, "dribbling": 1.7, "finishing": 2.0},
    "ChF": {"jumping_reach": 0.80, "strength": 1.15, "dribbling": 1.6, "vision": 1.7, "composure": 1.6},
    "POA": {"pace": 1.10, "acceleration": 1.12, "anticipation": 1.20, "finishing": 2.1, "composure": 1.7, "jumping_reach": 0.85, "vision": 0.7},
    "TF": {"jumping_reach": 1.45, "strength": 1.35, "heading": 2.2, "balance": 1.20, "finishing": 1.7, "dribbling": 0.7},
    "DLF": {"jumping_reach": 0.80, "strength": 1.15, "vision": 1.8, "composure": 1.6, "finishing": 1.6, "dribbling": 1.4},
}

POS_TO_KEY: dict[str, str] = {
    "GK": "gk",
    "SW": "sw",
    "DL": "dl",
    "DC": "dc",
    "DR": "dr",
    "WBL": "wbl",
    "WBR": "wbr",
    "DM": "dm",
    "ML": "ml",
    "MC": "mc",
    "MR": "mr",
    "AML": "aml",
    "AMC": "amc",
    "AMR": "amr",
    "ST": "stc",
    "STC": "stc",
}

# Sensible, non-radical retraining map (never ST <-> DC or GK <-> outfield!)
RETRAIN_ADJACENT: dict[str, tuple[str, ...]] = {
    "gk": (),
    "dc": ("dm", "dl", "dr", "sw"),
    "dl": ("wbl", "ml", "dc"),
    "dr": ("wbr", "mr", "dc"),
    "wbl": ("dl", "ml", "aml"),
    "wbr": ("dr", "mr", "amr"),
    "dm": ("mc", "dc"),
    "ml": ("aml", "wbl", "dl", "mr", "mc"),
    "mr": ("amr", "wbr", "dr", "ml", "mc"),
    "mc": ("dm", "amc", "ml", "mr"),
    "aml": ("ml", "amr", "amc", "stc"),
    "amr": ("mr", "aml", "amc", "stc"),
    "amc": ("mc", "stc", "aml", "amr"),
    "stc": ("amc", "aml", "amr"),
}

KEY_TO_POS_LABEL: dict[str, str] = {
    "gk": "GK",
    "sw": "SW",
    "dl": "DL",
    "dc": "DC",
    "dr": "DR",
    "wbl": "WBL",
    "wbr": "WBR",
    "dm": "DM",
    "ml": "ML",
    "mc": "MC",
    "mr": "MR",
    "aml": "AML",
    "amc": "AMC",
    "amr": "AMR",
    "stc": "ST",
}

_BOUNDS_CACHE: dict[tuple[str, bool, str], tuple[float, float]] = {}


def load_custom_roles(storage_path: Path) -> dict[str, dict[str, Any]]:
    """Reload custom role profiles from disk and merge with built-ins."""
    ROLE_PROFILES.clear()
    for k, v in BUILTIN_ROLE_PROFILES.items():
        ROLE_PROFILES[k] = json.loads(json.dumps(v))

    if storage_path.exists():
        try:
            raw = json.loads(storage_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key, prof in raw.items():
                    if isinstance(prof, dict) and "weights" in prof:
                        clean = dict(prof)
                        clean["custom"] = key not in BUILTIN_ROLE_PROFILES
                        clean["override"] = key in BUILTIN_ROLE_PROFILES
                        clean.setdefault("min_thresholds", {})
                        clean.setdefault("max_thresholds", {})
                        clean.setdefault("category", "MID")
                        clean.setdefault("exact_study", False)
                        ROLE_PROFILES[key] = clean
        except Exception:
            pass
    _BOUNDS_CACHE.clear()
    return ROLE_PROFILES


def save_custom_role(
    storage_path: Path, role_key: str, profile: dict[str, Any]
) -> dict[str, dict[str, Any]]:
    existing: dict[str, Any] = {}
    if storage_path.exists():
        try:
            loaded = json.loads(storage_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing = loaded
        except Exception:
            existing = {}

    clean = {
        "name": profile.get("name") or role_key,
        "name_ru": profile.get("name_ru") or profile.get("name") or role_key,
        "category": profile.get("category") or "MID",
        "description": profile.get("description") or "Пользовательский профиль роли",
        "how_plays": profile.get("how_plays") or "",
        "real_examples": list(profile.get("real_examples") or []),
        "legend_examples": list(profile.get("legend_examples") or []),
        "exact_study": False,
        "weights": {k: round(float(v), 3) for k, v in (profile.get("weights") or {}).items() if abs(float(v)) > 0.001},
        "min_thresholds": {k: int(v) for k, v in (profile.get("min_thresholds") or {}).items() if int(v) > 1},
        "max_thresholds": {k: int(v) for k, v in (profile.get("max_thresholds") or {}).items() if int(v) < 20},
    }
    existing[role_key] = clean
    storage_path.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
    return load_custom_roles(storage_path)


def delete_custom_role(storage_path: Path, role_key: str) -> dict[str, dict[str, Any]]:
    if storage_path.exists():
        try:
            existing = json.loads(storage_path.read_text(encoding="utf-8"))
            if isinstance(existing, dict) and role_key in existing:
                del existing[role_key]
                storage_path.write_text(
                    json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8"
                )
        except Exception:
            pass
    return load_custom_roles(storage_path)


def get_attr_value(player: dict[str, Any], attr: str) -> int:
    if attr == "left_foot":
        return player.get("left_foot", 10)
    if attr == "right_foot":
        return player.get("right_foot", 10)
    if attr in player["attrs"]:
        return player["attrs"][attr]
    if player.get("pers") and attr in player["pers"]:
        return player["pers"][attr]
    return 10


def _dwrs_role_sets(role_key: str) -> tuple[set[str], set[str]]:
    """Derive Key (x1.5) and Preferable (x1.2) visible attribute sets for a role."""
    profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    if profile.get("category") == "GK":
        k_t, p_t = DWRS_FM27_GK_ROLE_ATTRS.get(role_key, DWRS_FM27_GK_ROLE_ATTRS["GK"])
        return set(k_t), set(p_t)
    w_vis = [
        (k, w)
        for k, w in (profile.get("weights") or {}).items()
        if k not in HIDDEN_ATTRS and w > 0
    ]
    w_vis.sort(key=lambda kv: kv[1], reverse=True)
    key_set = {k for k, _ in w_vis[:6]}
    pref_set = {k for k, _ in w_vis[6:12]}
    # Always include explicit visible min_thresholds in key_set
    for k in (profile.get("min_thresholds") or {}):
        if k not in HIDDEN_ATTRS:
            key_set.add(k)
            pref_set.discard(k)
    return key_set, pref_set


def _active_weights(
    role_key: str, use_hidden: bool, weight_model: str = "hybrid"
) -> dict[str, float]:
    profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    # Custom user profiles always respect their own edited weights
    if profile.get("custom") or profile.get("override"):
        weights = dict(profile["weights"])
    elif weight_model == "dwrs":
        key_set, pref_set = _dwrs_role_sets(role_key)
        if profile.get("category") == "GK":
            # 80% FM27 GK empirical base + 20% GK role differentiators (visible only)
            weights = {k: round(v * 0.035, 4) for k, v in DWRS_FM27_GK_BASE.items()}
            for k in key_set:
                weights[k] = round(weights.get(k, 0.0) + 0.12, 4)
            for k in pref_set:
                weights[k] = round(weights.get(k, 0.0) + 0.07, 4)
            return weights
        # Outfield DWRS FM27: 67% harvestgreen22 visible curves (with x1.5 / x1.2 role factors) + 33% role share
        weights = {}
        for attr, knots in HARVESTGREEN_FM27_KNOTS.items():
            if attr in HIDDEN_ATTRS:
                continue
            factor = 1.5 if attr in key_set else (1.2 if attr in pref_set else 1.0)
            weights[attr] = round((knots[3] / 100.0) * factor * 0.67, 4)
        for attr in key_set:
            weights[attr] = round(weights.get(attr, 0.0) + 0.14, 4)
        for attr in pref_set:
            weights[attr] = round(weights.get(attr, 0.0) + 0.09, 4)
        return weights
    elif weight_model == "harvestgreen" and profile.get("category") != "GK":
        mults = _HG_ROLE_MULT.get(role_key, {})
        weights = {k: round(v * mults.get(k, 1.0), 4) for k, v in HARVESTGREEN_BASE_OUTFIELD.items()}
    else:
        weights = dict(profile["weights"])

    if use_hidden:
        return weights
    return {k: v for k, v in weights.items() if k not in HIDDEN_ATTRS}


def _role_scale_bounds(
    role_key: str, use_hidden: bool, weight_model: str = "hybrid"
) -> tuple[float, float]:
    weights = _active_weights(role_key, use_hidden, weight_model)
    gd_low = 0.0
    gd_high = 0.0
    for attr, w in weights.items():
        table = _CURVE_TABLES.get(attr, _LINEAR_TABLE)
        if w >= 0:
            gd_low += w * table[5]
            gd_high += w * table[18]
        else:
            gd_low += w * table[18]
            gd_high += w * table[5]
    return gd_low, gd_high


def get_role_bounds(
    role_key: str, use_hidden: bool, weight_model: str = "hybrid"
) -> tuple[float, float]:
    key = (role_key, use_hidden, weight_model)
    if key not in _BOUNDS_CACHE:
        _BOUNDS_CACHE[key] = _role_scale_bounds(role_key, use_hidden, weight_model)
    return _BOUNDS_CACHE[key]


def _deficit_severity(deficit: int) -> str:
    if deficit <= 0:
        return "ok"
    if deficit == 1:
        return "minor"
    if deficit == 2:
        return "moderate"
    return "severe"


def check_role_thresholds(
    player: dict[str, Any], role_key: str, *, use_hidden: bool = True
) -> dict[str, Any]:
    profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    min_t = profile.get("min_thresholds") or {}
    max_t = profile.get("max_thresholds") or {}
    total = 0
    passed = 0
    failed: list[str] = []
    failed_details: list[dict[str, Any]] = []
    max_deficit = 0

    for attr, req in min_t.items():
        if not use_hidden and attr in HIDDEN_ATTRS:
            continue
        total += 1
        val = get_attr_value(player, attr)
        if val >= req:
            passed += 1
        else:
            deficit = req - val
            max_deficit = max(max_deficit, deficit)
            lbl = ATTR_LABELS_RU.get(attr, attr)
            failed.append(f"{lbl} {val} (< {req})")
            failed_details.append(
                {
                    "attr": attr,
                    "label": lbl,
                    "val": val,
                    "req": req,
                    "op": "min",
                    "deficit": deficit,
                    "severity": _deficit_severity(deficit),
                }
            )

    for attr, limit in max_t.items():
        if not use_hidden and attr in HIDDEN_ATTRS:
            continue
        total += 1
        val = get_attr_value(player, attr)
        if val <= limit:
            passed += 1
        else:
            deficit = val - limit
            max_deficit = max(max_deficit, deficit)
            lbl = ATTR_LABELS_RU.get(attr, attr)
            failed.append(f"{lbl} {val} (> {limit})")
            failed_details.append(
                {
                    "attr": attr,
                    "label": lbl,
                    "val": val,
                    "req": limit,
                    "op": "max",
                    "deficit": deficit,
                    "severity": _deficit_severity(deficit),
                }
            )

    return {
        "passed": len(failed) == 0,
        "passed_count": passed,
        "total_count": total,
        "max_deficit": max_deficit,
        "severity": _deficit_severity(max_deficit),
        "failed": failed,
        "failed_details": failed_details,
    }


def evaluate_position_fit(
    player: dict[str, Any],
    ip_pos: str,
    oop_pos: str | None = None,
    *,
    allow_retrain: bool = False,
) -> tuple[int, str, float, str | None, str | None]:
    """Return (pos_rating, familiarity_label, gd_penalty, retrain_from, retrain_to).

    Evaluates BOTH In-Possession (`ip_pos`) and Out-of-Possession (`oop_pos`) phases!
    For hybrid roles (e.g. MR / DR):
      - A player must be able to play BOTH phases (>= 12 on both) to be considered ready
        without retraining.
      - If a player only knows one phase (e.g. Sørensen MR=14, DR=1 or Goglichidze DR=18, MR=1),
        they are flagged as `Retrain` (needing to learn the missing phase: `retrain_to`),
        heavily penalized in strict mode (`allow_retrain=False`), and sensibly allowed with a
        visible retraining badge in `allow_retrain=True`.
    """
    positions = player["positions"]
    ip_key = POS_TO_KEY.get(ip_pos.upper(), "mc")
    oop_key = POS_TO_KEY.get(oop_pos.upper(), ip_key) if oop_pos else ip_key
    ip_lbl = KEY_TO_POS_LABEL.get(ip_key, ip_pos.upper())
    oop_lbl = KEY_TO_POS_LABEL.get(oop_key, oop_pos.upper() if oop_pos else ip_lbl)

    if ip_key == "gk":
        r = positions.get("gk", 1)
        if r >= 18:
            return r, "Natural", 0.0, None, None
        if r >= 15:
            return r, "Accomplished", -0.35, None, None
        return r, "Out of Pos", -25.0, None, None

    if positions.get("gk", 1) >= 18 and max(
        v for k, v in positions.items() if k != "gk"
    ) < 12:
        return 1, "Out of Pos", -25.0, None, None

    r_ip = positions.get(ip_key, 1)
    r_oop = positions.get(oop_key, 1)
    is_hybrid = oop_key != ip_key

    if not is_hybrid:
        if r_ip >= 18:
            return r_ip, "Natural", 0.0, None, None
        if r_ip >= 15:
            return r_ip, "Accomplished", -0.25 if not allow_retrain else -0.20, None, None
        if r_ip >= 12:
            return r_ip, "Competent", -1.40 if not allow_retrain else -0.55, None, None
    else:
        # Hybrid slot: check BOTH IP and OOP positions!
        if r_ip >= 12 and r_oop >= 12:
            min_r = min(r_ip, r_oop)
            max_r = max(r_ip, r_oop)
            eff_r = int(round((r_ip + r_oop) / 2))
            if max_r >= 18 and min_r >= 15:
                return eff_r, "Natural", 0.0, None, None
            if min_r >= 15 or (max_r >= 18 and min_r >= 12):
                return eff_r, "Accomplished", -0.25 if not allow_retrain else -0.20, None, None
            return eff_r, "Competent", -1.10 if not allow_retrain else -0.50, None, None

        # Only knows IP (e.g. Sørensen MR=14, DR=1) -> must learn OOP position!
        if r_ip >= 12 and r_oop < 12:
            if allow_retrain:
                pen = -0.85 if r_ip >= 15 else -1.45
            else:
                pen = -11.0 if r_ip >= 15 else -13.0
            return r_oop, "Retrain", pen, ip_lbl, oop_lbl

        # Only knows OOP (e.g. Goglichidze DR=18, MR=1) -> must learn IP position!
        if r_oop >= 12 and r_ip < 12:
            if allow_retrain:
                pen = -0.85 if r_oop >= 15 else -1.45
            else:
                pen = -11.0 if r_oop >= 15 else -13.0
            return r_ip, "Retrain", pen, oop_lbl, ip_lbl

    # Neither IP nor OOP >= 12: check sensible adjacent retraining ONLY (never radical ST <-> DC!)
    adj_keys = list(RETRAIN_ADJACENT.get(ip_key, ()))
    if is_hybrid:
        for k in RETRAIN_ADJACENT.get(oop_key, ()):
            if k not in adj_keys and k not in (ip_key, oop_key):
                adj_keys.append(k)

    best_adj_key = None
    best_adj_val = 1
    for k in adj_keys:
        v = positions.get(k, 1)
        if v > best_adj_val:
            best_adj_val = v
            best_adj_key = k

    if best_adj_val >= 15 and best_adj_key is not None:
        from_lbl = KEY_TO_POS_LABEL.get(best_adj_key, best_adj_key.upper())
        pen = -1.10 if allow_retrain else -15.0
        return r_ip, "Retrain", pen, from_lbl, ip_lbl

    return r_ip, "Out of Pos", -25.0, None, None


def _score_dwrs_fm27(
    player: dict[str, Any],
    role_key: str,
    ip_pos: str,
    oop_pos: str | None,
    *,
    apply_pos_penalty: bool = True,
    allow_retrain: bool = False,
) -> dict[str, Any]:
    """Exact ElectroHugin DWRS FM27 calculation (0..100 normalized + GD-equivalent for UI)."""
    profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    is_gk = profile.get("category") == "GK"
    attrs = player["attrs"]
    key_set, pref_set = _dwrs_role_sets(role_key)

    def _v(a: str) -> int:
        val = attrs.get(a, 10)
        return 1 if val < 1 else (20 if val > 20 else val)

    if is_gk:
        # 80% empirical FM27 GK base (linear 1..20) + 20% GK role-differentiating attributes
        base_num = 0.0
        base_den = 0.0
        for attr, w in DWRS_FM27_GK_BASE.items():
            base_num += w * ((_v(attr) - 1) / 19.0)
            base_den += w
        base_100 = (base_num / base_den) * 100.0 if base_den > 0 else 50.0

        role_num = 0.0
        role_den = 0.0
        for attr in key_set:
            role_num += 1.5 * ((_v(attr) - 1) / 19.0)
            role_den += 1.5
        for attr in pref_set:
            role_num += 1.2 * ((_v(attr) - 1) / 19.0)
            role_den += 1.2
        role_100 = (role_num / role_den) * 100.0 if role_den > 0 else base_100
        raw_100 = 0.80 * base_100 + 0.20 * role_100
    else:
        # 67% harvestgreen22 isotonic 4-knot curves (visible only, plateau 18..20, x1.5/x1.2 factors)
        meta_num = 0.0
        meta_den = 0.0
        for attr, knots in HARVESTGREEN_FM27_KNOTS.items():
            if attr in HIDDEN_ATTRS:
                continue
            w = knots[3]
            if w <= 4.0:
                continue
            factor = 1.5 if attr in key_set else (1.2 if attr in pref_set else 1.0)
            ew = w * factor
            shape = _DWRS_SHAPES[attr]
            meta_num += ew * shape[_v(attr)]
            meta_den += ew
        meta_100 = (meta_num / meta_den) * 100.0 if meta_den > 0 else 50.0

        # 33% role share over Key (x1.5) & Preferable (x1.2) attributes (linear 1..20)
        role_num = 0.0
        role_den = 0.0
        for attr in key_set:
            role_num += 1.5 * ((_v(attr) - 1) / 19.0)
            role_den += 1.5
        for attr in pref_set:
            role_num += 1.2 * ((_v(attr) - 1) / 19.0)
            role_den += 1.2
        role_100 = (role_num / role_den) * 100.0 if role_den > 0 else meta_100
        raw_100 = 0.67 * meta_100 + 0.33 * role_100

    pos_rating, familiarity, pos_pen, retrain_from, retrain_to = evaluate_position_fit(
        player, ip_pos, oop_pos, allow_retrain=allow_retrain
    )
    # Map DWRS 0..100 cleanly onto GD scale (55 DWRS ~ 0 GD; +2.5 DWRS ~ +1.0 GD)
    raw_gd = (raw_100 - 55.0) * 0.42
    eff_gd = raw_gd + (pos_pen if apply_pos_penalty else 0.0)
    # Apply proportional familiarity penalty to DWRS rating when out of position / retraining
    rating_pen = (pos_pen * 2.1) if apply_pos_penalty else 0.0
    eff_100 = max(1.0, min(99.9, raw_100 + rating_pen))
    raw_100_c = max(1.0, min(99.9, raw_100))

    return {
        "gd": round(eff_gd, 2),
        "raw_gd": round(raw_gd, 2),
        "rating": round(eff_100, 1),
        "raw_rating": round(raw_100_c, 1),
        "pos_rating": pos_rating,
        "familiarity": familiarity,
        "retrain_from": retrain_from,
        "retrain_to": retrain_to,
        "pos_penalty": round(pos_pen, 2),
    }


def score_player_for_slot(
    player: dict[str, Any],
    role_key: str,
    ip_pos: str,
    oop_pos: str | None = None,
    *,
    use_hidden: bool = True,
    apply_pos_penalty: bool = True,
    allow_retrain: bool = False,
    weight_model: str = "hybrid",
) -> dict[str, Any]:
    if weight_model == "dwrs":
        return _score_dwrs_fm27(
            player,
            role_key,
            ip_pos,
            oop_pos,
            apply_pos_penalty=apply_pos_penalty,
            allow_retrain=allow_retrain,
        )

    weights = _active_weights(role_key, use_hidden, weight_model)
    raw_gd = 0.0
    attrs = player["attrs"]
    pers = player.get("pers")

    for attr, w in weights.items():
        if attr == "left_foot":
            val = player.get("left_foot", 10)
        elif attr == "right_foot":
            val = player.get("right_foot", 10)
        elif attr in attrs:
            val = attrs[attr]
        elif pers and attr in pers:
            val = pers[attr]
        else:
            val = 10
        if val < 1:
            val = 1
        elif val > 20:
            val = 20
        table = _CURVE_TABLES.get(attr, _LINEAR_TABLE)
        raw_gd += w * table[val]

    pos_rating, familiarity, pos_pen, retrain_from, retrain_to = evaluate_position_fit(
        player, ip_pos, oop_pos, allow_retrain=allow_retrain
    )
    eff_gd = raw_gd + (pos_pen if apply_pos_penalty else 0.0)

    gd_low, gd_high = get_role_bounds(role_key, use_hidden, weight_model)
    span = max(gd_high - gd_low, 1.0)
    rating_100 = max(1.0, min(99.9, 20.0 + 72.0 * (eff_gd - gd_low) / span))
    raw_100 = max(1.0, min(99.9, 20.0 + 72.0 * (raw_gd - gd_low) / span))

    return {
        "gd": round(eff_gd, 2),
        "raw_gd": round(raw_gd, 2),
        "rating": round(rating_100, 1),
        "raw_rating": round(raw_100, 1),
        "pos_rating": pos_rating,
        "familiarity": familiarity,
        "retrain_from": retrain_from,
        "retrain_to": retrain_to,
        "pos_penalty": round(pos_pen, 2),
    }


def estimate_transfer_interest(
    player: dict[str, Any],
    our_club_rep: int | None,
    save_date: date | None,
) -> dict[str, Any]:
    """Heuristic estimate of player transfer interest (0..100) from real save signals."""
    reasons: list[str] = []
    if player.get("club_uid") is None:
        return {
            "score": 92,
            "level": "high",
            "label": "Высокий",
            "reasons": ["Свободный агент"],
        }

    score = 58.0
    my_rep = our_club_rep or 6500
    p_club_rep = player.get("club_reputation")
    p_rep = player.get("rep_current")

    if p_club_rep is not None:
        diff = my_rep - p_club_rep
        if diff >= 1200:
            score += 20
            reasons.append("Шаг наверх по репутации клуба")
        elif diff >= 300:
            score += 10
            reasons.append("Клуб выше по статусу")
        elif diff <= -1500:
            score -= 28
            reasons.append("Играет в более статусном клубе")
        elif diff <= -600:
            score -= 14
            reasons.append("Текущий клуб статуснее")

    if p_rep is not None:
        if p_rep > my_rep + 1200:
            score -= 24
            reasons.append("Репутация игрока выше клуба")
        elif p_rep > my_rep + 500:
            score -= 10
        elif p_rep < my_rep - 800:
            score += 8

    sq = player.get("squad_status") or ""
    if sq in ("SURPLUS_TO_REQUIREMENTS", "FRINGE_PLAYER", "EMERGENCY_BACKUP"):
        score += 20
        reasons.append("Не нужен / запасной в клубе")
    elif sq in ("BACKUP", "IMPACT_SUB", "CUP_GOALKEEPER", "B_TEAM_REGULAR"):
        score += 10
        reasons.append("Роль ротации в текущем клубе")
    elif sq == "STAR_PLAYER":
        score -= 10
        reasons.append("Ключевой игрок своего клуба")

    if save_date and player.get("contract_end"):
        try:
            days_left = (date.fromisoformat(player["contract_end"]) - save_date).days
            if days_left <= 190:
                score += 18
                reasons.append("Контракт ≤ 6 мес.")
            elif days_left <= 370:
                score += 9
                reasons.append("Контракт ≤ 1 г.")
        except ValueError:
            pass

    morale = player.get("raw_morale")
    if morale is not None and morale <= 8:
        score += 10
        reasons.append("Низкая мораль")

    if player.get("on_loan"):
        score -= 14
        reasons.append("Сейчас в аренде")
    if player.get("has_future_transfer"):
        score -= 45
        ft_c = player.get("future_transfer_club") or "другой клуб"
        reasons.append(f"Согласован переход в {ft_c}")

    score_i = int(round(max(5.0, min(98.0, score))))
    if score_i >= 70:
        level, label = "high", "Высокий"
    elif score_i >= 46:
        level, label = "medium", "Средний"
    elif score_i >= 28:
        level, label = "low", "Низкий"
    else:
        level, label = "unlikely", "Маловероятно"

    return {
        "score": score_i,
        "level": level,
        "label": label,
        "reasons": reasons[:4] or ["Стандартный интерес"],
    }


def evaluate_affordability(
    player: dict[str, Any],
    transfer_budget: int | None,
    free_wage_weekly: int | None,
) -> dict[str, Any]:
    """Evaluate combined transfer fee + weekly wage affordability against club finances."""
    val = player.get("transfer_value")
    rc = player.get("release_clause")
    if player.get("club_uid") is None:
        eff_price = 0
    elif val is not None and rc is not None and rc > 0:
        eff_price = min(val, rc)
    else:
        eff_price = val

    cur_wage = player.get("wage") or 0
    est_wage = int(round(cur_wage * 1.15)) if cur_wage > 0 else 0

    fits_fee = True
    fee_score = 75.0
    fee_pct = None
    if eff_price == 0:
        fee_score = 100.0
        fee_pct = 0.0
    elif eff_price is not None and transfer_budget is not None and transfer_budget > 0:
        fee_pct = round(100.0 * eff_price / transfer_budget, 1)
        if eff_price <= transfer_budget * 0.35:
            fee_score = 95.0
        elif eff_price <= transfer_budget * 0.70:
            fee_score = 82.0
        elif eff_price <= transfer_budget:
            fee_score = 65.0
        elif eff_price <= transfer_budget * 1.35:
            fee_score = 35.0
            fits_fee = False
        else:
            fee_score = 10.0
            fits_fee = False
    elif eff_price is None:
        fee_score = 55.0

    fits_wage = True
    wage_score = 80.0
    wage_pct = None
    if free_wage_weekly is not None and free_wage_weekly > 0 and est_wage > 0:
        wage_pct = round(100.0 * est_wage / free_wage_weekly, 1)
        if est_wage <= free_wage_weekly * 0.35:
            wage_score = 95.0
        elif est_wage <= free_wage_weekly * 0.75:
            wage_score = 78.0
        elif est_wage <= free_wage_weekly:
            wage_score = 60.0
        elif est_wage <= free_wage_weekly * 1.4:
            wage_score = 30.0
            fits_wage = False
        else:
            wage_score = 10.0
            fits_wage = False

    combined = int(round(0.65 * fee_score + 0.35 * wage_score))
    if fits_fee and fits_wage and combined >= 82:
        level, label = "easy", "Легко доступен"
    elif fits_fee and fits_wage:
        level, label = "ok", "В бюджете"
    elif combined >= 40:
        level, label = "tight", "На пределе"
    else:
        level, label = "over", "Вне бюджета"

    return {
        "score": combined,
        "level": level,
        "label": label,
        "effective_price": eff_price,
        "estimated_wage": est_wage,
        "fee_pct_budget": fee_pct,
        "wage_pct_free": wage_pct,
        "fits_fee": fits_fee,
        "fits_wage": fits_wage,
    }


def compute_transfer_score(
    player: dict[str, Any],
    score_info: dict[str, Any],
    delta_gd: float,
    interest: dict[str, Any],
    affordability: dict[str, Any],
    thresholds: dict[str, Any],
    *,
    use_hidden: bool,
) -> dict[str, Any]:
    """Unified 0..100 Composite Transfer Recommendation Score with transparent breakdown."""
    # 1. Tactical impact (0..100): combines absolute role rating and upgrade over starter
    tactical = max(0.0, min(100.0, score_info["rating"] * 0.72 + (delta_gd + 3.0) * 4.2))

    # 2. Financial value & affordability (0..100)
    finance = float(affordability["score"])

    # 3. Realism / Interest (0..100)
    real = float(interest["score"])

    # 4. Age / Upside & threshold compliance (0..100)
    age = player.get("age") or 25
    age_score = max(25.0, min(95.0, 92.0 - max(0, age - 21) * 4.5))
    if use_hidden and player.get("pa") is not None and player.get("ca") is not None:
        headroom = max(0, player["pa"] - player["ca"])
        pa_part = min(100.0, (player["pa"] / 1.8) + headroom * 0.6)
        upside = 0.55 * age_score + 0.45 * pa_part
    else:
        upside = age_score

    if thresholds["total_count"] > 0 and not thresholds["passed"]:
        fail_ratio = len(thresholds["failed"]) / thresholds["total_count"]
        upside = max(10.0, upside - fail_ratio * 28.0)

    total = 0.46 * tactical + 0.20 * finance + 0.19 * real + 0.15 * upside
    return {
        "total": round(max(1.0, min(99.9, total)), 1),
        "tactical": round(tactical, 1),
        "finance": round(finance, 1),
        "interest": round(real, 1),
        "upside": round(upside, 1),
    }


def build_filter_card(
    role_key: str,
    *,
    use_hidden: bool = True,
    weight_model: str = "hybrid",
) -> dict[str, Any]:
    """Generate a ready-to-copy FM27 player search filter specification for a role."""
    profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    weights = _active_weights(role_key, use_hidden=False, weight_model=weight_model)
    min_t = {k: v for k, v in (profile.get("min_thresholds") or {}).items() if k not in HIDDEN_ATTRS}
    max_t = {k: v for k, v in (profile.get("max_thresholds") or {}).items() if k not in HIDDEN_ATTRS}

    ranked = sorted(weights.items(), key=lambda kv: kv[1], reverse=True)
    mandatory = [
        {"attr": a, "label": ATTR_LABELS_RU.get(a, a), "op": ">=", "value": v}
        for a, v in min_t.items()
    ]
    mandatory_keys = set(min_t.keys())
    optional = [
        {
            "attr": a,
            "label": ATTR_LABELS_RU.get(a, a),
            "op": ">=",
            "value": 13 if w >= 0.18 else 12,
            "weight": round(w, 2),
        }
        for a, w in ranked
        if w >= 0.08 and a not in mandatory_keys
    ][:5]
    avoid = [
        {"attr": a, "label": ATTR_LABELS_RU.get(a, a), "op": "<=", "value": v}
        for a, v in max_t.items()
    ]

    lines = [
        f"=== FM27 Фильтр поиска: {profile['name_ru']} ({role_key}) ===",
        "Обязательно (ВСЕ условия):",
    ]
    for m in mandatory:
        lines.append(f"  • {m['label']} >= {m['value']}")
    for av in avoid:
        lines.append(f"  • {av['label']} <= {av['value']}")
    if optional:
        need = max(1, min(3, len(optional) - 1))
        lines.append(f"Дополнительно (совпадение хотя бы {need} из {len(optional)}):")
        for o in optional:
            lines.append(f"  • {o['label']} >= {o['value']} (вес +{o['weight']})")
    lines.append("Отчёт скаута (скрытые): избегать минусов по Давлению, Важным матчам и Грязной игре.")

    return {
        "role_key": role_key,
        "role_name_ru": profile["name_ru"],
        "mandatory": mandatory,
        "optional": optional,
        "avoid": avoid,
        "text": "\n".join(lines),
    }


def analyze_tactic_key_skills(
    slots: list[dict[str, Any]],
    *,
    use_hidden: bool = True,
    weight_model: str = "hybrid",
) -> dict[str, Any]:
    totals: dict[str, float] = {}
    outfield_totals: dict[str, float] = {}
    slot_breakdowns: list[dict[str, Any]] = []

    outfield_count = 0
    for slot in slots:
        role_key = slot["role_profile"]
        profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
        weights = _active_weights(role_key, use_hidden, weight_model)
        is_gk = profile.get("category") == "GK"
        if not is_gk:
            outfield_count += 1

        for attr, w in weights.items():
            totals[attr] = totals.get(attr, 0.0) + w
            if not is_gk:
                outfield_totals[attr] = outfield_totals.get(attr, 0.0) + w

        ranked_role = sorted(weights.items(), key=lambda kv: abs(kv[1]), reverse=True)
        top_pos = [
            {
                "attr": a,
                "label": ATTR_LABELS_RU.get(a, a),
                "short": ATTR_SHORT.get(a, a[:3].title()),
                "weight": round(w, 2),
                "curve_type": CURVE_NOTES_RU.get(a, ("linear", "Равномерно важен"))[0],
                "curve_note": CURVE_NOTES_RU.get(a, ("linear", "Равномерно важен"))[1],
                "hidden": a in HIDDEN_ATTRS,
            }
            for a, w in ranked_role
            if w > 0.05
        ][:7]
        avoid = [
            {
                "attr": a,
                "label": ATTR_LABELS_RU.get(a, a),
                "weight": round(w, 2),
            }
            for a, w in ranked_role
            if w < -0.02
        ]
        slot_breakdowns.append(
            {
                "slot_number": slot["number"],
                "slot_label": slot["slot_label"],
                "role_profile": role_key,
                "role_name_ru": profile["name_ru"],
                "description": profile["description"],
                "exact_study": profile.get("exact_study", False),
                "min_thresholds": profile.get("min_thresholds", {}),
                "max_thresholds": profile.get("max_thresholds", {}),
                "top_attributes": top_pos,
                "avoid_attributes": avoid,
            }
        )

    denom = max(outfield_count, 1)
    team_ranking = []
    for attr, total_w in sorted(
        outfield_totals.items(), key=lambda kv: abs(kv[1]), reverse=True
    ):
        avg_w = total_w / denom
        if abs(avg_w) < 0.015:
            continue
        c_type, c_note = CURVE_NOTES_RU.get(attr, ("linear", "Равномерно важен"))
        team_ranking.append(
            {
                "attr": attr,
                "label": ATTR_LABELS_RU.get(attr, attr),
                "short": ATTR_SHORT.get(attr, attr[:3].title()),
                "team_avg_gd": round(avg_w, 3),
                "total_gd_all10": round(total_w, 2),
                "curve_type": c_type,
                "curve_note": c_note,
                "hidden": attr in HIDDEN_ATTRS,
            }
        )

    return {
        "team_ranking": team_ranking,
        "slot_breakdowns": slot_breakdowns,
    }


def ca_pa_to_eafc(val: int | None) -> int | None:
    """Convert FM 1..200 CA/PA to an EA FC / FIFA-style 1..99 overall/potential rating."""
    if val is None:
        return None
    v = max(1, min(200, int(val)))
    pts = (
        (1, 38.0),
        (30, 44.0),
        (60, 53.0),
        (90, 63.0),
        (110, 70.0),
        (125, 74.0),
        (140, 79.0),
        (155, 83.0),
        (170, 87.0),
        (185, 91.0),
        (200, 95.0),
    )
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if v <= x1:
            t = (v - x0) / (x1 - x0)
            return int(round(y0 + t * (y1 - y0)))
    return 95


def build_player_tags(
    player: dict[str, Any],
    role_key: str,
    *,
    use_hidden: bool,
    save_date: date | None,
) -> list[dict[str, Any]]:
    tags: list[dict[str, Any]] = []
    hidden_tags: list[dict[str, Any]] = []
    attrs = player["attrs"]
    pers = player.get("pers") or {}
    profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    is_gk = profile.get("category") == "GK"
    weights = profile["weights"]

    if not is_gk:
        pace = attrs.get("pace", 10)
        acc = attrs.get("acceleration", 10)
        jmp = attrs.get("jumping_reach", 10)
        sta = attrs.get("stamina", 10)
        wrk = attrs.get("work_rate", 10)
        agr = attrs.get("aggression", 10)

        if pace >= 16:
            tags.append({"type": "pro", "text": f"Топ скорость {pace}"})
        elif pace < 13:
            tags.append({"type": "warn", "text": f"Скорость < 13 ({pace})"})

        if acc >= 16:
            tags.append({"type": "pro", "text": f"Взрывной старт {acc}"})
        elif acc < 10:
            tags.append({"type": "warn", "text": f"Слабое ускорение ({acc})"})

        if weights.get("jumping_reach", 0) >= 0.25:
            if jmp >= 16:
                tags.append({"type": "pro", "text": f"Элитный воздух {jmp}"})
            elif jmp < 13:
                tags.append({"type": "warn", "text": f"Прыжок < 13 ({jmp})"})
        elif jmp >= 17:
            tags.append({"type": "pro", "text": f"Воздух {jmp}"})

        if sta < 12:
            tags.append({"type": "warn", "text": f"Низкая выносл. ({sta})"})
        if wrk < 9:
            tags.append({"type": "warn", "text": f"Низкая работосп. ({wrk})"})
        if agr >= 16 and weights.get("aggression", 0) <= -0.04:
            tags.append({"type": "warn", "text": f"Агрессия {agr}"})

        drt = attrs.get("dirtiness", 10)
        prs = pers.get("pressure", 10)
        imp = attrs.get("important_matches", 10)
        if drt >= 15 and weights.get("dirtiness", 0) <= -0.04:
            hidden_tags.append({"type": "warn", "text": f"Грязная игра {drt}", "hidden": True})
        if prs >= 15 and weights.get("pressure", 0) >= 0.12:
            hidden_tags.append({"type": "pro", "text": f"Давление {prs}", "hidden": True})
        elif prs <= 7 and weights.get("pressure", 0) >= 0.10:
            hidden_tags.append({"type": "warn", "text": f"Боится давления ({prs})", "hidden": True})
        if imp >= 15:
            hidden_tags.append({"type": "pro", "text": f"Важные матчи {imp}", "hidden": True})
    else:
        if attrs.get("agility", 10) >= 15:
            tags.append({"type": "pro", "text": f"Топ ловкость {attrs['agility']}"})
        elif attrs.get("agility", 10) < 11:
            tags.append({"type": "warn", "text": f"Низкая ловкость ({attrs['agility']})"})
        if attrs.get("reflexes", 10) >= 15:
            tags.append({"type": "pro", "text": f"Топ реакция {attrs['reflexes']}"})
        elif attrs.get("reflexes", 10) < 12:
            tags.append({"type": "warn", "text": f"Слабая реакция ({attrs['reflexes']})"})
        if attrs.get("aerial_reach", 10) >= 15:
            tags.append({"type": "pro", "text": f"Выходы {attrs['aerial_reach']}"})
        if attrs.get("consistency", 10) >= 15:
            hidden_tags.append({"type": "pro", "text": f"Стабильность {attrs['consistency']}", "hidden": True})

    if player.get("club_uid") is None:
        tags.append({"type": "deal", "text": "Свободный агент"})
    elif save_date and player.get("contract_end"):
        try:
            end_dt = date.fromisoformat(player["contract_end"])
            days_left = (end_dt - save_date).days
            if days_left <= 190:
                tags.append({"type": "deal", "text": "Контракт ≤ 6 мес."})
            elif days_left <= 370:
                tags.append({"type": "deal", "text": "Контракт ≤ 1 г."})
        except ValueError:
            pass

    rc = player.get("release_clause")
    if rc and rc > 0:
        rc_m = rc / 1_000_000
        label = f"Отступные {rc_m:.1f}M" if rc_m >= 1 else f"Отступные {rc // 1000}K"
        tags.append({"type": "deal", "text": label})

    if player.get("has_future_transfer"):
        ft_c = player.get("future_transfer_club") or "другой клуб"
        tags.insert(0, {"type": "warn", "text": f"Переход → {ft_c}"})

    if player.get("on_loan"):
        tags.append({"type": "info", "text": "В аренде"})

    return tags[:5] + hidden_tags[:3]


# Empirical FM27 attribute points gained per +1 CA (calibrated on 49k+ players in FM27 save)
_PEAK_SLOPE_BY_GROUP: dict[str, float] = {
    "GK": 1.33,
    "DC": 1.55,
    "FB": 1.48,
    "MID": 1.41,
    "WIDE": 1.42,
    "ATT": 1.38,
}

# Position-group growth affinity weights (how FM27 training/development distributes CA gain)
_PEAK_BASE_WEIGHTS: dict[str, dict[str, float]] = {
    "GK": {
        "reflexes": 1.50, "handling": 1.35, "one_on_ones": 1.30, "aerial_reach": 1.20,
        "command_of_area": 1.25, "communication": 1.25, "kicking": 1.05, "throwing": 0.95,
        "punching": 0.70, "rushing_out": 0.85, "passing": 0.75, "first_touch": 0.70,
        "anticipation": 1.35, "composure": 1.25, "concentration": 1.40, "decisions": 1.35,
        "positioning": 1.40, "teamwork": 0.85, "vision": 0.65,
        "agility": 1.20, "acceleration": 0.70, "balance": 0.75, "jumping_reach": 0.85,
        "pace": 0.45, "stamina": 0.55, "strength": 0.85,
    },
    "DC": {
        "marking": 1.50, "tackling": 1.50, "heading": 1.45, "passing": 1.00,
        "first_touch": 0.90, "technique": 0.85, "dribbling": 0.55, "long_shots": 0.25,
        "finishing": 0.20, "crossing": 0.25,
        "positioning": 1.55, "anticipation": 1.45, "concentration": 1.45, "decisions": 1.40,
        "composure": 1.25, "teamwork": 1.05, "work_rate": 0.95, "vision": 0.75, "off_the_ball": 0.35,
        "strength": 1.30, "jumping_reach": 1.15, "pace": 1.10, "acceleration": 1.05,
        "balance": 0.95, "stamina": 0.95, "agility": 0.85,
    },
    "FB": {
        "tackling": 1.35, "marking": 1.20, "crossing": 1.30, "dribbling": 1.15,
        "passing": 1.15, "first_touch": 1.10, "technique": 1.05, "heading": 0.65,
        "finishing": 0.35, "long_shots": 0.40,
        "positioning": 1.35, "anticipation": 1.35, "decisions": 1.35, "concentration": 1.25,
        "off_the_ball": 1.15, "teamwork": 1.15, "work_rate": 1.20, "composure": 1.10, "vision": 0.95,
        "pace": 1.25, "acceleration": 1.25, "stamina": 1.25, "agility": 1.05,
        "balance": 0.95, "strength": 0.85, "jumping_reach": 0.55,
    },
    "MID": {
        "passing": 1.50, "first_touch": 1.40, "technique": 1.35, "dribbling": 1.10,
        "tackling": 1.05, "marking": 0.85, "long_shots": 0.85, "finishing": 0.70,
        "crossing": 0.65, "heading": 0.55, "free_kick_taking": 0.45, "corners": 0.45, "penalty_taking": 0.40,
        "decisions": 1.55, "vision": 1.45, "anticipation": 1.40, "composure": 1.40,
        "teamwork": 1.25, "work_rate": 1.20, "off_the_ball": 1.15, "positioning": 1.15, "concentration": 1.20,
        "stamina": 1.15, "balance": 1.05, "agility": 1.00, "acceleration": 0.95,
        "pace": 0.90, "strength": 0.90, "jumping_reach": 0.50,
    },
    "WIDE": {
        "dribbling": 1.50, "crossing": 1.35, "first_touch": 1.35, "technique": 1.35,
        "finishing": 1.15, "passing": 1.15, "long_shots": 0.80, "tackling": 0.45,
        "marking": 0.35, "heading": 0.45, "corners": 0.45, "free_kick_taking": 0.40,
        "off_the_ball": 1.45, "decisions": 1.40, "anticipation": 1.35, "composure": 1.30,
        "vision": 1.20, "teamwork": 1.05, "work_rate": 1.05, "concentration": 1.00, "positioning": 0.50,
        "pace": 1.30, "acceleration": 1.35, "agility": 1.25, "balance": 1.10,
        "stamina": 1.05, "strength": 0.70, "jumping_reach": 0.45,
    },
    "ATT": {
        "finishing": 1.60, "first_touch": 1.40, "dribbling": 1.30, "technique": 1.30,
        "heading": 1.05, "passing": 0.95, "long_shots": 0.80, "penalty_taking": 0.65,
        "crossing": 0.45, "tackling": 0.20, "marking": 0.15,
        "off_the_ball": 1.60, "composure": 1.55, "anticipation": 1.50, "decisions": 1.45,
        "vision": 1.00, "teamwork": 1.00, "work_rate": 1.00, "concentration": 1.10, "positioning": 0.35,
        "acceleration": 1.25, "pace": 1.20, "agility": 1.10, "balance": 1.05,
        "strength": 1.05, "stamina": 0.95, "jumping_reach": 0.85,
    },
}

_PHYSICAL_GROW_ATTRS = frozenset(
    {"pace", "acceleration", "agility", "balance", "stamina", "strength", "jumping_reach"}
)
_MENTAL_GROW_ATTRS = frozenset(
    {
        "anticipation", "composure", "concentration", "decisions",
        "off_the_ball", "positioning", "teamwork", "vision", "work_rate",
    }
)


def _peak_pos_group(player: dict[str, Any], role_key: str) -> str:
    prof = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    cat = prof.get("category")
    nat = set(player.get("natural_positions") or ())
    if cat == "GK" or "GK" in nat:
        return "GK"
    if "DC" in nat and not (nat & {"ST", "STC", "AMC", "AML", "AMR"}):
        return "DC"
    if nat & {"DL", "DR", "WBL", "WBR"} and not (nat & {"ST", "STC"}):
        return "FB"
    if nat & {"ST", "STC"}:
        return "ATT"
    if nat & {"AML", "AMR", "ML", "MR"}:
        return "WIDE"
    if cat == "DEF":
        return "DC"
    if cat == "ATT":
        return "ATT"
    if cat == "WIDE":
        return "WIDE"
    return "MID"


def project_peak_development(
    player: dict[str, Any],
    role_key: str,
    ip_pos: str,
    oop_pos: str | None = None,
    *,
    use_hidden: bool = True,
    weight_model: str = "hybrid",
    starter_gd: float | None = None,
    max_age: int = 24,
) -> dict[str, Any] | None:
    """Project a young player's (age <= 24) attributes & role score at full PA development."""
    age = player.get("age")
    ca = player.get("ca")
    pa = player.get("pa")
    if age is None or age > max_age or ca is None or pa is None:
        return None

    delta_ca = max(0, int(pa) - int(ca))
    grp = _peak_pos_group(player, role_key)
    cur_sc = score_player_for_slot(
        player,
        role_key,
        ip_pos,
        oop_pos,
        use_hidden=use_hidden,
        allow_retrain=False,
        weight_model=weight_model,
    )

    attrs_now = dict(player["attrs"])
    if delta_ca <= 0:
        cur_thr = check_role_thresholds(player, role_key, use_hidden=use_hidden)
        ea_ovr = ca_pa_to_eafc(ca)
        return {
            "eligible": True,
            "at_peak": True,
            "age": age,
            "delta_ca": 0,
            "total_attr_gain": 0,
            "attrs": attrs_now,
            "deltas": {},
            "rating": cur_sc["rating"],
            "gd": cur_sc["gd"],
            "delta_gd": round(cur_sc["gd"] - starter_gd, 2) if starter_gd is not None else None,
            "rating_gain": 0.0,
            "gd_gain": 0.0,
            "thresholds": cur_thr,
            "ea_ovr": ea_ovr,
            "ea_pot": ea_ovr,
            "ca": ca,
            "pa": pa,
        }

    slope = _PEAK_SLOPE_BY_GROUP.get(grp, 1.42)
    budget = max(1, int(round(delta_ca * slope)))

    # Age scaling for physicals (FM physicals peak earlier than mentals/technicals)
    if age <= 19:
        phys_age_mult = 1.00
    elif age == 20:
        phys_age_mult = 0.88
    elif age == 21:
        phys_age_mult = 0.75
    elif age == 22:
        phys_age_mult = 0.60
    elif age == 23:
        phys_age_mult = 0.45
    else:
        phys_age_mult = 0.32

    base_w = dict(_PEAK_BASE_WEIGHTS.get(grp, _PEAK_BASE_WEIGHTS["MID"]))
    role_w = _active_weights(role_key, use_hidden=False, weight_model=weight_model)

    # Blend position training affinity with active role weights
    eff_weights: dict[str, float] = {}
    for attr, bw in base_w.items():
        if attr not in attrs_now:
            continue
        rw = max(0.0, float(role_w.get(attr, 0.0)))
        w = bw + rw * 1.4
        if attr in _MENTAL_GROW_ATTRS:
            w *= 1.15
        elif attr in _PHYSICAL_GROW_ATTRS:
            w *= phys_age_mult
            if attr == "jumping_reach" and age >= 20:
                w *= 0.55
        eff_weights[attr] = w

    proj_attrs = dict(attrs_now)
    gained: dict[str, int] = {k: 0 for k in eff_weights}

    def _cap_factor(val: int) -> float:
        if val >= 20:
            return 0.0
        if val == 19:
            return 0.14
        if val == 18:
            return 0.32
        if val == 17:
            return 0.55
        if val == 16:
            return 0.78
        if val <= 5:
            return 0.45  # very weak stats rarely explode unless position-critical
        return 1.0

    def _max_gain_for(attr: str) -> int:
        if attr == "jumping_reach":
            return 2 if age >= 20 else 3
        if attr in _PHYSICAL_GROW_ATTRS:
            return 3 if age <= 21 else 2
        if delta_ca >= 40:
            return 6
        if delta_ca >= 25:
            return 5
        return 4

    total_allocated = 0
    for _ in range(budget):
        best_attr = None
        best_score = 0.0
        for attr, w in eff_weights.items():
            cur_v = proj_attrs[attr]
            g = gained[attr]
            if cur_v >= 20 or g >= _max_gain_for(attr):
                continue
            cf = _cap_factor(cur_v)
            if cf <= 0.0:
                continue
            # Smooth distribution across attributes instead of stacking all points into 1 stat
            sc = w * cf / (1.0 + g * 0.52)
            if sc > best_score:
                best_score = sc
                best_attr = attr
        if best_attr is None:
            break
        proj_attrs[best_attr] += 1
        gained[best_attr] += 1
        total_allocated += 1

    proj_player = dict(player)
    proj_player["attrs"] = proj_attrs
    proj_player["ca"] = pa
    proj_sc = score_player_for_slot(
        proj_player,
        role_key,
        ip_pos,
        oop_pos,
        use_hidden=use_hidden,
        allow_retrain=False,
        weight_model=weight_model,
    )
    proj_thr = check_role_thresholds(proj_player, role_key, use_hidden=use_hidden)
    ea_peak = ca_pa_to_eafc(pa)
    deltas = {k: v for k, v in gained.items() if v > 0}

    return {
        "eligible": True,
        "at_peak": total_allocated == 0,
        "age": age,
        "delta_ca": delta_ca,
        "total_attr_gain": total_allocated,
        "attrs": proj_attrs,
        "deltas": deltas,
        "rating": proj_sc["rating"],
        "gd": proj_sc["gd"],
        "delta_gd": round(proj_sc["gd"] - starter_gd, 2) if starter_gd is not None else None,
        "rating_gain": round(proj_sc["rating"] - cur_sc["rating"], 1),
        "gd_gain": round(proj_sc["gd"] - cur_sc["gd"], 2),
        "thresholds": proj_thr,
        "ea_ovr": ea_peak,
        "ea_pot": ea_peak,
        "ca": pa,
        "pa": pa,
    }
