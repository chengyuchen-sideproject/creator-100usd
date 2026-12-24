---
title: "Running 3 Coding Agents in Parallel Broke My Repo (and Burned $40): Fix It With Git Worktree Locks"
description: "Why running multiple Claude Code, OpenCode, or Cursor agents in one working tree causes silent file overwrites and runaway token bills—and the boring git worktree + ownership lock setup that fixes it."
tags: ai, git, productivity, devops
---

Last week I tried the hottest late-2026 workflow everyone on Hacker News and Reddit is bragging about: spinning up 3 coding agents at once so they build features in parallel while I drink coffee.

Twenty minutes later, here is what actually happened:

- Agent 1 refactored `src/auth.ts` and ran tests.
- Agent 2 touched `src/auth.ts` three minutes later to add a helper, wiping out Agent 1's diff.
- Agent 1 saw its tests suddenly fail, panicked, and entered a 19-turn retry loop trying to "fix" code it didn't realize another agent had just overwritten.
- My API meter went up $38 before I even finished my sandwich.

Multi-agent coding isn't broken. Running multiple agents inside **one shared working directory with zero file ownership boundaries** is broken.

Here is the boring 3-part fix that finally made parallel agents safe (and cheap) on my machine.

## 1. One Agent = One `git worktree` (Never Share a Working Dir)

Stop letting two terminal agents share the same checkout. Git already solved isolated parallel checkouts a decade ago with `git worktree`:

```bash
git worktree add ../wt-agent-auth -b agent/auth-cleanup
git worktree add ../wt-agent-ui -b agent/ui-table
git worktree add ../wt-agent-tests -b agent/test-coverage
```

Now every agent gets its own directory, its own index, and its own branch. They literally cannot stomp on each other's uncommitted edits.

## 2. Declare Path Ownership Before You Hit Enter

Worktrees prevent live overwrites, but they don't stop two agents from editing the same file on separate branches and dumping a 600-line merge conflict in your lap.

Before spawning parallel agents, write a tiny `ownership.json` lock file:

```json
{
  "agent-auth": ["src/auth/**", "tests/auth/**"],
  "agent-ui": ["src/components/**", "src/styles/**"],
  "agent-docs": ["docs/**", "README.md"]
}
```

Then run a 30-line Python pre-merge check (and a GitHub Actions gate) that compares `git diff --name-only main...HEAD` against each agent's allowed globs. If `agent-ui` got "helpful" and touched `src/auth/session.ts`, the check fails immediately before you waste an hour reviewing a poisoned PR.

## 3. Put a Per-Agent Dollar & Turn Circuit Breaker on the Loop

When you run 4 agents concurrently, a single stuck retry loop multiplies your burn rate by 4x.

Give every agent run two hard ceilings:
- **Max turns per task:** `12` (if it hasn't fixed the error by turn 12, it's hallucinating—stop it).
- **Max spend per worktree:** `$2.50` for routine tasks, `$6.00` for deep refactors.

Check the spend log automatically between runs and kill any worker that crosses the cap.

## Want the Ready-to-Run Scripts + Mini-Course?

I packaged the exact zero-dependency Python worktree orchestrator, ownership lock verifier, per-agent budget circuit breaker, GitHub Actions merge gate, and a 3-lesson hands-on mini-course into one small kit (**Multi-Agent Git Worktree & Concurrency Guard Kit**).

Grab it with 50% off launch code `LAUNCH50` (or check out the free LLM cost calculator at [TokenCostLab](https://tokens.sysadminplaybook.com/)):

-> **https://chengyu5.gumroad.com/l/multi-agent-worktree-guard/LAUNCH50**
