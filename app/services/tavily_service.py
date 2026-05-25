import json
from tavily import TavilyClient
from app.core.settings import settings

class TavilyService:
    def __init__(self):
        self.client = TavilyClient(api_key=settings.tavily_api_key)

    def search_tiktok_trends(self, niche: str, region: str) -> list[dict]:
        """Search for current TikTok viral trends related to a niche and region."""
        queries = [
            f"viral TikTok trends {niche} {region} 2025",
            f"TikTok trending content {niche} {region} popular right now",
            f"TikTok viral video ideas {niche} {region}",
        ]

        all_results = []
        for query in queries:
            try:
                response = self.client.search(
                    query=query,
                    search_depth="advanced",
                    max_results=5,
                    include_answer=True,
                    include_raw_content=False,
                )
                all_results.append({
                    "query": query,
                    "answer": response.get("answer", ""),
                    "results": [
                        {
                            "title": r.get("title", ""),
                            "content": r.get("content", ""),
                            "url": r.get("url", ""),
                            "score": r.get("score", 0),
                        }
                        for r in response.get("results", [])
                    ],
                })
            except Exception as e:
                all_results.append({"query": query, "error": str(e), "results": []})

        return all_results
