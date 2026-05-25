import uuid
import logging
from datetime import datetime
from celery import Task
from sqlmodel import Session, select

from app.worker import celery_app
from app.models.engine import engine
from app.models.database import ContentRequest, Trend, GeneratedContent
from app.services.tavily_service import TavilyService
from app.services.llm_service import LLMService
from app.services.markdown_service import MarkdownService

logger = logging.getLogger(__name__)


class LoggedTask(Task):
    """Base task with structured logging."""

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error(f"[TASK FAILED] task_id={task_id} | error={exc}")
        request_id = kwargs.get("request_id") or (args[0] if args else None)
        if request_id:
            with Session(engine) as session:
                req = session.get(ContentRequest, request_id)
                if req:
                    req.status = "failed"
                    req.updated_at = datetime.utcnow()
                    session.add(req)
                    session.commit()

    def on_success(self, retval, task_id, args, kwargs):
        logger.info(f"[TASK SUCCESS] task_id={task_id}")


@celery_app.task(
    base=LoggedTask,
    bind=True,
    name="app.tasks.trend_tasks.process_tiktok_request",
    max_retries=2,
    default_retry_delay=10,
)
def process_tiktok_request(self, request_id: str):
    """
    Main Celery task pipeline:
    1. Fetch request from DB
    2. Search trends via Tavily
    3. Analyze trends via Openrouter LLM
    4. Generate content scripts via Openrouter LLM
    5. Save all to DB
    6. Write markdown report
    7. Update request status to 'done'
    """
    task_id = self.request.id
    logger.info(f"[TASK START] request_id={request_id} task_id={task_id}")

    with Session(engine) as session:
        req = session.get(ContentRequest, request_id)
        if not req:
            raise ValueError(f"ContentRequest {request_id} not found in DB")

        req.status = "processing"
        req.task_id = task_id
        req.updated_at = datetime.utcnow()
        session.add(req)
        session.commit()
        session.refresh(req)

        creator_profile = {
            "name": req.name,
            "niche": req.niche,
            "target_audience": req.target_audience,
            "goal": req.goal,
            "tone": req.tone,
            "language": req.language,
            "region": req.region,
            "duration": req.duration,
        }

        logger.info(f"[STEP 2] Searching trends via Tavily for niche='{req.niche}' region='{req.region}'")
        try:
            tavily = TavilyService()
            search_data = tavily.search_tiktok_trends(req.niche, req.region)
            logger.info(f"[STEP 2] Tavily returned {len(search_data)} query results")
        except Exception as exc:
            logger.warning(f"[STEP 2] Tavily search failed: {exc}. Proceeding with empty data.")
            search_data = []

        logger.info("[STEP 3] Analyzing trends via Openrouter LLM")
        llm = LLMService()
        raw_trends = llm.analyze_trends(creator_profile, search_data)
        logger.info(f"[STEP 3] Openrouter returned {len(raw_trends)} trends")

        db_trends = []
        for t in raw_trends:
            trend = Trend(
                trend_id=str(uuid.uuid4()),
                request_id=request_id,
                trend_name=t.get("trend_name", ""),
                summary=t.get("summary", ""),
                possible_niches=t.get("possible_niches", ""),
                reason=t.get("reason", ""),
                confidence_score=t.get("confidence_score", ""),
            )
            session.add(trend)
            db_trends.append(trend)

        session.commit()
        for t in db_trends:
            session.refresh(t)

        trends_for_llm = [
            {
                "trend_id": t.trend_id,
                "trend_name": t.trend_name,
                "summary": t.summary,
            }
            for t in db_trends
        ]
        logger.info("[STEP 4] Generating content scripts via Openrouter LLM")
        raw_contents = llm.generate_content(creator_profile, trends_for_llm)
        logger.info(f"[STEP 4] Openrouter generated {len(raw_contents)} scripts")

        db_contents = []
        for c in raw_contents:
            matched_trend_id = c.get("trend_id", "")
            valid_ids = {t.trend_id for t in db_trends}
            if matched_trend_id not in valid_ids and db_trends:
                matched_trend_id = db_trends[0].trend_id

            gc = GeneratedContent(
                generate_content_id=str(uuid.uuid4()),
                request_id=request_id,
                trend_id=matched_trend_id,
                hook=c.get("hook", ""),
                script=c.get("script", ""),
                shot_list=c.get("shot_list", ""),
                caption=c.get("caption", ""),
                hashtags=c.get("hashtags", ""),
            )
            session.add(gc)
            db_contents.append(gc)

        session.commit()
        for gc in db_contents:
            session.refresh(gc)

        logger.info("[STEP 5] Generating Markdown reports (raw + clean)")
        md_service = MarkdownService()

        trends_for_md = [
            {
                "trend_id": t.trend_id,
                "trend_name": t.trend_name,
                "summary": t.summary,
                "possible_niches": t.possible_niches,
                "reason": t.reason,
                "confidence_score": t.confidence_score,
            }
            for t in db_trends
        ]
        contents_for_md = [
            {
                "trend_id": gc.trend_id,
                "hook": gc.hook,
                "script": gc.script,
                "shot_list": gc.shot_list,
                "caption": gc.caption,
                "hashtags": gc.hashtags,
            }
            for gc in db_contents
        ]

        raw_markdown_path, clean_markdown_path = md_service.save_reports(
            creator_profile, trends_for_md, contents_for_md, request_id
        )
        logger.info(f"[STEP 5] Raw Markdown saved to: {raw_markdown_path}")
        logger.info(f"[STEP 5] Clean Markdown saved to: {clean_markdown_path}")

        req.status = "done"
        req.markdown_path = clean_markdown_path
        req.updated_at = datetime.utcnow()
        session.add(req)
        session.commit()
        logger.info(f"[TASK DONE] request_id={request_id}")

        return {
            "request_id": request_id,
            "status": "done",
            "trends_count": len(db_trends),
            "scripts_count": len(db_contents),
            "markdown_path": clean_markdown_path,
            "raw_markdown_path": raw_markdown_path,
            "clean_markdown_path": clean_markdown_path,
        }
