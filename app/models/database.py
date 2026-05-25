from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
import uuid

class ContentRequest(SQLModel, table=True):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    name: str
    niche: str
    target_audience: str
    goal: str
    tone: str
    language: str
    region: str
    duration: str
    status: str = Field(default="pending")  # pending | processing | done | failed
    task_id: Optional[str] = Field(default=None)
    markdown_path: Optional[str] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    trends: List["Trend"] = Relationship(back_populates="request")
    generated_contents: List["GeneratedContent"] = Relationship(back_populates="request")


class Trend(SQLModel, table=True):
    trend_id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    request_id: str = Field(foreign_key="contentrequest.id")
    trend_name: str
    summary: str
    possible_niches: str
    reason: str
    confidence_score: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    request: Optional[ContentRequest] = Relationship(back_populates="trends")
    generated_contents: List["GeneratedContent"] = Relationship(back_populates="trend")


class GeneratedContent(SQLModel, table=True):
    generate_content_id: str = Field(default_factory=lambda: str(uuid.uuid4()), primary_key=True)
    request_id: str = Field(foreign_key="contentrequest.id")
    trend_id: str = Field(foreign_key="trend.trend_id")
    hook: str
    script: str
    shot_list: str
    caption: str
    hashtags: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

    request: Optional[ContentRequest] = Relationship(back_populates="generated_contents")
    trend: Optional[Trend] = Relationship(back_populates="generated_contents")

