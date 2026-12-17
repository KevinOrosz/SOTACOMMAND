---
title: FAQ
nav_order: 6
description: "Answers on setup help, models, harnesses, the stable rule, re-running evals, network use, updates and contributing."
---

# FAQ

## Can someone set this up for me?

Open the clone in a file-aware assistant and type `WIZARD`. Review its plan before it writes to your project. The [quickstart](quickstart.md) and [harness guide](harnesses.md) cover a manual install.

<!-- cta -->

## Do I need a particular model?

No. Roles declare the capability tier they need (low, mid or high) instead of naming a model. In Claude Code, the role agents run on whatever model your session uses. Eval runs are the one place a model is pinned, so that scores stay comparable over time; CI sets it through repository variables, and no model name is written in any file.

## Which harnesses does it support?

Claude Code, Codex, GitHub Copilot, Cursor, Gemini CLI and Hermes Agent, plus any chat assistant or agent wrapper through one flat prompt file. The Claude Code plugin includes tool limits, hooks and worktrees. Elsewhere, check the host permissions and treat instructions as guidance. [Harnesses](harnesses.md) has the setup for each.

## What does "stable" mean for a skill?

A stable skill has a with-skill score of at least 0.80 and a Δ of at least +0.20 against no skill, over 3 or more runs per arm. Experimental skills load but haven't proven themselves yet, so they're offered, never fired on their own. [Qualify a skill](qualify-a-skill.md) has the details.

## Why publish results for skills that don't beat no skill?

Because an honest negative result is useful. It tells you where not to rely on a skill, and it stops a weak skill from looking proven. A skill with a Δ at or below 0 gets reworked or retired, and the [eval dashboard](evals/index.html) marks it as a regression in the meantime.

## Can I re-run the evals myself?

Yes. You need Claude Code v2.1.269 or later and your own model access, because every run is a real model call on your account. The cases ship with each pack, and [Qualify a skill](qualify-a-skill.md) gives the exact command. Expect some variation between runs, and more if you use a different model.

## Do the repository's tools call the network or a model?

No. The tools are standard-library Python, and they make no network calls and no model calls: models plan and judge, tools check. Eval runs are the exception, since they exist to call a model.

## Will updates overwrite my settings and notes?

They're designed not to. The engine keeps your instance files, meaning your configuration, your profile and your memory, in your own project, where a plugin update never touches them. Run `python3 tools/wizard/wizard.py update --target ~/my-project --dry-run` to inspect the plan. Review conflicts before adopting a suggested replacement.

## What can the owner-auditor see and change?

It reads what the system produces, and it writes only to memory. In the Claude Code engine, that limit is enforced by a protected-path hook rather than by instructions. It never takes on a health, finance, security or wellbeing lane, and it doesn't review specialist work.

## How do I propose a new skill?

Open a skill proposal in the repository's issues. A new skill starts as experimental in a pack under `labs/`, and it becomes stable after a qualifying run that meets the stable bar. `CONTRIBUTING.md` in the repository covers the details and the checks to run locally.

## Is there a version of these docs for agents?

Yes. [llms.txt](llms.txt) indexes every page with a one-line summary, and [llms-full.txt](llms-full.txt) holds every page in one file.
