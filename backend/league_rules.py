"""League transfer & registration rules inferred from FM27 save nation database IDs."""

from __future__ import annotations

from typing import Any

# Standard FM Nation Database IDs (verified directly against FM27 save)
EU_DB_IDS: frozenset[int] = frozenset(
    {
        755,  # Austria
        757,  # Belgium
        760,  # Bulgaria
        761,  # Croatia
        762,  # Cyprus
        763,  # Czechia
        764,  # Denmark
        766,  # Estonia
        768,  # Finland
        769,  # France
        771,  # Germany
        772,  # Greece
        773,  # Hungary
        776,  # Italy
        777,  # Latvia
        779,  # Lithuania
        780,  # Luxembourg
        782,  # Malta
        784,  # Netherlands
        787,  # Poland
        788,  # Portugal
        789,  # Ireland
        790,  # Romania
        794,  # Slovakia
        795,  # Slovenia
        796,  # Spain
        797,  # Sweden
    }
)

EEA_SWISS_DB_IDS: frozenset[int] = frozenset({774, 778, 786, 798})  # ISL, LIE, NOR, SUI
UK_DB_IDS: frozenset[int] = frozenset({765, 785, 793, 801})  # ENG, NIR, SCO, WAL
# Post-Brexit: UK players are Non-EU (especially restricted in Italy Serie B)
ITALY_EXEMPT_DB_IDS: frozenset[int] = EU_DB_IDS | EEA_SWISS_DB_IDS | {792}  # ЕС + ЕЭЗ/Швейцария + Сан-Марино
EAEU_DB_IDS: frozenset[int] = frozenset({791, 758, 754})  # RUS, BLR, ARM (+ KAZ/KGZ if mapped)

NATION_NAMES_RU: dict[int, str] = {
    776: "Италия (Serie A/B)",
    765: "Англия (Premier League / EFL)",
    796: "Испания (La Liga)",
    771: "Германия (Bundesliga)",
    769: "Франция (Ligue 1)",
    784: "Нидерланды (Eredivisie)",
    788: "Португалия (Liga Portugal)",
    791: "Россия (РПЛ)",
    799: "Турция (Süper Lig)",
    757: "Бельгия (Pro League)",
    793: "Шотландия (Premiership)",
    755: "Австрия (Bundesliga)",
    798: "Швейцария (Super League)",
}


def get_league_profile(club_nation_db_id: int | None, club_nation_local_id: int | None) -> dict[str, Any]:
    """Return human-readable rules profile for the managed club's domestic league."""
    db_id = club_nation_db_id
    name = NATION_NAMES_RU.get(db_id, f"Лига (nation_db={db_id})" if db_id else "Не определена")

    if db_id == 776:
        return {
            "code": "ITA",
            "nation_db_id": db_id,
            "nation_local_id": club_nation_local_id,
            "name": name,
            "short_rules": "В заявке из 25 игроков нужно минимум 4 воспитанника клуба и 4 воспитанника Италии; молодёжь до 22 лет заявляется без ограничений; на легионеров не из ЕС из-за рубежа (включая игроков из Великобритании после Brexit) действуют строгие ограничения (в Серии B подписание Non-EU из-за рубежа запрещено, в Серии А - квота до 2 новичков за сезон).",
            "hgc_min": 4,
            "hgn_min": 4,
            "u_exempt_age": 22,
            "foreign_quota_label": "Легионер не из ЕС (квота до 2 за сезон)",
        }
    if db_id == 765:
        return {
            "code": "ENG",
            "nation_db_id": db_id,
            "nation_local_id": club_nation_local_id,
            "name": name,
            "short_rules": "Иностранным игрокам требуется разрешение на работу (Work Permit); запрещён трансфер игроков до 18 лет из-за рубежа; в заявке из 25 игроков нужно минимум 8 воспитанников Англии; игроки до 21 года заявляются без ограничений.",
            "hgc_min": 0,
            "hgn_min": 8,
            "u_exempt_age": 21,
            "foreign_quota_label": "Требуется разрешение на работу",
        }
    if db_id == 796:
        return {
            "code": "ESP",
            "nation_db_id": db_id,
            "nation_local_id": club_nation_local_id,
            "name": name,
            "short_rules": "В заявке из 25 игроков допускается не более 3 легионеров без паспорта ЕС (второе гражданство ЕС снимает ограничение).",
            "hgc_min": 0,
            "hgn_min": 0,
            "u_exempt_age": 19,
            "non_eu_max_squad": 3,
            "foreign_quota_label": "Легионер не из ЕС (макс. 3 в заявке)",
        }
    if db_id == 769:
        return {
            "code": "FRA",
            "nation_db_id": db_id,
            "nation_local_id": club_nation_local_id,
            "name": name,
            "short_rules": "В заявке допускается не более 4 легионеров без гражданства ЕС и ЕЭЗ (европейские игроки без ограничений).",
            "hgc_min": 0,
            "hgn_min": 0,
            "u_exempt_age": 21,
            "non_eu_max_squad": 4,
            "foreign_quota_label": "Легионер не из ЕС (макс. 4 в заявке)",
        }
    if db_id == 771:
        return {
            "code": "GER",
            "nation_db_id": db_id,
            "nation_local_id": club_nation_local_id,
            "name": name,
            "short_rules": "Ограничений на иностранцев нет; для лицензии требуется минимум 12 немецких игроков и 8 воспитанников страны (из них минимум 4 - воспитанники клуба).",
            "hgc_min": 4,
            "hgn_min": 8,
            "u_exempt_age": 21,
            "foreign_quota_label": "Без ограничений",
        }
    if db_id == 791:
        return {
            "code": "RUS",
            "nation_db_id": db_id,
            "nation_local_id": club_nation_local_id,
            "name": name,
            "short_rules": "В заявке допускается до 13 легионеров и одновременно не более 8 на поле (игроки из России и стран ЕАЭС легионерами не считаются).",
            "hgc_min": 0,
            "hgn_min": 0,
            "u_exempt_age": 21,
            "foreign_quota_label": "Легионер (лимит 13 в заявке / 8 на поле)",
        }
    return {
        "code": "GENERIC",
        "nation_db_id": db_id,
        "nation_local_id": club_nation_local_id,
        "name": name,
        "short_rules": "Стандартные правила регистрации (отслеживаются HGC / HGN / U21)",
        "hgc_min": 0,
        "hgn_min": 0,
        "u_exempt_age": 21,
        "foreign_quota_label": "Иностранец",
    }


def evaluate_player_league_rule(
    player: dict[str, Any],
    league_profile: dict[str, Any],
    managed_club_uid: int | None,
) -> dict[str, Any]:
    """Evaluate a player's registration & transfer eligibility under the current league's rules."""
    code = league_profile.get("code", "GENERIC")
    league_db_id = league_profile.get("nation_db_id")
    league_local_id = league_profile.get("nation_local_id")
    age = player.get("age") or 25

    nat_db_ids = set(player.get("nation_db_ids") or ())
    hg_nations = set(player.get("home_grown_nation_ids") or ())
    hg_clubs = set(player.get("home_grown_club_uids") or ())
    p_club_nat_db = player.get("club_nation_db_id")

    is_hgc = managed_club_uid is not None and managed_club_uid in hg_clubs
    is_hgn = league_local_id is not None and league_local_id in hg_nations
    is_domestic_nat = league_db_id is not None and league_db_id in nat_db_ids
    u_age = league_profile.get("u_exempt_age", 21)
    is_u_exempt = age <= u_age

    # Base home-grown tag
    hg_tag = "HGC" if is_hgc else ("HGN" if is_hgn else None)

    if code == "ITA":
        is_eu = bool(nat_db_ids & ITALY_EXEMPT_DB_IDS) or is_hgn
        in_italy = p_club_nat_db == 776
        if is_hgc:
            return {
                "status": "ok",
                "badge": "HGC (Клуб)",
                "detail": "Воспитанник клуба - закрывает обязательную квоту 4 HGC в Серии А",
                "is_hgc": True,
                "is_hgn": True,
                "is_non_eu": False,
                "uses_foreign_slot": False,
                "is_u_exempt": is_u_exempt,
            }
        if is_hgn:
            return {
                "status": "ok",
                "badge": f"HGN{' · U22' if is_u_exempt else ''}",
                "detail": "Воспитанник Италии - закрывает квоту HGN в заявке Серии А",
                "is_hgc": False,
                "is_hgn": True,
                "is_non_eu": False,
                "uses_foreign_slot": False,
                "is_u_exempt": is_u_exempt,
            }
        if is_eu:
            return {
                "status": "ok",
                "badge": "EU · U22" if is_u_exempt else "EU",
                "detail": "Гражданство ЕС / ЕЭЗ / Швейцарии - без ограничений Non-EU в Италии",
                "is_hgc": False,
                "is_hgn": False,
                "is_non_eu": False,
                "uses_foreign_slot": False,
                "is_u_exempt": is_u_exempt,
            }
        if in_italy:
            return {
                "status": "ok",
                "badge": "Non-EU (в Италии)",
                "detail": "Non-EU, но уже зарегистрирован в Италии - не тратит зарубежную квоту",
                "is_hgc": False,
                "is_hgn": False,
                "is_non_eu": True,
                "uses_foreign_slot": False,
                "is_u_exempt": is_u_exempt,
            }
        return {
            "status": "quota",
            "badge": "Non-EU (квота)",
            "detail": "Легионер не из ЕС (в т.ч. Великобритания) из-за рубежа - недоступен в Серии B / тратит квоту Серии А",
            "is_hgc": False,
            "is_hgn": False,
            "is_non_eu": True,
            "uses_foreign_slot": True,
            "is_u_exempt": is_u_exempt,
        }

    if code == "ENG":
        is_uk = bool(nat_db_ids & (UK_DB_IDS | {789}))  # UK + Ireland
        in_eng = p_club_nat_db == 765
        if age < 18 and not is_uk and not in_eng:
            return {
                "status": "blocked",
                "badge": "Запрет U18 (Brexit)",
                "detail": "Игроков младше 18 лет нельзя подписывать из-за рубежа в Англию",
                "is_hgc": is_hgc,
                "is_hgn": is_hgn,
                "is_non_eu": True,
                "uses_foreign_slot": True,
                "is_u_exempt": True,
            }
        if is_uk or is_hgn:
            return {
                "status": "ok",
                "badge": hg_tag or ("UK · U21" if is_u_exempt else "UK"),
                "detail": "Не требует Work Permit (GBE)",
                "is_hgc": is_hgc,
                "is_hgn": is_hgn,
                "is_non_eu": False,
                "uses_foreign_slot": False,
                "is_u_exempt": is_u_exempt,
            }
        return {
            "status": "quota",
            "badge": "Work Permit (GBE)",
            "detail": "Потребуется разрешение на работу (GBE / ESC слот) в Англии",
            "is_hgc": False,
            "is_hgn": False,
            "is_non_eu": True,
            "uses_foreign_slot": True,
            "is_u_exempt": is_u_exempt,
        }

    if code in ("ESP", "FRA"):
        is_eu = bool(nat_db_ids & (EU_DB_IDS | EEA_SWISS_DB_IDS)) or is_hgn
        if is_eu:
            return {
                "status": "ok",
                "badge": hg_tag or "EU",
                "detail": "Гражданство ЕС/ЕЭЗ - не занимает слот Non-EU",
                "is_hgc": is_hgc,
                "is_hgn": is_hgn,
                "is_non_eu": False,
                "uses_foreign_slot": False,
                "is_u_exempt": is_u_exempt,
            }
        max_n = league_profile.get("non_eu_max_squad", 3)
        return {
            "status": "quota",
            "badge": f"Non-EU (лимит {max_n})",
            "detail": f"Занимает слот Non-EU (максимум {max_n} в заявке лиги)",
            "is_hgc": False,
            "is_hgn": False,
            "is_non_eu": True,
            "uses_foreign_slot": True,
            "is_u_exempt": is_u_exempt,
        }

    if code == "RUS":
        is_dom = bool(nat_db_ids & EAEU_DB_IDS) or is_hgn
        if is_dom:
            return {
                "status": "ok",
                "badge": hg_tag or "РФ/ЕАЭС",
                "detail": "Не считается легионером в РПЛ",
                "is_hgc": is_hgc,
                "is_hgn": is_hgn,
                "is_non_eu": False,
                "uses_foreign_slot": False,
                "is_u_exempt": is_u_exempt,
            }
        return {
            "status": "quota",
            "badge": "Легионер (13/8)",
            "detail": "Занимает слот легионера в заявке РПЛ",
            "is_hgc": False,
            "is_hgn": False,
            "is_non_eu": True,
            "uses_foreign_slot": True,
            "is_u_exempt": is_u_exempt,
        }

    # GER or GENERIC
    badge = hg_tag or ("Свой" if is_domestic_nat else ("U21" if is_u_exempt else "OK"))
    return {
        "status": "ok",
        "badge": badge,
        "detail": league_profile.get("short_rules", ""),
        "is_hgc": is_hgc,
        "is_hgn": is_hgn,
        "is_non_eu": not is_domestic_nat,
        "uses_foreign_slot": False,
        "is_u_exempt": is_u_exempt,
    }


def summarize_squad_league_compliance(
    squad: list[dict[str, Any]],
    league_profile: dict[str, Any],
    managed_club_uid: int | None,
) -> dict[str, Any]:
    hgc = 0
    hgn = 0
    non_eu = 0
    u_exempt = 0
    for pl in squad:
        info = evaluate_player_league_rule(pl, league_profile, managed_club_uid)
        if info["is_hgc"]:
            hgc += 1
        if info["is_hgn"]:
            hgn += 1
        if info["is_non_eu"]:
            non_eu += 1
        if info["is_u_exempt"]:
            u_exempt += 1

    warnings_ru: list[str] = []
    if league_profile.get("hgc_min", 0) > 0 and hgc < league_profile["hgc_min"]:
        need = league_profile["hgc_min"] - hgc
        warnings_ru.append(f"Не хватает {need} воспитанников клуба (сейчас {hgc} из {league_profile['hgc_min']})")
    if league_profile.get("hgn_min", 0) > 0 and hgn < league_profile["hgn_min"]:
        need = league_profile["hgn_min"] - hgn
        warnings_ru.append(f"Не хватает {need} воспитанников страны (сейчас {hgn} из {league_profile['hgn_min']})")
    if league_profile.get("non_eu_max_squad") and non_eu >= league_profile["non_eu_max_squad"]:
        warnings_ru.append(f"Лимит легионеров не из ЕС заполнен ({non_eu} из {league_profile['non_eu_max_squad']})")

    return {
        "league": league_profile,
        "squad_counts": {
            "hgc": hgc,
            "hgn": hgn,
            "non_eu": non_eu,
            "u_exempt": u_exempt,
            "total": len(squad),
        },
        "warnings": warnings_ru,
    }
