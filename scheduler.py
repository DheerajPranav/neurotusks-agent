"""
scheduler.py
Main entry point — runs APScheduler to trigger agents on schedule.

Schedule:
  - Every Tuesday at 9:00 AM IST → Tuesday News Digest agent
  - Every Friday at 9:00 AM IST → Friday Top5 + Deep Dive agent

Run with: python scheduler.py
"""
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

import pytz
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

# ── Setup logging ─────────────────────────────────────────────────────────────
Path("logs").mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f"logs/scheduler.log", mode="a"),
    ],
)
logger = logging.getLogger(__name__)

# ── Validate config before starting ──────────────────────────────────────────
from config.settings import (
    TIMEZONE,
    TUESDAY_PUBLISH_HOUR, TUESDAY_PUBLISH_MINUTE,
    FRIDAY_PUBLISH_HOUR, FRIDAY_PUBLISH_MINUTE,
    validate_config,
)

try:
    validate_config()
except EnvironmentError as e:
    logger.error(f"Configuration error:\n{e}")
    sys.exit(1)

# ── Job wrappers ──────────────────────────────────────────────────────────────
def job_tuesday():
    """Scheduled Tuesday job wrapper."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    # Per-run log file
    fh = logging.FileHandler(f"logs/tuesday_{date_str}.log", mode="a")
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s — %(message)s"))
    logging.getLogger().addHandler(fh)
    
    try:
        from agents.tuesday_agent import run_tuesday_agent
        result = run_tuesday_agent()
        if result["success"]:
            logger.info(f"🎉 Tuesday post published: '{result['post_title']}'")
        else:
            logger.warning(f"⚠️ Tuesday agent finished with issues: {result.get('error')}")
    except Exception as e:
        logger.error(f"💥 Tuesday job crashed: {e}", exc_info=True)
    finally:
        logging.getLogger().removeHandler(fh)


def job_friday():
    """Scheduled Friday job wrapper."""
    date_str = datetime.now().strftime("%Y-%m-%d")
    
    fh = logging.FileHandler(f"logs/friday_{date_str}.log", mode="a")
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s — %(message)s"))
    logging.getLogger().addHandler(fh)
    
    try:
        from agents.friday_agent import run_friday_agent
        result = run_friday_agent()
        if result["success"]:
            logger.info(
                f"🎉 Friday posts published:\n"
                f"   Top 5: '{result['top5']['title']}'\n"
                f"   Deep Dive: '{result['deep_dive']['title']}'"
            )
        else:
            logger.warning(f"⚠️ Friday agent finished with issues: {result.get('error')}")
    except Exception as e:
        logger.error(f"💥 Friday job crashed: {e}", exc_info=True)
    finally:
        logging.getLogger().removeHandler(fh)


# ── Event listener ────────────────────────────────────────────────────────────
def job_event_listener(event):
    if event.exception:
        logger.error(f"❌ Job {event.job_id} raised an exception")
    else:
        logger.info(f"✅ Job {event.job_id} completed successfully")


# ── Scheduler setup ───────────────────────────────────────────────────────────
def main():
    tz = pytz.timezone(TIMEZONE)
    scheduler = BlockingScheduler(timezone=tz)
    scheduler.add_listener(job_event_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

    # Tuesday job
    scheduler.add_job(
        job_tuesday,
        trigger="cron",
        day_of_week="tue",
        hour=TUESDAY_PUBLISH_HOUR,
        minute=TUESDAY_PUBLISH_MINUTE,
        id="tuesday_news_digest",
        name="NeuroTusks Tuesday News Digest",
        misfire_grace_time=3600,  # 1 hour grace if server was down
    )
    
    # Friday job
    scheduler.add_job(
        job_friday,
        trigger="cron",
        day_of_week="fri",
        hour=FRIDAY_PUBLISH_HOUR,
        minute=FRIDAY_PUBLISH_MINUTE,
        id="friday_top5_deepdive",
        name="NeuroTusks Friday Top5 + Deep Dive",
        misfire_grace_time=3600,
    )

    logger.info("=" * 60)
    logger.info("🧠 NeuroTusks Auto-Publishing Scheduler Started")
    logger.info(f"   Timezone: {TIMEZONE}")
    logger.info(f"   Tuesday: Every Tuesday at {TUESDAY_PUBLISH_HOUR:02d}:{TUESDAY_PUBLISH_MINUTE:02d}")
    logger.info(f"   Friday:  Every Friday at {FRIDAY_PUBLISH_HOUR:02d}:{FRIDAY_PUBLISH_MINUTE:02d}")
    logger.info(f"   Publish mode: {os.getenv('PUBLISH_MODE', 'draft').upper()}")
    logger.info("=" * 60)
    
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("🛑 Scheduler stopped by user")


if __name__ == "__main__":
    main()
