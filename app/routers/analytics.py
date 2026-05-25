"""Analytics router: pandas-based productivity analysis."""

import pandas as pd
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Task, User
from app.schemas import AnalyticsResponse

router = APIRouter(prefix="/api/analytics", tags=["analytics"])

PRIORITY_WEIGHTS = {"high": 3.0, "medium": 2.0, "low": 1.0}
LATE_PENALTY_FACTOR = 0.15


@router.get("/productivity", response_model=AnalyticsResponse)
def get_productivity_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Calculate user productivity index using pandas vectorized operations."""
    tasks = db.query(Task).filter(Task.user_id == current_user.id).all()

    if not tasks:
        return {
            "total_tasks": 0,
            "completed_tasks": 0,
            "on_time_completion_rate": 0.0,
            "high_priority_ratio": 0.0,
            "productivity_index": 0.0,
        }

    df = pd.DataFrame(
        [
            {
                "id": t.id,
                "status": t.status.value if t.status else None,
                "priority": t.priority.value if t.priority else None,
                "due_date": t.due_date,
                "completed_at": t.completed_at,
            }
            for t in tasks
        ]
    )

    total_tasks = len(df)

    completed_mask = df["status"] == "completed"
    completed_tasks = int(completed_mask.sum())

    # On-time completion rate
    completed_with_due = df[completed_mask & df["due_date"].notna() & df["completed_at"].notna()]
    if len(completed_with_due) > 0:
        on_time_mask = completed_with_due["completed_at"] <= completed_with_due["due_date"]
        on_time_completion_rate = float(on_time_mask.sum()) / len(completed_with_due)
    else:
        on_time_completion_rate = 0.0

    # High priority ratio
    high_priority_mask = df["priority"] == "high"
    high_priority_ratio = float(high_priority_mask.sum()) / total_tasks

    # Productivity Index: weighted score combining multiple dimensions
    df["priority_weight"] = df["priority"].map(PRIORITY_WEIGHTS).fillna(1.0)
    df["is_completed"] = completed_mask
    df["is_late"] = (
        df["is_completed"]
        & df["due_date"].notna()
        & df["completed_at"].notna()
        & (df["completed_at"] > df["due_date"])
    )

    grouped_metrics = df.groupby("status", dropna=False).agg(
        task_count=("id", "count"),
        priority_weight_sum=("priority_weight", "sum"),
        late_count=("is_late", "sum"),
    )

    completed_df = df[completed_mask].copy()
    if len(completed_df) > 0:
        completed_row = grouped_metrics.loc["completed"] if "completed" in grouped_metrics.index else None
        weighted_completion_score = float(completed_row["priority_weight_sum"]) if completed_row is not None else 0.0
        late_count = int(completed_row["late_count"]) if completed_row is not None else 0
        late_penalty = late_count * LATE_PENALTY_FACTOR * weighted_completion_score
        raw_score = weighted_completion_score - late_penalty
    else:
        raw_score = 0.0

    # Normalize: max possible score is total_tasks * max_weight (3.0)
    max_possible = total_tasks * 3.0
    productivity_index = round(max(0.0, min(raw_score / max_possible, 1.0)) * 100, 2) if max_possible > 0 else 0.0

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "on_time_completion_rate": round(on_time_completion_rate * 100, 2),
        "high_priority_ratio": round(high_priority_ratio * 100, 2),
        "productivity_index": productivity_index,
    }
