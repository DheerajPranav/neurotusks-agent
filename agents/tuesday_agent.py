"""
agents/tuesday_agent.py

Tuesday Agent — Weekly AI News Digest

Flow:
1. Fetch top AI/tech news from the past 7 days
2. Format and filter top stories
3. Write blog post with Claude
4. Publish to Substack (draft or live per PUBLISH_MODE)
5. Log result
"""
import logging
import time
from datetime import datetime

from tools.news_fetcher import fetch_all_news, format_stories_for_prompt, format_headlines_for_prompt
from agents.writer_agent import write_tuesday_digest
from tools.substack_publisher import publish_post
from config.settings import NEWS_STORIES_COUNT

logger = logging.getLogger(__name__)


def run_tuesday_agent() -> dict:
    """
    Main entry point for the Tuesday agent.
    Returns a result dict with run metadata.
    """
    start_time = time.time()
    run_date = datetime.now().strftime("%Y-%m-%d %H:%M IST")
    
    logger.info("=" * 60)
    logger.info(f"🗓️  TUESDAY AGENT STARTED — {run_date}")
    logger.info("=" * 60)
    
    result = {
        "agent": "tuesday",
        "run_date": run_date,
        "success": False,
        "stories_fetched": 0,
        "post_title": None,
        "draft_id": None,
        "published": False,
        "error": None,
        "duration_seconds": 0,
    }
    
    try:
        # ── Step 1: Fetch News ────────────────────────────────────────
        logger.info("📡 Step 1/4: Fetching AI/tech news...")
        all_news = fetch_all_news(days_back=7)
        result["stories_fetched"] = len(all_news)
        
        if not all_news:
            raise RuntimeError("No news stories fetched — check NewsAPI key and RSS feeds")
        
        logger.info(f"   Found {len(all_news)} stories total")
        
        # ── Step 2: Format for Claude ─────────────────────────────────
        logger.info(f"📋 Step 2/4: Selecting top {NEWS_STORIES_COUNT} stories...")
        stories_text = format_stories_for_prompt(all_news, count=NEWS_STORIES_COUNT)
        
        # ── Step 3: Write with Claude ─────────────────────────────────
        logger.info("🤖 Step 3/4: Writing blog with GROQ...")
        post = write_tuesday_digest(stories_text, story_count=NEWS_STORIES_COUNT)
        result["post_title"] = post["title"]
        logger.info(f"   Generated post: '{post['title']}'")
        
        # ── Step 4: Publish to Substack ───────────────────────────────
        logger.info("🚀 Step 4/4: Publishing to Substack...")
        pub_result = publish_post(
            title=post["title"],
            body_markdown=post["body"],
            subtitle=post["subtitle"],
        )
        
        result["draft_id"] = pub_result.get("draft_id")
        result["published"] = pub_result.get("published", False)
        result["success"] = pub_result.get("success", False)
        
        if pub_result.get("url"):
            logger.info(f"   Post URL: {pub_result['url']}")
    
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"❌ Tuesday agent failed: {e}", exc_info=True)
    
    finally:
        result["duration_seconds"] = round(time.time() - start_time, 2)
        status = "✅ SUCCESS" if result["success"] else "❌ FAILED"
        logger.info(f"\n{status} — Tuesday agent completed in {result['duration_seconds']}s")
        logger.info("=" * 60)
    
    return result
