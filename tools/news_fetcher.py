"""
tools/news_fetcher.py
Fetches AI/tech news from NewsAPI and RSS feeds.
"""
import feedparser
import requests
import logging
from datetime import datetime, timedelta
from typing import List, Dict
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import NEWS_API_KEY, NEWS_TOPICS

logger = logging.getLogger(__name__)


def _format_date_newsapi(days_back: int = 7) -> str:
    """Returns date string for NewsAPI 'from' param."""
    d = datetime.utcnow() - timedelta(days=days_back)
    return d.strftime("%Y-%m-%d")


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def fetch_newsapi_stories(query: str, days_back: int = 7, page_size: int = 10) -> List[Dict]:
    """Fetch articles from NewsAPI."""
    if not NEWS_API_KEY:
        logger.warning("NEWS_API_KEY not set — skipping NewsAPI fetch")
        return []
    
    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "from": _format_date_newsapi(days_back),
        "sortBy": "relevancy",
        "language": "en",
        "pageSize": page_size,
        "apiKey": NEWS_API_KEY,
    }
    
    try:
        resp = requests.get(url, params=params, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        articles = data.get("articles", [])
        return [
            {
                "title": a.get("title", ""),
                "description": a.get("description", ""),
                "url": a.get("url", ""),
                "source": a.get("source", {}).get("name", "Unknown"),
                "published_at": a.get("publishedAt", ""),
                "content": a.get("content", ""),
            }
            for a in articles
            if a.get("title") and "[Removed]" not in a.get("title", "")
        ]
    except Exception as e:
        logger.error(f"NewsAPI error for query '{query}': {e}")
        return []


def fetch_rss_feed(feed_url: str, max_items: int = 10) -> List[Dict]:
    """Fetch articles from an RSS feed."""
    try:
        feed = feedparser.parse(feed_url)
        items = []
        for entry in feed.entries[:max_items]:
            items.append({
                "title": entry.get("title", ""),
                "description": entry.get("summary", ""),
                "url": entry.get("link", ""),
                "source": feed.feed.get("title", "RSS"),
                "published_at": entry.get("published", ""),
                "content": entry.get("summary", ""),
            })
        return items
    except Exception as e:
        logger.error(f"RSS fetch error for {feed_url}: {e}")
        return []


# Curated AI/tech RSS feeds
AI_RSS_FEEDS = [
    "https://feeds.feedburner.com/oreilly/radar",
    "https://venturebeat.com/category/ai/feed/",
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
    "https://aibusiness.com/rss.xml",
]


def fetch_all_news(days_back: int = 7) -> List[Dict]:
    """
    Aggregate news from multiple sources.
    Returns a deduplicated, sorted list of news items.
    """
    all_items = []
    seen_titles = set()

    # NewsAPI — top combined query
    for topic in NEWS_TOPICS[:4]:  # limit to 4 queries to stay in free tier
        items = fetch_newsapi_stories(topic, days_back=days_back, page_size=5)
        for item in items:
            title_key = item["title"].lower()[:50]
            if title_key not in seen_titles and item["title"]:
                seen_titles.add(title_key)
                all_items.append(item)

    # RSS feeds
    for feed_url in AI_RSS_FEEDS:
        items = fetch_rss_feed(feed_url, max_items=5)
        for item in items:
            title_key = item["title"].lower()[:50]
            if title_key not in seen_titles and item["title"]:
                seen_titles.add(title_key)
                all_items.append(item)

    logger.info(f"Fetched {len(all_items)} total news items from all sources")
    return all_items


def format_stories_for_prompt(stories: List[Dict], count: int = 6) -> str:
    """Format news stories into a text block for Claude prompts."""
    selected = stories[:count]
    lines = []
    for i, story in enumerate(selected, 1):
        lines.append(f"**Story {i}: {story['title']}**")
        lines.append(f"Source: {story['source']}")
        if story.get("description"):
            lines.append(f"Summary: {story['description']}")
        if story.get("url"):
            lines.append(f"URL: {story['url']}")
        lines.append("")
    return "\n".join(lines)


def format_headlines_for_prompt(stories: List[Dict]) -> str:
    """Format just headlines + brief descriptions for topic selection."""
    lines = []
    for story in stories[:20]:
        lines.append(f"- {story['title']} ({story['source']})")
        if story.get("description"):
            lines.append(f"  {story['description'][:150]}...")
    return "\n".join(lines)
