from fastapi import APIRouter, HTTPException, Depends
from celery.result import AsyncResult
from sqlmodel import Session, select, col
from datetime import datetime
from typing import Protocol, cast

from app.models.engine import get_session
from app.models.database import ContentRequest,Trend,GeneratedContent
from app.models.schemas import ContentRequestInput, TaskAcceptedResponse, ContentResponseOut, TrendOut, GeneratedContentOut
from app.tasks.trend_tasks import process_tiktok_request

router = APIRouter()


class CeleryTask(Protocol):
    def delay(self, *args: object, **kwargs: object) -> AsyncResult:
        ...


@router.post(
    "/generate",
    response_model=TaskAcceptedResponse,
    summary="Submit TikTok Trend & Content Generation Request",
    description="""
Submit a request to discover viral TikTok trends and generate content scripts.

The process runs **asynchronously** via Celery workers:
1. 🔍 **Tavily** searches real-time TikTok trend data
2. 🤖 **Claude LLM** analyzes trends and finds the best fits for your niche
3. ✍️ **Claude LLM** generates hooks, scripts, shot lists, captions & hashtags
4. 📄 A **Markdown report** is saved to `outputs/markdown/`

Use the returned `request_id` to check status and retrieve results.
    """,
    tags=["TikTok Generator"],
)
def submit_generation_request(
    body: ContentRequestInput,
    session: Session = Depends(get_session),
):
    req = ContentRequest(
        name=body.name,
        niche=body.niche,
        target_audience=body.target_audience,
        goal=body.goal,
        tone=body.tone,
        language=body.language,
        region=body.region,
        duration=body.duration,
        status="pending",
    )
    session.add(req)
    session.commit()
    session.refresh(req)

    task = cast(CeleryTask, process_tiktok_request).delay(req.id)
    task_id = cast(str, task.id)

    req.task_id = task_id
    req.updated_at = datetime.utcnow()
    session.add(req)
    session.commit()

    return TaskAcceptedResponse(
        request_id=req.id,
        task_id=task_id,
        status="pending",
        message="Your request has been queued. Workers are processing trend analysis and content generation in the background.",
        check_status_url=f"/api/v1/status/{req.id}",
    )


@router.get(
    "/status/{request_id}",
    response_model=ContentResponseOut,
    summary="Check Request Status & Get Results",
    description="""
Poll this endpoint to check the status of your generation request.

**Status values:**
- `pending` — Queued, waiting for worker
- `processing` — Worker is actively running (Tavily search + LLM calls)
- `done` — Complete! Trends and scripts are ready. Markdown file has been saved.
- `failed` — An error occurred during processing

When status is `done`, the full trend analysis and content scripts are returned.
    """,
    tags=["TikTok Generator"],
)
def get_request_status(
    request_id: str,
    session: Session = Depends(get_session),
):
    req = session.get(ContentRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail=f"Request '{request_id}' not found")

    trends_db = session.exec(
        select(Trend).where(Trend.request_id == request_id)
    ).all()

    contents_db = session.exec(
        select(GeneratedContent).where(GeneratedContent.request_id == request_id)
    ).all()

    trends_out = [
        TrendOut(
            trend_id=t.trend_id,
            trend_name=t.trend_name,
            summary=t.summary,
            possible_niches=t.possible_niches,
            reason=t.reason,
            confidence_score=t.confidence_score,
        )
        for t in trends_db
    ]

    contents_out = [
        GeneratedContentOut(
            generate_content_id=gc.generate_content_id,
            trend_id=gc.trend_id,
            hook=gc.hook,
            script=gc.script,
            shot_list=gc.shot_list,
            caption=gc.caption,
            hashtags=gc.hashtags,
        )
        for gc in contents_db
    ]

    return ContentResponseOut(
        id=req.id,
        status=req.status,
        trend=trends_out,
        generate_content=contents_out,
        markdown_path=req.markdown_path,
        created_at=req.created_at,
    )


@router.get(
    "/requests",
    summary="List All Requests",
    description="Retrieve all submitted generation requests with their current status.",
    tags=["TikTok Generator"],
)
def list_requests(session: Session = Depends(get_session)):
    requests = session.exec(
        select(ContentRequest).order_by(col(ContentRequest.created_at).desc())
    ).all()

    return [
        {
            "id": r.id,
            "name": r.name,
            "niche": r.niche,
            "region": r.region,
            "status": r.status,
            "task_id": r.task_id,
            "markdown_path": r.markdown_path,
            "created_at": r.created_at,
            "updated_at": r.updated_at,
        }
        for r in requests
    ]
