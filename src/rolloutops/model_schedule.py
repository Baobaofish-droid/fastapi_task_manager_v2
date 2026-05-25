"""Model scheduling logic for five independent rollout runs."""

from __future__ import annotations

from .config import AppConfig
from .models import ModelScheduleEntry


ROLLOUTS_PER_PROMPT = 5


def model_for_rollout(config: AppConfig, prompt_index: int, rollout_index: int) -> str:
    """Return the model name for a prompt and rollout index.

    Both indices are one-based because the Feishu table and operational docs use
    one-based numbering.
    """

    if prompt_index < 1:
        raise ValueError("prompt_index must be >= 1")
    if rollout_index < 1 or rollout_index > ROLLOUTS_PER_PROMPT:
        raise ValueError("rollout_index must be between 1 and 5")

    if rollout_index <= len(config.fixed_models):
        return config.fixed_models[rollout_index - 1]

    rotation_offset = (prompt_index - 1) % len(config.fifth_rotation)
    return config.fifth_rotation[rotation_offset]


def build_schedule(config: AppConfig, prompt_count: int) -> list[ModelScheduleEntry]:
    """Build the full five-rollout schedule for the requested prompt count."""

    if prompt_count < 1:
        raise ValueError("prompt_count must be >= 1")

    entries: list[ModelScheduleEntry] = []
    for prompt_index in range(1, prompt_count + 1):
        for rollout_index in range(1, ROLLOUTS_PER_PROMPT + 1):
            entries.append(
                ModelScheduleEntry(
                    prompt_index=prompt_index,
                    rollout_index=rollout_index,
                    model_name=model_for_rollout(config, prompt_index, rollout_index),
                )
            )
    return entries


def schedule_as_rows(config: AppConfig, prompt_count: int) -> list[dict[str, str | int]]:
    """Return schedule rows ready for JSON or CSV export."""

    return [
        {
            "prompt_index": entry.prompt_index,
            "rollout_index": entry.rollout_index,
            "rollout_id": f"p{entry.prompt_index:02d}_r{entry.rollout_index}",
            "model_name": entry.model_name,
        }
        for entry in build_schedule(config, prompt_count)
    ]
