---
title: Your APM Says 200 OK While Your AI Agent Just Ran the Same RAG Query 14 Times
published: true
description: Traditional HTTP monitoring is blind to internal agent loops and silent token burn. Here is how to add lightweight OpenTelemetry GenAI trace-trees and RAG circuit breakers.
tags: ai, observability, python, devops
---

Last week I looked at a production dashboard for a simple support agent.

Every metric looked gorgeous:
- Uptime: `99.98%`
- Status code: `200 OK`
- Zero uncaught exceptions

Then I opened the LLM provider invoice. One single user session had burned `$0.92` on a question that should have cost half a cent.

When I finally dumped the internal trajectory, I laughed out loud (and cried a little). The agent didn't crash—it got stuck in **retrieval stutter**. It called `search_docs()` **14 times in a row**, slightly rephrasing the exact same query and getting back the exact same 3 vector chunks every single time, before politely answering the user with a `200 OK`.

## Traditional APM Only Sees the Front Door

Standard APM tools track the HTTP request coming in and the HTTP response going out. They have zero visibility into the 18 reasoning steps, tool retries, and duplicate RAG calls happening inside the box.

That's why "silent failures" are the #1 observability headache for AI engineers right now. An agent doesn't throw a `500 Internal Server Error` when it loops—it just quietly drains your credit card.

## 3 Guardrails You Can Ship This Afternoon

You don't need a massive enterprise observability stack to stop bleeding tokens:

1. **Emit OpenTelemetry GenAI / OpenInference Span Trees**: Wrap every `llm.call`, `rag.retrieve`, `tool.exec`, and `memory.write` in a parent `trace_id`. Even exporting OTLP-shaped JSONL locally lets you see the exact tree in seconds.
2. **Add a RAG Similarity Circuit Breaker**: Normalize every RAG query (strip stop-words, run Jaccard token similarity against previous queries in the same trace). If similarity crosses `0.72` twice, block the tool call and tell the model: *"You already searched this. Answer from existing chunks or ask the user to clarify."*
3. **Set Hard Per-Trace Budgets**: Cap `max_rag_calls`, `max_steps`, and `max_cost_usd` inside your tracer so a confused model hits a wall at `$0.10` instead of `$4.00`.

If you want to benchmark what those duplicate RAG loops actually cost across 19 current models (especially before Gemini Flash promo rates double on Jan 1, 2027), you can run the math free at [TokenCostLab](https://tokens.sysadminplaybook.com).

And if you want drop-in, zero-dependency Python modules for OTel GenAI tracing, RAG loop detection, and agent memory admission control (plus a 5-lesson practical guide), I packaged my exact setup into the [Agent Memory Guard & OpenTelemetry Trace Kit](https://chengyu5.gumroad.com/l/agent-memory-otel-kit).
