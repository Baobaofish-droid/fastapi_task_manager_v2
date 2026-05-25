"""Audit whether a score reason supports the assigned rollout score."""

from __future__ import annotations

import re

from .models import ScoreAuditResult


COMPLETION_TERMS = (
    "完成",
    "修复",
    "新增",
    "补充",
    "通过",
    "覆盖",
    "生成",
    "实现",
    "验证",
    "已",
)
FAILURE_TERMS = (
    "未完成",
    "失败",
    "错误",
    "没有",
    "无法",
    "遗漏",
    "跑不通",
    "未生成",
    "不符合",
)
EXPERIENCE_ISSUE_TERMS = (
    "额外操作",
    "不应修改",
    "体验不好",
    "手动",
    "多余",
    "粗糙",
    "部分",
    "不完整",
)
TASK_SPLIT_RE = re.compile(r"，|,|；|;|。|\n|并且|并|同时|以及")
TOKEN_RE = re.compile(r"[A-Za-z0-9_\-/\.]+|[\u4e00-\u9fff]{2,}")


def audit_score(prompt: str, score: int, reason: str) -> ScoreAuditResult:
    """Check if the reason is enough to support the assigned score.

    This function deliberately does not decide whether the model truly succeeded.
    It only checks whether the provided score reason carries enough evidence for
    the assigned score when read together with the original prompt.
    """

    if score not in {0, 1, 2}:
        raise ValueError("score must be 0, 1, or 2")

    core_tasks = extract_core_tasks(prompt)
    normalized_reason = reason.strip()

    if not normalized_reason:
        return ScoreAuditResult(
            reasonable=False,
            supportable_score=None,
            evidence_sufficient=False,
            core_tasks=core_tasks,
            covered_tasks=[],
            missing_requirements=core_tasks,
            current_score_supported=False,
            evidence_gap="依据不足：评分理由为空，无法判断核心任务是否完成。",
            conclusion="无法判断。评分理由为空，不能支撑当前分数，也不能据此认定任务失败。",
        )

    covered = _covered_tasks(core_tasks, normalized_reason)
    missing = [task for task in core_tasks if task not in covered]
    has_completion = any(term in normalized_reason for term in COMPLETION_TERMS)
    has_failure = any(term in normalized_reason for term in FAILURE_TERMS)
    has_experience_issue = any(term in normalized_reason for term in EXPERIENCE_ISSUE_TERMS)

    if has_failure and not has_completion:
        supportable = 0
        evidence_sufficient = True
    elif not core_tasks:
        supportable = 1 if has_completion else None
        evidence_sufficient = has_completion
    elif len(covered) == len(core_tasks) and has_completion and not has_experience_issue:
        supportable = 2
        evidence_sufficient = True
    elif covered and (has_completion or has_experience_issue):
        supportable = 1
        evidence_sufficient = True
    elif has_completion:
        supportable = 1
        evidence_sufficient = False
    else:
        supportable = None
        evidence_sufficient = False

    current_supported = supportable == score
    evidence_gap = None
    if supportable is None:
        evidence_gap = "依据不足：评分理由没有明确体现核心任务完成、失败或部分完成。"
    elif score == 2 and supportable < 2:
        evidence_gap = "依据不足：理由不足以证明所有核心要求完整且良好地完成。"
    elif score == 0 and supportable != 0:
        evidence_gap = "评分理由没有明确显示任务失败、错误或无有效产物。"

    conclusion = _build_conclusion(score, supportable, current_supported, evidence_gap)
    return ScoreAuditResult(
        reasonable=current_supported,
        supportable_score=supportable,
        evidence_sufficient=evidence_sufficient,
        core_tasks=core_tasks,
        covered_tasks=covered,
        missing_requirements=missing,
        current_score_supported=current_supported,
        evidence_gap=evidence_gap,
        conclusion=conclusion,
    )


def extract_core_tasks(prompt: str) -> list[str]:
    """Extract concise task fragments from a user prompt."""

    fragments = [part.strip() for part in TASK_SPLIT_RE.split(prompt) if part.strip()]
    core: list[str] = []
    for fragment in fragments:
        if len(fragment) < 4:
            continue
        if _looks_like_context_only(fragment):
            continue
        core.append(fragment)
    return core[:6]


def format_score_audit(result: ScoreAuditResult) -> str:
    """Render a score audit result in the required text format."""

    reasonable = "合理" if result.reasonable else "不合理"
    sufficient = "是" if result.evidence_sufficient else "否"
    missing = result.missing_requirements or ["无明显遗漏" if result.covered_tasks else "无法判断"]
    gap = result.evidence_gap or "否"

    return "\n".join(
        [
            f"是否合理：{reasonable}",
            f"理由可支撑的分数：{result.supportable_score_label()}",
            f"是否依据充分：{sufficient}",
            "判断依据：",
            f"- prompt 的核心任务点：{'; '.join(result.core_tasks) if result.core_tasks else '未能拆出明确核心任务'}",
            f"- 评分理由覆盖了哪些核心任务点：{'; '.join(result.covered_tasks) if result.covered_tasks else '未明确覆盖'}",
            f"- 是否遗漏关键要求：{'; '.join(missing)}",
            f"- 当前分数是否被充分支撑：{'是' if result.current_score_supported else '否'}",
            f"- 是否存在依据不足：{gap}",
            f"结论：{result.conclusion}",
        ]
    )


def _covered_tasks(core_tasks: list[str], reason: str) -> list[str]:
    reason_tokens = set(_tokens(reason))
    covered: list[str] = []
    for task in core_tasks:
        task_tokens = set(_tokens(task))
        if not task_tokens:
            continue
        overlap = task_tokens & reason_tokens
        if len(overlap) >= min(2, len(task_tokens)) or _important_path_overlap(task, reason):
            covered.append(task)
    return covered


def _tokens(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text) if len(token) > 1]


def _important_path_overlap(task: str, reason: str) -> bool:
    paths = [token for token in TOKEN_RE.findall(task) if "/" in token or "." in token]
    return any(path in reason for path in paths)


def _looks_like_context_only(fragment: str) -> bool:
    context_prefixes = ("现在", "目前", "注意", "如果", "因为")
    return any(fragment.startswith(prefix) and len(fragment) < 18 for prefix in context_prefixes)


def _build_conclusion(score: int, supportable: int | None, supported: bool, gap: str | None) -> str:
    if supported:
        return "当前分数可以被用户原始任务和评分理由支撑。"
    if supportable is None:
        return "无法判断。评分理由证据不足，不能支撑当前分数，也不能脑补真实执行结果。"
    if gap:
        return f"当前分数不被充分支撑；{gap}"
    return f"当前分数不合理，评分理由更能支撑 {supportable} 分。"
