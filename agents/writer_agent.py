"""
agents/writer_agent.py
Groq-powered blog writer for NeuroTusks (FREE — llama-3.3-70b-versatile).
"""
import logging
from datetime import datetime

from groq import Groq

from config.settings import GROQ_API_KEY, GROQ_MODEL, NEWS_DIGEST_WORD_COUNT, DEEP_DIVE_WORD_COUNT
from config.prompts import (
    WRITER_SYSTEM_PROMPT,
    TUESDAY_DIGEST_PROMPT,
    FRIDAY_TOP5_PROMPT,
    FRIDAY_DEEP_DIVE_PROMPT,
)

logger = logging.getLogger(__name__)
client = Groq(api_key=GROQ_API_KEY)


def _call_groq(user_prompt: str, max_tokens: int = 4096) -> str:
    """Call Groq LLM with system prompt. Free, fast, and high quality."""
    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": WRITER_SYSTEM_PROMPT},
                {"role": "user",   "content": user_prompt},
            ],
        )
        text = response.choices[0].message.content
        logger.info(f"Groq generated {len(text.split())} words ({len(text)} chars)")
        return text
    except Exception as e:
        logger.error(f"Groq API call failed: {e}")
        raise


def _extract_title(body: str, fallback: str):
    """Pull the first # heading out as the title. Returns (title, remaining_body)."""
    lines = body.strip().split('\n')
    for i, line in enumerate(lines[:4]):
        stripped = line.strip()
        if stripped.startswith('# '):
            return stripped[2:].strip(), '\n'.join(lines[i+1:]).strip()
        elif stripped.startswith('## '):
            return stripped[3:].strip(), '\n'.join(lines[i+1:]).strip()
    return fallback, body


def write_tuesday_digest(news_stories_text: str, story_count: int = 6) -> dict:
    """Write the Tuesday weekly news digest post."""
    today = datetime.now().strftime("%B %d, %Y")
    prompt = TUESDAY_DIGEST_PROMPT.format(
        news_stories=news_stories_text,
        count=story_count,
        word_count=NEWS_DIGEST_WORD_COUNT,
        date=today,
    )
    logger.info("✍️ Writing Tuesday news digest with Groq...")
    body = _call_groq(prompt, max_tokens=3000)
    title, body = _extract_title(body, "This Week in AI")
    return {
        "title": title,
        "subtitle": f"Your weekly AI & tech roundup — {today}",
        "body": body,
    }


def write_friday_top5(trending_topics_text: str) -> dict:
    """Write the Friday Top 5 roundup post."""
    today = datetime.now().strftime("%B %d, %Y")
    prompt = FRIDAY_TOP5_PROMPT.format(
        trending_topics=trending_topics_text,
        date=today,
    )
    logger.info("✍️ Writing Friday Top 5 post with Groq...")
    body = _call_groq(prompt, max_tokens=2000)
    title, body = _extract_title(body, "5 Things Worth Knowing This Week")
    return {
        "title": title,
        "subtitle": f"The week's top AI & tech highlights — {today}",
        "body": body,
    }


def write_friday_deep_dive(topic: str, topic_context: str = "", angle: str = "") -> dict:
    """Write the Friday deep-dive explainer post."""
    today = datetime.now().strftime("%B %d, %Y")
    prompt = FRIDAY_DEEP_DIVE_PROMPT.format(
        topic=topic,
        context=topic_context or f"Currently relevant topic in AI/tech as of {today}.",
        word_count=DEEP_DIVE_WORD_COUNT,
        angle=angle or f"A comprehensive explainer on {topic}",
    )
    logger.info(f"✍️ Writing deep dive on: {topic}")
    body = _call_groq(prompt, max_tokens=5000)
    title, body = _extract_title(body, f"Deep Dive: {topic.title()}")
    return {
        "title": title,
        "subtitle": f"Understanding {topic} — what it is, how it works, and why it matters now",
        "body": body,
    }
