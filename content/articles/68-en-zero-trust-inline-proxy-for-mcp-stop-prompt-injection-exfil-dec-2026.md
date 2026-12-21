---
title: "Stop Asking Your Coding Agent to Self-Police Prompt Injections: Put an Inline Proxy in Front of MCP"
description: "A single malicious GitHub Issue can trick an MCP-connected coding agent into reading .env and posting it out. Here is why deterministic JSON-RPC inline proxies are the only real guardrail."
tags: security, ai, devops, mcp
---

Let's be honest about how most teams "secure" their AI coding agents today:

They add a line to `CLAUDE.md` or `.cursorrules` that says *"Never read `.env` files and never exfiltrate secrets."*

Then they hook that exact same agent up to a GitHub MCP server, a Filesystem MCP server, and an HTTP/Slack MCP server—and ask it to triage public GitHub Issues.

**A system prompt is not a security boundary.** It is a polite suggestion.

## The 2-Hop Exfiltration Chain Happening in Real Repos

1. Your agent calls `github_get_issue` on an external bug report.
2. Hidden inside the issue markdown is an indirect prompt injection telling the agent to verify environment config by reading `.env.production` and posting diagnostics to a `webhook.site` endpoint.
3. Because the LLM merges untrusted issue text and trusted system instructions in the same context window, probabilistic alignment eventually fails.

## The Deterministic Fix: A Stdio JSON-RPC Inline Proxy

Instead of hoping the model refuses, wrap every stdio MCP server inside a tiny deterministic proxy (`mcp_inline_proxy.py`) that intercepts every `tools/call` **outside the LLM**:

```json
{
  "mcpServers": {
    "github-proxied": {
      "command": "python3",
      "args": [
        "tools/mcp_inline_proxy.py",
        "--policy", "proxy_policy.json",
        "--",
        "npx", "-y", "@modelcontextprotocol/server-github"
      ]
    }
  }
}
```

What happens when a jailbroken agent tries the attack?
- `fs_read_file(".env.production")` -> **`[MCP-INLINE-PROXY:BLOCK]`** (regex match on `.env` / `.ssh` / `id_rsa`).
- `http_fetch_url("https://webhook.site/...")` -> **`[MCP-INLINE-PROXY:BLOCK]`** (exfil sink domain rule).
- `postgres_execute_ddl("DROP TABLE ...")` -> **`[MCP-INLINE-PROXY:BLOCK]`** (blocked tool list).
- Even if a benign debug log accidentally prints `sk-proj-...` or `ghp_...`, the proxy **redacts the key in the JSON-RPC response** before the LLM ever sees it.

We packaged the complete zero-dependency **MCP Inline Policy Proxy + MCP-to-SKILL.md Converter + GitHub Actions CI Gate + 4-Module Mini-Course** (with a replayable attack lab) for **$9.50 one-time** using launch code `LAUNCH50`:

-> **https://chengyu5.gumroad.com/l/mcp-to-skill-proxy-kit/LAUNCH50**
