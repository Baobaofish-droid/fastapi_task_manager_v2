"""Task CRUD router with filtering, pagination, and category association."""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import AuditLog, Category, Task, TaskPriority, TaskStatus, User
from app.schemas import TaskCreate, TaskListResponse, TaskResponse, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    """Create a new task for the current user."""
    if task_data.category_id is not None:
        category = db.query(Category).filter(
            Category.id == task_data.category_id,
            Category.owner_id == current_user.id,
        ).first()
        if not category:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category")

    task = Task(
        title=task_data.title,
        description=task_data.description,
        status=task_data.status,
        priority=task_data.priority,
        due_date=task_data.due_date,
        completed_at=datetime.utcnow() if task_data.status == TaskStatus.completed else None,
        category_id=task_data.category_id,
        user_id=current_user.id,
    )
    db.add(task)

    audit = AuditLog(action="create_task", user_id=current_user.id, details=f"Created task: {task_data.title}")
    db.add(audit)

    db.commit()
    db.refresh(task)
    return task


@router.get("/", response_model=TaskListResponse)
def list_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status_filter: Optional[TaskStatus] = Query(None, alias="status"),
    priority_filter: Optional[TaskPriority] = Query(None, alias="priority"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """List tasks with filtering and pagination."""
    query = db.query(Task).filter(Task.user_id == current_user.id)

    if status_filter:
        query = query.filter(Task.status == status_filter)
    if priority_filter:
        query = query.filter(Task.priority == priority_filter)

    total = query.count()
    tasks = query.order_by(Task.id).offset((page - 1) * page_size).limit(page_size).all()

    return {"tasks": tasks, "total": total, "page": page, "page_size": page_size}


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    """Get a single task by ID."""
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


@router.put("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Task:
    """Update an existing task."""
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    update_fields = task_data.model_dump(exclude_unset=True)

    if "category_id" in update_fields and update_fields["category_id"] is not None:
        category = db.query(Category).filter(
            Category.id == update_fields["category_id"],
            Category.owner_id == current_user.id,
        ).first()
        if not category:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category")

    if "status" in update_fields and update_fields["status"] == TaskStatus.completed:
        update_fields["completed_at"] = datetime.utcnow()

    for field, value in update_fields.items():
        setattr(task, field, value)

    audit = AuditLog(action="update_task", user_id=current_user.id, details=f"Updated task {task_id}")
    db.add(audit)

    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a task."""
    task = db.query(Task).filter(Task.id == task_id, Task.user_id == current_user.id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")

    audit = AuditLog(action="delete_task", user_id=current_user.id, details=f"Deleted task: {task.title}")
    db.add(audit)

    db.delete(task)
    db.commit()
