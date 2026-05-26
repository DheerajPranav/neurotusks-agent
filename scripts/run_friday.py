"""
scripts/run_friday.py
Manually trigger the Friday Top5 + Deep Dive agent.

Usage:
    python scripts/run_friday.py
    python scripts/run_friday.py --live   # Override to publish live
    python scripts/run_friday.py --draft  # Force draft mode
"""
import sys
import os
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)

if "--live" in sys.argv:
    os.environ["PUBLISH_MODE"] = "live"
    print("⚠️  Override: PUBLISH_MODE=live — posts will be published to subscribers!")
elif "--draft" in sys.argv:
    os.environ["PUBLISH_MODE"] = "draft"
    print("📋 Override: PUBLISH_MODE=draft — posts will be saved as drafts")

from config.settings import validate_config, PUBLISH_MODE

print("\n🧠 NeuroTusks — Manual Friday Agent Run")
print(f"   Publish mode: {PUBLISH_MODE.upper()}")
print("-" * 50)

try:
    validate_config()
except EnvironmentError as e:
    print(f"\n❌ Config error: {e}")
    sys.exit(1)

from agents.friday_agent import run_friday_agent

result = run_friday_agent()

print("\n" + "=" * 50)
print("📊 RUN SUMMARY")
print("=" * 50)
print(f"Overall success:     {result['success']}")
print(f"Stories fetched:     {result['stories_fetched']}")
print()
print("📝 Top 5 Post:")
print(f"  Title:     {result['top5']['title']}")
print(f"  Draft ID:  {result['top5']['draft_id']}")
print(f"  Published: {result['top5']['published']}")
print(f"  Success:   {result['top5']['success']}")
print()
print("🔬 Deep Dive Post:")
print(f"  Topic:     {result['deep_dive']['topic']}")
print(f"  Title:     {result['deep_dive']['title']}")
print(f"  Draft ID:  {result['deep_dive']['draft_id']}")
print(f"  Published: {result['deep_dive']['published']}")
print(f"  Success:   {result['deep_dive']['success']}")
print()
print(f"Duration: {result['duration_seconds']}s")
if result.get("error"):
    print(f"Error:    {result['error']}")
print("=" * 50)
