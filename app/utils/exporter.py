"""Export utilities: generate CSV/Excel reports using pandas and openpyxl."""

import io
from typing import Literal

import pandas as pd
from sqlalchemy.orm import Session

from app.models import Task, User


def export_tasks(db: Session, user: User, fmt: Literal["csv", "xlsx"] = "csv") -> io.BytesIO:
    """Export user tasks to CSV or Excel format."""
    tasks = db.query(Task).filter(Task.user_id == user.id).all()

    data = [
        {
            "ID": t.id,
            "Title": t.title,
            "Status": t.status.value if t.status else "",
            "Priority": t.priority.value if t.priority else "",
            "Due Date": t.due_date.isoformat() if t.due_date else "",
            "Completed At": t.completed_at.isoformat() if t.completed_at else "",
        }
        for t in tasks
    ]

    df = pd.DataFrame(data)
    buffer = io.BytesIO()

    if fmt == "xlsx":
        df.to_excel(buffer, index=False, engine="openpyxl")
    else:
        buffer.write(df.to_csv(index=False).encode("utf-8"))

    buffer.seek(0)
    return buffer
