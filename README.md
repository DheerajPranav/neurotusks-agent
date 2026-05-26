# 🧠 NeuroTusks Substack Auto-Publishing Agent

Automated multi-agent system that publishes **2 blogs per week** to [neurotusks.substack.com](https://neurotusks.substack.com) — completely hands-free.

---

## 📅 Publishing Schedule

| Day | Blog | Content Strategy |
|-----|------|-----------------|
| **Tuesday** | 📰 *Weekly AI News Digest* | Top 5–7 AI & tech news stories from the past week, curated and written with analysis |
| **Friday** | 🔥 *Top 5 Things to Know This Week* + 🤖 *Deep Dive (AI/Software)* | Trending topics roundup **+** one detailed deep-dive on an AI or software concept |

---

## 🏗️ Architecture

```
neurotusks-agent/
├── agents/
│   ├── tuesday_agent.py       # News digest agent (runs every Tuesday 9am)
│   ├── friday_agent.py        # Top5 + Deep Dive agent (runs every Friday 9am)
│   ├── research_agent.py      # Web research + news gathering tool
│   └── writer_agent.py        # Claude-powered blog writer
├── tools/
│   ├── substack_publisher.py  # Publishes to Substack via unofficial API
│   ├── news_fetcher.py        # Fetches news via NewsAPI / RSS / web search
│   └── topic_selector.py      # Selects trending topics intelligently
├── config/
│   ├── settings.py            # Central config (loaded from .env)
│   └── prompts.py             # All system & user prompts for Claude
├── scripts/
│   ├── run_tuesday.py         # Manual trigger: Tuesday agent
│   ├── run_friday.py          # Manual trigger: Friday agent
│   └── test_publish.py        # Test a draft post (doesn't publish live)
├── logs/                      # Auto-generated run logs
├── scheduler.py               # Main cron scheduler (entry point)
├── requirements.txt
├── .env.example
└── README.md
```

---

## ⚙️ Setup Guide (Step-by-Step)

### Step 1: Clone & Install

```bash
git clone <your-repo>
cd neurotusks-agent
pip install -r requirements.txt
```

### Step 2: Get Your API Keys

#### 🔑 Anthropic API Key (Claude)
1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Click **API Keys** → **Create Key**
3. Copy the key → paste in `.env` as `ANTHROPIC_API_KEY`

#### 📰 NewsAPI Key (Free tier: 100 requests/day)
1. Go to [newsapi.org](https://newsapi.org) → Sign up free
2. Copy your API key → paste in `.env` as `NEWS_API_KEY`

#### 🔐 Substack Session Cookie (`connect.sid`)
This is how you authenticate with Substack (no official API exists):
1. Open [substack.com](https://substack.com) in Chrome
2. Log in to your account (`neurotusks.substack.com`)
3. Press **F12** → go to **Application** tab → **Cookies** → `https://substack.com`
4. Find the cookie named `connect.sid`
5. Copy its **Value** → paste in `.env` as `SUBSTACK_SESSION_COOKIE`

> ⚠️ **Security note**: This cookie is like a password. Keep it secret. It stays valid for months unless you log out of Substack.

### Step 3: Configure Environment

```bash
cp .env.example .env
# Edit .env with your keys
```

Your `.env` should look like:
```
ANTHROPIC_API_KEY=sk-ant-...
NEWS_API_KEY=your_newsapi_key
SUBSTACK_SESSION_COOKIE=s%3A...your_connect_sid_value...
SUBSTACK_PUBLICATION_URL=neurotusks.substack.com
SUBSTACK_EMAIL=your@email.com
PUBLISH_MODE=draft        # Set to "live" when ready to auto-publish
```

### Step 4: Test the Setup

```bash
# Test all connections
python scripts/test_publish.py

# Run Tuesday agent manually (creates a draft, won't publish if PUBLISH_MODE=draft)
python scripts/run_tuesday.py

# Run Friday agent manually
python scripts/run_friday.py
```

### Step 5: Start the Scheduler

```bash
# Run in foreground (for testing)
python scheduler.py

# Run as background service (Linux/Mac)
nohup python scheduler.py > logs/scheduler.log 2>&1 &

# Or use a process manager like PM2
pm2 start scheduler.py --interpreter python3 --name neurotusks-agent
```

---

## ☁️ Cloud Deployment (Recommended)

For 24/7 operation, deploy to a cloud server:

### Option A: Railway (Easiest — Free tier available)
1. Push code to GitHub
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Add environment variables in Railway dashboard
4. Done — Railway keeps it running 24/7

### Option B: AWS EC2 / DigitalOcean Droplet
```bash
# On your server
git clone <repo>
pip install -r requirements.txt
cp .env.example .env && nano .env   # Fill in your keys
# Add to crontab for auto-restart on reboot:
crontab -e
# Add: @reboot cd /path/to/neurotusks-agent && nohup python scheduler.py &
```

### Option C: GitHub Actions (Free — runs on schedule)
- See `.github/workflows/publish.yml` if you want to use GitHub Actions as your scheduler

---

## 📝 How the Agents Work

### Tuesday Agent — News Digest
1. Fetches top AI/tech/software news from the past 7 days via NewsAPI + web search
2. Filters and ranks stories by relevance and impact
3. Sends curated stories to Claude with a writing prompt
4. Claude writes a polished blog post with intro, story breakdowns, and analysis
5. Post is published to Substack (draft or live based on `PUBLISH_MODE`)

### Friday Agent — Top 5 + Deep Dive
**Blog 1: Top 5 This Week**
1. Identifies 5 trending topics in AI/tech from the week
2. Claude writes a punchy, opinionated roundup post

**Blog 2: AI/Software Deep Dive**
1. Picks one meaty concept from AI or software engineering
2. Claude writes a detailed explainer post (1500–2500 words)
3. Both posts published with a 5-minute gap

---

## 🛠️ Customization

Edit `config/prompts.py` to change:
- Blog tone, style, length
- Topic focus areas
- Writing persona

Edit `config/settings.py` to change:
- Publish times (default: Tue/Fri at 9am IST)
- Number of news stories to include
- Word count targets

---

## 🔍 Monitoring & Logs

All runs are logged to `logs/`:
```
logs/tuesday_2026-03-31.log
logs/friday_2026-04-04.log
logs/scheduler.log
```

Each log includes:
- Topics selected
- Claude's response time
- Whether publish succeeded or failed
- Links to published posts

---

## ❓ Troubleshooting

| Problem | Solution |
|---------|----------|
| `401 Unauthorized` on Substack | Your `connect.sid` cookie expired — refresh it from browser |
| `NewsAPI rate limit` | Free tier is 100 req/day — the agent uses ~5/run, should be fine |
| Claude API error | Check your `ANTHROPIC_API_KEY` is valid and has credits |
| Post published as draft | Change `PUBLISH_MODE=live` in `.env` |
| Scheduler not running on time | Make sure your server timezone matches `TIMEZONE` in `.env` |

---

## 📌 Notes
- Substack has **no official public API**. This agent uses the reverse-engineered internal API via your session cookie.
- Always test with `PUBLISH_MODE=draft` first before going live.
- The agent respects a **1 request/second** rate limit when calling Substack's API.
- Built for [NeuroTusks](https://neurotusks.substack.com) by Dheeraj Pranav.
