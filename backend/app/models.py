"""
数据库模型 — tasks, templates, borders, materials
"""
from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, Text, Column
import json


class Task(SQLModel, table=True):
    __tablename__ = "tasks"

    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: str = Field(index=True, unique=True, max_length=64)
    status: str = Field(default="pending", max_length=32)  # pending | running | completed | failed
    phase: Optional[str] = Field(default=None, max_length=64)
    progress: float = Field(default=0.0)
    progress_message: Optional[str] = Field(default=None, max_length=512)
    config_json: Optional[str] = Field(default=None, sa_column=Column(Text))
    output_path: Optional[str] = Field(default=None, max_length=1024)
    error_message: Optional[str] = Field(default=None, sa_column=Column(Text))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Template(SQLModel, table=True):
    __tablename__ = "templates"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=256)
    description: Optional[str] = Field(default=None, max_length=1024)
    json_content: str = Field(sa_column=Column(Text))
    game_window_x: Optional[int] = Field(default=None)
    game_window_y: Optional[int] = Field(default=None)
    game_window_w: Optional[int] = Field(default=None)
    game_window_h: Optional[int] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Border(SQLModel, table=True):
    __tablename__ = "borders"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=256)
    file_path: str = Field(max_length=1024)
    window_x: Optional[int] = Field(default=None)
    window_y: Optional[int] = Field(default=None)
    window_w: Optional[int] = Field(default=None)
    window_h: Optional[int] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Material(SQLModel, table=True):
    __tablename__ = "materials"

    id: Optional[int] = Field(default=None, primary_key=True)
    type: str = Field(max_length=64)  # effect / sticker / text_animation / overlay / other
    category: str = Field(max_length=256)
    name: str = Field(max_length=256)
    png_path: Optional[str] = Field(default=None, max_length=1024)
    mp4_path: Optional[str] = Field(default=None, max_length=1024)
    status: str = Field(default="ready", max_length=32)
    created_at: datetime = Field(default_factory=datetime.utcnow)
