"""Persistent shortlist matched across saves by FM Unique ID + CSV exporter."""

from __future__ import annotations

import csv
import io
import json
import time
from pathlib import Path
from typing import Any


def shortlist_key(unique_id: int | None, uid: int | None) -> str:
    if unique_id is not None:
        return f"uq:{unique_id}"
    return f"uid:{uid}"


def load_shortlist(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def upsert_shortlist_item(path: Path, item: dict[str, Any]) -> list[dict[str, Any]]:
    items = load_shortlist(path)
    key = shortlist_key(item.get("unique_id"), item.get("uid"))
    entry = {
        "key": key,
        "unique_id": item.get("unique_id"),
        "uid": item.get("uid"),
        "name": item.get("name") or "Unknown",
        "club_name": item.get("club_name") or "",
        "target_role": item.get("target_role") or "CM",
        "target_slot_label": item.get("target_slot_label") or "",
        "target_ip_pos": item.get("target_ip_pos") or "MC",
        "target_oop_pos": item.get("target_oop_pos") or item.get("target_ip_pos") or "MC",
        "note": item.get("note") or "",
        "added_at": time.strftime("%Y-%m-%d %H:%M"),
    }
    items = [x for x in items if x.get("key") != key]
    items.insert(0, entry)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    return items


def delete_shortlist_item(path: Path, key: str) -> list[dict[str, Any]]:
    items = [x for x in load_shortlist(path) if x.get("key") != key]
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    return items


def players_to_csv(rows: list[dict[str, Any]], use_hidden: bool = True) -> str:
    """Export scouted or shortlisted players to UTF-8 BOM CSV for Excel."""
    buf = io.StringIO()
    buf.write("\ufeff")
    cols = [
        "unique_id",
        "name",
        "age",
        "club_name",
        "natural_positions",
        "familiarity",
        "target_role",
        "transfer_score",
        "rating",
        "gd",
        "delta_gd",
        "interest_label",
        "interest_score",
        "affordability_label",
        "transfer_value",
        "release_clause",
        "wage",
        "contract_end",
        "thresholds_passed",
    ]
    if use_hidden:
        cols.extend(["ca", "pa"])
    cols.append("note")

    writer = csv.writer(buf)
    writer.writerow(cols)
    for r in rows:
        t_score = r.get("transfer_score")
        t_total = t_score["total"] if isinstance(t_score, dict) else t_score
        intr = r.get("interest") or {}
        aff = r.get("affordability") or {}
        thr = r.get("thresholds") or {}
        row = [
            r.get("unique_id", ""),
            r.get("name", ""),
            r.get("age", ""),
            r.get("club_name", ""),
            "/".join(r.get("natural_positions") or []),
            r.get("familiarity", ""),
            r.get("target_role", ""),
            t_total if t_total is not None else "",
            r.get("rating", ""),
            r.get("gd", ""),
            r.get("delta_gd", ""),
            intr.get("label", ""),
            intr.get("score", ""),
            aff.get("label", ""),
            r.get("transfer_value", ""),
            r.get("release_clause", ""),
            r.get("wage", ""),
            r.get("contract_end", ""),
            "OK" if thr.get("passed", True) else "; ".join(thr.get("failed") or []),
        ]
        if use_hidden:
            row.extend([r.get("ca", ""), r.get("pa", "")])
        row.append(r.get("note", ""))
        writer.writerow(row)
    return buf.getvalue()
