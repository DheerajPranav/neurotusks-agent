"""
scripts/test_publish.py
Test all connections before going live.
Checks: Groq API (free LLM), NewsAPI, RSS, Substack session.

Usage:
    python scripts/test_publish.py           # Connection tests only
    python scripts/test_publish.py --draft   # Also create a test draft post
"""
import sys
import os
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

from dotenv import load_dotenv
load_dotenv()

print("\n" + "=" * 55)
print("🧪 NeuroTusks Agent — Connection & Config Test")
print("=" * 55)

all_ok = True

# ── 1. Check .env file ────────────────────────────────────────
print("\n📋 Checking .env configuration...")
from config.settings import (
    GROQ_API_KEY,
    NEWS_API_KEY,
    SUBSTACK_SESSION_COOKIE,
    SUBSTACK_EMAIL,
    SUBSTACK_PUBLICATION_URL,
    PUBLISH_MODE,
)

checks = {
    "GROQ_API_KEY":             bool(GROQ_API_KEY and GROQ_API_KEY != "gsk_YOUR_GROQ_KEY_HERE"),
    "NEWS_API_KEY":             bool(NEWS_API_KEY and NEWS_API_KEY != "YOUR_NEWSAPI_KEY_HERE"),
    "SUBSTACK_SESSION_COOKIE":  bool(SUBSTACK_SESSION_COOKIE and "YOUR_CONNECT_SID" not in SUBSTACK_SESSION_COOKIE),
    "SUBSTACK_EMAIL":           bool(SUBSTACK_EMAIL and "@" in SUBSTACK_EMAIL),
    "SUBSTACK_PUBLICATION_URL": bool(SUBSTACK_PUBLICATION_URL),
}

for key, ok in checks.items():
    status = "✅" if ok else "❌"
    print(f"  {status} {key}")
    if not ok:
        all_ok = False

# ── 2. Test Groq API ──────────────────────────────────────────
print("\n🤖 Testing Groq API (free LLM)...")
try:
    from groq import Groq
    groq_client = Groq(api_key=GROQ_API_KEY)
    resp = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=30,
        messages=[{"role": "user", "content": "Say exactly: NeuroTusks agent online"}],
    )
    reply = resp.choices[0].message.content.strip()
    print(f"  ✅ Groq responded: {reply}")
except Exception as e:
    print(f"  ❌ Groq API failed: {e}")
    print("  Hint: Get a free key at console.groq.com → API Keys")
    all_ok = False

# ── 3. Test NewsAPI ───────────────────────────────────────────
print("\n📰 Testing NewsAPI...")
try:
    import requests
    resp = requests.get(
        "https://newsapi.org/v2/top-headlines",
        params={"category": "technology", "pageSize": 1, "apiKey": NEWS_API_KEY},
        timeout=10,
    )
    if resp.status_code == 200:
        total = resp.json().get("totalResults", 0)
        print(f"  ✅ NewsAPI OK — {total} tech headlines available")
    elif resp.status_code == 401:
        print("  ❌ NewsAPI: Invalid API key (401)")
        all_ok = False
    elif resp.status_code == 429:
        print("  ⚠️  NewsAPI: Rate limited — key is valid but quota hit")
    else:
        print(f"  ⚠️  NewsAPI: HTTP {resp.status_code}")
except Exception as e:
    print(f"  ❌ NewsAPI failed: {e}")
    all_ok = False

# ── 4. Test RSS Feed ──────────────────────────────────────────
print("\n📡 Testing RSS feed (TechCrunch AI)...")
try:
    from tools.news_fetcher import fetch_rss_feed
    items = fetch_rss_feed("https://techcrunch.com/category/artificial-intelligence/feed/", max_items=2)
    if items:
        print(f"  ✅ RSS OK — fetched {len(items)} items. First: '{items[0]['title'][:60]}...'")
    else:
        print("  ⚠️  RSS returned 0 items (may be a network issue)")
except Exception as e:
    print(f"  ❌ RSS fetch failed: {e}")

# ── 5. Test Substack Connection ───────────────────────────────
print("\n📬 Testing Substack connection...")
if not SUBSTACK_SESSION_COOKIE or "YOUR_CONNECT_SID" in SUBSTACK_SESSION_COOKIE:
    print("  ❌ SUBSTACK_SESSION_COOKIE not set in .env")
    print("  Hint: Chrome → substack.com → F12 → Application → Cookies → connect.sid")
    all_ok = False
else:
    try:
        from tools.substack_publisher import test_connection
        ok = test_connection()
        if not ok:
            print("  ⚠️  Substack returned 403 — your connect.sid cookie may be expired or wrong")
            print("  Fix: Log out and back into substack.com in Chrome, then get a fresh connect.sid")
            all_ok = False
    except Exception as e:
        print(f"  ❌ Substack test failed: {e}")
        all_ok = False

# ── 6. Optional: Create a test draft ─────────────────────────
if "--draft" in sys.argv and all_ok:
    print("\n📝 Creating test draft on Substack...")
    try:
        from tools.substack_publisher import publish_post
        result = publish_post(
            title="🧪 [TEST] NeuroTusks Agent Test Post",
            body_markdown="## Test\n\nThis is a test post. Safe to delete.",
            subtitle="Automated test — safe to delete",
        )
        if result["success"]:
            print(f"  ✅ Test draft created! Draft ID: {result['draft_id']}")
            print(f"  Check drafts at: https://{SUBSTACK_PUBLICATION_URL}/publish/posts")
        else:
            print("  ❌ Draft creation failed")
            all_ok = False
    except Exception as e:
        print(f"  ❌ Test draft failed: {e}")
        all_ok = False

# ── Summary ───────────────────────────────────────────────────
print("\n" + "=" * 55)
if all_ok:
    print("🎉 ALL CHECKS PASSED — Agent is ready to run!")
    print("\nNext steps:")
    print("  1. Set PUBLISH_MODE=live in .env when ready to go live")
    print("  2. Run: python scheduler.py")
    print("\nOr trigger manually:")
    print("  python scripts/run_tuesday.py")
    print("  python scripts/run_friday.py")
else:
    print("❌ SOME CHECKS FAILED — Fix the issues above before running the scheduler")
print("=" * 55 + "\n")

sys.exit(0 if all_ok else 1)
