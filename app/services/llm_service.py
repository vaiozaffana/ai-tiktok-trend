import json
import re
from openai import OpenAI
from app.core.settings import settings
from app.prompt.prompts import TREND_ANALYSIS_PROMPT ,CONTENT_GENERATION_PROMPT


def _clean_json(raw: str) -> str:
    """Strip markdown code fences and leading/trailing whitespace."""
    raw = raw.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return raw.strip()


class LLMService:
    def __init__(self):
        self.client = OpenAI(
            api_key=settings.openrouter_api_key,
            base_url=settings.openrouter_base_url,
        )
        self.model = settings.model

    def _chat(self, prompt: str, max_tokens: int = 4096) -> str:
        """Send a chat completion request to OpenRouter and return the text."""
        response = self.client.chat.completions.create(
            model=self.model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
            extra_headers={
                "HTTP-Referer": "https://tiktok-trend-finder.app",
                "X-Title": "TikTok Viral Trend Finder",
            },
        )
        return response.choices[0].message.content or ""

    def analyze_trends(self, creator_profile: dict, search_data: list) -> list[dict]:
        """Use GLM to analyze search data and extract relevant TikTok trends."""
        search_data_str = json.dumps(search_data, indent=2, ensure_ascii=False)

        prompt = TREND_ANALYSIS_PROMPT.format(
            name=creator_profile["name"],
            niche=creator_profile["niche"],
            target_audience=creator_profile["target_audience"],
            goal=creator_profile["goal"],
            region=creator_profile["region"],
            search_data=search_data_str,
        )

        raw = self._chat(prompt, max_tokens=4096)
        return json.loads(_clean_json(raw))

    def generate_content(self, creator_profile: dict, trends: list[dict]) -> list[dict]:
        """Use GLM to generate TikTok scripts for each trend."""
        trends_input = [
            {
                "trend_id": t.get("trend_id", f"trend_{i}"),
                "trend_name": t["trend_name"],
                "summary": t["summary"],
            }
            for i, t in enumerate(trends)
        ]
        trends_data_str = json.dumps(trends_input, indent=2, ensure_ascii=False)

        prompt = CONTENT_GENERATION_PROMPT.format(
            name=creator_profile["name"],
            niche=creator_profile["niche"],
            target_audience=creator_profile["target_audience"],
            goal=creator_profile["goal"],
            tone=creator_profile["tone"],
            language=creator_profile["language"],
            region=creator_profile["region"],
            duration=creator_profile["duration"],
            trends_data=trends_data_str,
        )

        raw = self._chat(prompt, max_tokens=8192)
        return json.loads(_clean_json(raw))
