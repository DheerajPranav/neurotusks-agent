# NeuroTusks Agent — Architecture

Automated multi-agent system that publishes **2 blogs per week** to [neurotusks.substack.com](https://neurotusks.substack.com) — completely hands-free.

## Publishing schedule


| Day         | Blog                             | Content strategy                                                                     |
| ----------- | -------------------------------- | ------------------------------------------------------------------------------------ |
| **Tuesday** | Weekly AI News Digest            | Top 5–7 AI & tech news stories from the past week, curated and written with analysis |
| **Friday**  | Top 5 Things to Know + Deep Dive | Trending topics roundup **plus** one detailed deep-dive on an AI or software concept |


---

## High-level architecture

```mermaid
flowchart TB
    subgraph triggers["Entry points"]
        SCH["scheduler.py<br/>APScheduler cron"]
        RT["scripts/run_tuesday.py"]
        RF["scripts/run_friday.py"]
        GHA[".github/workflows/publish.yml<br/>GitHub Actions cron"]
        TEST["scripts/test_publish.py"]
    end

    subgraph config["config/"]
        SET["settings.py<br/>.env, schedule, API keys"]
        PRM["prompts.py<br/>LLM prompt templates"]
    end

    subgraph agents["agents/"]
        TUE["tuesday_agent.py<br/>Weekly news digest"]
        FRI["friday_agent.py<br/>Top 5 + deep dive"]
        WR["writer_agent.py<br/>Blog generation"]
    end

    subgraph tools["tools/"]
        NF["news_fetcher.py<br/>NewsAPI + RSS"]
        TS["topic_selector.py<br/>Trending + deep-dive pick"]
        SP["substack_publisher.py<br/>Draft + publish"]
    end

    subgraph external["External services"]
        NEWSAPI["NewsAPI"]
        RSS["RSS feeds<br/>TechCrunch, Verge, etc."]
        GROQ["Groq API<br/>llama-3.3-70b"]
        SUB["Substack<br/>neurotusks.substack.com"]
    end

    subgraph output["Output"]
        LOGS["logs/<br/>scheduler, tuesday_*, friday_*"]
        POSTS["Substack posts<br/>draft or live"]
    end

    SCH --> TUE
    SCH --> FRI
    RT --> TUE
    RF --> FRI
    GHA --> RT
    GHA --> RF

    SET --> SCH
    SET --> TUE
    SET --> FRI
    SET --> NF
    SET --> SP
    PRM --> WR
    PRM --> TS

    TUE --> NF
    TUE --> WR
    TUE --> SP

    FRI --> NF
    FRI --> TS
    FRI --> WR
    FRI --> SP

    NF --> NEWSAPI
    NF --> RSS
    WR --> GROQ
    TS --> GROQ
    SP --> SUB

    TUE --> LOGS
    FRI --> LOGS
    SCH --> LOGS
    SP --> POSTS
```



---

## Tuesday agent flow (1 post)

```mermaid
sequenceDiagram
    participant Trigger as Scheduler / Script
    participant Tue as tuesday_agent
    participant News as news_fetcher
    participant Writer as writer_agent
    participant Groq as Groq API
    participant Sub as substack_publisher
    participant SS as Substack

    Trigger->>Tue: run_tuesday_agent()
    Tue->>News: fetch_all_news(7 days)
    News-->>Tue: deduplicated stories
    Tue->>News: format_stories_for_prompt(top N)
    Tue->>Writer: write_tuesday_digest()
    Writer->>Groq: chat completion + TUESDAY_DIGEST_PROMPT
    Groq-->>Writer: markdown blog
    Writer-->>Tue: {title, subtitle, body}
    Tue->>Sub: publish_post()
    Sub->>SS: POST /api/v1/drafts
    alt PUBLISH_MODE=live
        Sub->>SS: POST /drafts/{id}/publish
    end
    Sub-->>Tue: {success, draft_id, url}
```



### Steps

1. **Fetch news** — `news_fetcher.fetch_all_news(days_back=7)` aggregates NewsAPI queries and curated RSS feeds, deduplicated by title.
2. **Format stories** — `format_stories_for_prompt()` selects the top N stories for the prompt.
3. **Write post** — `writer_agent.write_tuesday_digest()` calls Groq with `TUESDAY_DIGEST_PROMPT`.
4. **Publish** — `substack_publisher.publish_post()` creates a draft; publishes live if `PUBLISH_MODE=live`.

---

## Friday agent flow (2 posts)

```mermaid
sequenceDiagram
    participant Trigger as Scheduler / Script
    participant Fri as friday_agent
    participant News as news_fetcher
    participant Topics as topic_selector
    participant Writer as writer_agent
    participant Groq as Groq API
    participant Sub as substack_publisher

    Trigger->>Fri: run_friday_agent()
    Fri->>News: fetch_all_news(7 days)
    News-->>Fri: headlines
    Fri->>Topics: extract_trending_topics()
    Topics->>Groq: TRENDING_TOPICS_PROMPT
    Groq-->>Topics: 7 topics JSON
    Fri->>Topics: select_deep_dive_topic()
    Topics->>Groq: TOPIC_SELECTOR_PROMPT
    Groq-->>Topics: {topic, reason, angle}
    Fri->>Writer: write_friday_top5()
    Writer->>Groq: FRIDAY_TOP5_PROMPT
    Fri->>Writer: write_friday_deep_dive()
    Writer->>Groq: FRIDAY_DEEP_DIVE_PROMPT
    Fri->>Sub: publish_post() — Top 5
    Note over Fri,Sub: 5 min gap if live mode
    Fri->>Sub: publish_post() — Deep dive
```



### Steps

1. **Fetch news** — same aggregation as Tuesday.
2. **Extract trending topics** — `topic_selector.extract_trending_topics()` returns up to 7 topics as JSON.
3. **Select deep-dive topic** — `topic_selector.select_deep_dive_topic()` picks one meaty concept with reason and angle.
4. **Write Top 5 post** — `writer_agent.write_friday_top5()`.
5. **Write deep dive** — `writer_agent.write_friday_deep_dive()`.
6. **Publish both** — Top 5 first, then deep dive after a 5-minute gap in live mode (2 seconds in draft mode).

---

## Module dependency map

```mermaid
graph LR
    subgraph core
        scheduler.py
        tuesday_agent.py
        friday_agent.py
    end

    subgraph shared
        writer_agent.py
        news_fetcher.py
        topic_selector.py
        substack_publisher.py
        settings.py
        prompts.py
    end

    scheduler.py --> tuesday_agent.py
    scheduler.py --> friday_agent.py
    scheduler.py --> settings.py

    tuesday_agent.py --> news_fetcher.py
    tuesday_agent.py --> writer_agent.py
    tuesday_agent.py --> substack_publisher.py

    friday_agent.py --> news_fetcher.py
    friday_agent.py --> topic_selector.py
    friday_agent.py --> writer_agent.py
    friday_agent.py --> substack_publisher.py

    writer_agent.py --> settings.py
    writer_agent.py --> prompts.py

    topic_selector.py --> settings.py
    topic_selector.py --> prompts.py

    news_fetcher.py --> settings.py
    substack_publisher.py --> settings.py
```



---

## Directory layout

```
neurotusks-agent/
├── agents/
│   ├── tuesday_agent.py       # News digest agent (runs every Tuesday 9am)
│   ├── friday_agent.py        # Top5 + Deep Dive agent (runs every Friday 9am)
│   └── writer_agent.py        # Groq-powered blog writer
├── tools/
│   ├── substack_publisher.py  # Publishes to Substack via unofficial API
│   ├── news_fetcher.py        # Fetches news via NewsAPI / RSS
│   └── topic_selector.py      # Selects trending topics intelligently
├── config/
│   ├── settings.py            # Central config (loaded from .env)
│   └── prompts.py             # All system & user prompts for Groq
├── scripts/
│   ├── run_tuesday.py         # Manual trigger: Tuesday agent
│   ├── run_friday.py          # Manual trigger: Friday agent
│   └── test_publish.py        # Test connections (doesn't publish live)
├── logs/                      # Auto-generated run logs
├── scheduler.py               # Main cron scheduler (entry point)
├── .github/workflows/
│   └── publish.yml            # GitHub Actions scheduled runs
└── docs/
    └── architecture.md        # This file
```

---

## Triggers and deployment


| Trigger        | When                  | What runs                          |
| -------------- | --------------------- | ---------------------------------- |
| `scheduler.py` | Tue & Fri 9:00 AM IST | Cron via APScheduler               |
| GitHub Actions | Tue & Fri 3:30 AM UTC | `run_tuesday.py` / `run_friday.py` |
| Manual scripts | On demand             | Same agents, optional `--live`     |


---

## Key design decisions

1. **Two orchestrators** — `tuesday_agent` and `friday_agent` own the end-to-end pipeline; tools are stateless helpers.
2. **Single LLM provider** — Groq (`llama-3.3-70b-versatile`) powers writing (`writer_agent`) and topic selection (`topic_selector`).
3. **News ingestion** — NewsAPI queries + curated RSS feeds, deduplicated by title.
4. **Publishing** — Substack's unofficial internal API via session cookies; `PUBLISH_MODE` controls draft vs live.
5. **Config split** — `settings.py` for env/runtime; `prompts.py` for content style and templates.

---

## External dependencies


| Service      | Used by                          | Purpose                              |
| ------------ | -------------------------------- | ------------------------------------ |
| NewsAPI      | `news_fetcher`                   | Query-based article search           |
| RSS feeds    | `news_fetcher`                   | TechCrunch, Verge, VentureBeat, etc. |
| Groq API     | `writer_agent`, `topic_selector` | Blog writing and topic selection     |
| Substack API | `substack_publisher`             | Draft creation and publishing        |


---

## Configuration

All runtime settings load from `.env` via `config/settings.py`:

- `GROQ_API_KEY` — LLM access
- `NEWS_API_KEY` — NewsAPI access
- `SUBSTACK_SESSION_COOKIE`, `SUBSTACK_LLI_COOKIE` — Substack auth
- `PUBLISH_MODE` — `draft` or `live`
- `TIMEZONE`, `TUESDAY_PUBLISH_`*, `FRIDAY_PUBLISH_*` — scheduler timing
- `NEWS_STORIES_COUNT`, `*_WORD_COUNT` — content targets

Prompt templates and writing persona live in `config/prompts.py`.