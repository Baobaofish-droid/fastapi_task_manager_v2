"""Helpers for collecting and validating git diff patch artifacts."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PatchSummary:
    path: Path
    empty: bool
    changed_files: tuple[str, ...]


def collect_git_diff(repo_dir: str | Path, output_path: str | Path) -> PatchSummary:
    """Write `git diff` output to a patch file and summarize it."""

    repo_path = Path(repo_dir)
    output = Path(output_path)
    diff = _run_git(repo_path, "diff")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(diff, encoding="utf-8")
    changed = tuple(_run_git(repo_path, "diff", "--name-only").splitlines())
    return PatchSummary(path=output, empty=(diff.strip() == ""), changed_files=changed)


def ensure_patch_or_note(patch_path: str | Path, note: str | None = None) -> Path:
    """Ensure an empty patch still has a useful explanation file body."""

    path = Path(patch_path)
    if path.exists() and path.read_text(encoding="utf-8").strip():
        return path
    message = note or "No code changes were produced for this rollout."
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# Empty patch\n\n{message}\n", encoding="utf-8")
    return path


def assert_git_repository(repo_dir: str | Path) -> None:
    """Raise a clear error if a directory is not a Git repository."""

    repo_path = Path(repo_dir)
    try:
        _run_git(repo_path, "rev-parse", "--is-inside-work-tree")
    except RuntimeError as exc:
        raise RuntimeError(f"{repo_path} is not a usable Git repository") from exc


def _run_git(repo_dir: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", *args],
        cwd=repo_dir,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or f"git {' '.join(args)} failed")
    return completed.stdout
