"""
scripts/run_tuesday.py
Manually trigger the Tuesday news digest agent.

Usage:
    python scripts/run_tuesday.py
    python scripts/run_tuesday.py --live   # Override to publish live
"""
import sys
import os
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Setup logging for manual run
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)

# Handle --live flag
if "--live" in sys.argv:
    os.environ["PUBLISH_MODE"] = "live"
    print("⚠️  Override: PUBLISH_MODE=live — post will be published to subscribers!")
elif "--draft" in sys.argv:
    os.environ["PUBLISH_MODE"] = "draft"
    print("📋 Override: PUBLISH_MODE=draft — post will be saved as draft")

from config.settings import validate_config, PUBLISH_MODE

print("\n🧠 NeuroTusks — Manual Tuesday Agent Run")
print(f"   Publish mode: {PUBLISH_MODE.upper()}")
print("-" * 50)

try:
    validate_config()
except EnvironmentError as e:
    print(f"\n❌ Config error: {e}")
    sys.exit(1)

from agents.tuesday_agent import run_tuesday_agent

result = run_tuesday_agent()

print("\n" + "=" * 50)
print("📊 RUN SUMMARY")
print("=" * 50)
print(f"Success:        {result['success']}")
print(f"Stories fetched:{result['stories_fetched']}")
print(f"Post title:     {result['post_title']}")
print(f"Draft ID:       {result['draft_id']}")
print(f"Published live: {result['published']}")
print(f"Duration:       {result['duration_seconds']}s")
if result.get("error"):
    print(f"Error:          {result['error']}")
print("=" * 50)
