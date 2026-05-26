"""
agents/friday_agent.py

Friday Agent — Top 5 Roundup + Deep Dive

Flow:
1. Fetch news from the past 7 days
2. Extract 7 trending topics using Claude → select best 5 for roundup
3. Claude also picks best deep-dive topic from the news
4. Write Top 5 post with Claude
5. Write Deep Dive post with Claude
6. Publish both to Substack (5 min gap between them)
7. Log results
"""
import logging
import time
from datetime import datetime

from tools.news_fetcher import fetch_all_news, format_headlines_for_prompt
from tools.topic_selector import (
    select_deep_dive_topic,
    extract_trending_topics,
    format_trending_for_prompt,
)
from agents.writer_agent import write_friday_top5, write_friday_deep_dive
from tools.substack_publisher import publish_post

logger = logging.getLogger(__name__)


def run_friday_agent() -> dict:
    """
    Main entry point for the Friday agent.
    Publishes 2 posts: Top 5 roundup + Deep Dive.
    Returns result dict with metadata for both posts.
    """
    start_time = time.time()
    run_date = datetime.now().strftime("%Y-%m-%d %H:%M IST")
    
    logger.info("=" * 60)
    logger.info(f"🗓️  FRIDAY AGENT STARTED — {run_date}")
    logger.info("=" * 60)
    
    result = {
        "agent": "friday",
        "run_date": run_date,
        "success": False,
        "stories_fetched": 0,
        "top5": {
            "title": None, "draft_id": None, "published": False, "success": False,
        },
        "deep_dive": {
            "topic": None, "title": None, "draft_id": None, "published": False, "success": False,
        },
        "error": None,
        "duration_seconds": 0,
    }
    
    try:
        # ── Step 1: Fetch News ────────────────────────────────────────
        logger.info("📡 Step 1/6: Fetching AI/tech news...")
        all_news = fetch_all_news(days_back=7)
        result["stories_fetched"] = len(all_news)
        
        if not all_news:
            raise RuntimeError("No news stories fetched — check NewsAPI key and RSS feeds")
        
        logger.info(f"   Found {len(all_news)} stories")
        headlines_text = format_headlines_for_prompt(all_news)
        
        # ── Step 2: Extract Trending Topics ──────────────────────────
        logger.info("🔍 Step 2/6: Extracting trending topics with Claude...")
        trending_topics = extract_trending_topics(headlines_text)
        logger.info(f"   Extracted {len(trending_topics)} trending topics")
        
        # ── Step 3: Select Deep Dive Topic ────────────────────────────
        logger.info("🎯 Step 3/6: Selecting deep dive topic with Claude...")
        deep_dive_info = select_deep_dive_topic(headlines_text)
        topic = deep_dive_info["topic"]
        result["deep_dive"]["topic"] = topic
        logger.info(f"   Selected: '{topic}' — {deep_dive_info.get('reason', '')}")
        
        # ── Step 4: Write Top 5 Post ──────────────────────────────────
        logger.info("✍️ Step 4/6: Writing Top 5 post with Claude...")
        trending_text = format_trending_for_prompt(trending_topics)
        top5_post = write_friday_top5(trending_text)
        result["top5"]["title"] = top5_post["title"]
        logger.info(f"   Top 5 title: '{top5_post['title']}'")
        
        # ── Step 5: Write Deep Dive Post ──────────────────────────────
        logger.info(f"✍️ Step 5/6: Writing Deep Dive on '{topic}' with Claude...")
        deep_post = write_friday_deep_dive(
            topic=topic,
            topic_context=deep_dive_info.get("reason", ""),
            angle=deep_dive_info.get("angle", ""),
        )
        result["deep_dive"]["title"] = deep_post["title"]
        logger.info(f"   Deep dive title: '{deep_post['title']}'")
        
        # ── Step 6a: Publish Top 5 ────────────────────────────────────
        logger.info("🚀 Step 6/6: Publishing Top 5 post...")
        pub1 = publish_post(
            title=top5_post["title"],
            body_markdown=top5_post["body"],
            subtitle=top5_post["subtitle"],
        )
        result["top5"]["draft_id"] = pub1.get("draft_id")
        result["top5"]["published"] = pub1.get("published", False)
        result["top5"]["success"] = pub1.get("success", False)
        
        if pub1.get("url"):
            logger.info(f"   Top 5 URL: {pub1['url']}")
        
        # ── Step 6b: Publish Deep Dive (5min gap if live) ─────────────
        from config.settings import PUBLISH_MODE
        if PUBLISH_MODE == "live":
            logger.info("⏳ Waiting 5 minutes before publishing deep dive...")
            time.sleep(300)  # 5-minute gap between live posts
        else:
            time.sleep(2)
        
        logger.info("🚀 Publishing Deep Dive post...")
        pub2 = publish_post(
            title=deep_post["title"],
            body_markdown=deep_post["body"],
            subtitle=deep_post["subtitle"],
        )
        result["deep_dive"]["draft_id"] = pub2.get("draft_id")
        result["deep_dive"]["published"] = pub2.get("published", False)
        result["deep_dive"]["success"] = pub2.get("success", False)
        
        if pub2.get("url"):
            logger.info(f"   Deep Dive URL: {pub2['url']}")
        
        result["success"] = result["top5"]["success"] and result["deep_dive"]["success"]
    
    except Exception as e:
        result["error"] = str(e)
        logger.error(f"❌ Friday agent failed: {e}", exc_info=True)
    
    finally:
        result["duration_seconds"] = round(time.time() - start_time, 2)
        status = "✅ SUCCESS" if result["success"] else "❌ FAILED"
        logger.info(f"\n{status} — Friday agent completed in {result['duration_seconds']}s")
        logger.info("=" * 60)
    
    return result
