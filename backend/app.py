"""FastAPI local server for FM Intelligence / FM27 Tactical Scout."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.version import APP_NAME, APP_VERSION

from backend.scoring import (
    ATTR_LABELS_RU,
    BUILTIN_ROLE_PROFILES,
    CURVE_NOTES_RU,
    HIDDEN_ATTRS,
    ROLE_PROFILES,
    build_filter_card,
    delete_custom_role,
    load_custom_roles,
    save_custom_role,
)
from backend.save_store import SaveStore, list_save_files
from backend.shortlist import (
    delete_shortlist_item,
    load_shortlist,
    players_to_csv,
    upsert_shortlist_item,
)
from backend.tactics import BUILTIN_PRESETS, load_custom_tactics, save_custom_tactic

if getattr(sys, "frozen", False):
    RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    USER_DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "FM27Intelligence"
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
else:
    RESOURCE_DIR = Path(__file__).resolve().parent.parent
    USER_DATA_DIR = RESOURCE_DIR

BASE_DIR = RESOURCE_DIR
FRONTEND_DIR = RESOURCE_DIR / "frontend"
CUSTOM_TACTICS_FILE = USER_DATA_DIR / "custom_tactics.json"
CUSTOM_ROLES_FILE = USER_DATA_DIR / "custom_roles.json"
SHORTLIST_FILE = USER_DATA_DIR / "shortlist.json"

load_custom_roles(CUSTOM_ROLES_FILE)

app = FastAPI(title=APP_NAME, version=APP_VERSION)
store = SaveStore()


class LoadSaveRequest(BaseModel):
    path: str | None = None


class AnalyzeTacticRequest(BaseModel):
    tactic: dict[str, Any]
    club_uid: int | None = None
    use_hidden: bool = True
    include_youth: bool = False
    weight_model: str = "hybrid"
    lang: str = "ru"


class RecommendRequest(BaseModel):
    tactic: dict[str, Any]
    slot_number: int = 0
    club_uid: int | None = None
    use_hidden: bool = True
    weight_model: str = "hybrid"
    query: str | None = None
    max_price: int | None = None
    max_wage: int | None = None
    min_age: int | None = None
    max_age: int | None = None
    min_pace: int | None = None
    min_jumping: int | None = None
    contract_max_months: int | None = None
    free_agents_only: bool = False
    free_transfer_only: bool = False
    include_retrain: bool = False
    exclude_own_club: bool = True
    exclude_on_loan: bool = False
    exclude_future_transfer: bool = False
    min_pa: int | None = None
    max_club_rep: int | None = None
    only_upgrades: bool = False
    strict_thresholds: bool = False
    only_realistic: bool = False
    only_affordable: bool = False
    respect_league_rules: bool = False
    only_homegrown: bool = False
    sort_by: str = "composite"
    limit: int = Field(default=80, ge=5, le=250)


class PriorityRecsRequest(BaseModel):
    tactic: dict[str, Any]
    club_uid: int | None = None
    use_hidden: bool = True
    weight_model: str = "hybrid"
    num_slots: int = Field(default=1, ge=1, le=8)
    per_slot: int = Field(default=7, ge=5, le=12)
    max_age: int = Field(default=28, ge=18, le=40)
    respect_league_rules: bool = True
    only_realistic: bool = True
    include_retrain: bool = False
    focus_slot: int | None = None


class SaveCustomTacticRequest(BaseModel):
    tactic: dict[str, Any]


class SaveCustomRoleRequest(BaseModel):
    role_key: str
    name: str
    name_ru: str
    category: str = "MID"
    description: str = ""
    how_plays: str = ""
    real_examples: list[str] = []
    legend_examples: list[str] = []
    weights: dict[str, float]
    min_thresholds: dict[str, int] = {}
    max_thresholds: dict[str, int] = {}


class ShortlistUpsertRequest(BaseModel):
    unique_id: int | None = None
    uid: int | None = None
    name: str
    club_name: str = ""
    target_role: str = "CM"
    target_slot_label: str = ""
    target_ip_pos: str = "MC"
    target_oop_pos: str = "MC"
    note: str = ""


class CompareRequest(BaseModel):
    uids: list[int]
    role_key: str
    ip_pos: str
    oop_pos: str | None = None
    use_hidden: bool = True
    weight_model: str = "hybrid"
    starter_gd: float | None = None


class PlayerProfileRequest(BaseModel):
    uid: int
    role_key: str
    ip_pos: str
    oop_pos: str | None = None
    use_hidden: bool = True
    weight_model: str = "hybrid"
    starter_gd: float | None = None
    peer_uids: list[int] = []


def _roles_payload() -> dict[str, Any]:
    out = {}
    for k, v in ROLE_PROFILES.items():
        out[k] = {
            "key": k,
            "name": v["name"],
            "name_ru": v["name_ru"],
            "category": v["category"],
            "description": v["description"],
            "how_plays": v.get("how_plays", ""),
            "real_examples": v.get("real_examples", []),
            "legend_examples": v.get("legend_examples", []),
            "exact_study": v.get("exact_study", False),
            "custom": v.get("custom", False),
            "override": v.get("override", False),
            "is_builtin": k in BUILTIN_ROLE_PROFILES,
            "weights": v["weights"],
            "min_thresholds": v.get("min_thresholds", {}),
            "max_thresholds": v.get("max_thresholds", {}),
        }
    return out


@app.get("/api/meta")
def get_meta() -> dict[str, Any]:
    return {
        "saves": list_save_files(),
        "presets": BUILTIN_PRESETS,
        "custom_tactics": load_custom_tactics(CUSTOM_TACTICS_FILE),
        "role_profiles": _roles_payload(),
        "positions": [
            "GK", "DC", "DL", "DR", "WBL", "WBR", "DM", "ML", "MC", "MR", "AML", "AMC", "AMR", "ST"
        ],
        "attr_labels": ATTR_LABELS_RU,
        "hidden_attrs": sorted(HIDDEN_ATTRS),
        "curve_notes": CURVE_NOTES_RU,
        "shortlist_keys": [x.get("key") for x in load_shortlist(SHORTLIST_FILE)],
        "state": store.summary(),
    }


@app.get("/api/saves")
def get_saves() -> dict[str, Any]:
    return {"saves": list_save_files()}


@app.post("/api/load-save")
def load_save(req: LoadSaveRequest) -> dict[str, Any]:
    path = req.path
    if not path:
        saves = list_save_files()
        if not saves:
            raise HTTPException(status_code=404, detail="Файлы сейвов .fm не найдены в папке FM27")
        path = saves[0]["path"]
    try:
        summary = store.load(path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Ошибка чтения сейва: {exc}") from exc
    return summary


@app.post("/api/analyze-tactic")
def analyze_tactic(req: AnalyzeTacticRequest) -> dict[str, Any]:
    if store.save_path is None:
        raise HTTPException(status_code=400, detail="Сначала загрузите сейв .fm")
    return store.analyze_tactic(
        req.tactic,
        club_uid=req.club_uid,
        use_hidden=req.use_hidden,
        include_youth=req.include_youth,
        weight_model=req.weight_model,
        lang=req.lang,
    )


@app.post("/api/recommend")
def recommend(req: RecommendRequest) -> dict[str, Any]:
    if store.save_path is None:
        raise HTTPException(status_code=400, detail="Сначала загрузите сейв .fm")
    return store.recommend_players(
        req.tactic,
        req.slot_number,
        club_uid=req.club_uid,
        use_hidden=req.use_hidden,
        weight_model=req.weight_model,
        query=req.query,
        max_price=req.max_price,
        max_wage=req.max_wage,
        min_age=req.min_age,
        max_age=req.max_age,
        min_pace=req.min_pace,
        min_jumping=req.min_jumping,
        contract_max_months=req.contract_max_months,
        free_agents_only=req.free_agents_only,
        free_transfer_only=req.free_transfer_only,
        include_retrain=req.include_retrain,
        exclude_own_club=req.exclude_own_club,
        exclude_on_loan=req.exclude_on_loan,
        exclude_future_transfer=req.exclude_future_transfer,
        min_pa=req.min_pa,
        max_club_rep=req.max_club_rep,
        only_upgrades=req.only_upgrades,
        strict_thresholds=req.strict_thresholds,
        only_realistic=req.only_realistic,
        only_affordable=req.only_affordable,
        respect_league_rules=req.respect_league_rules,
        only_homegrown=req.only_homegrown,
        sort_by=req.sort_by,
        limit=req.limit,
    )


@app.post("/api/priority-recommendations")
def priority_recommendations_endpoint(req: PriorityRecsRequest) -> dict[str, Any]:
    if store.save_path is None:
        raise HTTPException(status_code=400, detail="Сначала загрузите сейв .fm")
    return store.priority_recommendations(
        req.tactic,
        club_uid=req.club_uid,
        use_hidden=req.use_hidden,
        weight_model=req.weight_model,
        num_slots=req.num_slots,
        per_slot=req.per_slot,
        max_age=req.max_age,
        respect_league_rules=req.respect_league_rules,
        only_realistic=req.only_realistic,
        include_retrain=req.include_retrain,
        focus_slot=req.focus_slot,
    )


@app.get("/api/job-market")
def job_market_endpoint(refresh: bool = False, lang: str = "ru") -> dict[str, Any]:
    if store.save_path is None:
        raise HTTPException(status_code=400, detail="Сначала загрузите сейв .fm")
    return store.get_job_market(refresh=refresh, lang=lang)


@app.post("/api/recommend/export-csv")
def export_recommend_csv(req: RecommendRequest) -> Response:
    if store.save_path is None:
        raise HTTPException(status_code=400, detail="Сначала загрузите сейв .fm")
    data = recommend(req)
    csv_text = players_to_csv(data["results"], use_hidden=req.use_hidden)
    filename = f"fm27_scout_{data['role_profile']}.csv"
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/player-profile")
def player_profile_endpoint(req: PlayerProfileRequest) -> dict[str, Any]:
    if store.save_path is None:
        raise HTTPException(status_code=400, detail="Сначала загрузите сейв .fm")
    try:
        return store.get_player_profile(
            req.uid,
            req.role_key,
            req.ip_pos,
            req.oop_pos,
            use_hidden=req.use_hidden,
            weight_model=req.weight_model,
            starter_gd=req.starter_gd,
            peer_uids=req.peer_uids,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/compare")
def compare(req: CompareRequest) -> dict[str, Any]:
    if store.save_path is None:
        raise HTTPException(status_code=400, detail="Сначала загрузите сейв .fm")
    return {
        "role_key": req.role_key,
        "role_name_ru": ROLE_PROFILES.get(req.role_key, ROLE_PROFILES["CM"])["name_ru"],
        "role_highlights": store._build_role_highlights(
            req.role_key, use_hidden=req.use_hidden, weight_model=req.weight_model
        ),
        "players": store.compare_players(
            req.uids,
            req.role_key,
            req.ip_pos,
            req.oop_pos,
            use_hidden=req.use_hidden,
            weight_model=req.weight_model,
            starter_gd=req.starter_gd,
        ),
    }


@app.post("/api/save-tactic")
def save_tactic_endpoint(req: SaveCustomTacticRequest) -> dict[str, Any]:
    updated = save_custom_tactic(CUSTOM_TACTICS_FILE, req.tactic)
    return {"custom_tactics": updated}


# --- Role Explorer API ---
@app.get("/api/roles")
def get_roles() -> dict[str, Any]:
    return {"role_profiles": _roles_payload()}


@app.post("/api/roles/save")
def save_role_endpoint(req: SaveCustomRoleRequest) -> dict[str, Any]:
    key = "".join(ch for ch in req.role_key.strip().upper() if ch.isalnum() or ch in ("_", "-"))
    if not key:
        raise HTTPException(status_code=400, detail="Укажите корректный код роли (латиница/цифры)")
    save_custom_role(CUSTOM_ROLES_FILE, key, req.model_dump())
    return {"role_key": key, "role_profiles": _roles_payload()}


@app.delete("/api/roles/{role_key}")
def delete_role_endpoint(role_key: str) -> dict[str, Any]:
    delete_custom_role(CUSTOM_ROLES_FILE, role_key)
    return {"role_profiles": _roles_payload()}


@app.get("/api/roles/{role_key}/export-filter")
def export_role_filter(
    role_key: str, use_hidden: bool = True, weight_model: str = "hybrid"
) -> dict[str, Any]:
    if role_key not in ROLE_PROFILES:
        raise HTTPException(status_code=404, detail=f"Роль {role_key} не найдена")
    return build_filter_card(role_key, use_hidden=use_hidden, weight_model=weight_model)


# --- Shortlist API ---
@app.get("/api/shortlist")
def get_shortlist(use_hidden: bool = True, weight_model: str = "hybrid") -> dict[str, Any]:
    raw = load_shortlist(SHORTLIST_FILE)
    if store.save_path is not None:
        items = store.hydrate_shortlist(raw, use_hidden=use_hidden, weight_model=weight_model)
    else:
        items = raw
    return {"items": items, "keys": [x.get("key") for x in raw]}


@app.post("/api/shortlist/add")
def add_shortlist(req: ShortlistUpsertRequest) -> dict[str, Any]:
    raw = upsert_shortlist_item(SHORTLIST_FILE, req.model_dump())
    items = (
        store.hydrate_shortlist(raw) if store.save_path is not None else raw
    )
    return {"items": items, "keys": [x.get("key") for x in raw]}


@app.delete("/api/shortlist/{item_key:path}")
def remove_shortlist(item_key: str) -> dict[str, Any]:
    raw = delete_shortlist_item(SHORTLIST_FILE, item_key)
    items = (
        store.hydrate_shortlist(raw) if store.save_path is not None else raw
    )
    return {"items": items, "keys": [x.get("key") for x in raw]}


@app.get("/api/shortlist/export-csv")
def export_shortlist_csv(use_hidden: bool = True, weight_model: str = "hybrid") -> Response:
    raw = load_shortlist(SHORTLIST_FILE)
    items = (
        store.hydrate_shortlist(raw, use_hidden=use_hidden, weight_model=weight_model)
        if store.save_path is not None
        else raw
    )
    csv_text = players_to_csv(items, use_hidden=use_hidden)
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="fm27_shortlist.csv"'},
    )


@app.get("/")
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "index.html")


app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
