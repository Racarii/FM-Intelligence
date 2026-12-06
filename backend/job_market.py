"""Live FM27 Manager Job Market & Dynamic Save-Storyline Generator.

Automatically discovers fresh, compelling career-move ideas directly from the
currently loaded `.fm` save (never hardcoded to specific clubs or dates):
  - Genuinely vacant first-team manager jobs (`job_vacancies` + `staff` verification)
  - Separate "Hot Seat" watchlist of threatened managers in crisis clubs
  - 100% dynamic club trophy history & historical lore parsed directly from
    `comp_history_dt` inside the `.fm` save (covering historical titles AND
    trophies won during the current save!)
  - Steep year-over-year collapses (`last_league_position` vs live `league_tables`)
  - Financial crises & cash-burn rescues (`finances` balance + 12-month delta + wage overrun)
  - Attack/defense skews, summer contract-exodus rebuilds, and youth/academy projects
  - Personalized «Почему эта смена работы интересна» commentary relative to the user's club
"""

from __future__ import annotations

import struct
import warnings
from collections import Counter, defaultdict
from datetime import date
from typing import Any

import fmsave

# Common FM Nation Database IDs -> Russian country names (nominative)
NATION_DB_RU: dict[int, str] = {
    754: "Армения",
    755: "Австрия",
    757: "Бельгия",
    758: "Беларусь",
    760: "Болгария",
    761: "Хорватия",
    762: "Кипр",
    763: "Чехия",
    764: "Дания",
    765: "Англия",
    766: "Эстония",
    768: "Финляндия",
    769: "Франция",
    771: "Германия",
    772: "Греция",
    773: "Венгрия",
    774: "Исландия",
    776: "Италия",
    777: "Латвия",
    778: "Лихтенштейн",
    779: "Литва",
    780: "Люксембург",
    782: "Мальта",
    784: "Нидерланды",
    785: "Сев. Ирландия",
    786: "Норвегия",
    787: "Польша",
    788: "Португалия",
    789: "Ирландия",
    790: "Румыния",
    791: "Россия",
    792: "Сан-Марино",
    793: "Шотландия",
    794: "Словакия",
    795: "Словения",
    796: "Испания",
    797: "Швеция",
    798: "Швейцария",
    799: "Турция",
    800: "Украина",
    801: "Уэльс",
    802: "Сербия",
    1649: "Аргентина",
    1651: "Бразилия",
    1657: "Колумбия",
    1659: "Чили",
    379: "Мексика",
    1664: "Уругвай",
    390: "США",
    106: "Китай",
    116: "Япония",
    129: "Южная Корея",
    133: "Саудовская Аравия",
    135: "ОАЭ",
    128: "Катар",
}

# Genitive forms for automatic dynamic domestic competition naming ("чемпион Бельгии", "Кубок Бельгии")
NATION_DB_GEN_RU: dict[int, str] = {
    754: "Армении",
    755: "Австрии",
    757: "Бельгии",
    758: "Беларуси",
    760: "Болгарии",
    761: "Хорватии",
    762: "Кипра",
    763: "Чехии",
    764: "Дании",
    765: "Англии",
    766: "Эстонии",
    768: "Финляндии",
    769: "Франции",
    771: "Германии",
    772: "Греции",
    773: "Венгрии",
    774: "Исландии",
    776: "Италии",
    777: "Латвии",
    779: "Литвы",
    784: "Нидерландов",
    785: "Сев. Ирландии",
    786: "Норвегии",
    787: "Польши",
    788: "Португалии",
    789: "Ирландии",
    790: "Румынии",
    791: "России",
    793: "Шотландии",
    794: "Словакии",
    795: "Словении",
    796: "Испании",
    797: "Швеции",
    798: "Швейцарии",
    799: "Турции",
    800: "Украины",
    801: "Уэльса",
    802: "Сербии",
    1649: "Аргентины",
    1651: "Бразилии",
    1657: "Колумбии",
    1659: "Чили",
    379: "Мексики",
    1664: "Уругвая",
    390: "США",
    106: "Китая",
    116: "Японии",
    129: "Южной Кореи",
    133: "Саудовской Аравии",
}

ARCHETYPES: dict[str, dict[str, str]] = {
    "crisis_debt": {
        "key": "crisis_debt",
        "icon": "wallet",
        "title": "Долговая яма",
        "color": "warn",
    },
    "fallen_giant": {
        "key": "fallen_giant",
        "icon": "landmark",
        "title": "Крах гранда",
        "color": "warn",
    },
    "relegation_rescue": {
        "key": "relegation_rescue",
        "icon": "shield",
        "title": "Операция «Выживание»",
        "color": "warn",
    },
    "sleeping_giant": {
        "key": "sleeping_giant",
        "icon": "trophy",
        "title": "Былое величие",
        "color": "deal",
    },
    "youth_project": {
        "key": "youth_project",
        "icon": "youth",
        "title": "Молодёжный проект",
        "color": "pro",
    },
    "steady_step": {
        "key": "steady_step",
        "icon": "trend",
        "title": "Карьерный вызов",
        "color": "info",
    },
}

# Universal FM competition database IDs (stable across all FM27 saves; NO club hardcoding!)
# Format: dbid -> (kind, short_nom, genitive_full, runnerup_short_gen, weight)
_KNOWN_COMP_BY_DBID: dict[int, tuple[str, str, str, str, int]] = {
    # Continental & World competitions
    1301394: ("ucl", "ЛЧ / КЕЧ", "Лиги чемпионов / КЕЧ", "ЛЧ / КЕЧ", 100),
    1301396: ("uel", "ЛЕ / Кубок УЕФА", "Лиги Европы / Кубка УЕФА", "ЛЕ / Кубка УЕФА", 58),
    1301395: ("cwc", "Кубок кубков", "Кубка кубков УЕФА", "Кубка кубков", 52),
    31051584: ("uecl", "Лига конференций", "Лиги конференций УЕФА", "Лиги конференций", 36),
    2000378548: ("uel", "Кубок ярмарок", "Кубка ярмарок", "Кубка ярмарок", 30),
    2000321669: ("world", "Клубный ЧМ", "Клубного чемпионата мира", "Клубного ЧМ", 32),
    1301393: ("world", "Межконт. кубок", "Межконтинентального кубка", "Межконт. кубка", 32),
    1301397: ("supercup_cont", "Суперкубок УЕФА", "Суперкубка УЕФА", "Суперкубка УЕФА", 14),
    102415: ("cont_major", "Кубок Либертадорес", "Кубка Либертадорес", "Кубка Либертадорес", 90),
    317567: ("cont_second", "Южноамер. кубок", "Южноамериканского кубка", "Южноамер. кубка", 45),
    127286: ("cont_major", "ЛЧ АФК", "Лиги чемпионов АФК", "ЛЧ АФК", 70),
    # Non-senior / non-club / youth competitions to exclude
    214404: ("ignore", "", "", "", 0),       # UEFA Youth League
    2000179924: ("ignore", "", "", "", 0),   # UEFA Women's Champions League
    109134: ("ignore", "", "", "", 0),       # MLS All-Stars
    2000182343: ("ignore", "", "", "", 0),   # U20 Intercontinental Cup
    # Major Domestic Top Leagues (any other country is auto-detected from comp_history_dt!)
    11: ("dom_league", "чемпион Англии", "чемпионата Англии", "Англии", 66),
    67: ("dom_league", "чемпион Испании", "чемпионата Испании", "Испании", 66),
    32: ("dom_league", "Скудетто", "чемпионата Италии", "Италии", 66),
    22: ("dom_league", "чемпион Германии", "чемпионата Германии", "Германии", 66),
    16: ("dom_league", "чемпион Франции", "чемпионата Франции", "Франции", 60),
    29: ("dom_league", "чемпион Нидерландов", "чемпионата Нидерландов", "Нидерландов", 52),
    60: ("dom_league", "чемпион Португалии", "чемпионата Португалии", "Португалии", 52),
    130486: ("dom_league", "чемпион России", "чемпионата России", "России", 48),
    45: ("dom_league", "чемпион Шотландии", "чемпионата Шотландии", "Шотландии", 48),
    130286: ("dom_league", "чемпион Турции", "чемпионата Турции", "Турции", 48),
    129650: ("dom_league", "чемпион Греции", "чемпионата Греции", "Греции", 45),
    5314301: ("dom_league", "чемпион Украины", "чемпионата Украины", "Украины", 45),
    129558: ("dom_league", "чемпион Польши", "чемпионата Польши", "Польши", 44),
    137889: ("dom_league", "чемпион Швейцарии", "чемпионата Швейцарии", "Швейцарии", 44),
    129645: ("dom_league", "чемпион Хорватии", "чемпионата Хорватии", "Хорватии", 44),
    50: ("dom_league", "чемпион Швеции", "чемпионата Швеции", "Швеции", 42),
    1300397: ("dom_league", "чемпион Норвегии", "чемпионата Норвегии", "Норвегии", 42),
    102423: ("dom_league", "чемпион Бразилии", "чемпионата Бразилии", "Бразилии", 56),
    102421: ("dom_league", "чемпион Аргентины", "чемпионата Аргентины", "Аргентины", 56),
    # Major Domestic Main Cups
    1301426: ("dom_cup", "Кубок Англии", "Кубка Англии", "Кубка Англии", 30),
    1301427: ("dom_league_cup", "Кубок лиги", "Кубка английской лиги", "Кубка лиги", 18),
    1301422: ("dom_cup", "Кубок Испании", "Кубка Испании", "Кубка Испании", 30),
    1301412: ("dom_cup", "Кубок Италии", "Кубка Италии", "Кубка Италии", 30),
    1301410: ("dom_cup", "Кубок Германии", "Кубка Германии", "Кубка Германии", 30),
    1301407: ("dom_cup", "Кубок Франции", "Кубка Франции", "Кубка Франции", 28),
    1301408: ("dom_league_cup", "Кубок фр. лиги", "Кубка французской лиги", "Кубка фр. лиги", 16),
    1301411: ("dom_cup", "Кубок Нидерландов", "Кубка Нидерландов", "Кубка Нидерландов", 25),
    130694: ("dom_cup", "Кубок России", "Кубка России", "Кубка России", 25),
    1301430: ("dom_cup", "Кубок Шотландии", "Кубка Шотландии", "Кубка Шотландии", 25),
    1301431: ("dom_league_cup", "Кубок шотл. лиги", "Кубка шотландской лиги", "Кубка шотл. лиги", 14),
    1301404: ("dom_cup", "Кубок Бельгии", "Кубка Бельгии", "Кубка Бельгии", 24),
    130284: ("dom_cup", "Кубок Турции", "Кубка Турции", "Кубка Турции", 24),
    129649: ("dom_cup", "Кубок Греции", "Кубка Греции", "Кубка Греции", 22),
    5314307: ("dom_cup", "Кубок Украины", "Кубка Украины", "Кубка Украины", 22),
    129562: ("dom_cup", "Кубок Польши", "Кубка Польши", "Кубка Польши", 22),
    137892: ("dom_cup", "Кубок Швейцарии", "Кубка Швейцарии", "Кубка Швейцарии", 22),
    129648: ("dom_cup", "Кубок Хорватии", "Кубка Хорватии", "Кубка Хорватии", 22),
    1301424: ("dom_cup", "Кубок Швеции", "Кубка Швеции", "Кубка Швеции", 20),
    1301419: ("dom_cup", "Кубок Норвегии", "Кубка Норвегии", "Кубка Норвегии", 20),
    102427: ("dom_cup", "Кубок Бразилии", "Кубка Бразилии", "Кубка Бразилии", 26),
    # Domestic Supercups (tracked as low-weight / ignored for primary glory)
    1301428: ("dom_supercup", "Суперкубок Англии", "Суперкубка Англии", "Суперкубка Англии", 6),
    1301423: ("dom_supercup", "Суперкубок Испании", "Суперкубка Испании", "Суперкубка Испании", 6),
    1301414: ("dom_supercup", "Суперкубок Италии", "Суперкубка Италии", "Суперкубка Италии", 6),
    92030194: ("dom_supercup", "Суперкубок Германии", "Суперкубка Германии", "Суперкубка Германии", 6),
    109288: ("dom_supercup", "Суперкубок Франции", "Суперкубка Франции", "Суперкубка Франции", 6),
    120861: ("dom_supercup", "Суперкубок Нидерландов", "Суперкубка Нидерландов", "Суперкубка Нидерландов", 6),
    8053978: ("dom_supercup", "Суперкубок России", "Суперкубка России", "Суперкубка России", 6),
    155007: ("dom_supercup", "Суперкубок Турции", "Суперкубка Турции", "Суперкубка Турции", 6),
    1301403: ("dom_supercup", "Суперкубок Бельгии", "Суперкубка Бельгии", "Суперкубка Бельгии", 6),
    5320807: ("dom_supercup", "Суперкубок Украины", "Суперкубка Украины", "Суперкубка Украины", 6),
    130937: ("dom_supercup", "Суперкубок Польши", "Суперкубка Польши", "Суперкубка Польши", 6),
    130934: ("dom_supercup", "Суперкубок Хорватии", "Суперкубка Хорватии", "Суперкубка Хорватии", 6),
    # Historic Predecessor Top Leagues / Cups (USSR, Yugoslavia, DDR)
    8055768: ("historic_league", "чемпион СССР", "чемпионата СССР", "СССР", 50),
    8055871: ("historic_cup", "Кубок СССР", "Кубка СССР", "Кубка СССР", 26),
    5792232: ("historic_league", "чемпион Югославии", "чемпионата Югославии", "Югославии", 45),
    5792234: ("historic_cup", "Кубок Югославии", "Кубка Югославии", "Кубка Югославии", 22),
    35009046: ("historic_cup", "Кубок ГДР", "Кубка ГДР", "Кубка ГДР", 22),
}

_COMP_HIST_REC = struct.Struct("<11IB5H")  # 55-byte fixed record in comp_history_dt


def _cap_first(s: str) -> str:
    return (s[0].upper() + s[1:]) if s else s


def _ru_years(n: int) -> str:
    n_abs = abs(n)
    if 11 <= (n_abs % 100) <= 14:
        return "лет"
    rem = n_abs % 10
    if rem == 1:
        return "год"
    if 2 <= rem <= 4:
        return "года"
    return "лет"


def _fmt_years(years: list[int]) -> str:
    ys = sorted(set(years))
    if not ys:
        return ""
    if len(ys) <= 3:
        return ", ".join(str(y) for y in ys)
    return f"{ys[0]}–{ys[-1]}"


def _build_dynamic_club_glory(
    save: Any,
    clubs_by_uid: dict[int, Any],
    nation_db_map: dict[int, int],
    save_year: int,
) -> dict[int, dict[str, Any]]:
    """Dynamically parse `comp_history_dt` from the `.fm` save to generate factual
    club trophy lore & historic prestige scores for EVERY club (including in-save trophies!)."""
    try:
        with save._context.section("comp_history_dt") as mv:
            data = bytes(mv)
    except Exception:
        return {}

    if len(data) < 8 + _COMP_HIST_REC.size:
        return {}

    team_info: dict[int, tuple[Any, int]] = {}
    for club in clubs_by_uid.values():
        for t in club.teams:
            team_info[t.team_id] = (club, t.slot)

    comp_by_id = {c.id: c for c in save.competitions()}

    n_recs = (len(data) - 8) // _COMP_HIST_REC.size
    comp_agg: dict[int, dict[str, Any]] = defaultdict(
        lambda: {
            "n": 0,
            "has_third": 0,
            "resolved_w": 0,
            "slot0": 0,
            "men": 0,
            "min_y": 9999,
            "max_y": 0,
            "nations": Counter(),
            "rep_sum": 0,
            "rep_n": 0,
            "winner_years": [],
        }
    )
    club_records: dict[int, dict[int, dict[str, list[int]]]] = defaultdict(
        lambda: defaultdict(lambda: {"w": [], "r": [], "t": []})
    )

    unpack_from = _COMP_HIST_REC.unpack_from
    for i in range(n_recs):
        vals = unpack_from(data, 8 + i * 55)
        cid, raw_y, w, r, t3 = vals[0], vals[1], vals[2], vals[3], vals[4]
        year = raw_y & 0xFFFF
        if not (1850 <= year <= 2100):
            continue
        agg = comp_agg[cid]
        agg["n"] += 1
        if t3 != 0xFFFFFFFF:
            agg["has_third"] += 1
        if year < agg["min_y"]:
            agg["min_y"] = year
        if year > agg["max_y"]:
            agg["max_y"] = year

        if w != 0xFFFFFFFF and w in team_info:
            c, slot = team_info[w]
            agg["resolved_w"] += 1
            if slot == 0:
                agg["slot0"] += 1
            if getattr(c, "gender", None) is None or c.gender.raw == 0:
                agg["men"] += 1
            if slot == 0 and (getattr(c, "gender", None) is None or c.gender.raw == 0):
                agg["nations"][c.nation_id] += 1
                agg["winner_years"].append((c.uid, year))
                if c.reputation:
                    agg["rep_sum"] += c.reputation
                    agg["rep_n"] += 1
                club_records[c.uid][cid]["w"].append(year)
        if r != 0xFFFFFFFF and r in team_info:
            c, slot = team_info[r]
            if slot == 0 and (getattr(c, "gender", None) is None or c.gender.raw == 0):
                club_records[c.uid][cid]["r"].append(year)
        if t3 != 0xFFFFFFFF and t3 in team_info:
            c, slot = team_info[t3]
            if slot == 0 and (getattr(c, "gender", None) is None or c.gender.raw == 0):
                club_records[c.uid][cid]["t"].append(year)

    # Map known competition database_ids first
    comp_meta: dict[int, tuple[str, str, str, str, int]] = {}
    for cid in comp_agg:
        comp = comp_by_id.get(cid)
        dbid = comp.database_id if comp else None
        if dbid in _KNOWN_COMP_BY_DBID:
            comp_meta[cid] = _KNOWN_COMP_BY_DBID[dbid]

    known_dom_league_nats: set[int] = set()
    known_dom_cup_nats: set[int] = set()
    for cid, meta in comp_meta.items():
        if meta[0] == "dom_league" and comp_agg[cid]["nations"]:
            known_dom_league_nats.add(comp_agg[cid]["nations"].most_common(1)[0][0])
        elif meta[0] == "dom_cup" and comp_agg[cid]["nations"]:
            known_dom_cup_nats.add(comp_agg[cid]["nations"].most_common(1)[0][0])

    # Auto-detect Top League and Main National Cup for EVERY other nation in the save!
    by_nat_leagues: dict[int, list[tuple[float, int, int]]] = defaultdict(list)
    by_nat_cups: dict[int, list[tuple[float, int, int, int]]] = defaultdict(list)
    for cid, agg in comp_agg.items():
        if cid in comp_meta:
            continue
        if agg["n"] < 15 or agg["max_y"] < save_year - 4 or agg["resolved_w"] < 8:
            continue
        if agg["slot0"] < 0.8 * agg["resolved_w"] or agg["men"] < 0.85 * agg["resolved_w"]:
            continue
        if not agg["nations"] or agg["rep_n"] < 5:
            continue
        top_nat, top_cnt = agg["nations"].most_common(1)[0]
        if top_nat is None or top_cnt < 0.8 * sum(agg["nations"].values()):
            continue
        avg_r = agg["rep_sum"] / agg["rep_n"]
        if agg["has_third"] >= 0.45 * agg["n"]:
            by_nat_leagues[top_nat].append((avg_r, agg["n"], cid))
        else:
            by_nat_cups[top_nat].append((avg_r, agg["n"], agg["min_y"], cid))

    for nat, lst in by_nat_leagues.items():
        if nat in known_dom_league_nats:
            continue
        lst.sort(reverse=True)
        cid = lst[0][2]
        nat_db = nation_db_map.get(nat)
        nat_gen = NATION_DB_GEN_RU.get(nat_db) if nat_db else None
        if nat_gen:
            comp_meta[cid] = ("dom_league", f"чемпион {nat_gen}", f"чемпионата {nat_gen}", nat_gen, 46)
        else:
            comp_meta[cid] = ("dom_league", "чемпион страны", "высшей лиги страны", "страны", 44)
        known_dom_league_nats.add(nat)

    # Filter out supercups dynamically by checking winner-year overlap with that nation's top league
    top_league_winners_by_nat: dict[int, set[tuple[int, int]]] = defaultdict(set)
    for cid, meta in comp_meta.items():
        if meta[0] == "dom_league" and comp_agg[cid]["nations"]:
            nat = comp_agg[cid]["nations"].most_common(1)[0][0]
            for cuid, yr in comp_agg[cid]["winner_years"]:
                top_league_winners_by_nat[nat].add((cuid, yr))
                top_league_winners_by_nat[nat].add((cuid, yr + 1))

    for nat, lst in by_nat_cups.items():
        if nat in known_dom_cup_nats:
            continue
        candidates: list[tuple[float, int]] = []
        for avg_r, cnt, _min_y, cid in lst:
            wy = comp_agg[cid]["winner_years"]
            overlap = sum(1 for pair in wy if pair in top_league_winners_by_nat[nat]) / max(1, len(wy))
            if overlap >= 0.65:
                continue  # Supercup
            candidates.append((avg_r * (1.0 + min(cnt, 100) / 200.0), cid))
        if candidates:
            candidates.sort(reverse=True)
            cid = candidates[0][1]
            nat_db = nation_db_map.get(nat)
            nat_gen = NATION_DB_GEN_RU.get(nat_db) if nat_db else None
            if nat_gen:
                comp_meta[cid] = ("dom_cup", f"Кубок {nat_gen}", f"Кубка {nat_gen}", f"Кубка {nat_gen}", 22)
            else:
                comp_meta[cid] = ("dom_cup", "Кубок страны", "национального кубка", "национального кубка", 20)

    # Build glory summary for every club with meaningful historical or in-save honours
    glory_by_uid: dict[int, dict[str, Any]] = {}
    for cuid, recs in club_records.items():
        score = 0.0
        badges: list[tuple[float, str]] = []
        parts: list[tuple[float, str]] = []
        last_major_year = 0
        major_win_count = 0

        by_kind: dict[str, list[tuple[int, str, str, str, list[int], list[int], list[int]]]] = defaultdict(list)
        for cid, d in recs.items():
            meta = comp_meta.get(cid)
            if not meta or meta[0] in ("ignore", "dom_supercup", "supercup_cont"):
                continue
            kind, short_nom, gen_full, ru_gen, weight = meta
            ws = sorted(set(d["w"]))
            rs = sorted(set(d["r"]))
            ts = sorted(set(d["t"]))
            if not ws and not rs and not ts:
                continue
            by_kind[kind].append((weight, short_nom, gen_full, ru_gen, ws, rs, ts))

        # 1. Continental & world honours
        for kind in ("ucl", "cont_major", "uel", "cwc", "cont_second", "uecl", "world"):
            for weight, short_nom, gen_full, ru_gen, ws, rs, _ in by_kind.get(kind, []):
                if ws:
                    w_pts = weight * (1.0 + 0.35 * min(len(ws) - 1, 6))
                    score += w_pts
                    major_win_count += len(ws)
                    last_major_year = max(last_major_year, max(ws))
                    cnt_p = f"{len(ws)}× " if len(ws) > 1 else ""
                    badge_txt = f"{cnt_p}{short_nom} ({_fmt_years(ws)})" if len(ws) <= 2 else f"{cnt_p}{short_nom}"
                    badges.append((w_pts + 20, badge_txt))
                    parts.append((w_pts + 20, f"{cnt_p}победитель {gen_full} ({_fmt_years(ws)})"))
                elif rs and kind in ("ucl", "cont_major", "uel", "cwc", "uecl"):
                    r_pts = weight * 0.42 + min(len(rs) - 1, 3) * 5
                    score += r_pts
                    cnt_p = f"{len(rs)}× " if len(rs) > 1 else ""
                    badges.append((r_pts, f"{cnt_p}финал {ru_gen}"))
                    parts.append((r_pts, f"{cnt_p}финалист {gen_full} ({_fmt_years(rs)})"))

        # 2. Domestic top league (& historic USSR / Yugoslavia top league)
        for kind in ("dom_league", "historic_league"):
            for weight, short_nom, gen_full, ru_gen, ws, rs, ts in by_kind.get(kind, []):
                if ws:
                    w_pts = weight * (1.0 + 0.25 * min(len(ws) - 1, 10))
                    score += w_pts
                    major_win_count += len(ws)
                    last_major_year = max(last_major_year, max(ws))
                    if short_nom == "Скудетто":
                        if len(ws) == 1:
                            badges.append((w_pts + 10, f"Скудетто {ws[0]}"))
                            parts.append((w_pts + 10, f"чемпион Италии - Скудетто ({ws[0]})"))
                        else:
                            badges.append((w_pts + 10, f"{len(ws)}× Скудетто"))
                            parts.append((w_pts + 10, f"{len(ws)}-кратный чемпион Италии ({_fmt_years(ws)})"))
                    else:
                        if len(ws) == 1:
                            badges.append((w_pts + 10, f"{_cap_first(short_nom)} {ws[0]}"))
                            parts.append((w_pts + 10, f"{short_nom} ({ws[0]})"))
                        else:
                            badges.append((w_pts + 10, f"{len(ws)}× {short_nom}"))
                            parts.append((w_pts + 10, f"{len(ws)}-кратный {short_nom} ({_fmt_years(ws)})"))
                elif rs:
                    r_pts = 24.0 + min(len(rs), 4) * 4.0
                    score += r_pts
                    cnt_p = f"{len(rs)}× " if len(rs) > 1 else ""
                    badges.append((r_pts, f"{cnt_p}вице-чемпион ({_fmt_years(rs[-2:])})"))
                    parts.append((r_pts, f"{cnt_p}вице-чемпион {ru_gen} ({_fmt_years(rs)})"))
                elif ts and kind == "dom_league":
                    t_pts = 12.0 + min(len(ts), 3) * 2.0
                    score += t_pts
                    badges.append((t_pts, f"бронза ({ts[-1]})"))
                    parts.append((t_pts, f"призёр {gen_full} (3-е место: {_fmt_years(ts)})"))

        # 3. Domestic main cup (& historic cup)
        for kind in ("dom_cup", "historic_cup"):
            for weight, short_nom, gen_full, ru_gen, ws, rs, _ in by_kind.get(kind, []):
                if ws:
                    w_pts = weight * (1.0 + 0.2 * min(len(ws) - 1, 8))
                    score += w_pts
                    major_win_count += len(ws)
                    last_major_year = max(last_major_year, max(ws))
                    cnt_p = f"{len(ws)}× " if len(ws) > 1 else ""
                    badges.append((w_pts, f"{cnt_p}{short_nom}"))
                    parts.append((w_pts, f"{cnt_p}обладатель {gen_full} ({_fmt_years(ws)})"))
                elif rs:
                    r_pts = 15.0 + min(len(rs), 3) * 3.0
                    score += r_pts
                    cnt_p = f"{len(rs)}× " if len(rs) > 1 else ""
                    badges.append((r_pts, f"{cnt_p}финал {ru_gen}"))
                    parts.append((r_pts, f"{cnt_p}финалист {gen_full} ({_fmt_years(rs)})"))

        # 4. Domestic league cup
        for weight, short_nom, gen_full, _ru_gen, ws, _rs, _ in by_kind.get("dom_league_cup", []):
            if ws:
                w_pts = float(weight) * (1.0 + 0.15 * min(len(ws) - 1, 5))
                score += w_pts
                major_win_count += len(ws)
                last_major_year = max(last_major_year, max(ws))
                cnt_p = f"{len(ws)}× " if len(ws) > 1 else ""
                badges.append((w_pts, f"{cnt_p}{short_nom}"))
                parts.append((w_pts, f"{cnt_p}обладатель {gen_full} ({_fmt_years(ws)})"))

        if score < 15.0 or not parts:
            continue

        badges.sort(key=lambda x: -x[0])
        parts.sort(key=lambda x: -x[0])
        top_badge = " · ".join(_cap_first(b) for _, b in badges[:2])
        summary_body = "; ".join(p for _, p in parts[:3])
        summary = _cap_first(summary_body)

        drought = (save_year - last_major_year) if last_major_year else None
        if last_major_year and last_major_year >= 2026:
            summary += f". Последний трофей взят уже в этом сейве ({last_major_year})!"
        elif drought is not None and drought >= 10:
            summary += f". Без крупных трофеев уже {drought} {_ru_years(drought)} (с {last_major_year})."
        else:
            summary += "."

        # "Былое величие" eligibility: meaningful historical pedigree (title, cup win,
        # European final/trophy, or multiple major finals)
        is_sleeping_eligible = score >= 28.0 and (major_win_count >= 1 or score >= 36.0)

        glory_by_uid[cuid] = {
            "badge": top_badge,
            "summary": summary,
            "score": round(score, 1),
            "last_major_year": last_major_year or None,
            "is_sleeping_eligible": is_sleeping_eligible,
        }

    return glory_by_uid


def _fmt_eur_short(val: int | None) -> str:
    if val is None:
        return "-"
    sign = "−" if val < 0 else ""
    av = abs(val)
    if av >= 1_000_000:
        return f"{sign}€{av / 1_000_000:.1f}M"
    if av >= 1_000:
        return f"{sign}€{av / 1_000:.0f}K"
    return f"{sign}€{av}"


def _extract_recent_form(row: Any) -> list[str]:
    """Extract last 5 completed match outcomes ('W' / 'D' / 'L') from a LeagueTableRow."""
    matches = getattr(row, "matches", None) or ()
    played_outcomes: list[str] = []
    for m in matches:
        oc = getattr(m, "outcome", None)
        if oc is None:
            continue
        val = oc.value if hasattr(oc, "value") else str(oc).lower()
        if val == "win":
            played_outcomes.append("W")
        elif val == "draw":
            played_outcomes.append("D")
        elif val == "loss":
            played_outcomes.append("L")
    return played_outcomes[-5:]


def _build_dynamic_hooks(
    *,
    pos: int | None,
    last_pos: int | None,
    league_size: int | None,
    gf: int | None,
    ga: int | None,
    atk_rank: int | None,
    def_rank: int | None,
    form: list[str],
    balance: int | None,
    balance_delta: int | None,
    transfer_budget: int | None,
    free_wage: int | None,
    avg_age: float | None,
    expiring_6m: int,
    u21_prospects: int,
    academy: int | None,
) -> list[dict[str, str]]:
    """Detect concrete live anomalies in the save that make a club uniquely interesting."""
    hooks: list[dict[str, str]] = []

    # 1. Year-over-year table collapse (urgent attention pointer)
    if pos and last_pos and league_size and last_pos <= league_size:
        drop = pos - last_pos
        is_likely_promoted = last_pos <= 3 and (balance is None or pos >= league_size - 4)
        if drop >= 5 and last_pos <= 10 and (not is_likely_promoted or last_pos >= 4):
            hooks.append({"type": "warn", "text": f"⚠️ Обвал за год: {last_pos}→{pos} место"})
        elif pos >= league_size - 2:
            hooks.append({"type": "warn", "text": f"⚠️ Зона вылета ({pos}/{league_size})"})

    # 2. Recent form slump (urgent attention pointer)
    losses = form.count("L")
    if len(form) >= 5 and losses >= 4:
        hooks.append({"type": "warn", "text": f"⚠️ {losses} пораж. в 5 матчах"})

    # 3. Financial hooks
    if balance is not None and balance <= -15_000_000:
        hooks.append({"type": "warn", "text": f"⚠️ Долг {_fmt_eur_short(balance)}"})
    elif balance is not None and balance >= 25_000_000 and (transfer_budget or 0) >= 12_000_000:
        hooks.append({"type": "pro", "icon": "wallet", "text": f"Бюджет {_fmt_eur_short(transfer_budget)}"})
    if balance_delta is not None and balance_delta <= -10_000_000:
        hooks.append({"type": "warn", "text": f"⚠️ Сжигает {_fmt_eur_short(abs(balance_delta))}/год"})
    if free_wage is not None and free_wage < -10_000:
        hooks.append({"type": "warn", "text": "⚠️ Перерасход фонда З/П"})

    # 4. Attack / Defense skew (tactical puzzle!)
    if league_size and atk_rank and def_rank:
        if def_rank >= league_size - 2 and ga is not None:
            hooks.append({"type": "warn", "text": f"⚠️ Дырявая оборона ({ga} проп.)"})
        if atk_rank >= league_size - 2 and gf is not None:
            hooks.append({"type": "warn", "text": f"⚠️ Кризис атаки ({gf} гол.)"})
        elif atk_rank <= 5 and pos and pos >= 11:
            hooks.append({"type": "info", "icon": "bolt", "text": "Топ-атака, но провал в таблице"})

    # 5. Squad & academy hooks (neutral icons)
    if expiring_6m >= 5:
        hooks.append({"type": "deal", "icon": "clock", "text": f"{expiring_6m} контр. истекают летом"})
    if academy is not None and academy >= 15:
        hooks.append({"type": "pro", "icon": "academy", "text": f"Академия {academy}/20"})
    if u21_prospects >= 4:
        hooks.append({"type": "pro", "icon": "youth", "text": f"{u21_prospects} талантов U21"})
    if avg_age is not None and avg_age >= 27.8:
        hooks.append({"type": "info", "icon": "users", "text": f"Возрастная основа ({avg_age:.1f} л.)"})

    return hooks[:5]


def _build_why_interesting(
    *,
    club_name: str,
    country: str,
    rep: int,
    our_club_name: str | None,
    our_rep: int,
    our_budget: int | None,
    arch: str,
    pos: int | None,
    last_pos: int | None,
    league_size: int | None,
    gf: int | None,
    ga: int | None,
    atk_rank: int | None,
    def_rank: int | None,
    balance: int | None,
    transfer_budget: int | None,
    free_wage: int | None,
    avg_age: float | None,
    expiring_6m: int,
    u21_prospects: int,
    academy: int | None,
    is_vacant: bool,
) -> str:
    """Synthesize a concise, personalized Russian explanation of WHY switching to this club is fun."""
    reasons: list[str] = []

    # 1. Career arc relative to current club
    rep_diff = rep - our_rep
    from_txt = f"после {our_club_name}" if our_club_name else "в этом сейве"
    if rep_diff >= 1200:
        reasons.append(f"Мощный карьерный скачок {from_txt} в клуб уровнем выше ({country}, репутация {rep} против {our_rep})")
    elif rep_diff >= 350:
        reasons.append(f"Логичный шаг вверх {from_txt} с ростом статуса и давления ({country}, репутация {rep})")
    elif rep_diff <= -700:
        reasons.append(f"Смена масштаба {from_txt}: сложный авторский челлендж ({country}, репутация {rep})")
    else:
        reasons.append(f"Новый вызов сопоставимого уровня {from_txt} в другой обстановке ({country})")

    # 2. The unique live puzzle in this save
    puzzles: list[str] = []
    is_real_collapse = bool(
        pos and last_pos and league_size and last_pos <= league_size
        and (pos - last_pos) >= 5 and last_pos <= 10
        and (last_pos >= 4 or rep >= 7500)
    )
    if is_real_collapse:
        puzzles.append(f"ещё год назад клуб финишировал {last_pos}-м, а сейчас рухнул на {pos}-е - нужно понять, где сломалась система")
    if balance is not None and balance <= -12_000_000:
        puzzles.append(f"глубокий минус ({_fmt_eur_short(balance)}) заставит искать скрытые жемчужины, свободных агентов и продавать дороже, чем покупать")
    elif balance is not None and balance >= 25_000_000 and (transfer_budget or 0) >= 12_000_000 and pos and league_size and pos > league_size * 0.5:
        puzzles.append(f"редкое сочетание: клуб внизу таблицы ({pos}/{league_size}), но со свободным бюджетом {_fmt_eur_short(transfer_budget)} - можно за одно окно полностью перестроить состав под свою тактику")
    if league_size and def_rank and def_rank >= league_size - 2 and ga is not None:
        puzzles.append(f"команда пропускает больше почти всех в лиге ({ga} голов) - тактическая перестройка обороны даст мгновенный эффект")
    elif league_size and atk_rank and atk_rank >= league_size - 2 and gf is not None:
        puzzles.append(f"острая нехватка голов ({gf} мячей в сезоне) - идеальный полигон для атакующей тактики и точечного скаутинга форвардов")
    if expiring_6m >= 5:
        puzzles.append(f"летом истекают контракты сразу у {expiring_6m} игроков основы - можно безболезненно расчистить ведомость и собрать свою команду с нуля")
    if academy is not None and academy >= 15 and u21_prospects >= 3:
        puzzles.append(f"сильная академия ({academy}/20) и {u21_prospects} перспективных U21 позволяют строить долгосрочную династию на своих воспитанниках")
    elif avg_age is not None and avg_age >= 27.8:
        puzzles.append(f"основа заметно постарела (ср. возр. {avg_age:.1f} л.) - впереди интересный цикл смены поколений")
    if free_wage is not None and free_wage < -10_000:
        puzzles.append("зарплатная ведомость раздута выше лимита - придётся принимать жёсткие кадровые решения")

    if not puzzles:
        if arch == "relegation_rescue":
            puzzles.append("цена каждого очка максимальна - адреналиновая концовка сезона без права на ошибку")
        elif arch == "fallen_giant":
            puzzles.append("состав и бренд позволяют быстро вернуть клуб на вершину при правильной тактике")
        else:
            puzzles.append("сбалансированная площадка, чтобы проверить свою тактику в новой лиге")

    lead = reasons[0]
    detail = "; ".join(puzzles[:2])
    suffix = " Вакансия уже открыта - можно подавать заявку в FM27 прямо сейчас." if is_vacant else " Тренер под давлением - стоит добавить клуб в фокус на случай отставки."
    return f"{lead}: {detail}.{suffix}"


def _classify_and_pitch(
    *,
    club_name: str,
    rep: int,
    historic_glory: dict[str, Any] | None,
    pos: int | None,
    last_pos: int | None,
    league_size: int | None,
    played: int | None,
    points: int | None,
    gd: int | None,
    form: list[str],
    balance: int | None,
    balance_delta: int | None,
    transfer_budget: int | None,
    free_wage: int | None,
    academy: int | None,
    avg_age: float | None,
    expiring_6m: int,
    u21_prospects: int,
    is_vacant: bool,
    vacant_since: str | None,
    current_manager: str | None,
) -> tuple[str, int, int, str, list[str]]:
    """Return (archetype_key, interest_score, difficulty_1_to_5, pitch_ru, objectives_ru)."""
    in_relegation = bool(pos and league_size and pos >= league_size - 2)
    near_relegation = bool(pos and league_size and pos >= league_size - 4)
    bottom_half = bool(pos and league_size and pos > league_size * 0.55)
    has_glory = historic_glory is not None
    has_sleeping_glory = bool(historic_glory and historic_glory.get("is_sleeping_eligible"))
    steep_collapse = bool(
        pos and last_pos and league_size and last_pos <= league_size
        and (pos - last_pos) >= 6 and last_pos <= 10
        and (last_pos >= 4 or rep >= 7500)
    )
    deep_debt = balance is not None and balance <= -12_000_000
    mod_debt = balance is not None and balance <= -4_000_000
    rich_club = balance is not None and balance >= 20_000_000
    form_pts = sum(3 if x == "W" else (1 if x == "D" else 0) for x in form)
    bad_form = len(form) >= 4 and form_pts <= 4
    aging = avg_age is not None and avg_age >= 27.6
    good_academy = academy is not None and academy >= 14

    # Pick primary storyline archetype
    # STRICT RULE: "sleeping_giant" (Былое величие) ONLY for clubs with real dynamic trophy history!
    if (rep >= 7000 and (bottom_half or in_relegation or near_relegation)) or (steep_collapse and rep >= 6400):
        arch = "fallen_giant"
    elif deep_debt or (mod_debt and (in_relegation or near_relegation or (free_wage is not None and free_wage < 0))):
        arch = "crisis_debt"
    elif has_sleeping_glory and (bottom_half or (pos and pos >= 9) or is_vacant) and not in_relegation:
        arch = "sleeping_giant"
    elif in_relegation:
        arch = "relegation_rescue"
    elif near_relegation and (is_vacant or bad_form):
        arch = "relegation_rescue"
    elif (good_academy and u21_prospects >= 3) or (aging and good_academy) or expiring_6m >= 6:
        arch = "youth_project"
    else:
        arch = "steady_step"

    # Compute storyline excitement score (0..100) and difficulty (1..5)
    score = 34
    if is_vacant:
        score += 22
    if rep >= 8000:
        score += 18
    elif rep >= 7000:
        score += 14
    elif rep >= 6000:
        score += 10
    elif rep >= 5000:
        score += 5
    if steep_collapse:
        score += 12
    if deep_debt:
        score += 16
    elif mod_debt:
        score += 8
    if in_relegation:
        score += 14
    elif near_relegation:
        score += 7
    if bad_form:
        score += 6
    if rich_club and bottom_half:
        score += 10
    if good_academy and u21_prospects >= 3:
        score += 6
    elif good_academy:
        score += 3
    if has_sleeping_glory:
        score += 7
    elif has_glory:
        score += 4
    if expiring_6m >= 6:
        score += 5
    score = min(99, score)

    diff = 2
    if deep_debt:
        diff += 2
    elif mod_debt:
        diff += 1
    if in_relegation:
        diff += 1
    if transfer_budget is not None and transfer_budget < 500_000 and not rich_club:
        diff += 1
    if rich_club and not deep_debt:
        diff = max(2, diff - 1)
    diff = max(1, min(5, diff))

    pos_txt = (
        f"{pos}-е место из {league_size}" + (f" ({points} очк. в {played} матчах)" if points is not None and played else "")
        if (pos and league_size)
        else "вне активной таблицы"
    )
    bal_txt = _fmt_eur_short(balance)
    bud_txt = _fmt_eur_short(transfer_budget)

    objectives: list[str] = []
    if arch == "fallen_giant":
        collapse_note = (
            f" после {last_pos}-го места в прошлом сезоне"
            if (last_pos and league_size and last_pos <= league_size and pos and pos - last_pos >= 4)
            else ""
        )
        pitch = (
            f"Статусный клуб (репутация {rep}) провалил сезон и откатился на {pos_txt}{collapse_note}."
            + (f" При этом баланс ушёл в минус ({bal_txt}), а на трансферы осталось {bud_txt}." if (mod_debt or deep_debt) else f" На счёте {bal_txt}, но результаты резко упали ниже ожиданий.")
            + (" Кресло главного тренера уже вакантно." if is_vacant else f" Под {current_manager or 'текущим тренером'} шатается кресло.")
        )
        objectives.append("Остановить падение и вернуть команду в верхнюю половину таблицы")
        objectives.append("Вернуться в борьбу за еврокубки в течение 1–2 сезонов")
        if mod_debt or deep_debt:
            objectives.append("Оздоровить баланс за счёт разгрузки ведомости и умных продаж")
        else:
            objectives.append("Пересобрать тактику и усилить просевшие линии под уровень гранда")
    elif arch == "crisis_debt":
        pitch = (
            f"Тяжёлый финансовый кризис: баланс клуба просел до {bal_txt}"
            + (f" (динамика за год {_fmt_eur_short(balance_delta)})" if balance_delta is not None and balance_delta < -2_000_000 else "")
            + f", свободный бюджет на трансферы - {bud_txt}. "
            + (f"В чемпионате команда идёт на {pos_txt}. " if pos else "")
            + ("Главный тренер уже уволен - нужно срочно спасать проект." if is_vacant else "Жёсткий антикризисный вызов на выживание и финансовое оздоровление.")
        )
        if in_relegation or near_relegation:
            objectives.append(f"Сохранить прописку в лиге (сейчас {pos}/{league_size}) без крупных покупок")
        objectives.append("Вывести баланс из минуса через свободных агентов, аренды и продажи активов")
        objectives.append("Удержать зарплатную ведомость в жёстких рамках бюджета")
        if len(objectives) < 3:
            objectives.append("Опереться на воспитанников и недооценённых игроков Moneyball")
    elif arch == "relegation_rescue":
        zone_phrase = "в зоне вылета" if in_relegation else "в опасной близости от зоны вылета"
        pitch = (
            f"Клуб {zone_phrase} - {pos_txt}"
            + (f", и руководство уже отправило тренера в отставку ({vacant_since}). " if (is_vacant and vacant_since) else ". ")
            + (f"Финансовый запас скромный ({bal_txt}), права на ошибку почти нет." if (balance is not None and balance < 3_000_000) else f"На счёте есть {bal_txt}, что даёт шанс точечно спасти сезон.")
        )
        objectives.append(f"Спасти клуб от вылета в оставшихся турах (сейчас {pos}/{league_size})")
        objectives.append("Поставить прагматичную систему набора очков и наладить оборону")
        objectives.append("Летом провести точечную перестройку состава под новый сезон")
    elif arch == "sleeping_giant":
        glory_badge = historic_glory["badge"] if historic_glory else ""
        pitch = (
            f"Клуб с богатой историей ({glory_badge}) сейчас застрял на {pos_txt}, вдалеке от былых вершин. "
            + (f"На счёте накоплено {bal_txt} (бюджет {bud_txt}) - есть ресурс для возвращения наверх." if rich_club else f"Баланс {bal_txt} - потребуется грамотный менеджмент, чтобы вернуть легендарному имени прежний статус.")
        )
        objectives.append("Вернуть исторический клуб в борьбу за высшие места / повышение")
        objectives.append("Грамотно вложить ресурсы в молодых лидеров с высоким потенциалом")
        objectives.append("Завоевать новый крупный трофей и вернуть клуб в Европу")
    elif arch == "youth_project":
        pitch = (
            f"Отличная база для долгого сейва: "
            + (f"сильная академия ({academy}/20)" if good_academy else "удобная точка для перестройки")
            + (f", в составе {u21_prospects} молодых талантов до 21 года" if u21_prospects else "")
            + (f", а летом освобождаются сразу {expiring_6m} контрактов" if expiring_6m >= 5 else "")
            + (f". Сейчас команда на {pos_txt}." if pos else ".")
        )
        objectives.append("Сделать ставку на развитие молодёжи и интеграцию воспитанников")
        objectives.append("Омолодить состав и поднять рыночную стоимость активов")
        objectives.append("Выстроить узнаваемый игровой стиль на 3–5 сезонов вперёд")
    else:
        pitch = (
            f"Открытая вакансия в клубе с репутацией {rep}"
            + (f" ({pos_txt})" if pos else "")
            + f" и балансом {bal_txt}. Чистый лист для выстраивания своей тактики и постепенного роста."
        )
        objectives.append("Стабилизировать результаты и финишировать выше ожиданий руководства")
        objectives.append("Точечно усилить ключевые позиции в ближайшем трансферном окне")
        objectives.append("Создать задел для борьбы за топ-места в следующем сезоне")

    return arch, score, diff, pitch, objectives[:3]


def _build_spotlights(entries: list[dict[str, Any]], *, is_vacant_mode: bool) -> list[dict[str, Any]]:
    """Auto-curate up to 4 distinct top save ideas strictly within one mode (vacant OR hotseat)."""
    spotlights: list[dict[str, Any]] = []
    used_uids: set[int] = set()

    def _pick(label: str, icon: str, tag_type: str, candidates: list[dict[str, Any]], short_why_fn) -> None:
        for e in candidates:
            if e["club_uid"] in used_uids:
                continue
            used_uids.add(e["club_uid"])
            spotlights.append(
                {
                    "club_uid": e["club_uid"],
                    "club_name": e["club_name"],
                    "country": e["country"],
                    "is_vacant": e["is_vacant"],
                    "label": label,
                    "icon": icon,
                    "tag_type": tag_type,
                    "archetype_key": e["archetype"]["key"],
                    "summary": short_why_fn(e),
                }
            )
            return

    pool = [e for e in entries if e["is_vacant"] == is_vacant_mode]
    if not pool:
        return []

    if is_vacant_mode:
        # 1. Best open vacancy right now
        _pick(
            "Главная открытая вакансия",
            "briefcase",
            "pro",
            sorted(pool, key=lambda e: (-e["story_score"], -e["reputation"])),
            lambda e: (
                f"Свободна прямо сейчас ({e['archetype']['title']}): "
                + (f"{e['table']['position']}/{e['table']['league_size']} место, " if e["table"] else "")
                + f"баланс {_fmt_eur_short(e['finances']['balance'])}, репутация {e['reputation']}."
            ),
        )
    else:
        # 1. Biggest hot-seat crisis club
        _pick(
            "Гранд на грани отставки",
            "landmark",
            "warn",
            sorted(
                [e for e in pool if e["archetype"]["key"] == "fallen_giant"] or pool,
                key=lambda e: (-(e["table"]["drop_vs_last"] or 0) if e["table"] else 0, -e["reputation"]),
            ),
            lambda e: (
                f"Репутация {e['reputation']}, но лишь {e['table']['position']}/{e['table']['league_size']} место"
                + (f" (обвал с {e['table']['last_position']}-го!)" if (e["table"] and e["table"].get("drop_vs_last") and e["table"]["drop_vs_last"] >= 4) else "")
                + " - тренер под жёстким давлением."
            ),
        )

    # 2. Best "Былое величие" (strictly dynamic historic glory clubs!)
    historic_cands = sorted(
        [e for e in pool if e.get("historic_glory")],
        key=lambda e: (
            -(1 if e["archetype"]["key"] == "sleeping_giant" else 0),
            -(e["historic_glory"]["score"] if e.get("historic_glory") else 0),
            -e["story_score"],
        ),
    )
    _pick(
        "Возвращение былого величия",
        "trophy",
        "deal",
        historic_cands,
        lambda e: (
            f"{e['historic_glory']['badge']} - сейчас "
            + (f"{e['table']['position']}/{e['table']['league_size']} место" if e["table"] else "в кризисе")
            + "; шанс вернуть легенду на вершину."
        ),
    )

    if is_vacant_mode:
        # 3. Steepest fallen giant among vacant jobs
        collapsed = sorted(
            [e for e in pool if e["archetype"]["key"] == "fallen_giant"],
            key=lambda e: (-(e["table"]["drop_vs_last"] or 0) if e["table"] else 0, -e["reputation"]),
        )
        _pick(
            "Крупнейший крах гранда",
            "landmark",
            "warn",
            collapsed,
            lambda e: (
                f"Репутация {e['reputation']}, но лишь {e['table']['position']}/{e['table']['league_size']} место"
                + (f" (обвал с {e['table']['last_position']}-го!)" if (e["table"] and e["table"].get("drop_vs_last") and e["table"]["drop_vs_last"] >= 4) else "")
                + " - вакансия уже открыта."
            ),
        )

    # 4. Hardest financial rescue
    debts = sorted(
        [e for e in pool if (e["finances"]["balance"] or 0) <= -5_000_000],
        key=lambda e: e["finances"]["balance"] or 0,
    )
    _pick(
        "Финансовый хардкор",
        "wallet",
        "warn",
        debts,
        lambda e: f"Баланс {_fmt_eur_short(e['finances']['balance'])} и бюджет {_fmt_eur_short(e['finances']['transfer_budget'])} - жёсткий тест на Moneyball и антикризисный менеджмент.",
    )

    # Fill up to 4th slot if needed (e.g. Relegation rescue)
    if len(spotlights) < 4:
        rel_cands = sorted(
            [e for e in pool if e["archetype"]["key"] == "relegation_rescue"],
            key=lambda e: (-e["story_score"], -e["reputation"]),
        )
        _pick(
            "Операция «Выживание»",
            "shield",
            "warn",
            rel_cands,
            lambda e: (
                f"Команда на {e['table']['position']}/{e['table']['league_size']} месте"
                if e["table"]
                else "Тяжёлая борьба за выживание"
            )
            + " - адреналиновая концовка сезона без права на ошибку.",
        )

    return spotlights[:4]


def build_job_market(
    save_path: str,
    *,
    players: list[dict[str, Any]],
    managed_club: dict[str, Any] | None,
    nation_db_map: dict[int, int],
) -> dict[str, Any]:
    """Scan the save for real vacant manager jobs + separate hot-seat storylines,
    with 100% dynamic trophy history parsed from `comp_history_dt`."""
    managed_uid = managed_club["club_uid"] if managed_club else None
    our_club_name = managed_club["club_name"] if managed_club else None
    our_rep = (managed_club.get("reputation") or 6000) if managed_club else 6000
    our_budget = managed_club.get("transfer_budget_remaining") if managed_club else None

    squad_by_club: dict[int, list[dict[str, Any]]] = {}
    for pl in players:
        cuid = pl.get("club_uid")
        if cuid is not None:
            squad_by_club.setdefault(cuid, []).append(pl)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with fmsave.open(save_path) as save:
            game_date: date | None = save.info.game_date
            save_year = game_date.year if game_date else 2027
            clubs_by_uid = {c.uid: c for c in save.clubs()}

            # 0. Dynamic club trophy & historical prestige from comp_history_dt
            dynamic_glory_by_uid = _build_dynamic_club_glory(
                save, clubs_by_uid, nation_db_map, save_year
            )

            # 1. Active first-team managers from staff()
            mgr_by_club: dict[int, list[tuple[str, str, date | None]]] = {}
            for st in save.staff():
                if st.club_uid is None or st.team_slot != 0 or st.job is None:
                    continue
                jname = st.job.label.name
                if jname == "MANAGER" or (
                    "MANAGER" in jname
                    and "ASSISTANT" not in jname
                    and "LOAN" not in jname
                    and "GENERAL" not in jname
                ):
                    mgr_by_club.setdefault(st.club_uid, []).append(
                        (st.name or "Тренер", jname, st.contract_end)
                    )

            # 2. Job vacancies advertised for first-team Manager (role == 16, team_slot == 0)
            vac_date_by_club: dict[int, date] = {}
            for jv in save.job_vacancies():
                if jv.club_uid is None or jv.team_slot != 0:
                    continue
                if jv.unknown.get("role") != 16:
                    continue
                if jv.advertised_date is not None:
                    prev = vac_date_by_club.get(jv.club_uid)
                    if prev is None or jv.advertised_date > prev:
                        vac_date_by_club[jv.club_uid] = jv.advertised_date

            # 3. Domestic league tables + league-wide attack/defense rankings
            dom_lt: dict[int, tuple[int, Any, int | None, int | None]] = {}
            for lt in save.league_tables():
                n_teams = len(lt.rows)
                if not (12 <= n_teams <= 26):
                    continue
                if max((r.played for r in lt.rows), default=0) < 6:
                    continue
                rows_list = list(lt.rows)
                atk_sorted = sorted(rows_list, key=lambda x: -(x.goals_for or 0))
                def_sorted = sorted(rows_list, key=lambda x: (x.goals_against if x.goals_against is not None else 999))
                atk_rank_map = {r.club_uid: i + 1 for i, r in enumerate(atk_sorted) if r.club_uid is not None}
                def_rank_map = {r.club_uid: i + 1 for i, r in enumerate(def_sorted) if r.club_uid is not None}
                for r in rows_list:
                    if r.club_uid is not None and r.team_slot == 0:
                        prev = dom_lt.get(r.club_uid)
                        if prev is None or r.played > prev[1].played:
                            dom_lt[r.club_uid] = (
                                n_teams,
                                r,
                                atk_rank_map.get(r.club_uid),
                                def_rank_map.get(r.club_uid),
                            )

            # 4. Finances (latest + 12-month delta) for all tracked playable clubs
            fin_series: dict[int, list[Any]] = {}
            for fm in save.finances():
                fin_series.setdefault(fm.club_uid, []).append(fm)

            # 5. Facilities
            facs_by_club = {f.club_uid: f for f in save.facilities()}

    entries: list[dict[str, Any]] = []
    # Strictly playable loaded-league clubs tracked in save.finances()
    candidate_uids = set(fin_series.keys())

    for cuid in candidate_uids:
        if managed_uid is not None and cuid == managed_uid:
            continue
        club = clubs_by_uid.get(cuid)
        if club is None:
            continue
        if getattr(club, "gender", None) is not None and club.gender.raw != 0:
            continue
        rep = club.reputation or 0
        if rep < 2500:
            continue

        cur_mgrs = mgr_by_club.get(cuid, [])
        has_perm_mgr = any(m[1] == "MANAGER" for m in cur_mgrs)
        is_vacant = not has_perm_mgr
        vac_date = vac_date_by_club.get(cuid)

        lt_info = dom_lt.get(cuid)
        fins = fin_series.get(cuid)
        if not fins:
            continue

        latest_fin = fins[-1]
        balance = latest_fin.balance
        transfer_budget = latest_fin.transfer_budget_remaining
        wage_budget = latest_fin.wage_budget_weekly
        wage_payroll = latest_fin.wage_payroll_weekly
        free_wage = (
            (wage_budget - wage_payroll)
            if (wage_budget is not None and wage_payroll is not None)
            else None
        )
        balance_delta = None
        if len(fins) >= 2 and latest_fin.balance is not None:
            ref_fin = fins[max(0, len(fins) - 13)]
            if ref_fin.balance is not None:
                balance_delta = latest_fin.balance - ref_fin.balance

        pos = lt_info[1].position if lt_info else None
        last_pos = club.last_league_position
        league_size = lt_info[0] if lt_info else None
        played = lt_info[1].played if lt_info else None
        won = lt_info[1].won if lt_info else None
        drawn = lt_info[1].drawn if lt_info else None
        lost = lt_info[1].lost if lt_info else None
        gf = lt_info[1].goals_for if lt_info else None
        ga = lt_info[1].goals_against if lt_info else None
        points = lt_info[1].points if lt_info else None
        atk_rank = lt_info[2] if lt_info else None
        def_rank = lt_info[3] if lt_info else None
        gd = (gf - ga) if (gf is not None and ga is not None) else None
        drop_vs_last = (
            (pos - last_pos)
            if (pos and last_pos and league_size and last_pos <= league_size)
            else None
        )
        form = _extract_recent_form(lt_info[1]) if lt_info else []

        fac = facs_by_club.get(cuid)
        academy = fac.academy_coaching.raw if (fac and fac.academy_coaching) else None
        youth_rec = fac.youth_recruitment.raw if (fac and fac.youth_recruitment) else None

        squad = squad_by_club.get(cuid, [])
        first_team = [p for p in squad if p.get("team_slot") == 0] or squad
        ages = [p["age"] for p in first_team if p.get("age")]
        avg_age = round(sum(ages) / len(ages), 1) if ages else None
        expiring_6m = 0
        if game_date:
            for p in first_team:
                ce = p.get("contract_end")
                if ce:
                    try:
                        if 0 <= (date.fromisoformat(ce) - game_date).days <= 190:
                            expiring_6m += 1
                    except ValueError:
                        pass
        u21_prospects = sum(
            1
            for p in squad
            if (p.get("age") or 30) <= 21
            and ((p.get("pa") or 0) >= 135 or (p.get("ca") or 0) >= 115)
        )
        stars = sorted(
            first_team,
            key=lambda p: (p.get("rep_current") or 0, p.get("transfer_value") or 0),
            reverse=True,
        )[:3]
        star_views = [
            {
                "uid": st["uid"],
                "name": st["name"],
                "age": st["age"],
                "positions": st["natural_positions"][:2],
                "value": st["transfer_value"],
            }
            for st in stars
        ]

        # 100% dynamic historic trophy glory parsed straight from comp_history_dt
        historic_glory = dynamic_glory_by_uid.get(cuid)

        # Filter non-vacant clubs to genuinely dramatic/compelling live situations in the save
        if not is_vacant:
            in_rel = bool(pos and league_size and pos >= league_size - 2)
            near_rel = bool(pos and league_size and pos >= league_size - 3)
            fallen = bool(rep >= 7000 and pos and league_size and pos >= 11)
            steep_drop = bool(
                drop_vs_last is not None and drop_vs_last >= 6
                and last_pos and last_pos <= 10 and (last_pos >= 4 or rep >= 7500)
                and rep >= 6000
            )
            severe_debt = balance is not None and balance <= -15_000_000
            form_pts = sum(3 if x == "W" else (1 if x == "D" else 0) for x in form)
            terrible_form = len(form) >= 5 and form_pts <= 3 and near_rel
            sleeping = bool(
                historic_glory is not None
                and historic_glory.get("is_sleeping_eligible")
                and pos and league_size and pos >= 11
            )
            youth_rebuild = bool(academy and academy >= 15 and u21_prospects >= 4 and pos and league_size and pos >= 12)
            if not (fallen or steep_drop or severe_debt or terrible_form or (in_rel and rep >= 5800) or sleeping or youth_rebuild):
                continue

        cur_mgr_name = cur_mgrs[0][0] if cur_mgrs else None
        vac_since_str = vac_date.isoformat() if vac_date else None
        nat_db = nation_db_map.get(club.nation_id) if club.nation_id is not None else None
        country_ru = NATION_DB_RU.get(nat_db, "Другая лига") if nat_db else "-"

        arch_key, story_score, difficulty, pitch, objectives = _classify_and_pitch(
            club_name=club.short_name or club.name,
            rep=rep,
            historic_glory=historic_glory,
            pos=pos,
            last_pos=last_pos,
            league_size=league_size,
            played=played,
            points=points,
            gd=gd,
            form=form,
            balance=balance,
            balance_delta=balance_delta,
            transfer_budget=transfer_budget,
            free_wage=free_wage,
            academy=academy,
            avg_age=avg_age,
            expiring_6m=expiring_6m,
            u21_prospects=u21_prospects,
            is_vacant=is_vacant,
            vacant_since=vac_since_str,
            current_manager=cur_mgr_name,
        )

        hooks = _build_dynamic_hooks(
            pos=pos,
            last_pos=last_pos,
            league_size=league_size,
            gf=gf,
            ga=ga,
            atk_rank=atk_rank,
            def_rank=def_rank,
            form=form,
            balance=balance,
            balance_delta=balance_delta,
            transfer_budget=transfer_budget,
            free_wage=free_wage,
            avg_age=avg_age,
            expiring_6m=expiring_6m,
            u21_prospects=u21_prospects,
            academy=academy,
        )

        why_interesting = _build_why_interesting(
            club_name=club.short_name or club.name,
            country=country_ru,
            rep=rep,
            our_club_name=our_club_name,
            our_rep=our_rep,
            our_budget=our_budget,
            arch=arch_key,
            pos=pos,
            last_pos=last_pos,
            league_size=league_size,
            gf=gf,
            ga=ga,
            atk_rank=atk_rank,
            def_rank=def_rank,
            balance=balance,
            transfer_budget=transfer_budget,
            free_wage=free_wage,
            avg_age=avg_age,
            expiring_6m=expiring_6m,
            u21_prospects=u21_prospects,
            academy=academy,
            is_vacant=is_vacant,
        )

        rep_diff = rep - our_rep
        if rep_diff >= 1200:
            step_label = "Амбициозный шаг вверх"
            step_type = "deal"
        elif rep_diff >= 300:
            step_label = "Повышение"
            step_type = "pro"
        elif rep_diff >= -600:
            step_label = "Сопоставимый уровень"
            step_type = "info"
        else:
            step_label = "Шаг вниз / перестройка"
            step_type = "warn"

        if historic_glory is not None:
            hooks = [{"type": "deal", "icon": "trophy", "text": historic_glory["badge"]}] + hooks
            hooks = hooks[:5]

        # Strict curation: ONLY genuinely interesting save ideas (drop generic mid-table filler!)
        if arch_key == "steady_step":
            continue
        if not hooks:
            continue
        if is_vacant and story_score < 66:
            continue
        if not is_vacant and story_score < 72:
            continue

        entries.append(
            {
                "club_uid": cuid,
                "club_name": club.short_name or club.name,
                "club_full_name": club.name,
                "country": country_ru,
                "reputation": rep,
                "is_vacant": is_vacant,
                "vacant_since": vac_since_str,
                "current_manager": cur_mgr_name,
                "archetype": ARCHETYPES[arch_key],
                "story_score": story_score,
                "difficulty": difficulty,
                "pitch": pitch,
                "why_interesting": why_interesting,
                "historic_glory": historic_glory,
                "hooks": hooks,
                "objectives": objectives,
                "step_label": step_label,
                "step_type": step_type,
                "table": (
                    {
                        "position": pos,
                        "last_position": last_pos,
                        "drop_vs_last": drop_vs_last,
                        "league_size": league_size,
                        "played": played,
                        "won": won,
                        "drawn": drawn,
                        "lost": lost,
                        "goals_for": gf,
                        "goals_against": ga,
                        "points": points,
                        "gd": gd,
                        "form": form,
                    }
                    if pos is not None
                    else None
                ),
                "finances": {
                    "balance": balance,
                    "balance_delta_12m": balance_delta,
                    "transfer_budget": transfer_budget,
                    "wage_budget": wage_budget,
                    "wage_payroll": wage_payroll,
                    "free_wage": free_wage,
                },
                "squad": {
                    "size": len(first_team),
                    "avg_age": avg_age,
                    "expiring_6m": expiring_6m,
                    "u21_prospects": u21_prospects,
                    "academy": academy,
                    "youth_recruitment": youth_rec,
                    "stars": star_views,
                },
            }
        )

    entries.sort(
        key=lambda e: (
            1 if e["is_vacant"] else 0,
            e["story_score"],
            e["reputation"],
        ),
        reverse=True,
    )

    # Curate a sharp, diverse set of top save ideas (no wall of noise!)
    vacant_all = [e for e in entries if e["is_vacant"]]
    hot_all = [e for e in entries if not e["is_vacant"]]

    curated_vacant = vacant_all[:10]
    # Keep hot-seat ideas diverse across archetypes (max 4 per archetype, max 12 total)
    curated_hot: list[dict[str, Any]] = []
    arch_counts: dict[str, int] = {}
    for e in hot_all:
        ak = e["archetype"]["key"]
        if arch_counts.get(ak, 0) >= 4:
            continue
        arch_counts[ak] = arch_counts.get(ak, 0) + 1
        curated_hot.append(e)
        if len(curated_hot) >= 12:
            break

    entries = curated_vacant + curated_hot

    spotlights_vacant = _build_spotlights(curated_vacant, is_vacant_mode=True)
    spotlights_hotseat = _build_spotlights(curated_hot, is_vacant_mode=False)
    vacant_count = len(curated_vacant)
    hotseat_count = len(curated_hot)
    countries = sorted({e["country"] for e in entries if e["country"] and e["country"] != "-"})

    return {
        "game_date": game_date.isoformat() if game_date else None,
        "managed_club_name": our_club_name,
        "managed_club_rep": our_rep,
        "vacant_count": vacant_count,
        "hotseat_count": hotseat_count,
        "countries": countries,
        "archetypes": [v for k, v in ARCHETYPES.items() if k != "steady_step"],
        "spotlights": spotlights_vacant,
        "spotlights_vacant": spotlights_vacant,
        "spotlights_hotseat": spotlights_hotseat,
        "entries": entries,
    }
