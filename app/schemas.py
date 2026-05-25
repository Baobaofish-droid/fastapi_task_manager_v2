"""Pydantic schemas for request/response validation and serialization."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models import TaskPriority, TaskStatus


# --- Auth Schemas ---

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    email: str = Field(..., max_length=100)


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# --- Category Schemas ---

class CategoryCreate(BaseModel):
    name: str = Field(..., max_length=100)
    color_code: str = Field(default="#000000", max_length=7)


class CategoryResponse(BaseModel):
    id: int
    name: str
    color_code: str
    owner_id: int

    model_config = {"from_attributes": True}


# --- Task Schemas ---

class TaskCreate(BaseModel):
    title: str = Field(..., max_length=200)
    description: Optional[str] = None
    status: TaskStatus = TaskStatus.pending
    priority: TaskPriority = TaskPriority.medium
    due_date: Optional[datetime] = None
    category_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    status: Optional[TaskStatus] = None
    priority: Optional[TaskPriority] = None
    due_date: Optional[datetime] = None
    category_id: Optional[int] = None


class TaskResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    status: TaskStatus
    priority: TaskPriority
    due_date: Optional[datetime]
    completed_at: Optional[datetime]
    user_id: int
    category_id: Optional[int]

    model_config = {"from_attributes": True}


class TaskListResponse(BaseModel):
    tasks: list[TaskResponse]
    total: int
    page: int
    page_size: int


# --- Analytics Schemas ---

class AnalyticsResponse(BaseModel):
    total_tasks: int
    completed_tasks: int
    on_time_completion_rate: float
    high_priority_ratio: float
    productivity_index: float
