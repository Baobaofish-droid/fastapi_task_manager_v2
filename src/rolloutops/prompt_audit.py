"""Heuristic prompt quality audit.

The production review instructions are human-facing. This module implements a
small deterministic checker that mirrors those instructions closely enough for
local preflight review and regression tests.
"""

from __future__ import annotations

import re

from .config import AuditConfig
from .models import PromptAuditHits, PromptAuditResult, Severity


ACTION_TERMS = (
    "帮",
    "修",
    "排查",
    "看下",
    "新增",
    "补充",
    "重构",
    "解释",
    "分析",
    "测试",
    "启动",
    "验证",
    "导出",
    "记录",
    "fix",
    "debug",
    "add",
    "implement",
    "refactor",
    "explain",
    "test",
)
GENERIC_BAD_PATTERNS = (
    "优化一下这个项目",
    "看看代码有没有问题",
    "介绍一下这个仓库",
    "写一个快速排序",
    "什么是 orm",
    "什么是微服务",
    "typescript 和 javascript 有什么区别",
)
QUESTION_TERMS = ("为什么", "解释", "分析", "说明", "原因", "怎么", "如何")
NATURAL_TERMS = ("帮", "看下", "排查", "解释一下", "补一下", "修一下", "帮我")
REPO_TOKEN_RE = re.compile(
    r"([A-Za-z0-9_\-]+/)+[A-Za-z0-9_.\-]+|[A-Za-z0-9_\-]+\.(py|js|ts|tsx|json|ya?ml|toml|md|sh|txt)",
    re.IGNORECASE,
)


def audit_prompt(prompt: str, config: AuditConfig) -> PromptAuditResult:
    """Audit whether a prompt looks like a grounded repository task."""

    normalized = " ".join(prompt.strip().split())
    lower = normalized.lower()

    if not normalized:
        hits = PromptAuditHits(False, False, False, False, True, False)
        return PromptAuditResult(
            qualified=False,
            score=0,
            summary="prompt 为空，无法作为可执行仓库任务。",
            reasons=["未提供任何任务内容。"],
            hits=hits,
            severity=Severity.CRITICAL,
            suggestions=["补充基于仓库文件、模块或运行现象的具体请求。"],
        )

    dind_risk = any(term in lower for term in config.dind_terms)
    repo_grounded = _has_repo_anchor(normalized, config.repo_anchors)
    actionable = any(term in lower for term in ACTION_TERMS) and len(normalized) >= 12
    natural = any(term in normalized for term in NATURAL_TERMS) or not _looks_like_exam(normalized)
    qa_like = any(term in normalized for term in QUESTION_TERMS)
    repo_related_qa = True if not qa_like else repo_grounded
    real_dev = repo_grounded and actionable and not _matches_generic_bad(lower)

    score = 100
    reasons: list[str] = []
    suggestions: list[str] = []

    if repo_grounded:
        reasons.append("prompt 包含文件、模块、配置或路径等仓库上下文锚点。")
    else:
        score -= 35
        reasons.append("prompt 缺少明确的仓库上下文锚点。")
        suggestions.append("加入具体文件路径、模块名、配置项、报错或运行现象。")

    if actionable:
        reasons.append("任务表述具备可执行动作。")
    else:
        score -= 25
        reasons.append("任务目标不够具体，难以驱动 Agent 开展工作。")
        suggestions.append("明确要修复、补充、验证或解释的对象和验收方向。")

    if natural:
        reasons.append("表达方式接近真实开发者向 Agent 提出的请求。")
    else:
        score -= 10
        reasons.append("表达较像命题或模板化任务。")

    if not real_dev:
        score -= 10
        reasons.append("真实开发场景信号偏弱。")

    if qa_like and not repo_related_qa:
        score -= 20
        reasons.append("问答或分析类任务没有直接关联仓库实现。")
        suggestions.append("将问题指向当前仓库中的实现机制、配置或运行现象。")

    if _matches_generic_bad(lower):
        score -= 35
        reasons.append("prompt 命中过泛或泛知识类不合格模式。")

    if _looks_like_exam(normalized):
        score -= 20
        reasons.append("prompt 表达像考试题、教学题或抽象命题。")

    if dind_risk:
        score = min(score, 30)
        reasons.append("prompt 明显要求在容器内运行 Docker，存在 DinD 风险。")
        suggestions.append("改为在当前容器已有环境内完成任务，不依赖 docker build/run/compose。")

    score = max(0, min(100, score))
    qualified = score >= config.min_prompt_score and not dind_risk
    severity = _severity_for(score, dind_risk)
    summary = "prompt 合格，具备仓库上下文和可执行任务目标。" if qualified else "prompt 不合格或存疑，需要补强仓库上下文和任务目标。"

    return PromptAuditResult(
        qualified=qualified,
        score=score,
        summary=summary,
        reasons=reasons[:5],
        hits=PromptAuditHits(
            real_dev_scenario=real_dev,
            repo_grounded=repo_grounded,
            actionable=actionable,
            natural_request_style=natural,
            repo_related_qa_if_applicable=repo_related_qa,
            dind_risk=dind_risk,
        ),
        severity=severity,
        suggestions=_dedupe(suggestions)[:3],
    )


def _has_repo_anchor(prompt: str, anchors: tuple[str, ...]) -> bool:
    return bool(REPO_TOKEN_RE.search(prompt)) or any(anchor in prompt for anchor in anchors)


def _matches_generic_bad(lower_prompt: str) -> bool:
    return any(pattern in lower_prompt for pattern in GENERIC_BAD_PATTERNS)


def _looks_like_exam(prompt: str) -> bool:
    exam_terms = ("时间复杂度", "实验报告", "请证明", "根据下面要求", "面试题")
    return any(term in prompt for term in exam_terms)


def _severity_for(score: int, dind_risk: bool) -> Severity:
    if dind_risk or score < 50:
        return Severity.CRITICAL
    if score < 70:
        return Severity.MAJOR
    if score < 90:
        return Severity.MINOR
    return Severity.NONE


def _dedupe(items: list[str]) -> list[str]:
    result: list[str] = []
    for item in items:
        if item not in result:
            result.append(item)
    return result
