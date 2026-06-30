"""Load and index the SHL product catalog."""

import json
import os
from pathlib import Path
from typing import Optional

CATALOG_PATH = Path(__file__).resolve().parent.parent / "catalog_data.json"

_catalog: list[dict] = []
_index_by_name: dict[str, dict] = {}
_index_by_entity_id: dict[str, dict] = {}


def _normalise_keys(keys: list[str]) -> list[str]:
    """Map raw key strings to short test_type codes used in the API response."""
    mapping = {
        "Knowledge & Skills": "K",
        "Personality & Behavior": "P",
        "Simulations": "S",
        "Ability & Aptitude": "A",
        "Competencies": "C",
        "Biodata & Situational Judgment": "B",
        "Development & 360": "D",
        "Assessment Exercises": "E",
    }
    return [mapping.get(k, k) for k in keys]


def load_catalog(path: Optional[Path] = None) -> list[dict]:
    """Load the catalog JSON and build lookup indices.

    Returns the full list of catalog items (each enriched with ``test_type_codes``).
    """
    global _catalog, _index_by_name, _index_by_entity_id

    p = path or CATALOG_PATH
    with open(p, "r", encoding="utf-8") as f:
        content = f.read()
    raw = json.loads(content, strict=False)

    _catalog = []
    for item in raw:
        item["test_type_codes"] = _normalise_keys(item.get("keys", []))
        _catalog.append(item)

    _index_by_name = {item["name"].lower(): item for item in _catalog}
    _index_by_entity_id = {item["entity_id"]: item for item in _catalog}

    return _catalog


def get_catalog() -> list[dict]:
    if not _catalog:
        load_catalog()
    return _catalog


def lookup_by_name(name: str) -> Optional[dict]:
    if not _index_by_name:
        load_catalog()
    return _index_by_name.get(name.lower())


def lookup_by_entity_id(entity_id: str) -> Optional[dict]:
    if not _index_by_entity_id:
        load_catalog()
    return _index_by_entity_id.get(entity_id)


def get_test_type_label(codes: list[str]) -> str:
    """Human-readable label for a list of test_type_codes."""
    labels = {
        "K": "Knowledge & Skills",
        "P": "Personality & Behavior",
        "S": "Simulations",
        "A": "Ability & Aptitude",
        "C": "Competencies",
        "B": "Biodata & Situational Judgment",
        "D": "Development & 360",
        "E": "Assessment Exercises",
    }
    return ", ".join(labels.get(c, c) for c in codes)


def format_catalog_for_prompt(items: list[dict], max_items: int = 80) -> str:
    """Format a subset of catalog items into a compact text block for the LLM prompt."""
    lines = []
    for item in items[:max_items]:
        codes = item.get("test_type_codes", [])
        duration = item.get("duration") or "N/A"
        langs = ", ".join(item.get("languages", [])[:3])
        if len(item.get("languages", [])) > 3:
            langs += f" +{len(item['languages']) - 3} more"
        lines.append(
            f"- [{item['entity_id']}] {item['name']} | Type: {'+'.join(codes)} | "
            f"Duration: {duration} | Langs: {langs or 'N/A'} | "
            f"URL: {item['link']}"
        )
    return "\n".join(lines)
