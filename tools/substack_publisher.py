"""
tools/substack_publisher.py

Publishes blog posts to Substack using the unofficial internal API.
Authentication is done strictly via the substack.sid and _substack_lli cookies.
"""
import time
import logging
import re
from typing import Optional, Dict
import requests

from config.settings import (
    SUBSTACK_SESSION_COOKIE,
    SUBSTACK_LLI_COOKIE,
    SUBSTACK_PUBLICATION_URL,
    PUBLISH_MODE,
)

logger = logging.getLogger(__name__)

# Extract domain and build clean endpoints
CLEAN_DOMAIN = SUBSTACK_PUBLICATION_URL.replace("https://", "").replace("http://", "").strip("/")
BASE_URL = f"https://{CLEAN_DOMAIN}"
DRAFTS_URL = f"{BASE_URL}/api/v1/drafts"
PUBLISH_URL = f"{BASE_URL}/api/v1/drafts/{{draft_id}}/publish"


def _get_headers() -> Dict[str, str]:
    """Build exact browser-match request headers."""
    # Ensure the cookie is URL-encoded exactly as the browser sends it
    raw_cookie = SUBSTACK_SESSION_COOKIE
    if raw_cookie.startswith("s:"):
        raw_cookie = raw_cookie.replace("s:", "s%3A").replace("/", "%2F")

    # We only use substack.sid (no connect.sid) to avoid parser conflicts
    cookie_str = f"substack.sid={raw_cookie}"
    if SUBSTACK_LLI_COOKIE:
        cookie_str += f"; _substack_lli={SUBSTACK_LLI_COOKIE}"

    return {
        "Cookie": cookie_str,
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": BASE_URL,
        "Referer": f"{BASE_URL}/publish", # Substack expects traffic to come from the publish dashboard
    }


def _markdown_to_substack_html(markdown_text: str) -> str:
    """Convert Markdown to basic HTML that Substack's editor understands."""
    text = markdown_text
    text = re.sub(r'^### (.+)$', r'<h3>\1</h3>', text, flags=re.MULTILINE)
    text = re.sub(r'^## (.+)$', r'<h2>\1</h2>', text, flags=re.MULTILINE)
    text = re.sub(r'^# (.+)$', r'<h1>\1</h1>', text, flags=re.MULTILINE)
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'\*(.+?)\*', r'<em>\1</em>', text)
    text = re.sub(r'_(.+?)_', r'<em>\1</em>', text)
    text = re.sub(r'^> (.+)$', r'<blockquote>\1</blockquote>', text, flags=re.MULTILINE)
    text = re.sub(r'```[\w]*\n(.*?)```', r'<pre><code>\1</code></pre>', text, flags=re.DOTALL)
    text = re.sub(r'`(.+?)`', r'<code>\1</code>', text)
    text = re.sub(r'^---+$', r'<hr>', text, flags=re.MULTILINE)
    text = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2">\1</a>', text)

    lines = text.split('\n')
    processed = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            processed.append('')
        elif stripped.startswith('<h') or stripped.startswith('<blockquote') or \
             stripped.startswith('<pre') or stripped.startswith('<hr'):
            processed.append(stripped)
        else:
            processed.append(f'<p>{stripped}</p>')
    return '\n'.join(processed)


def create_draft(title: str, body_markdown: str, subtitle: str = "") -> Optional[str]:
    body_html = _markdown_to_substack_html(body_markdown)
    payload = {
        "draft_title": title,
        "draft_subtitle": subtitle,
        "draft_body": body_html,
        "draft_bylines": [],
        "section_chosen": False,
        "type": "newsletter",
    }

    try:
        resp = requests.post(DRAFTS_URL, json=payload, headers=_get_headers(), timeout=30)
        if resp.status_code in (200, 201):
            draft_id = resp.json().get("id")
            logger.info(f"✅ Draft created: ID={draft_id}")
            return str(draft_id)
        else:
            logger.error(f"❌ Draft creation failed: HTTP {resp.status_code} - {resp.text[:200]}")
            return None
    except Exception as e:
        logger.error(f"❌ Draft exception: {e}")
        return None


def publish_draft(draft_id: str, send_email: bool = True) -> bool:
    url = PUBLISH_URL.format(draft_id=draft_id)
    payload = {"send_email": send_email, "share_automatically": True}
    try:
        resp = requests.post(url, json=payload, headers=_get_headers(), timeout=30)
        if resp.status_code in (200, 201):
            return True
        else:
            logger.error(f"❌ Publish failed: HTTP {resp.status_code}")
            return False
    except Exception as e:
        logger.error(f"❌ Publish exception: {e}")
        return False


def publish_post(title: str, body_markdown: str, subtitle: str = "") -> Dict:
    result = {"success": False, "draft_id": None, "published": False, "mode": PUBLISH_MODE, "url": None}
    draft_id = create_draft(title, body_markdown, subtitle)
    if not draft_id:
        return result

    result.update({"draft_id": draft_id, "success": True, "url": f"https://{CLEAN_DOMAIN}/publish/post/{draft_id}"})

    if PUBLISH_MODE == "live":
        time.sleep(2)
        if publish_draft(draft_id, send_email=True):
            result["published"] = True
    return result


def test_connection() -> bool:
    """Test Substack connection by directly accessing the drafts folder."""
    try:
        # If we can fetch the drafts list, we have full admin write-access
        resp = requests.get(DRAFTS_URL, headers=_get_headers(), timeout=10)

        if resp.status_code == 200:
            logger.info("✅ Substack authentication successful (Admin write-access confirmed)!")
            return True
        else:
            logger.warning(
                f"⚠️ Substack returned HTTP {resp.status_code}\n"
                f"Response text: {resp.text[:150]}"
            )
            return False
    except Exception as e:
        logger.error(f"❌ Substack connection test failed: {e}")
        return False
