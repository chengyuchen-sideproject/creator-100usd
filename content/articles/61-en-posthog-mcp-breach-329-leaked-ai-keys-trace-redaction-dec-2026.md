---
title: "The PostHog MCP Breach Stolen-Key Lesson: Stop Logging Plaintext AI Keys in LLM Traces"
description: "An attacker chained an MCP server bug to scrape 14 days of AI traces and steal 329 OpenAI, Anthropic, and Google keys. Here is the 15-line Python redaction middleware every solo dev needs."
tags: security, ai, python, devops
---

The most uncomfortable security postmortem of December 2026 wasn't some exotic zero-day kernel exploit.

In early December, an attacker chained a vulnerability in PostHog's MCP server with a legacy endpoint bug, got read access to 14 days of internal query logs and AI traces, and walked away with **329 live third-party AI provider keys** — OpenAI, Anthropic, Google, Groq, OpenRouter, xAI.

Not from a vaulted secrets database.

From **plaintext prompts, chat debugging sessions, and trace logs** where developers and users casually pasted live API keys while debugging.

Be honest for three seconds: have you ever pasted a failing `curl` command (with `Authorization: Bearer sk-...` still in it) or a `.env` snippet into an AI coding tool, playground, or MCP-connected agent?

Me too. And if your app forwards raw prompts to an observability vendor, Langfuse/OTel collector, or MCP server, those keys sit in searchable plaintext logs for weeks.

## Why "our observability dashboard masks secrets" isn't enough

Redacting secrets in the UI layer is security theater. If an attacker reads the underlying log store or trace export, the raw string is still sitting there.

You have to strip credentials **at the producer** — inside your app, *before* the prompt or tool output is ever serialized to logs, OTel spans, or MCP responses.

## The 15-line zero-dependency Python trace redactor

Drop this straight in front of your logger, trace exporter, and MCP tool wrapper:

```python
import re

SECRET_PATTERNS = [
    re.compile(r"\bsk-(?!or-v1-|ant-)(?:proj-|svcacct-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bsk-or-v1-[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxai-[A-Za-z0-9]{20,}\b"),
    re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._-]+"),
]

def redact_trace_text(text: str) -> str:
    cleaned = text
    for pat in SECRET_PATTERNS:
        cleaned = pat.sub("[REDACTED_API_KEY]", cleaned)
    return cleaned
```

Zero external libraries. Takes 0.1ms per payload. Catches OpenAI, Anthropic, Google AI, Groq, OpenRouter, xAI, and raw Bearer headers before they ever hit disk or leave your VPC.

## 3 quick checks to run today

1. **Audit committed `.jsonl` trace fixtures and logs** — developers accidentally commit sample agent traces with live keys all the time.
2. **Keep MCP servers read-only & scoped** — "USB-C for AI" shouldn't have blanket SQL access to tables containing session logs or billing metadata.
3. **Add a CI secret-and-model gate** — fail PRs automatically if anyone commits a plaintext AI key or a retiring Jan 14 `gpt-4o`/`gpt-4.1` model string.

I wired this exact trace-secret scanner into my zero-dep **Jan 2027 LLM Sunset & Cliff Migration Kit** (alongside the Jan 1 Gemini 2x cliff auditor, Jan 12 cache break-even calculator, and 4-module mini-course — currently **$9.50 with code `LAUNCH50`**):

-> **https://chengyu5.gumroad.com/l/jan2027-llm-sunset-migrator/LAUNCH50**

Or if you just want the free $0 LLM FinOps cheat sheet + open-source trace loop scanner first, grab it here:

-> **https://chengyu5.gumroad.com/l/llm-agent-finops-free-starter**

Rotate any key you've ever pasted into a chat box. Seriously.
