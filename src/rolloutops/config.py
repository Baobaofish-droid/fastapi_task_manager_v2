"""Configuration loading for RolloutOps."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "default.yml"


@dataclass(frozen=True)
class AuditConfig:
    min_prompt_score: int
    dind_terms: tuple[str, ...]
    repo_anchors: tuple[str, ...]


@dataclass(frozen=True)
class AppConfig:
    fixed_models: tuple[str, ...]
    fifth_rotation: tuple[str, ...]
    audit: AuditConfig


def load_config(path: str | Path | None = None) -> AppConfig:
    """Load YAML config and validate the pieces used by the app."""

    config_path = Path(path) if path else DEFAULT_CONFIG_PATH
    with config_path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}

    models = _require_mapping(raw, "models")
    fixed = tuple(_require_list(models, "fixed"))
    fifth_rotation = tuple(_require_list(models, "fifth_rotation"))
    audit = _require_mapping(raw, "audit")

    if len(fixed) != 4:
        raise ValueError("models.fixed must contain exactly four model names")
    if not fifth_rotation:
        raise ValueError("models.fifth_rotation must contain at least one model name")

    return AppConfig(
        fixed_models=fixed,
        fifth_rotation=fifth_rotation,
        audit=AuditConfig(
            min_prompt_score=int(audit.get("min_prompt_score", 70)),
            dind_terms=tuple(str(item).lower() for item in audit.get("dind_terms", ())),
            repo_anchors=tuple(str(item) for item in audit.get("repo_anchors", ())),
        ),
    )


def _require_mapping(raw: dict[str, Any], key: str) -> dict[str, Any]:
    value = raw.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"{key} must be a mapping")
    return value


def _require_list(raw: dict[str, Any], key: str) -> list[str]:
    value = raw.get(key)
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise ValueError(f"{key} must be a list of strings")
    return value
