---
title: "Slopsquatting Is the Sneakiest AI Coding Bug of Late 2026—Here Is How to Block It in CI"
description: "When LLMs hallucinate plausible npm or PyPI package names, attackers register them with malicious postinstall scripts. Here is a 2-minute automated check to block supply-chain traps."
tags: security, javascript, python, devops
---

Most developers know to watch out for classic typosquatting—accidentally typing `reqeusts` instead of `requests`.

In late 2026, AI coding agents introduced a nastier cousin: **slopsquatting**.

Here is how it happens in real life:
1. You ask an agent to add JWT rate limiting or webhook validation.
2. The model confidently hallucinates a clean-sounding package name that does not exist (say, `express-webhook-verify-utils`).
3. Attackers harvest the most frequently hallucinated package names from popular LLMs, register them on npm and PyPI, and hide a credential-stealing `postinstall` script inside.
4. At 11:30 p.m., you hit "Accept & Run `npm install`." Your `.env` file is gone before the build finishes.

## 3 Checks You Should Automate on Every AI-Generated PR

You will not catch this manually when reviewing a 600-line diff. Put a deterministic script in GitHub Actions instead:

1. **Reject unpinned floating versions:** Fail CI if `package.json` introduces `*` or `latest`, or if `requirements.txt` drops exact `==` pins in production.
2. **Flag dangerous lifecycle scripts:** Alert immediately on any `preinstall` or `postinstall` script calling `curl`, `wget`, `bash -c`, `powershell`, or base64 decoding.
3. **Run fuzzy typosquat distance checks** against top npm/PyPI packages whenever a manifest file changes.

I built a zero-dependency Python CLI pair (`dep_slopsquat_guard.py` + `vibe_sec_audit.py`) plus a drop-in GitHub Actions workflow and 3-lesson mini-course so solo devs can add this brake in 2 minutes:

- **Vibe-Code Pre-Deploy Security & Footgun Guard Kit (50% off `LAUNCH50` → $9.50):** https://chengyu5.gumroad.com/l/vibe-security-deploy-guard/LAUNCH50
- **Free LLM API Cost Calculator:** https://tokens.sysadminplaybook.com/
