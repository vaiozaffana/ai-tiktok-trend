TREND_ANALYSIS_PROMPT = """You are a TikTok trend analyst and viral content strategist.

Based on the following real-time search data about TikTok trends, analyze and extract the top 3-5 most relevant viral trends for the creator profile below.

## Creator Profile:
- Name: {name}
- Niche: {niche}
- Target Audience: {target_audience}
- Goal: {goal}
- Region: {region}

## Real-time Trend Search Data:
{search_data}

Respond ONLY with a valid JSON array (no markdown, no extra text). Each object must follow this exact structure:
[
  {{
    "trend_name": "Name of the trend",
    "summary": "2-3 sentence summary of what this trend is about",
    "possible_niches": "comma-separated list of niches this fits",
    "reason": "Why this trend suits the creator profile",
    "confidence_score": "High / Medium / Low with brief rationale"
  }}
]"""

CONTENT_GENERATION_PROMPT = """You are an expert TikTok content scriptwriter.

Create a compelling TikTok script for each of the following trends, tailored to the creator profile.

## Creator Profile:
- Name: {name}
- Niche: {niche}
- Target Audience: {target_audience}
- Goal: {goal}
- Tone: {tone}
- Language: {language}
- Region: {region}
- Target Duration: {duration}

## Trends to create content for:
{trends_data}

Respond ONLY with a valid JSON array (no markdown, no extra text). Each object must follow this exact structure:
[
  {{
    "trend_id": "<trend_id from input>",
    "hook": "Opening hook line (first 3 seconds - attention grabbing, in {language})",
    "script": "Full video script with clear sections: Hook / Main Content / CTA. Written in {language}, natural for {duration} video",
    "shot_list": "Numbered list of shots: 1. Shot description | 2. Shot description | etc.",
    "caption": "TikTok caption in {language}, engaging and concise, under 150 chars",
    "hashtags": "#hashtag1 #hashtag2 #hashtag3 (10-15 relevant hashtags mix trending + niche)"
  }}
]"""