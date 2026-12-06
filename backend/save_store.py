"""In-memory FM27 save loader, Best XI optimizer, Transfer Intelligence, and Shortlist hydrator."""

from __future__ import annotations

import gc
import re
import struct
import sys
import threading
import time
import warnings
from collections.abc import Iterator, Mapping
from datetime import date
from pathlib import Path
from typing import Any

import fmsave
from fmsave.models.contracts import ClauseKind
from fmsave.readers.club_table import walk_club_table

from backend.i18n_en import localize_job_market_en, localize_tactic_analysis_en
from backend.job_market import build_job_market
from backend.league_rules import (
    evaluate_player_league_rule,
    get_league_profile,
    summarize_squad_league_compliance,
)
from backend.presave_history import PreSaveHistoryReader
from backend.scoring import (
    ROLE_PROFILES,
    _active_weights,
    analyze_tactic_key_skills,
    build_player_tags,
    ca_pa_to_eafc,
    check_role_thresholds,
    compute_transfer_score,
    estimate_transfer_interest,
    evaluate_affordability,
    evaluate_position_fit,
    project_peak_development,
    score_player_for_slot,
)
from backend.shortlist import shortlist_key
from backend.tactics import convert_fmsave_tactic, describe_tactic_style

DEFAULT_FM27_DIR = (
    Path.home() / "OneDrive" / "Documents" / "Sports Interactive" / "Football Manager 27"
)
ALT_FM27_DIR = Path.home() / "Documents" / "Sports Interactive" / "Football Manager 27"

# Only unconditionally active release clauses count toward effective transfer price!
ACTIVE_RELEASE_CLAUSE_KINDS = {
    ClauseKind.MINIMUM_FEE_RELEASE,
    ClauseKind.MINIMUM_FEE_RELEASE_FOREIGN,
    ClauseKind.MINIMUM_FEE_RELEASE_DOMESTIC,
}
CONDITIONAL_RELEASE_CLAUSE_LABELS: dict[ClauseKind, str] = {
    ClauseKind.RELEGATION_RELEASE: "При вылете",
    ClauseKind.NON_PROMOTION_RELEASE: "При невыходе",
    ClauseKind.MINIMUM_FEE_RELEASE_DOMESTIC_HIGHER_DIVISION: "Для высш. дивизиона",
}

STORED_ATTRS: tuple[str, ...] = (
    "pace",
    "acceleration",
    "stamina",
    "jumping_reach",
    "anticipation",
    "strength",
    "concentration",
    "work_rate",
    "balance",
    "determination",
    "dribbling",
    "finishing",
    "agility",
    "heading",
    "composure",
    "vision",
    "decisions",
    "aggression",
    "passing",
    "leadership",
    "long_shots",
    "crossing",
    "tackling",
    "marking",
    "positioning",
    "first_touch",
    "technique",
    "off_the_ball",
    "natural_fitness",
    "bravery",
    "flair",
    "teamwork",
    "corners",
    "free_kick_taking",
    "penalty_taking",
    "long_throws",
    # Hidden
    "dirtiness",
    "important_matches",
    "consistency",
    "injury_proneness",
    "versatility",
    # GK
    "reflexes",
    "one_on_ones",
    "aerial_reach",
    "command_of_area",
    "handling",
    "communication",
    "throwing",
    "rushing_out",
    "kicking",
    "punching",
    "eccentricity",
)

STORED_POSITIONS: tuple[str, ...] = (
    "gk",
    "sw",
    "dl",
    "dc",
    "dr",
    "wbl",
    "wbr",
    "dm",
    "ml",
    "mc",
    "mr",
    "aml",
    "amc",
    "amr",
    "stc",
)

STORED_PERS: tuple[str, ...] = (
    "pressure",
    "professionalism",
    "ambition",
    "adaptability",
    "loyalty",
    "sportsmanship",
    "temperament",
)

_ATTR_IDX: dict[str, int] = {k: i for i, k in enumerate(STORED_ATTRS)}
_POS_IDX: dict[str, int] = {k: i for i, k in enumerate(STORED_POSITIONS)}
_PERS_IDX: dict[str, int] = {k: i for i, k in enumerate(STORED_PERS)}


class _CompactByteMap(Mapping[str, int]):
    """Ultra-compact read-only dict view over a uint8 bytes buffer (~20x less RAM than Python dict)."""

    __slots__ = ("_buf",)
    _IDX: dict[str, int] = {}
    _KEYS: tuple[str, ...] = ()

    def __init__(self, buf: bytes) -> None:
        self._buf = buf

    def __getitem__(self, key: str) -> int:
        return self._buf[self._IDX[key]]

    def get(self, key: str, default: Any = None) -> Any:
        i = self._IDX.get(key)
        return self._buf[i] if i is not None else default

    def __contains__(self, key: object) -> bool:
        return key in self._IDX

    def __iter__(self) -> Iterator[str]:
        return iter(self._KEYS)

    def __len__(self) -> int:
        return len(self._KEYS)


class _AttrBytes(_CompactByteMap):
    __slots__ = ()
    _IDX = _ATTR_IDX
    _KEYS = STORED_ATTRS


class _PosBytes(_CompactByteMap):
    __slots__ = ()
    _IDX = _POS_IDX
    _KEYS = STORED_POSITIONS


class _PersBytes(_CompactByteMap):
    __slots__ = ()
    _IDX = _PERS_IDX
    _KEYS = STORED_PERS


_PLAYER_SLOTS: tuple[str, ...] = (
    "uid",
    "unique_id",
    "name",
    "age",
    "height_cm",
    "nation_id",
    "nation_db_ids",
    "club_nation_db_id",
    "home_grown_nation_ids",
    "home_grown_club_uids",
    "club_uid",
    "club_name",
    "club_name_lower",
    "club_reputation",
    "rep_current",
    "rep_world",
    "raw_morale",
    "team_slot",
    "natural_positions",
    "accomplished_positions",
    "positions",
    "attrs",
    "pers",
    "left_foot",
    "right_foot",
    "ca",
    "pa",
    "transfer_value",
    "wage",
    "contract_end",
    "squad_status",
    "release_clause",
    "conditional_release_clauses",
    "on_loan",
    "loan_parent",
    "loan_parent_uid",
    "has_future_transfer",
    "future_transfer_club",
    "future_transfer_date",
    "club_join_date",
)
_PLAYER_KEY_SET: frozenset[str] = frozenset(_PLAYER_SLOTS) | {"name_lower"}


class _PlayerRec(Mapping[str, Any]):
    """Slotted, read-only Mapping for a player record (~6x less RAM than Python dict)."""

    __slots__ = _PLAYER_SLOTS

    def __init__(self, *values: Any) -> None:
        for slot, val in zip(_PLAYER_SLOTS, values):
            object.__setattr__(self, slot, val)

    def __getitem__(self, key: str) -> Any:
        if key == "name_lower":
            return self.name.lower()
        try:
            return getattr(self, key)
        except AttributeError as exc:
            raise KeyError(key) from exc

    def get(self, key: str, default: Any = None) -> Any:
        if key == "name_lower":
            return self.name.lower()
        return getattr(self, key, default)

    def __contains__(self, key: object) -> bool:
        return key in _PLAYER_KEY_SET

    def __iter__(self) -> Iterator[str]:
        return iter(_PLAYER_SLOTS)

    def __len__(self) -> int:
        return len(_PLAYER_SLOTS)


def _clamp_u8(v: Any, default: int = 10) -> int:
    if v is None:
        return default
    iv = int(v)
    return 0 if iv < 0 else (255 if iv > 255 else iv)


def _intern_opt(s: str | None) -> str | None:
    return sys.intern(s) if s else None


def find_games_dir() -> Path:
    for base in (DEFAULT_FM27_DIR, ALT_FM27_DIR):
        games = base / "games"
        if games.exists():
            return games
    return DEFAULT_FM27_DIR / "games"


def find_tactics_dir() -> Path:
    for base in (DEFAULT_FM27_DIR, ALT_FM27_DIR):
        t = base / "tactics"
        if t.exists():
            return t
    return DEFAULT_FM27_DIR / "tactics"


def list_save_files() -> list[dict[str, Any]]:
    games_dir = find_games_dir()
    if not games_dir.exists():
        return []
    items: list[dict[str, Any]] = []
    for p in games_dir.glob("*.fm"):
        try:
            st = p.stat()
            items.append(
                {
                    "name": p.name,
                    "path": str(p),
                    "size_mb": round(st.st_size / (1024 * 1024), 1),
                    "mtime": st.st_mtime,
                    "mtime_str": time.strftime("%Y-%m-%d %H:%M", time.localtime(st.st_mtime)),
                }
            )
        except OSError:
            continue
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items


def list_tactic_files() -> list[str]:
    tdir = find_tactics_dir()
    if not tdir.exists():
        return []
    return sorted(p.name for p in tdir.glob("*.fmf"))


def _extract_release_clauses(
    contract: Any,
    *,
    is_same_nation: bool | None = None,
) -> tuple[int | None, list[dict[str, Any]]]:
    """Return (active_unconditional_rc, conditional_clauses_info).

    Relegation / non-promotion / higher-division clauses are NOT unconditional buyouts
    and must never override transfer_value or trigger active release-clause pricing.
    """
    if contract is None or not getattr(contract, "clauses", None):
        return None, []
    active_vals: list[int] = []
    cond_list: list[dict[str, Any]] = []
    for c in contract.clauses:
        val = c.value
        if val is None or val <= 0:
            continue
        kind = c.kind.label
        if kind == ClauseKind.MINIMUM_FEE_RELEASE:
            active_vals.append(int(val))
        elif kind == ClauseKind.MINIMUM_FEE_RELEASE_FOREIGN:
            if is_same_nation is False:
                active_vals.append(int(val))
            elif is_same_nation is True:
                cond_list.append({"label": "Для заруб. клубов", "value": int(val)})
            else:
                active_vals.append(int(val))
        elif kind == ClauseKind.MINIMUM_FEE_RELEASE_DOMESTIC:
            if is_same_nation is True:
                active_vals.append(int(val))
            elif is_same_nation is False:
                cond_list.append({"label": "Для внутр. клубов", "value": int(val)})
            else:
                active_vals.append(int(val))
        elif kind in CONDITIONAL_RELEASE_CLAUSE_LABELS:
            cond_list.append({"label": CONDITIONAL_RELEASE_CLAUSE_LABELS[kind], "value": int(val)})
    return (min(active_vals) if active_vals else None), cond_list


def _compact_player(
    p: Any,
    nation_db_map: dict[int, int],
    save_date: date | None = None,
    managed_nation_db_id: int | None = None,
) -> dict[str, Any]:
    a = p.attributes
    attrs = _AttrBytes(bytes(_clamp_u8(getattr(a, k), 10) for k in STORED_ATTRS))
    pers = None
    if p.personality is not None:
        pr = p.personality
        pers = _PersBytes(bytes(_clamp_u8(getattr(pr, k), 10) for k in STORED_PERS))
    pos_obj = p.positions
    positions = _PosBytes(bytes(_clamp_u8(getattr(pos_obj, k), 1) for k in STORED_POSITIONS))

    c = p.contract
    wage = c.wage if c is not None else None
    contract_end = _intern_opt(c.end.isoformat()) if (c is not None and c.end is not None) else None
    squad_status = (
        sys.intern(c.squad_status.label.name)
        if (c is not None and c.squad_status is not None)
        else None
    )
    rep = p.reputation

    nat_db_ids: list[int] = []
    if p.nation_id is not None and p.nation_id in nation_db_map:
        nat_db_ids.append(nation_db_map[p.nation_id])
    for sn in p.second_nation_ids or ():
        if sn in nation_db_map and nation_db_map[sn] not in nat_db_ids:
            nat_db_ids.append(nation_db_map[sn])
    club_nat_db = nation_db_map.get(p.club_nation_id) if p.club_nation_id is not None else None
    is_same_nation = (
        (club_nat_db == managed_nation_db_id)
        if (club_nat_db is not None and managed_nation_db_id is not None)
        else None
    )
    release_clause, conditional_rcs = _extract_release_clauses(c, is_same_nation=is_same_nation)
    hg_clubs = tuple(x for x in (p.home_grown_club_uids or ()) if x is not None)

    on_loan = bool(p.on_loan or (c is not None and c.on_loan))
    future_club: str | None = None
    future_date: str | None = None
    if c is not None and getattr(c, "chain", None) and save_date is not None:
        future_entries = [
            ce
            for ce in c.chain
            if ce.start is not None
            and ce.start > save_date
            and ce.club_uid is not None
            and ce.club_uid != p.club_uid
        ]
        if future_entries:
            future_entries.sort(key=lambda ce: ce.start)
            fe = future_entries[0]
            future_club = _intern_opt(fe.club_name or f"Клуб #{fe.club_uid}")
            future_date = _intern_opt(fe.start.isoformat())

    cname = sys.intern(p.club_name or "Свободный агент")
    cname_l = sys.intern((p.club_name or "").lower())
    join_dt = _intern_opt(p.club_join_date.isoformat()) if getattr(p, "club_join_date", None) else None

    return _PlayerRec(
        p.uid,
        p.unique_id,
        p.name or f"Player #{p.uid}",
        p.age,
        p.height_cm,
        p.nation_id,
        tuple(nat_db_ids),
        club_nat_db,
        tuple(p.home_grown_nation_ids or ()),
        hg_clubs,
        p.club_uid,
        cname,
        cname_l,
        p.club_reputation,
        rep.current if rep else None,
        rep.world if rep else None,
        p.raw_morale,
        p.team_slot,
        tuple(sys.intern(x) for x in p.natural_positions),
        tuple(sys.intern(x) for x in p.accomplished_positions),
        positions,
        attrs,
        pers,
        p.left_foot,
        p.right_foot,
        p.ability.current,
        p.ability.potential,
        p.transfer_value,
        wage,
        contract_end,
        squad_status,
        release_clause,
        tuple(conditional_rcs) if conditional_rcs else (),
        on_loan,
        _intern_opt(p.loan_parent_club_name),
        p.loan_parent_club_uid,
        future_club is not None,
        future_club,
        future_date,
        join_dt,
    )


def _hungarian_max(matrix: list[list[float]]) -> list[int]:
    n = len(matrix)
    if n == 0:
        return []
    m = len(matrix[0])
    if m < n:
        pad = n - m
        matrix = [row + [-1e9] * pad for row in matrix]
        m = n

    max_val = max(max(row) for row in matrix)
    cost = [[max_val - val for val in row] for row in matrix]

    u = [0.0] * (n + 1)
    v = [0.0] * (m + 1)
    p = [0] * (m + 1)
    way = [0] * (m + 1)

    for i in range(1, n + 1):
        p[0] = i
        j0 = 0
        minv = [float("inf")] * (m + 1)
        used = [False] * (m + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = float("inf")
            j1 = 0
            row_cost = cost[i0 - 1]
            for j in range(1, m + 1):
                if not used[j]:
                    cur = row_cost[j - 1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        way[j] = j0
                    if minv[j] < delta:
                        delta = minv[j]
                        j1 = j
            for j in range(m + 1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if p[j0] == 0:
                break
        while True:
            j1 = way[j0]
            p[j0] = p[j1]
            j0 = j1
            if j0 == 0:
                break

    assignment = [-1] * n
    for j in range(1, m + 1):
        if p[j] != 0:
            assignment[p[j] - 1] = j - 1
    return assignment


def _compute_radar_axes(p: dict[str, Any], is_gk: bool) -> list[dict[str, Any]]:
    """Compute FM27-style 8-axis radar polygon values (1..20)."""
    a = p["attrs"]
    avg = lambda *keys: round(sum(a.get(k, 10) for k in keys) / len(keys), 1)
    if is_gk:
        return [
            {"key": "reflexes", "label": "Реакция", "value": avg("reflexes", "one_on_ones")},
            {"key": "agility", "label": "Ловкость", "value": avg("agility", "balance")},
            {"key": "aerial", "label": "Игра в воздухе", "value": avg("aerial_reach", "command_of_area")},
            {"key": "handling", "label": "Игра руками", "value": avg("handling", "communication")},
            {"key": "mental", "label": "Психология", "value": avg("concentration", "decisions", "anticipation")},
            {"key": "positioning", "label": "Выбор позиции", "value": avg("positioning", "rushing_out")},
            {"key": "distribution", "label": "Ввод мяча", "value": avg("throwing", "kicking", "passing")},
            {"key": "physical", "label": "Физика", "value": avg("natural_fitness", "strength", "stamina")},
        ]
    return [
        {"key": "defending", "label": "Навыки защиты", "value": avg("tackling", "marking", "positioning")},
        {"key": "physical", "label": "Физические", "value": avg("stamina", "strength", "balance", "agility", "natural_fitness")},
        {"key": "speed", "label": "Скорость", "value": avg("pace", "acceleration")},
        {"key": "vision", "label": "Видение поля", "value": avg("vision", "passing", "flair", "decisions")},
        {"key": "attacking", "label": "Атакующие", "value": avg("finishing", "off_the_ball", "composure", "long_shots")},
        {"key": "technical", "label": "Технические", "value": avg("dribbling", "first_touch", "technique", "crossing")},
        {"key": "aerial", "label": "Игра в воздухе", "value": avg("jumping_reach", "heading", "bravery")},
        {"key": "mental", "label": "Психологические", "value": avg("anticipation", "concentration", "work_rate", "teamwork", "determination")},
    ]


def _full_player_attrs_payload(p: dict[str, Any], use_hidden: bool = True) -> dict[str, Any]:
    # Always include all attributes (including hidden) so UI can toggle visibility instantly without reloading
    out = dict(p["attrs"])
    pers = p.get("pers") or {}
    for pk, pv in pers.items():
        out[pk] = pv
    return out


def _detect_active_tactic_id(
    tactics: list[dict[str, Any]],
    selections_by_slot: dict[int, int],
    players_by_uid: dict[int, dict[str, Any]],
) -> str | None:
    """Infer which saved tactic matches the team's current starting XI (`selections`)."""
    if not tactics:
        return None
    if not selections_by_slot:
        return tactics[0]["id"]

    best_id = tactics[0]["id"]
    best_score = -1.0
    for idx, t in enumerate(tactics):
        match_score = 0.0
        for s in t["slots"]:
            uid = selections_by_slot.get(s["number"])
            pl = players_by_uid.get(uid) if uid is not None else None
            if pl is None:
                continue
            pos_r, fam, _pen, _rf, _rt = evaluate_position_fit(
                pl, s["ip_pos"], s.get("oop_pos"), allow_retrain=False
            )
            match_score += pos_r
            if fam == "Natural":
                match_score += 8.0
            elif fam == "Accomplished":
                match_score += 4.0
        # Slight tiebreaker in favor of index 0 (first stored slot in FM)
        match_score -= idx * 0.05
        if match_score > best_score:
            best_score = match_score
            best_id = t["id"]
    return best_id


def _public_player_view(
    p: dict[str, Any],
    score_info: dict[str, Any],
    role_key: str,
    *,
    use_hidden: bool,
    save_date: date | None,
    starter_gd: float | None = None,
    our_club_rep: int | None = None,
    transfer_budget: int | None = None,
    free_wage_weekly: int | None = None,
    league_profile: dict[str, Any] | None = None,
    managed_club_uid: int | None = None,
    include_transfer_intel: bool = False,
) -> dict[str, Any]:
    attrs = p["attrs"]
    pers = p.get("pers") or {}
    profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
    is_gk = profile.get("category") == "GK"

    if is_gk:
        key_attrs = {
            "agi": attrs["agility"],
            "ref": attrs["reflexes"],
            "aer": attrs["aerial_reach"],
            "cnt": attrs["concentration"],
            "han": attrs["handling"],
            "1v1": attrs["one_on_ones"],
            "ant": attrs["anticipation"],
            "pos": attrs["positioning"],
            "cmd": attrs["command_of_area"],
            "dec": attrs["decisions"],
            "con": attrs["consistency"],
            "imp": attrs["important_matches"],
            "prs": pers.get("pressure", 10),
        }
    else:
        key_attrs = {
            "pac": attrs["pace"],
            "acc": attrs["acceleration"],
            "sta": attrs["stamina"],
            "jmp": attrs["jumping_reach"],
            "ant": attrs["anticipation"],
            "str": attrs["strength"],
            "cnt": attrs["concentration"],
            "wrk": attrs["work_rate"],
            "nat": attrs["natural_fitness"],
            "dri": attrs["dribbling"],
            "fin": attrs["finishing"],
            "vis": attrs["vision"],
            "cmp": attrs["composure"],
            "pas": attrs["passing"],
            "dec": attrs["decisions"],
            "agr": attrs["aggression"],
            "bal": attrs["balance"],
            "det": attrs["determination"],
            "agi": attrs["agility"],
            "hea": attrs["heading"],
            "prs": pers.get("pressure", 10),
            "imp": attrs["important_matches"],
            "drt": attrs["dirtiness"],
            "pro": pers.get("professionalism", 10),
        }

    delta_gd = (
        round(score_info["gd"] - starter_gd, 2) if starter_gd is not None else None
    )
    thresholds = check_role_thresholds(p, role_key, use_hidden=use_hidden)

    out: dict[str, Any] = {
        "uid": p["uid"],
        "unique_id": p["unique_id"],
        "shortlist_key": shortlist_key(p["unique_id"], p["uid"]),
        "name": p["name"],
        "age": p["age"],
        "height_cm": p["height_cm"],
        "club_uid": p["club_uid"],
        "club_name": p["club_name"],
        "club_reputation": p["club_reputation"],
        "team_slot": p["team_slot"],
        "natural_positions": p["natural_positions"],
        "accomplished_positions": p["accomplished_positions"],
        "transfer_value": p["transfer_value"],
        "wage": p["wage"],
        "contract_end": p["contract_end"],
        "squad_status": p["squad_status"],
        "release_clause": p["release_clause"],
        "conditional_release_clauses": p.get("conditional_release_clauses") or [],
        "on_loan": p["on_loan"],
        "loan_parent": p["loan_parent"],
        "has_future_transfer": p.get("has_future_transfer", False),
        "future_transfer_club": p.get("future_transfer_club"),
        "future_transfer_date": p.get("future_transfer_date"),
        "left_foot": p["left_foot"],
        "right_foot": p["right_foot"],
        "gd": score_info["gd"],
        "raw_gd": score_info["raw_gd"],
        "rating": score_info["rating"],
        "raw_rating": score_info["raw_rating"],
        "pos_rating": score_info["pos_rating"],
        "familiarity": score_info["familiarity"],
        "retrain_from": score_info.get("retrain_from"),
        "retrain_to": score_info.get("retrain_to"),
        "delta_gd": delta_gd,
        "thresholds": thresholds,
        "key_attrs": key_attrs,
        "tags": build_player_tags(p, role_key, use_hidden=use_hidden, save_date=save_date),
    }
    if league_profile is not None:
        out["league_rule"] = evaluate_player_league_rule(p, league_profile, managed_club_uid)

    if include_transfer_intel:
        interest = estimate_transfer_interest(p, our_club_rep, save_date)
        affordability = evaluate_affordability(p, transfer_budget, free_wage_weekly)
        t_score = compute_transfer_score(
            p,
            score_info,
            delta_gd if delta_gd is not None else 0.0,
            interest,
            affordability,
            thresholds,
            use_hidden=use_hidden,
        )
        out["interest"] = interest
        out["affordability"] = affordability
        out["transfer_score"] = t_score

    ea_ovr = ca_pa_to_eafc(p["ca"])
    ea_pot_raw = ca_pa_to_eafc(p["pa"])
    ea_pot = max(ea_pot_raw, ea_ovr) if (ea_pot_raw is not None and ea_ovr is not None) else ea_pot_raw
    out["ca"] = p["ca"]
    out["pa"] = p["pa"]
    out["ea_ovr"] = ea_ovr
    out["ea_pot"] = ea_pot
    return out


class SaveStore:
    def __init__(self) -> None:
        self.save_path: str | None = None
        self.loaded_at: float | None = None
        self.load_seconds: float = 0.0
        self.save_info: dict[str, Any] | None = None
        self.save_date: date | None = None
        self.managed_club: dict[str, Any] | None = None
        self.league_profile: dict[str, Any] = get_league_profile(None, None)
        self.nation_db_map: dict[int, int] = {}
        self.tactics: list[dict[str, Any]] = []
        self.active_tactic_id: str | None = None
        self.selections_by_slot: dict[int, int] = {}
        self.players: list[dict[str, Any]] = []
        self.players_by_uid: dict[int, dict[str, Any]] = {}
        self.players_by_unique_id: dict[int, dict[str, Any]] = {}
        self.clubs_summary: list[dict[str, Any]] = []
        self.clubs_by_unique_id: dict[int, tuple[int, str]] = {}
        self.club_parent_by_uid: dict[int, int] = {}
        self.career_by_uid: dict[int, list[dict[str, Any]]] = {}
        self._career_ready = threading.Event()
        self._career_load_id = 0
        self._current_season_year: int | None = None
        self._first_save_year: int | None = None
        self._presave_reader: PreSaveHistoryReader | None = None
        self._presave_db_version: str | None = None
        self._job_market_cache: dict[str, Any] | None = None

    def load(self, path: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        p = Path(path)
        if not p.exists():
            raise FileNotFoundError(f"Save file not found: {path}")

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with fmsave.open(str(p)) as save:
                info = save.info
                self.save_date = info.game_date
                self.save_info = {
                    "file_name": p.name,
                    "path": str(p),
                    "game": info.game,
                    "build": info.build,
                    "db_version": getattr(info, "db_version", None),
                    "game_date": info.game_date.isoformat() if info.game_date else None,
                }

                managed_list = list(save.managed_clubs())
                mc = managed_list[0] if managed_list else None
                transfer_remaining = None
                wage_budget = None
                wage_payroll = None
                balance = mc.balance if mc else None
                club_rep = None
                club_unique_id = None
                club_nation_local = None

                nation_db_map: dict[int, int] = {}
                try:
                    for n in save.nations():
                        nation_db_map[n.nation_id] = n.database_id
                except Exception:
                    nation_db_map = {}
                self.nation_db_map = nation_db_map

                clubs_by_uniq: dict[int, tuple[int, str]] = {}
                club_parent_by_uid: dict[int, int] = {}
                try:
                    for c_obj in save.clubs():
                        c_uniq = getattr(c_obj, "unique_id", None)
                        if c_uniq is not None:
                            clubs_by_uniq[int(c_uniq)] = (
                                int(c_obj.uid),
                                c_obj.short_name or c_obj.name or f"Клуб #{c_uniq}",
                            )
                        p_uid = getattr(c_obj, "parent_club_uid", None)
                        if p_uid is not None:
                            club_parent_by_uid[int(c_obj.uid)] = int(p_uid)
                        if mc is not None and c_obj.uid == mc.club_uid:
                            club_rep = c_obj.reputation
                            club_unique_id = c_obj.unique_id
                            club_nation_local = c_obj.nation_id
                except Exception:
                    pass
                self.clubs_by_unique_id = clubs_by_uniq
                self.club_parent_by_uid = club_parent_by_uid

                if mc is not None:
                    try:
                        fins = [f for f in save.finances() if f.club_uid == mc.club_uid]
                        if fins:
                            latest = fins[-1]
                            transfer_remaining = latest.transfer_budget_remaining
                            wage_budget = latest.wage_budget_weekly
                            wage_payroll = latest.wage_payroll_weekly
                            if latest.balance is not None:
                                balance = latest.balance
                    except Exception:
                        pass

                club_nation_db = (
                    nation_db_map.get(club_nation_local) if club_nation_local is not None else None
                )
                self.league_profile = get_league_profile(club_nation_db, club_nation_local)

                free_wage = (
                    max(0, wage_budget - wage_payroll)
                    if (wage_budget is not None and wage_payroll is not None)
                    else None
                )
                self.managed_club = (
                    {
                        "club_uid": mc.club_uid,
                        "club_unique_id": club_unique_id,
                        "club_name": mc.club_name,
                        "short_name": mc.club_short_name,
                        "manager_name": mc.manager_name,
                        "reputation": club_rep,
                        "nation_db_id": club_nation_db,
                        "balance": balance,
                        "transfer_budget_remaining": transfer_remaining,
                        "wage_budget_weekly": wage_budget,
                        "wage_payroll_weekly": wage_payroll,
                        "free_wage_weekly": free_wage,
                    }
                    if mc
                    else None
                )

                extracted_tactics: list[dict[str, Any]] = []
                try:
                    for t in save.tactics():
                        if t.team_slot == 0 and len(t.slots) == 11:
                            extracted_tactics.append(convert_fmsave_tactic(t))
                except Exception:
                    extracted_tactics = []
                self.tactics = extracted_tactics

                sel_map: dict[int, int] = {}
                try:
                    for sel in save.selections():
                        if not sel.substitute and sel.team_slot == 0 and sel.player_uid is not None:
                            sel_map[sel.slot] = sel.player_uid
                except Exception:
                    sel_map = {}
                self.selections_by_slot = sel_map

                compact = [
                    _compact_player(pl, nation_db_map, self.save_date, club_nation_db)
                    for pl in save.players()
                ]
                self.players = compact
                self.players_by_uid = {pl["uid"]: pl for pl in compact}
                self.players_by_unique_id = {
                    pl["unique_id"]: pl for pl in compact if pl["unique_id"] is not None
                }
                self.active_tactic_id = _detect_active_tactic_id(
                    self.tactics, self.selections_by_slot, self.players_by_uid
                )

                # Fill club_rep from player records if club table didn't have it
                if self.managed_club and self.managed_club["reputation"] is None:
                    for pl in compact:
                        if pl["club_uid"] == self.managed_club["club_uid"] and pl["club_reputation"]:
                            self.managed_club["reputation"] = pl["club_reputation"]
                            break

                club_counts: dict[int, tuple[str, int, int | None]] = {}
                for pl in compact:
                    cuid = pl["club_uid"]
                    if cuid is not None:
                        if cuid in club_counts:
                            nm, cnt, rep = club_counts[cuid]
                            club_counts[cuid] = (nm, cnt + 1, rep)
                        else:
                            club_counts[cuid] = (pl["club_name"], 1, pl["club_reputation"])
                self.clubs_summary = sorted(
                    [
                        {"club_uid": uid, "club_name": nm, "count": cnt, "reputation": rep}
                        for uid, (nm, cnt, rep) in club_counts.items()
                    ],
                    key=lambda c: (c["reputation"] or 0, c["count"]),
                    reverse=True,
                )

        self.save_path = str(p)
        self.loaded_at = time.time()
        self.load_seconds = round(time.perf_counter() - t0, 2)
        self._job_market_cache = None
        gc.collect()

        # Launch background career-history loader (doesn't add latency to initial save load)
        if self.save_date:
            cur_sy = self.save_date.year if self.save_date.month >= 7 else (self.save_date.year - 1)
        else:
            cur_sy = 2028
        self._current_season_year = cur_sy
        self._career_load_id += 1
        load_id = self._career_load_id
        self.career_by_uid = {}
        self._career_ready.clear()
        db_ver = self.save_info.get("db_version")
        threading.Thread(
            target=self._load_career_bg,
            args=(str(p), load_id, cur_sy, db_ver),
            daemon=True,
        ).start()

        return self.summary()

    def _load_career_bg(
        self, path: str, load_id: int, current_season_year: int, db_version: str | None = None
    ) -> None:
        """Read player_season_history + player_season_stats and open FM27 pre-save DB in background."""
        # Open FM27 pre-save career history index (pl_hist_*.dat) if installed locally
        if self._presave_reader is None or self._presave_db_version != db_version:
            reader = PreSaveHistoryReader.open_for_db_version(db_version)
            if load_id == self._career_load_id:
                self._presave_reader = reader
                self._presave_db_version = db_version

        official_kinds = {"league", "cup", "continental"}
        valid_uids = self.players_by_uid
        # Compact list accumulator: (uid, season_year, club_uid) -> list of 22 numeric/str fields (~9x less RAM than dicts)
        # idx: 0=sy, 1=club_uid, 2=club_name, 3=is_cur, 4=apps, 5=starts, 6=subs, 7=g, 8=a, 9=pm,
        #      10=cs, 11=ga, 12=ra, 13=rsum, 14=xg, 15=xa, 16=lg_apps, 17=lg_g, 18=lg_a, 19=lg_pm,
        #      20=lg_cs, 21=lg_ga, 22=lg_ra, 23=lg_rsum
        agg: dict[tuple[int, int, int | None], list[Any]] = {}
        min_hist_year: int | None = None

        def _add_rec(rec: Any, season_year: int, is_current: bool) -> None:
            uid = rec.player_uid
            if uid not in valid_uids:
                return
            k_val = rec.kind.value if hasattr(rec.kind, "value") else str(rec.kind)
            if k_val not in official_kinds:
                return
            starts = int(rec.starts or 0)
            subs = int(rec.substitute_appearances or 0)
            apps = starts + subs
            key = (uid, season_year, rec.club_uid)
            row = agg.get(key)
            if row is None:
                cname = sys.intern(rec.club_short_name or rec.club_name or "Неизвестный клуб")
                row = [
                    season_year, rec.club_uid, cname, is_current,
                    0, 0, 0, 0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0,
                    0, 0, 0, 0, 0, 0, 0, 0.0,
                ]
                agg[key] = row
            g = int(rec.goals or 0)
            a = int(rec.assists or 0)
            pm = int(rec.player_of_the_match or 0)
            cs = int(rec.clean_sheets or 0)
            ga = int(rec.goals_allowed or 0)
            ra = int(rec.rated_appearances or 0)
            rsum = float(rec.average_rating) * ra if (ra > 0 and rec.average_rating is not None) else 0.0

            row[4] += apps
            row[5] += starts
            row[6] += subs
            row[7] += g
            row[8] += a
            row[9] += pm
            row[10] += cs
            row[11] += ga
            if ra > 0 and rec.average_rating is not None:
                row[12] += ra
                row[13] += rsum
            row[14] += float(rec.expected_goals or 0.0)
            row[15] += float(rec.expected_assists or 0.0)

            if k_val == "league":
                row[16] += apps
                row[17] += g
                row[18] += a
                row[19] += pm
                row[20] += cs
                row[21] += ga
                if ra > 0 and rec.average_rating is not None:
                    row[22] += ra
                    row[23] += rsum

        extra_clubs_by_uniq: dict[int, tuple[int | None, str]] = {}
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                with fmsave.open(path) as save:
                    for h in save.player_season_history():
                        if h.season_year is None:
                            continue
                        sy = int(h.season_year)
                        if min_hist_year is None or sy < min_hist_year:
                            min_hist_year = sy
                        _add_rec(h, sy, is_current=False)
                    for st in save.player_season_stats():
                        _add_rec(st, current_season_year, is_current=True)
                    # Recover omitted/extended/historical club names (e.g. U23 / B-teams) from game_db
                    try:
                        ci = save._context.club_index()
                        tl = ci.table_layout
                        if tl is not None and ci.record_spans:
                            first_span = min(ci.record_spans, key=lambda sp: sp.record_start)
                            header = first_span.record_start - tl.header_bytes
                            with save._context.section("game_db") as game_db:
                                walked = walk_club_table(game_db, header, tl)
                                if walked:
                                    known_uniq = self.clubs_by_unique_id
                                    for wr in walked:
                                        u_id = int(wr.unique_id)
                                        if u_id in known_uniq:
                                            continue
                                        cur = wr.body_start + 1 + tl.prefix_bytes
                                        if game_db[wr.body_start] == tl.extended_variant:
                                            cur += tl.extended_prefix_bytes
                                        l1 = struct.unpack_from("<I", game_db, cur)[0]
                                        long_n = game_db[cur + 4 : cur + 4 + l1].decode("utf-8", errors="ignore").strip()
                                        cur2 = cur + 4 + l1
                                        l2 = struct.unpack_from("<I", game_db, cur2)[0]
                                        short_n = game_db[cur2 + 4 : cur2 + 4 + l2].decode("utf-8", errors="ignore").strip()
                                        nm = short_n or long_n
                                        if nm:
                                            extra_clubs_by_uniq[u_id] = (None, nm)
                    except Exception:
                        pass
        except Exception:
            if load_id == self._career_load_id:
                self._career_ready.set()
            return

        by_uid: dict[int, list[tuple[Any, ...]]] = {}
        for (uid, _sy, _cuid), row in agg.items():
            if row[4] == 0 and not row[3]:
                continue
            by_uid.setdefault(uid, []).append(tuple(row))
        agg.clear()

        if load_id == self._career_load_id:
            if extra_clubs_by_uniq:
                merged_clubs = dict(self.clubs_by_unique_id)
                merged_clubs.update(extra_clubs_by_uniq)
                self.clubs_by_unique_id = merged_clubs
            self._first_save_year = min_hist_year if min_hist_year is not None else current_season_year
            self.career_by_uid = by_uid
            self._career_ready.set()
            gc.collect()

    @staticmethod
    def _unpack_career_tuple(t: tuple[Any, ...]) -> dict[str, Any]:
        cuid = t[1]
        is_cur = bool(t[3])
        return {
            "season_year": t[0],
            "club_uid": cuid,
            "club_key": f"uid:{cuid}" if cuid is not None else "none",
            "club_name": t[2],
            "is_current": is_cur,
            "is_presave": False,
            "is_youth": False,
            "order_in_year": 1 if is_cur else 0,
            "fee_gbp": None,
            "apps": t[4],
            "starts": t[5],
            "subs": t[6],
            "goals": t[7],
            "assists": t[8],
            "potm": t[9],
            "clean_sheets": t[10],
            "goals_allowed": t[11],
            "rated_apps": t[12],
            "rating_sum": t[13],
            "xg": t[14],
            "xa": t[15],
            "league_apps": t[16],
            "league_goals": t[17],
            "league_assists": t[18],
            "league_potm": t[19],
            "league_clean_sheets": t[20],
            "league_goals_allowed": t[21],
            "league_rated_apps": t[22],
            "league_rating_sum": t[23],
        }

    def get_player_career(self, uid: int) -> dict[str, Any]:
        """Build chronological club-stint summary + per-season breakdown (pre-save + in-save)."""
        self._career_ready.wait(timeout=15.0)
        raw_save_tuples = self.career_by_uid.get(uid) or []
        raw_save_rows = [self._unpack_career_tuple(t) for t in raw_save_tuples]
        pl = self.players_by_uid.get(uid)
        cur_sy = self._current_season_year or 2028
        first_save_year = self._first_save_year if self._first_save_year is not None else cur_sy

        # 1. Clean in-save rows
        by_year_save: dict[int, list[dict[str, Any]]] = {}
        for r in raw_save_rows:
            by_year_save.setdefault(r["season_year"], []).append(dict(r))

        in_save_cleaned: list[dict[str, Any]] = []
        in_save_years: set[int] = set()
        for sy in sorted(by_year_save.keys()):
            yr_rows = by_year_save[sy]
            for r in yr_rows:
                if r["apps"] == 0 and not r["is_current"]:
                    continue
                in_save_cleaned.append(r)
                in_save_years.add(sy)

        # 2. Fetch pre-save rows from FM27's local pl_hist_*.dat (if installed)
        presave_rows: list[dict[str, Any]] = []
        has_presave_source = self._presave_reader is not None
        if self._presave_reader is not None and pl and pl.get("unique_id"):
            raw_pre = self._presave_reader.get_player_records(pl["unique_id"])
            by_year_pre: dict[int, list[dict[str, Any]]] = {}
            for pr in raw_pre:
                sy = pr["season_year"]
                # Skip placeholder rows (apps=255) and seasons already covered by the save
                if pr["league_apps"] is None:
                    continue
                if sy >= first_save_year or sy in in_save_years:
                    continue
                c_uniq = pr["club_unique_id"]
                if c_uniq > 0 and c_uniq in self.clubs_by_unique_id:
                    cuid, cname = self.clubs_by_unique_id[c_uniq]
                    ckey = f"uid:{cuid}" if cuid is not None else f"uniq:{c_uniq}"
                elif c_uniq > 0:
                    cuid = None
                    cname = f"Клуб #{c_uniq}"
                    ckey = f"uniq:{c_uniq}"
                else:
                    cuid = None
                    cname = "Без клуба"
                    ckey = "none"

                lg_apps = int(pr["league_apps"])
                lg_goals = int(pr["league_goals"] or 0)
                by_year_pre.setdefault(sy, []).append(
                    {
                        "season_year": sy,
                        "club_uid": cuid,
                        "club_key": ckey,
                        "club_name": cname,
                        "is_current": False,
                        "is_presave": True,
                        "is_loan": bool(pr["is_loan"]),
                        "is_youth": bool(pr["is_youth"]),
                        "loan_from": None,
                        "order_in_year": pr["order_in_year"],
                        "fee_gbp": pr["fee_gbp"],
                        "apps": lg_apps,
                        "starts": 0,
                        "subs": 0,
                        "goals": lg_goals,
                        "assists": 0,
                        "potm": 0,
                        "clean_sheets": 0,
                        "goals_allowed": 0,
                        "rated_apps": 0,
                        "rating_sum": 0.0,
                        "xg": 0.0,
                        "xa": 0.0,
                        "league_apps": lg_apps,
                        "league_goals": lg_goals,
                        "league_assists": 0,
                        "league_potm": 0,
                        "league_clean_sheets": 0,
                        "league_goals_allowed": 0,
                        "league_rated_apps": 0,
                        "league_rating_sum": 0.0,
                    }
                )
            # Collapse redundant 0-app youth rows in years where the player already made appearances
            for sy in sorted(by_year_pre.keys()):
                yr_list = by_year_pre[sy]
                has_played = any(x["league_apps"] > 0 for x in yr_list)
                for x in yr_list:
                    if has_played and x["league_apps"] == 0:
                        continue
                    presave_rows.append(x)

        # 3. Combine chronologically: oldest -> newest
        cleaned: list[dict[str, Any]] = presave_rows + in_save_cleaned
        cleaned.sort(
            key=lambda r: (
                r["season_year"],
                1 if r["is_current"] else 0,
                r.get("order_in_year", 0),
                r["league_apps"],
            )
        )

        # 4. Detect 2nd/reserve/B-teams & chronological loans
        _res_suffix_re = re.compile(
            r"\s+(?:2|3|II|III|B|C|U23|U22|U21|U20|U19|U18|Reserves|Res\.|B-Team|Next Gen|Futuro|Primavera|Castilla|Atl[eè]tic|Mestalla|Promesas|Vetusta|Fabril|Mirandilla|Sanse|Amateur(?:e|s)?|Juvenil(?:\s+[A-Z0-9]+)?)$",
            re.IGNORECASE,
        )
        _res_prefix_re = re.compile(r"^(?:Jong|Young)\s+", re.IGNORECASE)
        _res_aliases = (
            ("zebre", "juventus"),
            ("milan", "casciavit"),
            ("inter", "blu-neri"),
            ("real madrid", "r. madrid"),
            ("atletico", "a. madrid"),
            ("athletic", "a. bilbao"),
            ("bilbao athletic", "athletic"),
            ("real sociedad", "r. sociedad"),
            ("sanse", "sociedad"),
            ("mestalla", "valencia"),
            ("barca", "barcelona"),
            ("barça", "barcelona"),
            ("bergamo", "atalanta"),
        )

        def _norm_club(name: str) -> str:
            s = re.sub(r"[^a-zа-я0-9]+", " ", (name or "").lower()).strip()
            for tok in ("fc ", "cf ", "sc ", "ac ", "as ", "us ", "ss ", "rc ", "ogc ", "olympique ", "stade ", "sporting "):
                if s.startswith(tok) and len(s) > len(tok) + 2:
                    s = s[len(tok):].strip()
            return s

        def _detect_reserve(cname: str, cuid: int | None) -> tuple[bool, str | None, int | None]:
            p_uid = self.club_parent_by_uid.get(cuid) if cuid is not None else None
            nm = (cname or "").strip()
            if _res_suffix_re.search(nm):
                base = _res_suffix_re.sub("", nm).strip()
                return True, _norm_club(base), p_uid
            if _res_prefix_re.match(nm):
                base = _res_prefix_re.sub("", nm).strip()
                return True, _norm_club(base), p_uid
            low_nm = nm.lower()
            if low_nm in ("bilbao athletic", "real madrid castilla", "barça atlètic", "barca atletic", "milan futuro"):
                return True, _norm_club(nm), p_uid
            if p_uid is not None:
                return True, _norm_club(nm), p_uid
            return False, None, None

        def _is_reserve_of(row: dict[str, Any], main_uid: int | None, main_name: str) -> bool:
            if not row.get("is_reserve"):
                return False
            if row.get("parent_club_uid") is not None and main_uid is not None and row["parent_club_uid"] == main_uid:
                return True
            base = row.get("reserve_base") or ""
            m_norm = _norm_club(main_name)
            if base and m_norm:
                if base == m_norm:
                    return True
                if len(base) >= 3 and (base in m_norm or m_norm in base):
                    return True
                for a, b in _res_aliases:
                    if (a in base and b in m_norm) or (b in base and a in m_norm):
                        return True
            return False

        for r in cleaned:
            is_res, res_base, p_uid = _detect_reserve(r["club_name"], r["club_uid"])
            r["is_reserve"] = is_res
            r["reserve_base"] = res_base
            r["parent_club_uid"] = p_uid

        join_year = None
        if pl and pl.get("club_join_date"):
            try:
                jd = date.fromisoformat(pl["club_join_date"])
                join_year = jd.year if jd.month >= 7 else (jd.year - 1)
            except ValueError:
                join_year = None

        cur_club_uid = pl["club_uid"] if pl else None
        cur_club_name = pl["club_name"] if pl else None
        cur_on_loan = bool(pl["on_loan"]) if pl else False
        cur_loan_parent = pl.get("loan_parent") if pl else None

        def _nearest_non_reserve(start_i: int, step: int) -> dict[str, Any] | None:
            j = start_i + step
            while 0 <= j < len(cleaned):
                cand = cleaned[j]
                if not cand.get("is_reserve") and not cand.get("is_loan"):
                    return cand
                j += step
            return None

        for idx, r in enumerate(cleaned):
            if r["is_presave"]:
                is_loan = bool(r.get("is_loan"))
                loan_from = None
                if is_loan:
                    prev_p = _nearest_non_reserve(idx, -1)
                    next_p = _nearest_non_reserve(idx, 1)
                    if prev_p and next_p and prev_p["club_key"] == next_p["club_key"] and r["club_key"] != prev_p["club_key"]:
                        loan_from = prev_p["club_name"]
                r["is_loan"] = is_loan
                r["loan_from"] = loan_from
            else:
                is_loan = False
                loan_from = None
                if r["is_current"] and cur_on_loan and r["club_uid"] == cur_club_uid:
                    is_loan = True
                    loan_from = cur_loan_parent
                elif (
                    not r["is_current"]
                    and not r["is_reserve"]
                    and not cur_on_loan
                    and cur_club_uid is not None
                    and r["club_uid"] != cur_club_uid
                    and join_year is not None
                    and r["season_year"] >= join_year
                ):
                    is_loan = True
                    loan_from = cur_club_name
                elif not r["is_reserve"]:
                    prev_p = _nearest_non_reserve(idx, -1)
                    next_p = _nearest_non_reserve(idx, 1)
                    if prev_p and next_p and prev_p["club_key"] == next_p["club_key"] and r["club_key"] != prev_p["club_key"]:
                        is_loan = True
                        loan_from = prev_p["club_name"]
                r["is_loan"] = is_loan
                r["loan_from"] = loan_from

        def _fmt_season(y: int) -> str:
            return f"{y}/{str(y + 1)[-2:]}"

        has_presave_rows = any(r["is_presave"] for r in cleaned)

        seasons_out: list[dict[str, Any]] = []
        for r in cleaned:
            is_pre = r["is_presave"]
            if is_pre:
                avg_r = None
            else:
                # Prefer league avg rating (matches FM27 Career History), fallback to official avg
                if r["league_rated_apps"] > 0:
                    avg_r = round(r["league_rating_sum"] / r["league_rated_apps"], 2)
                elif r["rated_apps"] > 0:
                    avg_r = round(r["rating_sum"] / r["rated_apps"], 2)
                else:
                    avg_r = None
            seasons_out.append(
                {
                    "season_year": r["season_year"],
                    "season_label": _fmt_season(r["season_year"]),
                    "club_uid": r["club_uid"],
                    "club_name": r["club_name"],
                    "is_loan": r["is_loan"],
                    "is_reserve": r["is_reserve"],
                    "is_sub_row": False,
                    "loan_from": r["loan_from"],
                    "is_youth": bool(r.get("is_youth") and r["league_apps"] == 0),
                    "is_current": r["is_current"],
                    "is_presave": is_pre,
                    "has_in_save": not is_pre,
                    "fee_gbp": r.get("fee_gbp"),
                    # League stats (consistent across pre-save + in-save!)
                    "league_apps": r["league_apps"],
                    "league_goals": r["league_goals"],
                    "league_assists": None if is_pre else r["league_assists"],
                    "league_potm": None if is_pre else r["league_potm"],
                    "league_clean_sheets": None if is_pre else r["league_clean_sheets"],
                    "league_goals_allowed": None if is_pre else r["league_goals_allowed"],
                    # All official competitions (for in-save tooltip / cup details)
                    "apps": r["apps"],
                    "starts": r["starts"],
                    "subs": r["subs"],
                    "goals": r["goals"],
                    "assists": None if is_pre else r["assists"],
                    "ga": r["league_goals"] if is_pre else (r["league_goals"] + r["league_assists"]),
                    "potm": None if is_pre else r["potm"],
                    "clean_sheets": None if is_pre else r["clean_sheets"],
                    "goals_allowed": None if is_pre else r["goals_allowed"],
                    "avg_rating": avg_r,
                    "xg": round(r["xg"], 2),
                    "xa": round(r["xa"], 2),
                }
            )

        # 5. Aggregate by continuous permanent club spell!
        #    Drops to a 2nd/B/U23 team or loans out do NOT split the parent club's total matches;
        #    instead, the parent club shows ONE combined total row, while each 2nd-team drop or
        #    loan spell is emitted as its own separate sub-row directly underneath it.
        def _agg_rows_to_stint(
            rows_grp: list[dict[str, Any]],
            *,
            is_loan: bool = False,
            is_reserve: bool = False,
            is_sub_row: bool = False,
            loan_from: str | None = None,
            parent_club_name: str | None = None,
        ) -> dict[str, Any]:
            start_y = min(x["season_year"] for x in rows_grp)
            end_y = max(x["season_year"] for x in rows_grp)
            period = _fmt_season(start_y) if start_y == end_y else f"{_fmt_season(start_y)} – {_fmt_season(end_y)}"
            has_pre = any(x["is_presave"] for x in rows_grp)
            has_save = any(not x["is_presave"] for x in rows_grp)
            lg_ra = sum(x["league_rated_apps"] for x in rows_grp)
            lg_rsum = sum(x["league_rating_sum"] for x in rows_grp)
            ra = sum(x["rated_apps"] for x in rows_grp)
            rsum = sum(x["rating_sum"] for x in rows_grp)
            if lg_ra > 0:
                avg_r = round(lg_rsum / lg_ra, 2)
            elif ra > 0:
                avg_r = round(rsum / ra, 2)
            else:
                avg_r = None
            lg_apps = sum(x["league_apps"] for x in rows_grp)
            lg_goals = sum(x["league_goals"] for x in rows_grp)
            lg_assists = sum(x["league_assists"] for x in rows_grp)
            lg_potm = sum(x["league_potm"] for x in rows_grp)
            lg_cs = sum(x["league_clean_sheets"] for x in rows_grp)
            lg_ga = sum(x["league_goals_allowed"] for x in rows_grp)
            all_youth = all(bool(x.get("is_youth")) for x in rows_grp)
            ref = rows_grp[-1]
            eff_loan_from = loan_from or next((x.get("loan_from") for x in rows_grp if x.get("loan_from")), None)
            return {
                "period": period,
                "start_year": start_y,
                "end_year": end_y,
                "seasons_count": len({x["season_year"] for x in rows_grp}),
                "club_uid": ref["club_uid"],
                "club_name": ref["club_name"],
                "is_loan": is_loan,
                "is_reserve": is_reserve,
                "is_sub_row": is_sub_row,
                "loan_from": eff_loan_from,
                "parent_club_name": parent_club_name,
                "is_youth": bool(all_youth and lg_apps == 0 and not is_reserve),
                "is_current": any(x["is_current"] for x in rows_grp),
                "is_presave": has_pre and not has_save,
                "has_presave": has_pre,
                "has_in_save": has_save,
                "league_apps": lg_apps,
                "league_goals": lg_goals,
                "league_assists": lg_assists if has_save else None,
                "league_potm": lg_potm if has_save else None,
                "league_clean_sheets": lg_cs if has_save else None,
                "league_goals_allowed": lg_ga if has_save else None,
                "apps": sum(x["apps"] for x in rows_grp),
                "starts": sum(x["starts"] for x in rows_grp),
                "subs": sum(x["subs"] for x in rows_grp),
                "goals": sum(x["goals"] for x in rows_grp),
                "assists": sum(x["assists"] for x in rows_grp) if has_save else None,
                "ga": (lg_goals + lg_assists) if has_save else lg_goals,
                "potm": sum(x["potm"] for x in rows_grp) if has_save else None,
                "clean_sheets": sum(x["clean_sheets"] for x in rows_grp) if has_save else None,
                "goals_allowed": sum(x["goals_allowed"] for x in rows_grp) if has_save else None,
                "avg_rating": avg_r,
                "xg": round(sum(x["xg"] for x in rows_grp), 2),
                "xa": round(sum(x["xa"] for x in rows_grp), 2),
            }

        spells: list[dict[str, Any]] = []
        for idx, r in enumerate(cleaned):
            active = spells[-1] if spells else None

            if r["is_loan"]:
                if active is not None and active["kind"] == "permanent" and r["club_key"] != active["club_key"]:
                    active["sub_rows"].append(r)
                else:
                    # Standalone loan (e.g. player's very first season is on loan)
                    if active is not None and active["kind"] == "loan" and active["club_key"] == r["club_key"] and r["season_year"] <= active["last_year"] + 1:
                        active["main_rows"].append(r)
                        active["last_year"] = max(active["last_year"], r["season_year"])
                    else:
                        spells.append({
                            "kind": "loan",
                            "club_key": r["club_key"],
                            "club_uid": r["club_uid"],
                            "club_name": r["club_name"],
                            "last_year": r["season_year"],
                            "main_rows": [r],
                            "sub_rows": [],
                        })
                continue

            if r["is_reserve"]:
                # Belongs to current permanent parent club?
                if active is not None and active["kind"] == "permanent":
                    belongs_to_active = (
                        _is_reserve_of(r, active["club_uid"], active["club_name"])
                        or r["season_year"] == active["last_year"]
                    )
                    if not belongs_to_active:
                        # Also check if sandwiched before another row of the same active parent club
                        nxt = _nearest_non_reserve(idx, 1)
                        if nxt is not None and nxt["club_key"] == active["club_key"]:
                            belongs_to_active = True
                    if belongs_to_active:
                        active["sub_rows"].append(r)
                        active["last_year"] = max(active["last_year"], r["season_year"])
                        continue

                # Or precedes its parent club's first-team debut?
                nxt = _nearest_non_reserve(idx, 1)
                if nxt is not None and _is_reserve_of(r, nxt["club_uid"], nxt["club_name"]):
                    spells.append({
                        "kind": "permanent",
                        "club_key": nxt["club_key"],
                        "club_uid": nxt["club_uid"],
                        "club_name": nxt["club_name"],
                        "last_year": r["season_year"],
                        "main_rows": [],
                        "sub_rows": [r],
                    })
                    continue

                # Standalone 2nd-team spell (never appeared for parent first team)
                if active is not None and active["kind"] == "reserve" and active["club_key"] == r["club_key"]:
                    active["main_rows"].append(r)
                    active["last_year"] = max(active["last_year"], r["season_year"])
                else:
                    spells.append({
                        "kind": "reserve",
                        "club_key": r["club_key"],
                        "club_uid": r["club_uid"],
                        "club_name": r["club_name"],
                        "last_year": r["season_year"],
                        "main_rows": [r],
                        "sub_rows": [],
                    })
                continue

            # Permanent main-club row
            if active is not None and active["kind"] == "permanent" and active["club_key"] == r["club_key"]:
                active["main_rows"].append(r)
                active["last_year"] = max(active["last_year"], r["season_year"])
            else:
                spells.append({
                    "kind": "permanent",
                    "club_key": r["club_key"],
                    "club_uid": r["club_uid"],
                    "club_name": r["club_name"],
                    "last_year": r["season_year"],
                    "main_rows": [r],
                    "sub_rows": [],
                })

        # Emit final stints list in FM27 order (newest spell at top; sub-rows directly beneath their parent club!)
        stints_out: list[dict[str, Any]] = []
        for sp in reversed(spells):
            if sp["kind"] == "loan":
                stints_out.append(_agg_rows_to_stint(sp["main_rows"], is_loan=True))
                continue
            if sp["kind"] == "reserve":
                stints_out.append(_agg_rows_to_stint(sp["main_rows"], is_reserve=True))
                continue

            # Permanent spell: build sub-rows (grouped by reserve club or distinct loan stint)
            sub_stints: list[dict[str, Any]] = []
            # 1) All drops to the same 2nd/reserve team during this spell merge into ONE clean 2nd-team row
            res_by_key: dict[str, list[dict[str, Any]]] = {}
            loan_rows: list[dict[str, Any]] = []
            for sr in sp["sub_rows"]:
                if sr["is_loan"]:
                    loan_rows.append(sr)
                else:
                    res_by_key.setdefault(sr["club_key"], []).append(sr)

            for _rk, rlist in res_by_key.items():
                sub_stints.append(
                    _agg_rows_to_stint(
                        rlist,
                        is_reserve=True,
                        is_sub_row=bool(sp["main_rows"]),
                        parent_club_name=sp["club_name"],
                    )
                )

            # 2) Loans: merge consecutive seasons at the same loan club, keep separate loan spells distinct
            loan_groups: list[list[dict[str, Any]]] = []
            for lr in loan_rows:
                if (
                    loan_groups
                    and loan_groups[-1][-1]["club_key"] == lr["club_key"]
                    and lr["season_year"] <= loan_groups[-1][-1]["season_year"] + 1
                ):
                    loan_groups[-1].append(lr)
                else:
                    loan_groups.append([lr])
            for lg in loan_groups:
                sub_stints.append(
                    _agg_rows_to_stint(
                        lg,
                        is_loan=True,
                        is_sub_row=bool(sp["main_rows"]),
                        loan_from=sp["club_name"],
                        parent_club_name=sp["club_name"],
                    )
                )

            # Newest sub-rows first
            sub_stints.sort(key=lambda x: (1 if x["is_current"] else 0, x["end_year"], x["start_year"]), reverse=True)

            # If a loan sub-row is the player's CURRENT active club, show it right at the top above the parent club
            cur_subs = [s for s in sub_stints if s["is_current"]]
            other_subs = [s for s in sub_stints if not s["is_current"]]
            for cs in cur_subs:
                cs["is_sub_row"] = False
                stints_out.append(cs)

            if sp["main_rows"]:
                stints_out.append(_agg_rows_to_stint(sp["main_rows"]))

            stints_out.extend(other_subs)

        # 6. Totals (League-primary matching FM27 Career History + in-save extras)
        has_any_in_save = any(not r["is_presave"] for r in cleaned)
        tot_apps = sum(r["apps"] for r in cleaned)
        tot_league = sum(r["league_apps"] for r in cleaned)
        tot_lg_goals = sum(r["league_goals"] for r in cleaned)
        tot_lg_assists = sum(r["league_assists"] for r in cleaned)
        tot_lg_potm = sum(r["league_potm"] for r in cleaned)
        tot_lg_cs = sum(r["league_clean_sheets"] for r in cleaned)
        tot_lg_ga = sum(r["league_goals_allowed"] for r in cleaned)
        tot_lg_ra = sum(r["league_rated_apps"] for r in cleaned)
        tot_lg_rsum = sum(r["league_rating_sum"] for r in cleaned)
        tot_ra = sum(r["rated_apps"] for r in cleaned)
        tot_rsum = sum(r["rating_sum"] for r in cleaned)
        if tot_lg_ra > 0:
            tot_avg = round(tot_lg_rsum / tot_lg_ra, 2)
        elif tot_ra > 0:
            tot_avg = round(tot_rsum / tot_ra, 2)
        else:
            tot_avg = None

        # Reverse seasons so newest season is at the top (stints_out is already newest-first)
        seasons_out.reverse()

        return {
            "stints": stints_out,
            "seasons": seasons_out,
            "has_presave": has_presave_rows,
            "presave_available": has_presave_source,
            "first_save_season": _fmt_season(first_save_year),
            "totals": {
                "apps": tot_apps,
                "league_apps": tot_league,
                "league_goals": tot_lg_goals,
                "goals": tot_lg_goals,
                "assists": tot_lg_assists if has_any_in_save else None,
                "ga": tot_lg_goals + (tot_lg_assists if has_any_in_save else 0),
                "potm": tot_lg_potm if has_any_in_save else None,
                "clean_sheets": tot_lg_cs if has_any_in_save else None,
                "goals_allowed": tot_lg_ga if has_any_in_save else None,
                "avg_rating": tot_avg,
                "has_in_save": has_any_in_save,
            },
            "current_season_label": _fmt_season(cur_sy),
        }

    def summary(self) -> dict[str, Any]:
        return {
            "loaded": self.save_path is not None,
            "load_seconds": self.load_seconds,
            "save_info": self.save_info,
            "managed_club": self.managed_club,
            "league_profile": self.league_profile,
            "player_count": len(self.players),
            "unique_id_count": len(self.players_by_unique_id),
            "tactics": self.tactics,
            "active_tactic_id": self.active_tactic_id,
            "tactic_files_on_disk": list_tactic_files(),
        }

    def get_club_squad(self, club_uid: int | None, include_youth: bool = True) -> list[dict[str, Any]]:
        if club_uid is None:
            return []
        if include_youth:
            return [p for p in self.players if p["club_uid"] == club_uid]
        return [p for p in self.players if p["club_uid"] == club_uid and p["team_slot"] == 0]

    def analyze_tactic(
        self,
        tactic: dict[str, Any],
        *,
        club_uid: int | None = None,
        use_hidden: bool = True,
        include_youth: bool = False,
        weight_model: str = "hybrid",
        lang: str = "ru",
    ) -> dict[str, Any]:
        slots = tactic["slots"]
        key_skills = analyze_tactic_key_skills(
            slots, use_hidden=use_hidden, weight_model=weight_model
        )

        target_club_uid = (
            club_uid
            if club_uid is not None
            else (self.managed_club["club_uid"] if self.managed_club else None)
        )
        squad = self.get_club_squad(target_club_uid, include_youth=include_youth)

        score_matrix: list[list[dict[str, Any]]] = []
        gd_matrix: list[list[float]] = []
        retrain_score_matrix: list[list[dict[str, Any]]] = []
        retrain_gd_matrix: list[list[float]] = []
        for s in slots:
            row_info = []
            row_gd = []
            r_row_info = []
            r_row_gd = []
            for pl in squad:
                sc = score_player_for_slot(
                    pl,
                    s["role_profile"],
                    s["ip_pos"],
                    s.get("oop_pos"),
                    use_hidden=use_hidden,
                    allow_retrain=False,
                    weight_model=weight_model,
                )
                row_info.append(sc)
                row_gd.append(sc["gd"])

                rsc = score_player_for_slot(
                    pl,
                    s["role_profile"],
                    s["ip_pos"],
                    s.get("oop_pos"),
                    use_hidden=use_hidden,
                    allow_retrain=True,
                    weight_model=weight_model,
                )
                r_row_info.append(rsc)
                r_row_gd.append(rsc["gd"])
            score_matrix.append(row_info)
            gd_matrix.append(row_gd)
            retrain_score_matrix.append(r_row_info)
            retrain_gd_matrix.append(r_row_gd)

        best_assignment = _hungarian_max(gd_matrix) if squad else []
        retrain_assignment = _hungarian_max(retrain_gd_matrix) if squad else []
        is_managed = (
            self.managed_club is not None and target_club_uid == self.managed_club["club_uid"]
        )

        slot_results: list[dict[str, Any]] = []
        retrain_slot_results: list[dict[str, Any]] = []
        retrain_suggestions: list[dict[str, Any]] = []
        total_best_gd = 0.0
        total_retrain_gd = 0.0
        total_current_gd = 0.0
        best_ratings: list[float] = []
        retrain_ratings: list[float] = []
        current_ratings: list[float] = []

        for idx, s in enumerate(slots):
            role_key = s["role_profile"]
            best_player_view = None
            backup_player_view = None

            if idx < len(best_assignment) and 0 <= best_assignment[idx] < len(squad):
                b_idx = best_assignment[idx]
                best_pl = squad[b_idx]
                best_sc = score_matrix[idx][b_idx]
                best_player_view = _public_player_view(
                    best_pl,
                    best_sc,
                    role_key,
                    use_hidden=use_hidden,
                    save_date=self.save_date,
                    league_profile=self.league_profile,
                    managed_club_uid=target_club_uid,
                )
                total_best_gd += best_sc["gd"]
                best_ratings.append(best_sc["rating"])

                backup_candidates = [
                    (score_matrix[idx][j]["gd"], j)
                    for j in range(len(squad))
                    if j != b_idx and score_matrix[idx][j]["pos_penalty"] > -5.0
                ]
                if backup_candidates:
                    backup_candidates.sort(reverse=True)
                    bk_idx = backup_candidates[0][1]
                    backup_player_view = _public_player_view(
                        squad[bk_idx],
                        score_matrix[idx][bk_idx],
                        role_key,
                        use_hidden=use_hidden,
                        save_date=self.save_date,
                        league_profile=self.league_profile,
                        managed_club_uid=target_club_uid,
                    )

            # Retrain Best XI slot
            r_best_view = None
            r_backup_view = None
            if idx < len(retrain_assignment) and 0 <= retrain_assignment[idx] < len(squad):
                rb_idx = retrain_assignment[idx]
                rb_pl = squad[rb_idx]
                rb_sc = retrain_score_matrix[idx][rb_idx]
                r_best_view = _public_player_view(
                    rb_pl,
                    rb_sc,
                    role_key,
                    use_hidden=use_hidden,
                    save_date=self.save_date,
                    league_profile=self.league_profile,
                    managed_club_uid=target_club_uid,
                )
                total_retrain_gd += rb_sc["gd"]
                retrain_ratings.append(rb_sc["rating"])

                r_bk_cands = [
                    (retrain_score_matrix[idx][j]["gd"], j)
                    for j in range(len(squad))
                    if j != rb_idx and retrain_score_matrix[idx][j]["pos_penalty"] > -5.0
                ]
                if r_bk_cands:
                    r_bk_cands.sort(reverse=True)
                    rbk_idx = r_bk_cands[0][1]
                    r_backup_view = _public_player_view(
                        squad[rbk_idx],
                        retrain_score_matrix[idx][rbk_idx],
                        role_key,
                        use_hidden=use_hidden,
                        save_date=self.save_date,
                        league_profile=self.league_profile,
                        managed_club_uid=target_club_uid,
                    )

                if rb_sc["familiarity"] == "Retrain" and rb_sc.get("retrain_from"):
                    strict_gd = best_player_view["gd"] if best_player_view else 0.0
                    retrain_suggestions.append(
                        {
                            "slot_number": s["number"],
                            "slot_label": s["slot_label"],
                            "role_profile": role_key,
                            "player_name": rb_pl["name"],
                            "from_pos": rb_sc["retrain_from"],
                            "to_pos": rb_sc.get("retrain_to") or s["ip_pos"],
                            "retrain_rating": rb_sc["rating"],
                            "retrain_gd": rb_sc["gd"],
                            "gain_vs_strict_gd": round(rb_sc["gd"] - strict_gd, 2),
                        }
                    )

            current_starter_view = None
            if is_managed and s["number"] in self.selections_by_slot:
                cur_uid = self.selections_by_slot[s["number"]]
                cur_pl = self.players_by_uid.get(cur_uid)
                if cur_pl is not None:
                    cur_sc = score_player_for_slot(
                        cur_pl,
                        role_key,
                        s["ip_pos"],
                        s.get("oop_pos"),
                        use_hidden=use_hidden,
                        allow_retrain=False,
                        weight_model=weight_model,
                    )
                    current_starter_view = _public_player_view(
                        cur_pl,
                        cur_sc,
                        role_key,
                        use_hidden=use_hidden,
                        save_date=self.save_date,
                        league_profile=self.league_profile,
                        managed_club_uid=target_club_uid,
                    )
                    total_current_gd += cur_sc["gd"]
                    current_ratings.append(cur_sc["rating"])

            def _build_slot_candidates(sc_row: list[dict[str, Any]]) -> list[dict[str, Any]]:
                out_cands: list[dict[str, Any]] = []
                must_uids = {
                    x["uid"]
                    for x in (best_player_view, r_best_view, current_starter_view)
                    if x is not None
                }
                for j, pl_cand in enumerate(squad):
                    sc_c = sc_row[j]
                    if sc_c["pos_penalty"] <= -5.0 and pl_cand["uid"] not in must_uids:
                        continue
                    out_cands.append(
                        {
                            "uid": pl_cand["uid"],
                            "name": pl_cand["name"],
                            "age": pl_cand["age"],
                            "team_slot": pl_cand["team_slot"],
                            "rating": sc_c["rating"],
                            "gd": sc_c["gd"],
                            "familiarity": sc_c["familiarity"],
                            "retrain_from": sc_c.get("retrain_from"),
                            "retrain_to": sc_c.get("retrain_to"),
                            "thresholds": check_role_thresholds(pl_cand, role_key),
                        }
                    )
                out_cands.sort(key=lambda x: (x["gd"], x["rating"]), reverse=True)
                return out_cands

            strict_candidates = _build_slot_candidates(score_matrix[idx]) if squad else []
            retrain_candidates = _build_slot_candidates(retrain_score_matrix[idx]) if squad else []

            slot_results.append(
                {
                    "slot": s,
                    "role_name_ru": ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])["name_ru"],
                    "best_player": best_player_view,
                    "backup_player": backup_player_view,
                    "current_starter": current_starter_view,
                    "candidates": strict_candidates,
                }
            )
            retrain_slot_results.append(
                {
                    "slot": s,
                    "role_name_ru": ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])["name_ru"],
                    "best_player": r_best_view,
                    "backup_player": r_backup_view,
                    "current_starter": current_starter_view,
                    "candidates": retrain_candidates,
                }
            )

        avg_rating = round(sum(best_ratings) / len(best_ratings), 1) if best_ratings else 0.0
        avg_retrain_rating = (
            round(sum(retrain_ratings) / len(retrain_ratings), 1) if retrain_ratings else 0.0
        )
        avg_current_rating = (
            round(sum(current_ratings) / len(current_ratings), 1) if current_ratings else None
        )
        league_compliance = summarize_squad_league_compliance(
            squad, self.league_profile, target_club_uid
        )

        upgrade_priorities = sorted(
            [
                {
                    "slot_number": r["slot"]["number"],
                    "slot_label": r["slot"]["slot_label"],
                    "role_profile": r["slot"]["role_profile"],
                    "role_name_ru": r["role_name_ru"],
                    "player_name": r["best_player"]["name"] if r["best_player"] else "-",
                    "age": r["best_player"]["age"] if r["best_player"] else None,
                    "rating": r["best_player"]["rating"] if r["best_player"] else 0.0,
                    "gd": r["best_player"]["gd"] if r["best_player"] else -10.0,
                    "gap_vs_team_avg": round(
                        (r["best_player"]["rating"] if r["best_player"] else 0.0) - avg_rating, 1
                    ),
                    "familiarity": r["best_player"]["familiarity"] if r["best_player"] else "-",
                    "thresholds": r["best_player"]["thresholds"] if r["best_player"] else None,
                    "tags": r["best_player"]["tags"] if r["best_player"] else [],
                }
                for r in slot_results
            ],
            key=lambda x: x["rating"],
        )

        squad_matrix = []
        for j, pl in enumerate(squad):
            per_slot = [
                {
                    "slot_number": slots[i]["number"],
                    "rating": score_matrix[i][j]["rating"],
                    "gd": score_matrix[i][j]["gd"],
                    "familiarity": score_matrix[i][j]["familiarity"],
                }
                for i in range(len(slots))
            ]
            best_s = max(per_slot, key=lambda x: x["rating"])
            row = {
                "uid": pl["uid"],
                "unique_id": pl["unique_id"],
                "name": pl["name"],
                "age": pl["age"],
                "team_slot": pl["team_slot"],
                "natural_positions": pl["natural_positions"],
                "transfer_value": pl["transfer_value"],
                "wage": pl["wage"],
                "contract_end": pl["contract_end"],
                "best_slot": best_s["slot_number"],
                "best_rating": best_s["rating"],
                "best_gd": best_s["gd"],
                "per_slot": per_slot,
                "pace": pl["attrs"]["pace"],
                "acceleration": pl["attrs"]["acceleration"],
                "stamina": pl["attrs"]["stamina"],
                "jumping_reach": pl["attrs"]["jumping_reach"],
                "anticipation": pl["attrs"]["anticipation"],
            }
            ea_ovr = ca_pa_to_eafc(pl["ca"])
            ea_pot_raw = ca_pa_to_eafc(pl["pa"])
            row["ca"] = pl["ca"]
            row["pa"] = pl["pa"]
            row["ea_ovr"] = ea_ovr
            row["ea_pot"] = max(ea_pot_raw, ea_ovr) if (ea_pot_raw is not None and ea_ovr is not None) else ea_pot_raw
            squad_matrix.append(row)
        squad_matrix.sort(key=lambda x: x["best_rating"], reverse=True)

        result = {
            "tactic": tactic,
            "tactic_style": describe_tactic_style(tactic),
            "key_skills": key_skills,
            "best_xi": slot_results,
            "best_xi_retrain": retrain_slot_results,
            "retrain_suggestions": retrain_suggestions,
            "league_compliance": league_compliance,
            "team_summary": {
                "squad_size": len(squad),
                "avg_rating": avg_rating,
                "avg_retrain_rating": avg_retrain_rating,
                "avg_current_rating": avg_current_rating,
                "total_best_gd": round(total_best_gd, 2),
                "total_retrain_gd": round(total_retrain_gd, 2),
                "total_current_gd": round(total_current_gd, 2) if is_managed else None,
            },
            "upgrade_priorities": upgrade_priorities,
            "squad_matrix": squad_matrix,
        }
        return localize_tactic_analysis_en(result, ROLE_PROFILES) if lang == "en" else result

    def recommend_players(
        self,
        tactic: dict[str, Any],
        slot_number: int,
        *,
        club_uid: int | None = None,
        use_hidden: bool = True,
        weight_model: str = "hybrid",
        query: str | None = None,
        max_price: int | None = None,
        max_wage: int | None = None,
        min_age: int | None = None,
        max_age: int | None = None,
        min_pace: int | None = None,
        min_jumping: int | None = None,
        contract_max_months: int | None = None,
        free_agents_only: bool = False,
        free_transfer_only: bool = False,
        include_retrain: bool = False,
        exclude_own_club: bool = True,
        exclude_on_loan: bool = False,
        exclude_future_transfer: bool = False,
        min_pa: int | None = None,
        max_club_rep: int | None = None,
        only_upgrades: bool = False,
        strict_thresholds: bool = False,
        only_realistic: bool = False,
        only_affordable: bool = False,
        respect_league_rules: bool = False,
        only_homegrown: bool = False,
        sort_by: str = "composite",
        limit: int = 80,
        _precomputed_analysis: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        slots = tactic["slots"]
        slot = next((s for s in slots if s["number"] == slot_number), slots[0])
        role_key = slot["role_profile"]
        ip_pos = slot["ip_pos"]
        oop_pos = slot.get("oop_pos")
        profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
        is_gk = profile.get("category") == "GK"

        target_club_uid = (
            club_uid
            if club_uid is not None
            else (self.managed_club["club_uid"] if self.managed_club else None)
        )
        our_rep = self.managed_club["reputation"] if self.managed_club else None
        t_budget = self.managed_club["transfer_budget_remaining"] if self.managed_club else None
        free_wage = self.managed_club["free_wage_weekly"] if self.managed_club else None

        analysis = _precomputed_analysis or self.analyze_tactic(
            tactic,
            club_uid=target_club_uid,
            use_hidden=use_hidden,
            include_youth=False,
            weight_model=weight_model,
        )
        slot_entry = next(
            (r for r in analysis["best_xi"] if r["slot"]["number"] == slot["number"]), None
        )
        benchmark_player = slot_entry["best_player"] if slot_entry else None
        starter_gd = benchmark_player["gd"] if benchmark_player else 0.0

        allowed_fams = (
            {"Natural", "Accomplished", "Competent", "Retrain"}
            if include_retrain
            else {"Natural", "Accomplished"}
        )

        max_days_contract = contract_max_months * 31 if contract_max_months is not None else None
        q_clean = (query or "").strip().lower()
        q_int = int(q_clean) if q_clean.isdigit() else None

        candidates: list[tuple[float, dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]] = []
        scanned = 0

        for pl in self.players:
            if exclude_own_club and target_club_uid is not None and (
                pl["club_uid"] == target_club_uid or pl["loan_parent_uid"] == target_club_uid
            ):
                continue
            if exclude_on_loan and pl["on_loan"]:
                continue
            if exclude_future_transfer and pl.get("has_future_transfer"):
                continue
            if free_agents_only and pl["club_uid"] is not None:
                continue

            if q_clean:
                if q_int is not None:
                    if pl["unique_id"] != q_int and pl["uid"] != q_int:
                        continue
                else:
                    if q_clean not in pl["name_lower"] and q_clean not in pl["club_name_lower"]:
                        continue

            age = pl["age"]
            if min_age is not None and (age is None or age < min_age):
                continue
            if max_age is not None and (age is None or age > max_age):
                continue

            if not is_gk:
                if min_pace is not None and pl["attrs"]["pace"] < min_pace:
                    continue
                if min_jumping is not None and pl["attrs"]["jumping_reach"] < min_jumping:
                    continue

            if use_hidden and min_pa is not None:
                pa = pl["pa"]
                if pa is None or pa < min_pa:
                    continue

            if max_club_rep is not None and pl["club_reputation"] is not None:
                if pl["club_reputation"] > max_club_rep:
                    continue

            val = pl["transfer_value"]
            rc = pl["release_clause"]
            if pl["club_uid"] is None:
                eff_price = 0
            elif val is not None and rc is not None and rc > 0:
                eff_price = min(val, rc)
            else:
                eff_price = val

            if max_price is not None:
                if eff_price is None or eff_price > max_price:
                    continue

            if max_wage is not None:
                w = pl["wage"]
                if w is not None and w > max_wage:
                    continue

            if max_days_contract is not None:
                if pl["club_uid"] is not None:
                    if not pl["contract_end"] or not self.save_date:
                        continue
                    try:
                        days_left = (date.fromisoformat(pl["contract_end"]) - self.save_date).days
                    except ValueError:
                        continue
                    if days_left > max_days_contract:
                        continue

            if free_transfer_only:
                is_free_now = pl["club_uid"] is None or (eff_price is not None and eff_price == 0)
                is_bosman = False
                if not is_free_now and pl["contract_end"] and self.save_date:
                    try:
                        is_bosman = (date.fromisoformat(pl["contract_end"]) - self.save_date).days <= 190
                    except ValueError:
                        is_bosman = False
                if not (is_free_now or is_bosman):
                    continue

            _pr, fam, _pen, _rfrom, _rto = evaluate_position_fit(
                pl, ip_pos, oop_pos, allow_retrain=include_retrain
            )
            if fam not in allowed_fams:
                continue

            l_rule = evaluate_player_league_rule(pl, self.league_profile, target_club_uid)
            if respect_league_rules and l_rule["status"] in ("blocked", "quota"):
                continue
            if only_homegrown and not (l_rule["is_hgn"] or l_rule["is_hgc"]):
                continue

            thr = check_role_thresholds(pl, role_key, use_hidden=use_hidden)
            if strict_thresholds and not thr["passed"]:
                continue

            scanned += 1
            sc = score_player_for_slot(
                pl,
                role_key,
                ip_pos,
                oop_pos,
                use_hidden=use_hidden,
                allow_retrain=include_retrain,
                weight_model=weight_model,
            )
            delta = sc["gd"] - starter_gd
            if only_upgrades and delta <= 0.0:
                continue

            interest = estimate_transfer_interest(pl, our_rep, self.save_date)
            if only_realistic and interest["score"] < 46:
                continue

            aff = evaluate_affordability(pl, t_budget, free_wage)
            if only_affordable and not (aff["fits_fee"] and aff["fits_wage"]):
                continue

            t_score = compute_transfer_score(
                pl, sc, delta, interest, aff, thr, use_hidden=use_hidden
            )
            # Slight league-rule bonus/penalty in composite score
            if l_rule["status"] == "blocked":
                t_score["total"] = round(max(1.0, t_score["total"] - 25.0), 1)
            elif l_rule["status"] == "quota":
                t_score["total"] = round(max(1.0, t_score["total"] - 4.0), 1)
            elif l_rule["is_hgc"]:
                t_score["total"] = round(min(99.9, t_score["total"] + 3.0), 1)
            elif l_rule["is_hgn"]:
                t_score["total"] = round(min(99.9, t_score["total"] + 1.5), 1)

            if sort_by == "composite":
                sort_key = t_score["total"]
            elif sort_by == "value":
                price_m = max((eff_price or 0) / 1_000_000.0, 0.25)
                sort_key = (sc["rating"] + max(delta, -2.0) * 3.0) / (price_m ** 0.35)
            elif sort_by == "potential":
                age_bonus = max(0, 24 - (age or 25)) * 1.4
                if use_hidden and pl["pa"] is not None:
                    pa_bonus = (pl["pa"] - (pl["ca"] or 100)) * 0.35 + pl["pa"] * 0.15
                    sort_key = sc["rating"] * 0.65 + pa_bonus + age_bonus
                else:
                    sort_key = sc["rating"] + age_bonus * 1.8
            elif sort_by == "raw":
                sort_key = sc["raw_gd"]
            elif sort_by == "ca":
                sort_key = float(pl["ca"] or 0) + sc["rating"] * 0.001
            elif sort_by == "pa":
                sort_key = float(pl["pa"] or 0) + sc["rating"] * 0.001
            else:
                sort_key = sc["gd"]

            candidates.append((sort_key, pl, sc, interest, aff, t_score))

        candidates.sort(key=lambda item: item[0], reverse=True)
        top = candidates[:limit]

        results = []
        for _sk, pl, sc, interest, aff, t_score in top:
            view = _public_player_view(
                pl,
                sc,
                role_key,
                use_hidden=use_hidden,
                save_date=self.save_date,
                starter_gd=starter_gd,
                league_profile=self.league_profile,
                managed_club_uid=target_club_uid,
            )
            view["interest"] = interest
            view["affordability"] = aff
            view["transfer_score"] = t_score
            view["target_role"] = role_key
            results.append(view)

        return {
            "slot": slot,
            "role_profile": role_key,
            "role_name_ru": profile["name_ru"],
            "benchmark_player": benchmark_player,
            "scanned_eligible": scanned,
            "total_matched": len(candidates),
            "results": results,
        }

    def priority_recommendations(
        self,
        tactic: dict[str, Any],
        *,
        club_uid: int | None = None,
        use_hidden: bool = True,
        weight_model: str = "hybrid",
        num_slots: int = 5,
        per_slot: int = 7,
        max_age: int = 28,
        respect_league_rules: bool = True,
        only_realistic: bool = True,
        include_retrain: bool = False,
        focus_slot: int | None = None,
    ) -> dict[str, Any]:
        """Auto-detect weakest / problematic tactical slots and return 5-10 targeted signings per slot + window plan."""
        target_club_uid = (
            club_uid
            if club_uid is not None
            else (self.managed_club["club_uid"] if self.managed_club else None)
        )
        t_budget = self.managed_club["transfer_budget_remaining"] if self.managed_club else None
        free_wage = self.managed_club["free_wage_weekly"] if self.managed_club else None

        analysis = self.analyze_tactic(
            tactic,
            club_uid=target_club_uid,
            use_hidden=use_hidden,
            include_youth=False,
            weight_model=weight_model,
        )

        # Rank slots by problem severity: out-of-pos/retrain first, then lowest rating
        def _severity(u: dict[str, Any]) -> tuple[int, float]:
            fam_bad = 0 if u["familiarity"] in ("Out of Pos", "Retrain") else (1 if u["familiarity"] == "Competent" else 2)
            return (fam_bad, u["rating"])

        all_ranked = sorted(analysis["upgrade_priorities"], key=_severity)
        if focus_slot is not None:
            focus_u = next((u for u in analysis["upgrade_priorities"] if u["slot_number"] == focus_slot), None)
            ordered = [focus_u] if focus_u is not None else all_ranked[:1]
        else:
            ordered = all_ranked[:num_slots]
        xi_by_slot = {r["slot"]["number"]: r for r in analysis["best_xi"]}

        groups: list[dict[str, Any]] = []
        for u in ordered:
            s_num = u["slot_number"]
            rec = self.recommend_players(
                tactic,
                s_num,
                club_uid=target_club_uid,
                use_hidden=use_hidden,
                weight_model=weight_model,
                max_price=t_budget,
                max_wage=free_wage,
                max_age=max_age,
                include_retrain=include_retrain,
                exclude_on_loan=True,
                exclude_future_transfer=True,
                only_upgrades=True,
                only_realistic=only_realistic,
                respect_league_rules=respect_league_rules,
                sort_by="composite",
                limit=per_slot,
                _precomputed_analysis=analysis,
            )
            # If strict budget+realistic yields < 3, relax budget slightly so user still sees options
            if len(rec["results"]) < 3:
                rec = self.recommend_players(
                    tactic,
                    s_num,
                    club_uid=target_club_uid,
                    use_hidden=use_hidden,
                    weight_model=weight_model,
                    max_price=int(t_budget * 1.4) if t_budget else None,
                    max_age=max_age + 2,
                    include_retrain=include_retrain,
                    exclude_on_loan=True,
                    exclude_future_transfer=True,
                    only_upgrades=True,
                    only_realistic=False,
                    respect_league_rules=respect_league_rules,
                    sort_by="composite",
                    limit=per_slot,
                    _precomputed_analysis=analysis,
                )

            reasons: list[str] = []
            if u["familiarity"] in ("Out of Pos", "Retrain", "Competent"):
                reasons.append(f"Нет натурального игрока ({u['familiarity']})")
            if u["gap_vs_team_avg"] <= -2.0:
                reasons.append(f"Ниже среднего по команде ({u['gap_vs_team_avg']:+.1f})")
            if u.get("thresholds") and not u["thresholds"]["passed"]:
                reasons.append("Ниже требований роли: " + ", ".join(u["thresholds"]["failed"]))
            if u.get("age") and u["age"] >= 31:
                reasons.append(f"Возрастной игрок ({u['age']} л.)")
            if not reasons:
                reasons.append("Потенциал заметного усиления основы")

            groups.append(
                {
                    "slot": xi_by_slot[s_num]["slot"],
                    "priority": u,
                    "reasons": reasons,
                    "benchmark_player": rec["benchmark_player"],
                    "recommendations": rec["results"],
                    "total_matched": rec["total_matched"],
                    "is_focused": (focus_slot is not None and s_num == focus_slot),
                }
            )

        # Sort groups relative to focus_slot (clicked pitch slot first, then nearest lines/positions)
        pos_line_order = {
            "GK": 0,
            "SW": 1,
            "DC": 2,
            "DL": 3,
            "DR": 4,
            "WBL": 5,
            "WBR": 6,
            "DM": 7,
            "ML": 8,
            "MC": 9,
            "MR": 10,
            "AML": 11,
            "AMC": 12,
            "AMR": 13,
            "ST": 14,
            "STC": 14,
        }
        if focus_slot is not None and focus_slot in xi_by_slot:
            fs = xi_by_slot[focus_slot]["slot"]
            f_pos = (fs.get("ip_pos") or "").upper()
            f_line = pos_line_order.get(f_pos, 7)
            fx = float(fs.get("ip_x", 50.0))
            fy = float(fs.get("ip_y", 50.0))

            def _focus_sort_key(g: dict[str, Any]) -> tuple[int, int, float, float]:
                sl = g["slot"]
                sn = sl["number"]
                if sn == focus_slot:
                    return (0, 0, 0.0, 0.0)
                pos = (sl.get("ip_pos") or "").upper()
                same_pos = 0 if pos == f_pos else 1
                dist_y = abs(float(sl.get("ip_y", 50.0)) - fy)
                dist_xy = ((float(sl.get("ip_x", 50.0)) - fx) ** 2 + (dist_y * 1.35) ** 2) ** 0.5
                line_diff = abs(pos_line_order.get(pos, 7) - f_line)
                return (1, same_pos, round(dist_xy + line_diff * 3.0, 2), float(g["priority"]["rating"]))

            groups.sort(key=_focus_sort_key)
        else:
            groups.sort(
                key=lambda g: (
                    pos_line_order.get((g["slot"].get("ip_pos") or "").upper(), 99),
                    g["slot"].get("ip_x", 50.0),
                    g["slot"]["number"],
                )
            )

        # Build a realistic cumulative Transfer Window Plan within club budgets (no duplicate players)
        rem_budget = t_budget if t_budget is not None else 999_999_999
        rem_wage = free_wage if free_wage is not None else 999_999_999
        used_uids: set[int] = set()
        plan_picks: list[dict[str, Any]] = []
        total_spend = 0
        total_wage_add = 0
        total_gd_gain = 0.0

        for g in groups:
            for cand in g["recommendations"]:
                if cand["uid"] in used_uids:
                    continue
                aff = cand.get("affordability") or {}
                eff_fee = aff.get("effective_price")
                est_w = aff.get("estimated_wage") or 0
                if eff_fee is None:
                    continue
                if eff_fee <= rem_budget and est_w <= rem_wage and (cand.get("delta_gd") or 0) > 0:
                    used_uids.add(cand["uid"])
                    rem_budget -= eff_fee
                    rem_wage -= est_w
                    total_spend += eff_fee
                    total_wage_add += est_w
                    total_gd_gain += cand.get("delta_gd") or 0.0
                    plan_picks.append(
                        {
                            "slot_number": g["slot"]["number"],
                            "slot_label": g["slot"]["slot_label"],
                            "role_profile": g["slot"]["role_profile"],
                            "replaces": g["priority"]["player_name"],
                            "player": cand,
                            "effective_fee": eff_fee,
                            "estimated_wage": est_w,
                        }
                    )
                    break

        return {
            "focus_slot": focus_slot,
            "league_compliance": analysis["league_compliance"],
            "groups": groups,
            "window_plan": {
                "picks": plan_picks,
                "total_spend": total_spend,
                "total_wage_add": total_wage_add,
                "total_gd_gain": round(total_gd_gain, 2),
                "remaining_budget": rem_budget if t_budget is not None else None,
                "remaining_wage": rem_wage if free_wage is not None else None,
            },
        }

    def _build_role_highlights(
        self, role_key: str, *, use_hidden: bool, weight_model: str
    ) -> dict[str, str]:
        weights = _active_weights(role_key, use_hidden, weight_model)
        highlights: dict[str, str] = {}
        for attr, w in weights.items():
            if w >= 0.20:
                highlights[attr] = "key"
            elif w >= 0.07:
                highlights[attr] = "pref"
            elif w <= -0.03:
                highlights[attr] = "avoid"
        return highlights

    def get_player_profile(
        self,
        uid: int,
        role_key: str,
        ip_pos: str,
        oop_pos: str | None = None,
        *,
        use_hidden: bool = True,
        weight_model: str = "hybrid",
        starter_gd: float | None = None,
        peer_uids: list[int] | None = None,
    ) -> dict[str, Any]:
        pl = self.players_by_uid.get(uid)
        if pl is None:
            raise KeyError(f"Player uid={uid} not found")

        profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
        is_gk = profile.get("category") == "GK"
        our_rep = self.managed_club["reputation"] if self.managed_club else None
        t_budget = self.managed_club["transfer_budget_remaining"] if self.managed_club else None
        free_wage = self.managed_club["free_wage_weekly"] if self.managed_club else None
        mc_uid = self.managed_club["club_uid"] if self.managed_club else None

        sc = score_player_for_slot(
            pl,
            role_key,
            ip_pos,
            oop_pos,
            use_hidden=use_hidden,
            allow_retrain=False,
            weight_model=weight_model,
        )
        view = _public_player_view(
            pl,
            sc,
            role_key,
            use_hidden=use_hidden,
            save_date=self.save_date,
            starter_gd=starter_gd,
            our_club_rep=our_rep,
            transfer_budget=t_budget,
            free_wage_weekly=free_wage,
            league_profile=self.league_profile,
            managed_club_uid=mc_uid,
            include_transfer_intel=True,
        )
        view["all_attrs"] = _full_player_attrs_payload(pl, use_hidden)
        view["positions"] = dict(pl["positions"])
        view["radar"] = _compute_radar_axes(pl, is_gk)
        view["is_gk"] = is_gk

        # Build competitor dropdown list:
        # 1) Managed club players able to play this position (sorted by rating)
        competitors: list[dict[str, Any]] = []
        seen: set[int] = {uid}

        if mc_uid is not None:
            club_cands = []
            for cp in self.get_club_squad(mc_uid, include_youth=True):
                if cp["uid"] in seen:
                    continue
                _pr, fam, _pen, _rf, _rt = evaluate_position_fit(cp, ip_pos, oop_pos, allow_retrain=True)
                if fam in ("Natural", "Accomplished", "Competent", "Retrain"):
                    csc = score_player_for_slot(
                        cp, role_key, ip_pos, oop_pos, use_hidden=use_hidden, allow_retrain=True, weight_model=weight_model
                    )
                    club_cands.append((csc["rating"], cp, csc, fam))
            club_cands.sort(key=lambda x: x[0], reverse=True)
            for _r, cp, csc, fam in club_cands[:10]:
                seen.add(cp["uid"])
                competitors.append(
                    {
                        "uid": cp["uid"],
                        "name": cp["name"],
                        "group": "Ваш клуб",
                        "label": f"{cp['name']} ({cp['age']} л., ваш клуб · рейт {csc['rating']})",
                        "rating": csc["rating"],
                        "familiarity": fam,
                    }
                )

        # 2) Peer candidates from current scouting/recommendations list
        for puid in (peer_uids or [])[:12]:
            if puid in seen:
                continue
            pp = self.players_by_uid.get(puid)
            if pp is None:
                continue
            psc = score_player_for_slot(
                pp, role_key, ip_pos, oop_pos, use_hidden=use_hidden, allow_retrain=True, weight_model=weight_model
            )
            seen.add(puid)
            competitors.append(
                {
                    "uid": pp["uid"],
                    "name": pp["name"],
                    "group": "Кандидаты",
                    "label": f"{pp['name']} ({pp['age']} л., {pp['club_name']} · рейт {psc['rating']})",
                    "rating": psc["rating"],
                    "familiarity": psc["familiarity"],
                }
            )

        peak_proj = project_peak_development(
            pl,
            role_key,
            ip_pos,
            oop_pos,
            use_hidden=use_hidden,
            weight_model=weight_model,
            starter_gd=starter_gd,
            max_age=24,
        )
        if peak_proj is not None:
            proj_pl = dict(pl)
            proj_pl["attrs"] = peak_proj["attrs"]
            peak_proj["all_attrs"] = _full_player_attrs_payload(proj_pl, use_hidden)
            peak_proj["radar"] = _compute_radar_axes(proj_pl, is_gk)
            del peak_proj["attrs"]

        return {
            "role_key": role_key,
            "role_name_ru": profile["name_ru"],
            "ip_pos": ip_pos,
            "oop_pos": oop_pos or ip_pos,
            "is_gk": is_gk,
            "role_highlights": self._build_role_highlights(
                role_key, use_hidden=use_hidden, weight_model=weight_model
            ),
            "player": view,
            "peak_projection": peak_proj,
            "career": self.get_player_career(uid),
            "competitors": competitors,
        }

    def get_job_market(self, *, refresh: bool = False, lang: str = "ru") -> dict[str, Any]:
        """Return live open manager vacancies & crisis storylines from the loaded save."""
        if self.save_path is None:
            raise RuntimeError("No save loaded")
        if self._job_market_cache is None or refresh:
            self._job_market_cache = build_job_market(
                self.save_path,
                players=self.players,
                managed_club=self.managed_club,
                nation_db_map=self.nation_db_map,
            )
        return localize_job_market_en(self._job_market_cache) if lang == "en" else self._job_market_cache

    def compare_players(
        self,
        uids: list[int],
        role_key: str,
        ip_pos: str,
        oop_pos: str | None = None,
        *,
        use_hidden: bool = True,
        weight_model: str = "hybrid",
        starter_gd: float | None = None,
    ) -> list[dict[str, Any]]:
        profile = ROLE_PROFILES.get(role_key, ROLE_PROFILES["CM"])
        is_gk = profile.get("category") == "GK"
        our_rep = self.managed_club["reputation"] if self.managed_club else None
        t_budget = self.managed_club["transfer_budget_remaining"] if self.managed_club else None
        free_wage = self.managed_club["free_wage_weekly"] if self.managed_club else None
        mc_uid = self.managed_club["club_uid"] if self.managed_club else None

        views = []
        for uid in uids[:5]:
            pl = self.players_by_uid.get(uid)
            if pl is None:
                continue
            sc = score_player_for_slot(
                pl,
                role_key,
                ip_pos,
                oop_pos,
                use_hidden=use_hidden,
                allow_retrain=False,
                weight_model=weight_model,
            )
            view = _public_player_view(
                pl,
                sc,
                role_key,
                use_hidden=use_hidden,
                save_date=self.save_date,
                starter_gd=starter_gd,
                our_club_rep=our_rep,
                transfer_budget=t_budget,
                free_wage_weekly=free_wage,
                league_profile=self.league_profile,
                managed_club_uid=mc_uid,
                include_transfer_intel=True,
            )
            view["all_attrs"] = _full_player_attrs_payload(pl, use_hidden)
            view["positions"] = dict(pl["positions"])
            view["radar"] = _compute_radar_axes(pl, is_gk)
            view["is_gk"] = is_gk
            views.append(view)
        return views

    def hydrate_shortlist(
        self,
        entries: list[dict[str, Any]],
        *,
        use_hidden: bool = True,
        weight_model: str = "hybrid",
    ) -> list[dict[str, Any]]:
        """Match saved shortlist items against current save by Unique ID (fallback uid)."""
        our_rep = self.managed_club["reputation"] if self.managed_club else None
        t_budget = self.managed_club["transfer_budget_remaining"] if self.managed_club else None
        free_wage = self.managed_club["free_wage_weekly"] if self.managed_club else None

        hydrated = []
        for item in entries:
            uq = item.get("unique_id")
            pl = self.players_by_unique_id.get(uq) if uq is not None else None
            if pl is None and item.get("uid") is not None:
                pl = self.players_by_uid.get(item["uid"])

            role_key = item.get("target_role") or "CM"
            ip_pos = item.get("target_ip_pos") or "MC"
            oop_pos = item.get("target_oop_pos") or ip_pos

            if pl is not None:
                sc = score_player_for_slot(
                    pl, role_key, ip_pos, oop_pos, use_hidden=use_hidden, weight_model=weight_model
                )
                view = _public_player_view(
                    pl,
                    sc,
                    role_key,
                    use_hidden=use_hidden,
                    save_date=self.save_date,
                    our_club_rep=our_rep,
                    transfer_budget=t_budget,
                    free_wage_weekly=free_wage,
                    league_profile=self.league_profile,
                    managed_club_uid=self.managed_club["club_uid"] if self.managed_club else None,
                    include_transfer_intel=True,
                )
                view["found_in_save"] = True
                view["matched_by"] = "unique_id" if (uq is not None and uq in self.players_by_unique_id) else "uid"
            else:
                view = {
                    "uid": item.get("uid"),
                    "unique_id": uq,
                    "shortlist_key": item.get("key"),
                    "name": item.get("name"),
                    "club_name": item.get("club_name") or "Не найден в сейве",
                    "found_in_save": False,
                    "matched_by": None,
                }
            view["key"] = item.get("key")
            view["target_role"] = role_key
            view["target_slot_label"] = item.get("target_slot_label") or ip_pos
            view["target_ip_pos"] = ip_pos
            view["target_oop_pos"] = oop_pos
            view["note"] = item.get("note") or ""
            view["added_at"] = item.get("added_at") or ""
            hydrated.append(view)
        return hydrated
