"""
tools/topic_selector.py
Topic selection using Groq (free) — picks deep-dive topic and extracts trending topics.
"""
import json
import logging
import random
from datetime import datetime
from typing import List, Dict

from groq import Groq

from config.settings import GROQ_API_KEY, GROQ_MODEL, DEEP_DIVE_TOPICS
from config.prompts import TOPIC_SELECTOR_PROMPT, TRENDING_TOPICS_PROMPT

logger = logging.getLogger(__name__)
client = Groq(api_key=GROQ_API_KEY)


def _call_groq(prompt: str, max_tokens: int = 1000) -> str:
    """Call Groq for JSON-output tasks."""
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.choices[0].message.content


def _parse_json(raw: str):
    """Strip markdown fences and parse JSON safely."""
    text = raw.strip()
    if text.startswith("```"):
        parts = text.split("```")
        text = parts[1] if len(parts) > 1 else text
        if text.startswith("json"):
            text = text[4:]
    return json.loads(text.strip())


def select_deep_dive_topic(news_summary: str) -> Dict:
    """Ask Groq to pick the best deep-dive topic for this week."""
    today = datetime.now().strftime("%B %d, %Y")
    prompt = TOPIC_SELECTOR_PROMPT.format(news_summary=news_summary, date=today)
    try:
        raw = _call_groq(prompt, max_tokens=500)
        result = _parse_json(raw)
        logger.info(f"Selected deep dive topic: {result['topic']}")
        return result
    except Exception as e:
        logger.error(f"Topic selection failed: {e} — using random fallback")
        topic = random.choice(DEEP_DIVE_TOPICS)
        return {
            "topic": topic,
            "reason": "Auto-selected from topic pool",
            "angle": f"A comprehensive explainer on {topic}",
        }


def extract_trending_topics(headlines_text: str) -> List[Dict]:
    """Ask Groq to extract 7 trending topics from headlines."""
    prompt = TRENDING_TOPICS_PROMPT.format(headlines=headlines_text)
    try:
        raw = _call_groq(prompt, max_tokens=1500)
        topics = _parse_json(raw)
        logger.info(f"Extracted {len(topics)} trending topics")
        return topics[:7]
    except Exception as e:
        logger.error(f"Trending topic extraction failed: {e}")
        return [{"title": "AI developments this week", "summary": "Various AI advancements making news."}]


def format_trending_for_prompt(topics: List[Dict]) -> str:
    """Format trending topics into text for the Top 5 prompt."""
    lines = []
    for i, t in enumerate(topics, 1):
        lines.append(f"{i}. **{t['title']}**")
        lines.append(f"   {t['summary']}")
        lines.append("")
    return "\n".join(lines)
