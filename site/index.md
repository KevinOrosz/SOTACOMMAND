---
title: Overview
nav_order: 1
description: "Try six AI roles on a sample project, preview an installation and find decisions from a past session."
---

# Decide who does what

Use the researcher to compare two rooms, the builder to update the booking form and the writer to draft an invitation. You decide when to book the room and who gets the invitation.

[Start with a sample project](quickstart.md) or open the clone in your agent tool and type `WIZARD`. The interview creates a team card, project instructions and a place to record decisions. You can choose the roles you need.

<div id="setup-planner" hidden></div>

## Four layers in one place

The project folder carries your instructions across sessions. Here is where to look when a job needs a different role, a review or a decision from last week.

| Layer | What you get |
|---|---|
| **Team** | Six role descriptions with handoffs. The host determines which tool restrictions apply. |
| **Skills** | A library with a status lifecycle: experimental, stable and retired. Every stable skill ships its eval cases and results. |
| **Memory** | A short handoff, lessons and a searchable history of decisions. |
| **Governance** | A review process for work, an owner-time audit and checks before closing a task. |

[Concepts](concepts.md) explains each layer with a diagram.

## Proof, not claims

A skill is called stable only when it measurably beats having no skill at all. Each skill ships eval cases in the standard `claude plugin eval` format. A qualifying evaluation runs each case at least three times with the skill and three times without it, which gives two numbers: the with-skill score, from 0 to 1, and Δ, how far that score sits above the no-skill baseline.

- **Stable** means a with-skill score of at least 0.80 and a Δ of at least +0.20, over 3 or more runs.
- **Experimental** means the skill loads but hasn't proven itself yet.
- **Δ at or below 0** means the skill doesn't beat no skill, so it gets reworked or retired. That result is published too.

The [eval dashboard](evals/index.html) lists every measured skill, and [Qualify a skill](qualify-a-skill.md) shows how to re-run the numbers yourself.

## A role that audits your time

One role, the owner-auditor, measures what the agent team costs you: the hours you spend steering it, the interventions you have to repeat, and the one fix that would save you the most time. It reports facts and a single recommendation, and it leaves the decision with you. It has no lane in health, finance, security or wellbeing, and it doesn't review specialist work.

## Works where you work

| Harness | How it reads the OS |
|---|---|
| Claude Code | Plugins from this repository's marketplace |
| Codex | `AGENTS.md` and skills in `.agents/skills/` |
| GitHub Copilot | Custom agents in `.github/agents/` |
| Cursor | `AGENTS.md` and an always-applied rule in `.cursor/rules/` |
| Gemini CLI | `GEMINI.md`, which imports `AGENTS.md` |
| Hermes Agent | `AGENTS.md`, plus the skills in `.agents/skills/` once the project is trusted |
| Any chat assistant | One flat prompt file, `SOTACOMMAND.prompt.md` |

Setup for each is on [Harnesses](harnesses.md).

## Start here

- [Quickstart](quickstart.md): install what exists today.
- [Concepts](concepts.md): team, skills, memory and governance.
- [Qualify a skill](qualify-a-skill.md): the stable rule, and how to run the evals with a no-skill baseline.
- [FAQ](faq.md): models, harnesses, updates and setup help.
