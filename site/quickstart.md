---
title: Quickstart
nav_order: 2
description: "Run the offline demo, preview a project install and verify the team card."
---

# Quickstart

> **The one-word start.** Clone the repository, open it in any agent tool, and type `WIZARD`. It interviews you in plain words (your project, who it's for, which helpers you want), then does every step below for you and shows each command first.

## 1. Get the repository

```bash
git clone https://github.com/KevinOrosz/SOTACOMMAND.git SOTACOMMAND
cd SOTACOMMAND
```

Use Python 3.9 or later. Run `python3 tools/wizard/wizard.py doctor` for a machine check. To try a disposable team before installing, run the offline demo.

```bash
python3 tools/wizard/wizard.py demo
```

It tests the role policy on two sample events and recovers a workshop booking. Look for `wizard: ready (demo project removed)`.

<div id="setup-planner" hidden></div>

## 2. Install into your project

The examples use an existing `~/my-project` folder. Add `--create` for a new project. Preview your chosen line with `--dry-run` first.

```bash
python3 tools/wizard/wizard.py install --target ~/my-project --harness claude    # Claude Code
python3 tools/wizard/wizard.py install --target ~/my-project --harness codex     # Codex
python3 tools/wizard/wizard.py install --target ~/my-project --harness copilot   # GitHub Copilot
python3 tools/wizard/wizard.py install --target ~/my-project --harness generic   # any other tool
```

For Claude Code, also run the two `claude plugin ...` commands the installer prints. [Harnesses](harnesses.md#claude-code) covers sharing a plugin with your team and turning on experimental packs.

## 3. Do the interview

```bash
python3 tools/wizard/wizard.py interview --target ~/my-project
```

About ten plain questions. It writes `TEAM.md`, your team card with the exact words to say to each helper, and `profile/owner.md`, the rules you set. Keep the profile and team card private.

## 4. Check it

```bash
python3 tools/wizard/wizard.py check --target ~/my-project
```

You want `wizard: ready`.

## 5. Give it a task

Open your project in your agent tool and say a line from your `TEAM.md`, or something like *"Add a dark-mode toggle to the settings page."* Ask the builder to use a separate worktree and show its test output. Check permissions in your host. Try *"Run the owner-auditor for this week"* to see where your time went.

Using another tool? See [Harnesses](harnesses.md). For reviewed notes, pair it with [SOTASECONDBRAIN](https://github.com/KevinOrosz/SOTASECONDBRAIN).
