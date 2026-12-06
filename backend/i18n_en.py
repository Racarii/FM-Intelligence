"""Native English localization helpers for dynamic backend responses (FM27 Intelligence)."""

from __future__ import annotations

import copy
import re
from typing import Any

COUNTRY_EN: dict[str, str] = {
    "Армения": "Armenia", "Австрия": "Austria", "Бельгия": "Belgium", "Беларусь": "Belarus",
    "Болгария": "Bulgaria", "Хорватия": "Croatia", "Кипр": "Cyprus", "Чехия": "Czechia",
    "Дания": "Denmark", "Англия": "England", "Эстония": "Estonia", "Финляндия": "Finland",
    "Франция": "France", "Германия": "Germany", "Греция": "Greece", "Венгрия": "Hungary",
    "Исландия": "Iceland", "Италия": "Italy", "Латвия": "Latvia", "Лихтенштейн": "Liechtenstein",
    "Литва": "Lithuania", "Люксембург": "Luxembourg", "Мальта": "Malta", "Нидерланды": "Netherlands",
    "Сев. Ирландия": "Northern Ireland", "Норвегия": "Norway", "Польша": "Poland",
    "Португалия": "Portugal", "Ирландия": "Ireland", "Румыния": "Romania", "Россия": "Russia",
    "Сан-Марино": "San Marino", "Шотландия": "Scotland", "Словакия": "Slovakia",
    "Словения": "Slovenia", "Испания": "Spain", "Швеция": "Sweden", "Швейцария": "Switzerland",
    "Турция": "Turkey", "Украина": "Ukraine", "Уэльс": "Wales", "Сербия": "Serbia",
    "Аргентина": "Argentina", "Бразилия": "Brazil", "Колумбия": "Colombia", "Чили": "Chile",
    "Мексика": "Mexico", "Уругвай": "Uruguay", "США": "USA", "Китай": "China",
    "Япония": "Japan", "Южная Корея": "South Korea", "Саудовская Аравия": "Saudi Arabia",
    "ОАЭ": "UAE", "Катар": "Qatar", "Другая лига": "Other League",
}

ARCH_TITLE_EN: dict[str, str] = {
    "crisis_debt": "Debt Crisis",
    "fallen_giant": "Fallen Giant",
    "relegation_rescue": "Relegation Rescue",
    "sleeping_giant": "Sleeping Giant",
    "youth_project": "Youth Project",
    "steady_step": "Career Challenge",
}

STEP_LABEL_EN: dict[str, str] = {
    "Амбициозный шаг вверх": "Ambitious Step Up",
    "Повышение": "Step Up",
    "Сопоставимый уровень": "Lateral Move",
    "Шаг вниз / перестройка": "Rebuild Challenge",
}

SPOT_LABEL_EN: dict[str, str] = {
    "Главная открытая вакансия": "Top Open Vacancy",
    "Гранд на грани отставки": "Giant On The Brink",
    "Возвращение былого величия": "Sleeping Giant Revival",
    "Крупнейший крах гранда": "Steepest Giant Collapse",
    "Финансовый хардкор": "Financial Hardcore",
    "Операция «Выживание»": "Relegation Battle",
}

CURVE_NOTES_EN_BY_ATTR: dict[str, str] = {
    "pace": "Need 13+ (strong climb across 6–18)",
    "acceleration": "Need 12+ (scales strongly up to 18)",
    "stamina": "Scales up to 18 (doubled importance in FM27)",
    "jumping_reach": "Huge boost at 12–18 (biggest payoff at the top)",
    "anticipation": "Biggest value up to 12 (softer past 12)",
    "pressure": "Avoid low values (critical up to 6–12+)",
    "strength": "Biggest value up to 12 (softer past 12)",
    "concentration": "Steady impact (up to 18)",
    "work_rate": "Aim for 12+ (flat above 12)",
    "balance": "12 is enough (flat above 12)",
    "determination": "Need 6+ plus extra boost at 12–18",
    "important_matches": "12 is enough (flat above 12)",
    "dribbling": "Steady impact (1 to 18)",
    "finishing": "Steady (biggest jump at 6–12)",
    "long_shots": "12 is enough (flat above 12)",
    "agility": "12 is enough for outfield (flat above 12)",
    "heading": "12 is enough (flat above 12)",
    "composure": "Steady impact (role & build-up)",
    "vision": "Main gain on 6–12",
    "crossing": "Main gain on 6–12",
    "consistency": "Steady impact (hidden)",
    "natural_fitness": "Biggest value up to 12 (season durability)",
    "dirtiness": "Hurts role (extra fouls & cards)",
    "aggression": "Risky when too high (extra fouls)",
}

CURVE_NOTE_EN: dict[str, str] = {
    "explosive": "Huge boost at 14–20",
    "floor": "Avoid low values",
    "ceiling": "13–15 is enough",
    "linear": "Steady impact",
    "threshold": "Aim for minimum baseline",
    "diminishing": "Softer gains past 14",
    "negative": "Hurts role if too high",
}

ATTR_EN: dict[str, str] = {
    "corners": "Corners", "crossing": "Crossing", "dribbling": "Dribbling", "finishing": "Finishing",
    "first_touch": "First Touch", "free_kick_taking": "Free Kick Taking", "heading": "Heading",
    "long_shots": "Long Shots", "long_throws": "Long Throws", "marking": "Marking",
    "passing": "Passing", "penalty_taking": "Penalty Taking", "tackling": "Tackling", "technique": "Technique",
    "aggression": "Aggression", "anticipation": "Anticipation", "bravery": "Bravery", "composure": "Composure",
    "concentration": "Concentration", "decisions": "Decisions", "determination": "Determination", "flair": "Flair",
    "leadership": "Leadership", "off_the_ball": "Off The Ball", "positioning": "Positioning",
    "teamwork": "Teamwork", "vision": "Vision", "work_rate": "Work Rate",
    "acceleration": "Acceleration", "agility": "Agility", "balance": "Balance", "jumping_reach": "Jumping Reach",
    "natural_fitness": "Natural Fitness", "pace": "Pace", "stamina": "Stamina", "strength": "Strength",
    "aerial_reach": "Aerial Reach", "command_of_area": "Command of Area", "communication": "Communication",
    "eccentricity": "Eccentricity", "handling": "Handling", "kicking": "Kicking", "one_on_ones": "One on Ones",
    "punching": "Punching", "reflexes": "Reflexes", "rushing_out": "Rushing Out", "throwing": "Throwing",
    "pressure": "Pressure", "important_matches": "Important Matches", "consistency": "Consistency",
    "professionalism": "Professionalism", "ambition": "Ambition", "dirtiness": "Dirtiness",
    "injury_proneness": "Injury Proneness",
}


def _fmt_eur(val: int | None) -> str:
    if val is None:
        return "-"
    sign = "-" if val < 0 else ""
    av = abs(val)
    if av >= 1_000_000:
        return f"{sign}€{av / 1_000_000:.1f}M"
    if av >= 1_000:
        return f"{sign}€{av / 1_000:.0f}K"
    return f"{sign}€{av}"


def _tr_glory_text(text: str) -> str:
    """Translate dynamic trophy badge & summary strings cleanly from RU to EN."""
    s = text
    replacements = [
        ("Лиги чемпионов / КЕЧ", "UEFA Champions League / European Cup"),
        ("ЛЧ / КЕЧ", "UCL / European Cup"),
        ("Лиги Европы / Кубка УЕФА", "UEFA Europa League / UEFA Cup"),
        ("ЛЕ / Кубок УЕФА", "UEL / UEFA Cup"),
        ("Кубка кубков УЕФА", "UEFA Cup Winners' Cup"),
        ("Кубок кубков", "Cup Winners' Cup"),
        ("Лиги конференций УЕФА", "UEFA Conference League"),
        ("Лига конференций", "Conference League"),
        ("Кубка ярмарок", "Inter-Cities Fairs Cup"),
        ("Кубок ярмарок", "Fairs Cup"),
        ("Клубного чемпионата мира", "FIFA Club World Cup"),
        ("Клубный ЧМ", "Club World Cup"),
        ("Межконтинентального кубка", "Intercontinental Cup"),
        ("Межконт. кубок", "Intercontinental Cup"),
        ("Кубка Либертадорес", "Copa Libertadores"),
        ("Кубок Либертадорес", "Copa Libertadores"),
        ("Южноамериканского кубка", "Copa Sudamericana"),
        ("Южноамер. кубок", "Copa Sudamericana"),
        ("Лиги чемпионов АФК", "AFC Champions League"),
        ("ЛЧ АФК", "AFC Champions League"),
        ("чемпионата Англии", "English Top Flight"),
        ("чемпионата Испании", "La Liga"),
        ("чемпионата Италии", "Serie A"),
        ("чемпионата Германии", "German Top Flight"),
        ("чемпионата Франции", "Ligue 1"),
        ("чемпионата Нидерландов", "Eredivisie"),
        ("чемпионата Португалии", "Primeira Liga"),
        ("чемпионата России", "Russian Premier League"),
        ("чемпионата Шотландии", "Scottish Premiership"),
        ("чемпионата Турции", "Turkish Süper Lig"),
        ("чемпионата Греции", "Greek Super League"),
        ("чемпионата Украины", "Ukrainian Premier League"),
        ("чемпионата Польши", "Polish Ekstraklasa"),
        ("чемпионата Швейцарии", "Swiss Super League"),
        ("чемпионата Хорватии", "Croatian HNL"),
        ("чемпионата Швеции", "Swedish Allsvenskan"),
        ("чемпионата Норвегии", "Norwegian Eliteserien"),
        ("чемпионата Бразилии", "Campeonato Brasileiro"),
        ("чемпионата Аргентины", "Argentine Primera División"),
        ("чемпионата Бельгии", "Belgian Pro League"),
        ("чемпионата СССР", "Soviet Top League"),
        ("чемпионата Югославии", "Yugoslav First League"),
        ("высшей лиги страны", "National Top Flight"),
        ("чемпион Италии - Скудетто", "Italian Champion (Scudetto)"),
        ("Чемпион Италии - Скудетто", "Italian Champion (Scudetto)"),
        ("Скудетто", "Scudetto"),
        ("Кубка английской лиги", "EFL League Cup"),
        ("Кубок английской лиги", "EFL League Cup"),
        ("Кубка французской лиги", "Coupe de la Ligue"),
        ("Кубок фр. лиги", "Coupe de la Ligue"),
        ("Кубка шотландской лиги", "Scottish League Cup"),
        ("Кубок шотл. лиги", "Scottish League Cup"),
        ("Кубка лиги", "League Cup"),
        ("Кубок лиги", "League Cup"),
        ("Кубка Англии", "FA Cup"),
        ("Кубок Англии", "FA Cup"),
        ("Кубка Испании", "Copa del Rey"),
        ("Кубок Испании", "Copa del Rey"),
        ("Кубка Италии", "Coppa Italia"),
        ("Кубок Италии", "Coppa Italia"),
        ("Кубка Германии", "DFB-Pokal"),
        ("Кубок Германии", "DFB-Pokal"),
        ("Кубка Франции", "Coupe de France"),
        ("Кубок Франции", "Coupe de France"),
        ("Кубка Нидерландов", "KNVB Cup"),
        ("Кубок Нидерландов", "KNVB Cup"),
        ("Кубка России", "Russian Cup"),
        ("Кубок России", "Russian Cup"),
        ("Кубка Шотландии", "Scottish Cup"),
        ("Кубок Шотландии", "Scottish Cup"),
        ("Кубка Бельгии", "Belgian Cup"),
        ("Кубок Бельгии", "Belgian Cup"),
        ("Кубка Турции", "Turkish Cup"),
        ("Кубок Турции", "Turkish Cup"),
        ("Кубка Греции", "Greek Cup"),
        ("Кубок Греции", "Greek Cup"),
        ("Кубка Украины", "Ukrainian Cup"),
        ("Кубок Украины", "Ukrainian Cup"),
        ("Кубка Польши", "Polish Cup"),
        ("Кубок Польши", "Polish Cup"),
        ("Кубка Швейцарии", "Swiss Cup"),
        ("Кубок Швейцарии", "Swiss Cup"),
        ("Кубка Хорватии", "Croatian Cup"),
        ("Кубок Хорватии", "Croatian Cup"),
        ("Кубка Швеции", "Svenska Cupen"),
        ("Кубок Швеции", "Svenska Cupen"),
        ("Кубка Норвегии", "Norwegian Cup"),
        ("Кубок Норвегии", "Norwegian Cup"),
        ("Кубка Бразилии", "Copa do Brasil"),
        ("Кубок Бразилии", "Copa do Brasil"),
        ("Кубка СССР", "Soviet Cup"),
        ("Кубок СССР", "Soviet Cup"),
        ("Кубка ГДР", "FDGB-Pokal (East Germany)"),
        ("Кубок ГДР", "FDGB-Pokal"),
        ("Кубка Югославии", "Yugoslav Cup"),
        ("Кубок Югославии", "Yugoslav Cup"),
        ("национального кубка", "National Cup"),
        ("Кубок страны", "National Cup"),
        ("чемпион Англии", "English Champion"),
        ("Чемпион Англии", "English Champion"),
        ("чемпион Испании", "Spanish Champion"),
        ("Чемпион Испании", "Spanish Champion"),
        ("чемпион Италии", "Italian Champion"),
        ("Чемпион Италии", "Italian Champion"),
        ("чемпион Германии", "German Champion"),
        ("Чемпион Германии", "German Champion"),
        ("чемпион Франции", "French Champion"),
        ("Чемпион Франции", "French Champion"),
        ("чемпион Нидерландов", "Dutch Champion"),
        ("Чемпион Нидерландов", "Dutch Champion"),
        ("чемпион Португалии", "Portuguese Champion"),
        ("Чемпион Португалии", "Portuguese Champion"),
        ("чемпион России", "Russian Champion"),
        ("Чемпион России", "Russian Champion"),
        ("чемпион Шотландии", "Scottish Champion"),
        ("Чемпион Шотландии", "Scottish Champion"),
        ("чемпион Турции", "Turkish Champion"),
        ("Чемпион Турции", "Turkish Champion"),
        ("чемпион Греции", "Greek Champion"),
        ("Чемпион Греции", "Greek Champion"),
        ("чемпион Украины", "Ukrainian Champion"),
        ("Чемпион Украины", "Ukrainian Champion"),
        ("чемпион Польши", "Polish Champion"),
        ("Чемпион Польши", "Polish Champion"),
        ("чемпион Швейцарии", "Swiss Champion"),
        ("Чемпион Швейцарии", "Swiss Champion"),
        ("чемпион Хорватии", "Croatian Champion"),
        ("Чемпион Хорватии", "Croatian Champion"),
        ("чемпион Швеции", "Swedish Champion"),
        ("Чемпион Швеции", "Swedish Champion"),
        ("чемпион Норвегии", "Norwegian Champion"),
        ("Чемпион Норвегии", "Norwegian Champion"),
        ("чемпион Бразилии", "Brazilian Champion"),
        ("Чемпион Бразилии", "Brazilian Champion"),
        ("чемпион Аргентины", "Argentine Champion"),
        ("Чемпион Аргентины", "Argentine Champion"),
        ("чемпион Бельгии", "Belgian Champion"),
        ("Чемпион Бельгии", "Belgian Champion"),
        ("чемпион СССР", "Soviet Champion"),
        ("Чемпион СССР", "Soviet Champion"),
        ("чемпион Югославии", "Yugoslav Champion"),
        ("Чемпион Югославии", "Yugoslav Champion"),
        ("чемпион страны", "National Champion"),
        ("Чемпион страны", "National Champion"),
    ]
    for a, b in replacements:
        s = s.replace(a, b)

    # Phrases & grammar
    s = re.sub(r"(\d+)-кратный ", r"\1x ", s)
    s = re.sub(r"(\d+)× ", r"\1x ", s)
    s = s.replace("Победитель ", "Winner of ").replace("победитель ", "winner of ")
    s = s.replace("Обладатель ", "Winner of ").replace("обладатель ", "winner of ")
    s = s.replace("Финалист ", "Runner-up in ").replace("финалист ", "runner-up in ")
    s = s.replace("Финал ", "Finalist: ").replace("финал ", "Finalist: ")
    s = s.replace("Вице-чемпион ", "League Runner-up: ").replace("вице-чемпион ", "league runner-up: ")
    s = s.replace("Призёр ", "Top-3 finisher in ").replace("призёр ", "top-3 finisher in ")
    s = s.replace("3-е место:", "3rd place:")
    s = s.replace("Бронза ", "3rd place ").replace("бронза ", "3rd place ")
    s = re.sub(r"Последний трофей взят уже в этом сейве \((\d+)\)!", r"Latest trophy won during this save (\1)!", s)
    s = re.sub(r"Без крупных трофеев уже (\d+) (?:год|года|лет) \(с (\d+)\)\.", r"Major trophy drought: \1 years (since \2).", s)
    for ru_g, en_g in [
        ("Англии", "England"), ("Испании", "Spain"), ("Италии", "Italy"), ("Германии", "Germany"),
        ("Франции", "France"), ("Нидерландов", "Netherlands"), ("Португалии", "Portugal"),
        ("России", "Russia"), ("Шотландии", "Scotland"), ("Бельгии", "Belgium"),
        ("Турции", "Turkey"), ("Греции", "Greece"), ("Украины", "Ukraine"),
    ]:
        s = s.replace(f"Runner-up: {ru_g}", f"Runner-up ({en_g})")
        s = s.replace(f"runner-up: {ru_g}", f"runner-up ({en_g})")
    return s


def _tr_hook_en(h: dict[str, Any]) -> dict[str, Any]:
    out = dict(h)
    txt = str(h.get("text") or "")
    if h.get("icon") == "trophy":
        out["text"] = _tr_glory_text(txt)
        return out
    m = re.search(r"Обвал за год: (\d+)→(\d+)", txt)
    if m:
        out["text"] = f"⚠️ Year-on-year collapse: {m.group(1)}→{m.group(2)}"
        return out
    m = re.search(r"Зона вылета \(([^)]+)\)", txt)
    if m:
        out["text"] = f"⚠️ Relegation zone ({m.group(1)})"
        return out
    m = re.search(r"(\d+) пораж\. в 5 матчах", txt)
    if m:
        out["text"] = f"⚠️ {m.group(1)} losses in last 5"
        return out
    m = re.search(r"Долг (.+)", txt)
    if m:
        out["text"] = f"⚠️ Debt {m.group(1)}"
        return out
    m = re.search(r"Бюджет (.+)", txt)
    if m:
        out["text"] = f"Budget {m.group(1)}"
        return out
    m = re.search(r"Сжигает (.+)/год", txt)
    if m:
        out["text"] = f"⚠️ Burning {m.group(1)}/yr"
        return out
    if "Перерасход фонда З/П" in txt:
        out["text"] = "⚠️ Over wage budget"
        return out
    m = re.search(r"Дырявая оборона \((\d+)", txt)
    if m:
        out["text"] = f"⚠️ Leaky defense ({m.group(1)} conc.)"
        return out
    m = re.search(r"Кризис атаки \((\d+)", txt)
    if m:
        out["text"] = f"⚠️ Scoring drought ({m.group(1)} goals)"
        return out
    if "Топ-атака" in txt:
        out["text"] = "Top attack, poor league position"
        return out
    m = re.search(r"(\d+) контр\. истекают", txt)
    if m:
        out["text"] = f"{m.group(1)} contracts expiring this summer"
        return out
    m = re.search(r"Академия (\d+/20)", txt)
    if m:
        out["text"] = f"Academy {m.group(1)}"
        return out
    m = re.search(r"(\d+) талантов U21", txt)
    if m:
        out["text"] = f"{m.group(1)} U21 prospects"
        return out
    m = re.search(r"Возрастная основа \(([\d.]+)", txt)
    if m:
        out["text"] = f"Aging squad (avg {m.group(1)} y.o.)"
        return out
    return out


def localize_job_market_en(data: dict[str, Any]) -> dict[str, Any]:
    """Produce a crisp native English version of the live Save Ideas payload."""
    out = copy.deepcopy(data)
    our_club = out.get("managed_club_name")
    our_rep = out.get("managed_club_rep") or 6000

    for a in out.get("archetypes", []):
        if a["key"] in ARCH_TITLE_EN:
            a["title"] = ARCH_TITLE_EN[a["key"]]

    out["countries"] = sorted({COUNTRY_EN.get(c, c) for c in out.get("countries", [])})

    entry_by_uid: dict[int, dict[str, Any]] = {}
    for e in out.get("entries", []):
        e["country"] = COUNTRY_EN.get(e["country"], e["country"])
        ak = e["archetype"]["key"]
        e["archetype"]["title"] = ARCH_TITLE_EN.get(ak, e["archetype"]["title"])
        e["step_label"] = STEP_LABEL_EN.get(e["step_label"], e["step_label"])
        e["hooks"] = [_tr_hook_en(h) for h in e.get("hooks", [])]
        if e.get("historic_glory"):
            e["historic_glory"]["badge"] = _tr_glory_text(e["historic_glory"]["badge"])
            e["historic_glory"]["summary"] = _tr_glory_text(e["historic_glory"]["summary"])

        t = e.get("table")
        fin = e.get("finances") or {}
        sq = e.get("squad") or {}
        pos = t["position"] if t else None
        lsize = t["league_size"] if t else None
        last_pos = t.get("last_position") if t else None
        drop = t.get("drop_vs_last") if t else None
        bal_txt = _fmt_eur(fin.get("balance"))
        bud_txt = _fmt_eur(fin.get("transfer_budget"))
        pos_txt = f"{pos}/{lsize} ({t['points']} pts in {t['played']} games)" if (t and pos and lsize) else "outside active table"
        rep = e["reputation"]
        vac = e["is_vacant"]

        # Native EN pitch & objectives
        if ak == "fallen_giant":
            col_note = f" after finishing {last_pos}th last season" if (drop and drop >= 4 and last_pos) else ""
            e["pitch"] = (
                f"High-reputation club ({rep}) suffering a sharp collapse to {pos_txt}{col_note}. "
                f"Balance sits at {bal_txt} with {bud_txt} transfer budget. "
                + ("The manager role is open right now." if vac else f"Heavy pressure mounting on {e.get('current_manager') or 'the current manager'}.")
            )
            e["objectives"] = [
                "Arrest the slide and restore top-half form immediately",
                "Return the club to European qualification within 1–2 seasons",
                "Rebuild weak tactical units and stabilize wage/transfer balance",
            ]
        elif ak == "crisis_debt":
            e["pitch"] = (
                f"Severe financial crisis: club balance dropped to {bal_txt} with {bud_txt} available for transfers. "
                + (f"Currently sitting {pos_txt}. " if pos else "")
                + ("Manager already dismissed - urgent turnaround needed." if vac else "Hardcore anti-crisis and Moneyball rescue challenge.")
            )
            e["objectives"] = [
                f"Secure league status ({pos}/{lsize}) without heavy spending" if (pos and lsize) else "Stabilize results without big transfers",
                "Repair club finances via free agents, loans, and smart player sales",
                "Keep payroll strictly inside wage budget limits",
            ]
        elif ak == "relegation_rescue":
            e["pitch"] = (
                f"Deep in the relegation fight at {pos_txt}"
                + (f" after sacking the manager ({e['vacant_since']}). " if (vac and e.get("vacant_since")) else ". ")
                + f"Club balance stands at {bal_txt} - every single point matters from day one."
            )
            e["objectives"] = [
                f"Avoid relegation over the remaining fixtures (currently {pos}/{lsize})" if (pos and lsize) else "Avoid relegation this season",
                "Tighten defensive structure and grind out crucial points",
                "Execute a targeted summer squad rebuild once safety is secured",
            ]
        elif ak == "sleeping_giant":
            gb = e["historic_glory"]["badge"] if e.get("historic_glory") else "historic honours"
            e["pitch"] = (
                f"Storied club ({gb}) currently stuck at {pos_txt}, far below its historic stature. "
                f"Balance is {bal_txt} (transfer budget {bud_txt}) - a classic restoration project."
            )
            e["objectives"] = [
                "Return this historic club to the upper reaches of the table / promotion",
                "Invest smartly in high-upside young core players",
                "Win a major trophy and bring the club back to European football",
            ]
        else:
            e["pitch"] = (
                f"Strong long-term rebuild platform: academy rating {sq.get('academy') or '-'}/20"
                + (f", {sq['u21_prospects']} U21 prospects" if sq.get("u21_prospects") else "")
                + (f", and {sq['expiring_6m']} contracts expiring this summer" if (sq.get("expiring_6m") or 0) >= 5 else "")
                + (f". Currently {pos_txt}." if pos else ".")
            )
            e["objectives"] = [
                "Integrate academy graduates and U21 prospects into the starting XI",
                "Lower squad average age and grow player resale value",
                "Build a cohesive tactical identity over a 3–5 season cycle",
            ]

        # Native EN why_interesting
        from_txt = f"from {our_club}" if our_club else "in this save"
        rdiff = rep - our_rep
        if rdiff >= 1200:
            lead = f"Major career leap {from_txt} to a bigger stage ({e['country']}, rep {rep} vs {our_rep})"
        elif rdiff >= 350:
            lead = f"Natural step up {from_txt} with higher status and pressure ({e['country']}, rep {rep})"
        elif rdiff <= -700:
            lead = f"Fresh underdog challenge {from_txt} ({e['country']}, rep {rep})"
        else:
            lead = f"Comparable-level switch {from_txt} in a new environment ({e['country']})"

        puzzles = []
        if drop and drop >= 5 and last_pos and last_pos <= 10:
            puzzles.append(f"collapsed from {last_pos}th last year to {pos}th - intriguing tactical mystery to fix")
        if fin.get("balance") is not None and fin["balance"] <= -12_000_000:
            puzzles.append(f"deep debt ({bal_txt}) demands sharp Moneyball recruitment and free transfers")
        if (sq.get("expiring_6m") or 0) >= 5:
            puzzles.append(f"{sq['expiring_6m']} first-team deals expire this summer, enabling an instant squad overhaul")
        if (sq.get("academy") or 0) >= 15 and (sq.get("u21_prospects") or 0) >= 3:
            puzzles.append(f"strong {sq['academy']}/20 academy and {sq['u21_prospects']} U21 talents for a youth dynasty")
        if not puzzles:
            puzzles.append("compelling live storyline with clear room to outperform expectations through tactics")
        suffix = " Vacancy is open now - you can apply in FM27 immediately." if vac else " Manager is on thin ice - worth tracking for an imminent sacking."
        e["why_interesting"] = f"{lead}: {'; '.join(puzzles[:2])}.{suffix}"

        entry_by_uid[e["club_uid"]] = e

    def _tr_spots(spots: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for sp in spots:
            sp["country"] = COUNTRY_EN.get(sp["country"], sp["country"])
            sp["label"] = SPOT_LABEL_EN.get(sp["label"], sp["label"])
            e = entry_by_uid.get(sp["club_uid"])
            if e:
                t = e.get("table")
                pos_s = f"{t['position']}/{t['league_size']}" if t else "-"
                if sp["label"] == "Sleeping Giant Revival" and e.get("historic_glory"):
                    sp["summary"] = f"{e['historic_glory']['badge']} - currently {pos_s}; chance to restore a legend."
                elif sp["label"] == "Financial Hardcore":
                    sp["summary"] = f"Balance {_fmt_eur(e['finances']['balance'])} & budget {_fmt_eur(e['finances']['transfer_budget'])} - hardcore Moneyball survival test."
                elif sp["label"] == "Top Open Vacancy":
                    sp["summary"] = f"Open right now ({e['archetype']['title']}): {pos_s}, balance {_fmt_eur(e['finances']['balance'])}, rep {e['reputation']}."
                elif sp["label"] in ("Steepest Giant Collapse", "Giant On The Brink"):
                    drop_s = f" (down from {t['last_position']}th!)" if (t and t.get("drop_vs_last") and t["drop_vs_last"] >= 4) else ""
                    sp["summary"] = f"Reputation {e['reputation']}, sitting {pos_s}{drop_s} - prime turnaround challenge."
                else:
                    sp["summary"] = f"Currently {pos_s} - high-stakes relegation survival run-in."
        return spots

    out["spotlights_vacant"] = _tr_spots(out.get("spotlights_vacant") or [])
    out["spotlights_hotseat"] = _tr_spots(out.get("spotlights_hotseat") or [])
    out["spotlights"] = out["spotlights_vacant"]
    return out


def localize_tactic_analysis_en(analysis: dict[str, Any], role_profiles: dict[str, Any]) -> dict[str, Any]:
    """Localize dynamic backend tactic_style, key_skills labels/curve notes, and warnings to EN."""
    out = copy.deepcopy(analysis)

    # 1. Key skills labels & curve notes
    ks = out.get("key_skills") or {}
    for r in ks.get("team_ranking", []):
        attr_k = r["attr"]
        r["label"] = ATTR_EN.get(attr_k, r["label"])
        r["curve_note"] = CURVE_NOTES_EN_BY_ATTR.get(
            attr_k, CURVE_NOTE_EN.get(r.get("curve_type", ""), r.get("curve_note", ""))
        )
    for bd in ks.get("slot_breakdowns", []):
        rk = bd.get("role_profile")
        if rk and rk in role_profiles:
            bd["role_name_ru"] = role_profiles[rk].get("name", bd.get("role_name_ru"))
        for a in bd.get("top_attributes", []):
            ak = a["attr"]
            a["label"] = ATTR_EN.get(ak, a["label"])
            a["curve_note"] = CURVE_NOTES_EN_BY_ATTR.get(
                ak, CURVE_NOTE_EN.get(a.get("curve_type", ""), a.get("curve_note", ""))
            )

    # 2. Tactic style summary in clean native English
    st = out.get("tactic_style")
    if st:
        f_ip = st.get("formation_ip", "")
        f_oop = st.get("formation_oop", "")
        ment = st.get("mentality", "Balanced")
        m = st.get("metrics") or {}
        o_sc = m.get("orientation", {}).get("score", 55)
        p_mid = m.get("possession", {}).get("mid", 52)
        r_sc = m.get("aggression", {}).get("score", 50)

        st["title"] = (
            f"Attacking {f_ip}" if o_sc >= 76 else f"Positive {f_ip}" if o_sc >= 60 else f"Balanced {f_ip}" if o_sc >= 42 else f"Defensive {f_ip}"
        ) + (f" (defending in {f_oop})" if f_ip != f_oop else "")

        badge_map = {
            "Тройка ЦЗ": "Back Three", "Четвёрка обороны": "Back Four",
            "Двойная опорная": "Double Pivot", "Гибридные фланги": "Hybrid Wingers",
            "Атакующие вингбэки": "Attacking Wing-Backs", "Тройка форвардов": "Front Three",
            "Два форварда": "Two Strikers", "Игра через плеймейкера": "Playmaker Driven",
            "Перестроение фаз": "Fluid Phase Shift", "Высокий темп и вертикальность": "High-Tempo Vertical",
            "Розыгрыш от вратаря": "Build From Back", "Контроль центра": "Midfield Control",
        }
        st["badges"] = [badge_map.get(b, b) for b in st.get("badges", []) if b in badge_map][:5] or [f"{f_ip} Shape", f"{ment} Mentality"]

        if "orientation" in m:
            m["orientation"]["label"] = "Attacking" if o_sc >= 78 else "Positive-Attacking" if o_sc >= 60 else "Balanced" if o_sc >= 42 else "Defensive"
            m["orientation"]["note"] = f"Mentality: {ment}" + (f" · OOP {f_oop}" if f_ip != f_oop else "")
        if "possession" in m:
            m["possession"]["label"] = "Possession Control" if p_mid >= 57 else "Balanced" if p_mid >= 49 else "Direct / Transitions"
            m["possession"]["note"] = "Estimated from playmaker, build-up & direct roles"
        if "aggression" in m:
            m["aggression"]["label"] = "Very Aggressive (Card Risk)" if r_sc >= 78 else "Aggressive Pressing" if r_sc >= 60 else "Moderate Intensity" if r_sc >= 42 else "Composed / Controlled"
            m["aggression"]["note"] = "Estimated from ball-winning & pressing roles"

        st["summary"] = (
            f"Your team operates in a {f_ip} shape in possession"
            + (f" and shifts cleanly into a compact {f_oop} out of possession" if f_ip != f_oop else "")
            + f" with a {ment.lower()} mentality ({m.get('possession', {}).get('range', '~52%')} projected possession)."
        )
        st["in_possession"] = (
            f"In possession ({f_ip}), build-up progresses through your defensive spine and midfield pivot into wide channels and half-spaces to overload the box."
        )
        st["out_of_possession"] = (
            f"Out of possession ({f_oop}), the midfield and defensive block maintain compactness, funneling attacks wide and triggering quick vertical transitions on turnovers."
        )
        st["interactions"] = [
            "Back line ↔ Pivot: defensive cover shields transitions while wide defenders push forward.",
            "Midfield ↔ Attack: central runners link build-up and arrive late into the box behind the strikers.",
            "Wide channels ↔ Box: wingers and full-backs create 2v1 overloads for cut-backs and diagonal balls.",
        ]
        st["risks"] = [
            "Watch stamina and pace on wide and box-to-box roles - fatigue can open spaces between the lines late in matches."
        ]

    # 3. League compliance warnings
    lc = out.get("league_compliance")
    if lc and lc.get("warnings"):
        en_w = []
        for w in lc["warnings"]:
            w2 = w.replace("Не хватает воспитанников клуба", "Short on club homegrown players")
            w2 = w2.replace("Не хватает воспитанников страны", "Short on nation homegrown players")
            w2 = w2.replace("Превышен лимит легионеров не из ЕС", "Non-EU quota exceeded")
            en_w.append(w2)
        lc["warnings"] = en_w

    return out
