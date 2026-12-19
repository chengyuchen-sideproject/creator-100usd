---
title: "13 Days to Gemini 2x Flash Rates, 26 Days to the GPT-4o Shutdown: My Pre-Jan-2027 Repo Audit"
description: "Gemini 3.8 Flash doubles on Jan 1, Gemini 4 cache writes jump to 1.25x on Jan 12, and OpenAI shuts down gpt-4o/4.1 on Jan 14. Here is the exact 5-minute audit I ran across my side projects."
tags: ai, llm, devops, finops
---

I thought my side projects were clean until I ran a quick regex across my own GitHub repos this morning.

Turns out I still had `gpt-4o-mini` hardcoded in a nightly cron job, `gpt-4.1-mini` hiding inside an old GitHub Action, and `gemini-3.8-flash` powering a summarization script I forgot existed since August.

If you ship solo apps or maintain internal AI scripts, the first two weeks of January 2027 are quietly brutal:

- **Jan 1, 2027 (13 days away):** Google's introductory pricing for `gemini-3.8-flash` and `gemini-3.6-flash` expires. Input jumps from **$0.75 to $1.50/1M**, output jumps from **$3.75 to $7.50/1M**, and cache storage doubles from **$0.50 to $1.00/1M/hr**.
- **Jan 12, 2027 (24 days away):** Gemini 4 explicit Prompt Cache writes move to **1.25x base input** with a **5-minute minimum TTL** (in exchange for 95% off reads).
- **Jan 14, 2027 (26 days away):** OpenAI permanently shuts down **`gpt-4o`, `gpt-4o-mini`, `gpt-4.1`, `gpt-4.1-mini`, `tts-1`, and `tts-1-hd`**. Not "deprecated with a warning" — hard 404/410 production outages.

Oh, and if you were planning to retrain an old OpenAI fine-tune over the holidays: self-serve fine-tuning creation quietly closed on **Dec 15, 2026**.

## The sneaky part isn't the shutdown — it's the Jan 12 cache math

Everyone knows a 404 outage hurts. What catches people off guard is the new `1.25x` cache-write fee.

If you cache a 25,000-token system prompt on a low-traffic endpoint that only fires once every 10 minutes:

- Every call pays `1.25x` base input for a cold write PLUS 5 minutes of storage billing.
- Zero subsequent calls hit that cache before the 5-minute TTL expires.
- You end up paying **~30% more** than if you had never turned caching on.

Rule of thumb for 2027: **only enable explicit cache writes on routes averaging >= 2 hits inside a 5-minute window**, or batch worker jobs by shared prefix so they actually reuse the warm cache.

## What I'm migrating each legacy tier to

Don't blindly replace `gpt-4o-mini` with a flagship reasoning model unless you enjoy tripling your invoice:

- **`gpt-4o-mini` (classification / JSON extraction):** `gpt-6-luna` or `deepseek-v4-1-flash` (or off-peak DeepSeek V4 at 50% off for async jobs)
- **`gpt-4o` / `gpt-4.1` (app chat / tool calls):** `gpt-6-2-sol` or `claude-sonnet-5-5`
- **`gemini-3.8-flash` (high-volume cheap tasks):** `gemini-3-5-flash-lite`, `gpt-6-luna`, or 50% Batch APIs

Before flipping production traffic, capture 20 real payloads and validate JSON schema compliance + latency ratios — newer endpoints are way stricter on `additionalProperties` and love emitting 2x more output tokens unless you explicitly cap `max_tokens`.

## Quick free check (and the toolkit I packaged)

If you want to sanity-check what your post-Jan-1 bill looks like across 19 current models (with cache hit rates and 50% batch toggles), I keep a free zero-signup calculator updated here:

-> **https://tokens.sysadminplaybook.com/**

And because I got tired of grepping 14 repos by hand, I packaged my zero-dependency Python scanners (`sunset_repo_scanner.py` for Jan 1/12/14 deadlines + leaked trace keys, `cache_write_breakeven.py`, and `shadow_migrator.py`) plus a GitHub Actions PR gate and a 4-module migration playbook into one small ZIP ($19, or **$9.50 with code `LAUNCH50`**):

-> **https://chengyu5.gumroad.com/l/jan2027-llm-sunset-migrator/LAUNCH50**

Either way, grep your `.github/workflows/` and cron scripts before New Year's Eve. Future you holding a coffee on Jan 14 will appreciate it.
