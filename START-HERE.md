![SOTA Command by Kevin Orosz, with a breaking ink wave](site/assets/img/ink-tide.jpg)

# Start here

[Try the demo](#a-first-job) · [Install](#step-3--install-into-your-project) · [Update](#updating) · [Agent instructions](#part-2--for-agents)

Open the downloaded folder in your agent tool and type **`WIZARD`**. The interview covers your project, its audience, who can do what and which decisions stay with you. Choose a separate folder for your team. Open that folder when setup finishes.

## A first job

Run the following command in the repository to try a temporary printmaking workshop project. The researcher is enabled and the builder is disabled. The demo checks both roles and finds a room booking in a previous handoff.

```bash
python3 tools/wizard/wizard.py demo
```

After the demo removes the sample, follow the instructions below to set up your own team. You can add [SOTASECONDBRAIN](https://github.com/KevinOrosz/SOTASECONDBRAIN) later for a library of [reviewed notes](integrations/second-brain/README.md).

## Part 1 · For people

### What you need

- **Python 3.9 or later.** Check with `python3 --version`. Mac: `brew install python` or python.org. Linux: your distro's `python3` package.
- **git**, to clone and update.
- **An agent tool** for real jobs. The Claude Code plugin includes role hooks. Other tools may rely on written instructions and the permissions you grant.

The local demo needs no account. Your chosen agent tool may require one.

### Step 1 · Get it

```bash
git clone https://github.com/KevinOrosz/SOTACOMMAND.git SOTACOMMAND
cd SOTACOMMAND
```

### Step 2 · Boot it

Open the `SOTACOMMAND` folder in your agent tool and type `WIZARD`. It interviews you, then does Steps 3 to 5 for you and shows each command first. Prefer to do it yourself? Keep reading.

### Step 3 · Install into your project

Your project is any folder you want the team to work in, even an empty one. Pick your tool:

| Your tool | Command |
|---|---|
| Claude Code | `python3 tools/wizard/wizard.py install --target ~/my-project --harness claude`, then run the two `claude plugin ...` commands it prints |
| Codex | `python3 tools/wizard/wizard.py install --target ~/my-project --harness codex` |
| GitHub Copilot | `python3 tools/wizard/wizard.py install --target ~/my-project --harness copilot --harness generic` |
| Cursor | `python3 tools/wizard/wizard.py install --target ~/my-project --harness cursor` |
| Gemini CLI | `python3 tools/wizard/wizard.py install --target ~/my-project --harness gemini` |
| Hermes Agent | `python3 tools/wizard/wizard.py install --target ~/my-project --harness hermes`, then run the `hermes skills trust` command it prints |
| A chat assistant that can't read files | `python3 tools/wizard/wizard.py install --target ~/my-project --harness flat`, then paste `SOTACOMMAND.prompt.md` into its instructions |
| Anything else | `python3 tools/wizard/wizard.py install --target ~/my-project --harness generic` |

Add `--create` if the folder doesn't exist yet, and `--dry-run` first to see what it would write. Review the plan before installing, especially when you already have agent instructions. To take it out again, `python3 tools/wizard/wizard.py uninstall --target ~/my-project` removes what it wrote and keeps every file you changed.

### Step 3b · Do the interview

```bash
python3 tools/wizard/wizard.py interview --target ~/my-project
```

About ten questions, in plain words. Press Enter to skip an optional one. It writes three files into your project:

| File | What it is |
|---|---|
| `TEAM.md` | Your team card: your helpers, what each does for your project, and the exact words to say |
| `profile/owner.md` | Who you are, how the team should sound, what needs your OK, what it must never do. Treat the file as private |
| `profile/answers.json` | Your raw answers |

Review the files before sharing your project. In a new Git repository, run the installer or update again after `git init` so it can set local privacy exclusions. Check `git status` and stage only reviewed paths. Exclusions cannot untrack previously committed files.

To replace your interview answers, run `interview` again with `--redo`.

### Step 4 · Check it

```bash
python3 tools/wizard/wizard.py check --target ~/my-project
```

Look for `wizard: ready`. Add `--json` for a machine-readable check.

### Step 5 · Use it

Open your project in your tool and talk to it normally. Five things to try:

1. *"Add a dark-mode toggle to the settings page."* Request a separate worktree and test results from the builder.
2. *"Compare three ways to send transactional email and recommend one."* The researcher returns evidence, a counterargument and a spec.
3. *"Run the owner-auditor for this week."* You get `memory/owner-ledger.md`: where your time went, and the one fix that saves the most.
4. *"Run convergence on: should we move billing to a new provider?"* Independent opinions, then one honest summary of agreements and disagreements.
5. *"Summarize sales.csv into summary.md."* The `csv-summary` skill does it.

### What got installed in your project

| File | What it is | Who changes it |
|---|---|---|
| `os.config.json` | Your settings: memory caps, protected paths, the verify command the close gate runs | You, by hand. Check host permissions. |
| `memory/HANDOFF.md` | The short status note every session starts from (at most 15 lines) | The orchestrator, at the end of each session |
| `memory/lessons.md` | Standing rules the team keeps (14 lines and 600 bytes by default) | The orchestrator, when you agree a new rule |
| `AGENTS.md` | Instructions any agent tool reads first | You can edit it freely |
| `.agents/skills/` | The skills, as plain folders | Reinstall to update |
| `.github/agents/` | Copilot agent profiles (if you chose Copilot) | Reinstall to update |

### Save a handoff

From the clone, run `python3 tools/wizard/wizard.py memory --target ~/my-project --save` after writing a decision in `memory/HANDOFF.md`. Use `python3 tools/wizard/wizard.py memory --target ~/my-project --find "decision"` to find it by keyword. Results can include personal notes, so keep the output private.

### Updating

```bash
git pull --ff-only
python3 tools/wizard/wizard.py update --target ~/my-project --dry-run
```

Review that plan. Apply it with `python3 tools/wizard/wizard.py update --target ~/my-project`. It replaces files you haven't changed, keeps the ones you have and writes the new version beside each as `<name>.new`, and adds new settings to `os.config.json` after backing it up. Your profile and memory are never touched. Claude Code users also run `claude plugin update sotacommand-engine@sotacommand`.

### If something goes wrong

| You see | Do this |
|---|---|
| `FAIL python` | Install Python 3.9 or later, then try again. |
| `target folder does not exist` | Create it: `mkdir -p ~/my-project`. |
| `MISSING ...` from `check` | Run `install` again. |
| `OVER memory/HANDOFF.md` | The note grew past its cap. Ask the orchestrator to shorten it. |
| Anything else | Type `WIZARD`: it reads the output and tells you what to do. Or open an issue with the bug template. |

---

## Part 2 · For agents

You are setting SOTACOMMAND up for a user. If they typed `WIZARD`, follow [`WIZARD.md`](WIZARD.md) instead: it is the full procedure with its hard rules. Otherwise:

1. **Don't edit this repository.** It is the source. The user's project is the workspace.
2. **Ask for the project folder.** Never guess it.
3. **Detect the harness.** `python3 tools/wizard/wizard.py doctor` lists which agent CLIs are on the machine. Use the one you are running in; add `generic` so any other tool gets the same team.
4. **Preview, then install:** `wizard.py install --target <folder> --harness <h> --dry-run`, show the user, then run it without `--dry-run` after they agree.
5. **Interview:** `wizard.py questions` prints the interview. Ask the questions one at a time in those words, save the answers as JSON, and run `wizard.py interview --target <folder> --answers <file>`. Never invent an answer.
6. **Verify:** `wizard.py check --target <folder>` must print `wizard: ready`. Report every line as a fact.
7. **Show them `TEAM.md`** and walk one line from its **Try saying** column.

### What each harness gets

| Harness | Entry point | How role limits are enforced |
|---|---|---|
| Claude Code | The `sotacommand-engine` plugin: six subagents, hooks, the `os-boot` and `wizard` skills, the convergence workflow; the session starts as the orchestrator | Tool allowlists and denylists per role, a protected-path hook on every write, a git worktree for the builder, a close gate that runs the project's verify command |
| Codex | `AGENTS.md` plus `.agents/skills/` | Written rules in `AGENTS.md`; the agent follows them |
| GitHub Copilot | `.github/agents/<role>.agent.md` | Copilot tool aliases per role, plus written rules for what Copilot can't enforce |
| Any other tool | `AGENTS.md` plus `.agents/skills/` | Written rules |

Model choice is never written in a file. Roles declare a capability tier (`low`, `mid`, `high`); each install maps tiers to models.

### Rules every agent follows here

- Route each task to exactly one role. Hand back evidence with every result.
- Write session state only to `memory/`. Never edit `os.config.json`.
- Report facts, not directives. Stop on a consequential blocker instead of working around it.
- Verify before you say done: run the project's verify command, or the close gate does it for you in Claude Code.

### Building on SOTACOMMAND

Contributing to this repository is different from using it: read [`AGENTS.md`](AGENTS.md) (rules, lane map, command contracts) and [`CONTRIBUTING.md`](CONTRIBUTING.md). Upgrades and new skills are welcome; the stable rule and the leak gate keep the bar high. Known gaps are in [`ROADMAP.md`](ROADMAP.md).

In a Git project the wizard adds exclusions for local interview answers, owner profiles, handoffs and runtime state. It warns if Git already tracks private files; exclusions affect future additions and cannot erase published history.
