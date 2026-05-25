from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional, List

class ContentRequestInput(SQLModel):
    name: str = Field(..., description="Creator/brand name")
    niche: str = Field(..., description="Content niche")
    target_audience: str = Field(..., description="Target audience description")
    goal: str = Field(..., description="Content goal")
    tone: str = Field(..., description="Tone of content")
    language: str = Field(..., description="Language for script")
    region: str = Field(..., description="Region/market")
    duration: str = Field(..., description="Video duration target")


class TaskAcceptedResponse(SQLModel):
    request_id: str
    task_id: str
    status: str
    message: str
    check_status_url: str


class TrendOut(SQLModel):
    trend_id: str
    trend_name: str
    summary: str
    possible_niches: str
    reason: str
    confidence_score: str


class GeneratedContentOut(SQLModel):
    generate_content_id: str
    trend_id: str
    hook: str
    script: str
    shot_list: str
    caption: str
    hashtags: str


class ContentResponseOut(SQLModel):
    id: str
    status: str
    trend: List[TrendOut]
    generate_content: List[GeneratedContentOut]
    markdown_path: Optional[str] = None
    created_at: datetime