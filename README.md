<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="site/assets/img/ink-tide.jpg">
  <img src="site/assets/img/ink-tide.gif" alt="SOTA Command by Kevin Orosz. Cranes fly over an ink wave and a vermilion sun." width="1500">
</picture>

# SOTACOMMAND

Give an AI assistant a team of six roles, a record of past decisions and a clear point to stop for your approval.

[Setup guide](START-HERE.md) · [Choose your tool](site/harnesses.md) · [See a first job](#a-first-job) · [CI](https://github.com/KevinOrosz/SOTACOMMAND/actions/workflows/ci.yml) · [Apache 2.0](LICENSE)

> [!TIP]
> **New to AI agents? Start here.** Download the [ZIP](https://github.com/KevinOrosz/SOTACOMMAND/archive/refs/heads/main.zip) and unzip it, or clone below. Open the folder in a file-aware agent such as Claude Code or Codex. Type **`WIZARD`**. If your tool needs directions, ask it to read [WIZARD.md](WIZARD.md).

## Try a team without installing one

Run this from a terminal with Git and Python 3.9 or newer. The demo works offline after cloning and needs no model or API key.

```bash
git clone https://github.com/KevinOrosz/SOTACOMMAND.git
cd SOTACOMMAND
python3 tools/wizard/wizard.py demo
```

A printmaking workshop needs a room. The demo sets up a temporary team, runs two sample requests through the role check and retrieves a decision from an older project note. Look for these lines in the output.

```text
researcher allowed
builder denied
We booked the courtyard studio. It has 24 seats.
```

The demo removes its project when it finishes. Your agent tool supplies the model for real work and may have its own fees and data policies.

## What happens when you type WIZARD

You describe the project and choose the roles. WIZARD previews the installation, asks which actions need permission and writes a **[team card](START-HERE.md#step-3b--do-the-interview)** in your project. Open `TEAM.md` there to see the prompts for each role.

<details>
<summary>Watch the terminal interview</summary>

![An interview asks for the project and its audience, then shows the team card and example requests for the chosen helpers.](site/assets/img/wizard-demo.gif)

A real run of the interview. The chat version asks the same questions.

</details>

## A first job

> Researcher, compare two replies. Courtyard says “24 seats.” Loft says “22 seats, step-free entrance.” We need 24 seats and step-free access. What do I need to ask before booking?

The Loft is two seats short. Ask the Courtyard to confirm step-free access. A useful researcher flags that gap before recommending a room.

## Your team

| Role | Ask for |
|---|---|
| Lead · `orchestrator` | A plan with one person responsible for each task and a review before delivery |
| Researcher · `researcher` | Evidence for a decision and the strongest argument against it |
| Builder · `builder` | A working change with the exact checks that passed |
| Time-keeper · `owner-auditor` | A count of repeated interruptions and one change to try |
| Listener · `sensor` | Recurring questions from feedback you supply |
| Writer · `repurposer` | Drafts drawn from material you approved |

**Who enforces the rules?** The Claude Code plugin includes tool restrictions and hooks. Other tools rely on their own permissions and written role instructions. Check what your host allows before giving it sensitive files or accounts. See [host differences](site/harnesses.md) and [untested integrations](ROADMAP.md).

## Install

Work from the clone. Replace `~/my-project` with your project folder. Preview first, then run the remaining steps if the plan looks right. Use `--create` for a new folder.

```bash
python3 tools/wizard/wizard.py install --target ~/my-project --create --harness generic --dry-run
python3 tools/wizard/wizard.py install --target ~/my-project --create --harness generic
python3 tools/wizard/wizard.py interview --target ~/my-project
python3 tools/wizard/wizard.py check --target ~/my-project
```

Look for `wizard: ready`. Add `--json` to `check` for automation. Keep your profile, team card and history private. Review staged files before you push.

### Codex

Replace `--harness generic` with `--harness codex` in the install steps to write `AGENTS.md` and `.agents/skills/`. Open the target project for the next session.

### Claude Code

Use `--harness claude` and install the engine from the marketplace.

```bash
claude plugin marketplace add KevinOrosz/SOTACOMMAND
claude plugin install sotacommand-engine@sotacommand
```

For GitHub Copilot, Cursor, Gemini CLI, Hermes Agent or a flat chat prompt, see [the installation table](START-HERE.md#step-3--install-into-your-project). The [maintenance guide](START-HERE.md#updating) covers updates and removal.

## Recover a decision

Save the current `memory/HANDOFF.md` before replacing it. Later, search by a word from your own project. Replace “courtyard” below with that word. The demo’s notes are gone.

```bash
python3 tools/wizard/wizard.py memory --target ~/my-project --save
python3 tools/wizard/wizard.py memory --target ~/my-project --find "courtyard"
```

Need to keep a source library across projects? [SOTASECONDBRAIN](https://github.com/KevinOrosz/SOTASECONDBRAIN) adds reviewed Markdown pages and citations. Both work independently. [Connect your team to a library](integrations/second-brain/README.md).

## What your agent team cost you this week

Ask the owner-auditor where you repeated yourself. It needs a record of your interventions to estimate time.

<details>
<summary>Read a sample weekly report</summary>

*Example report with synthetic numbers.*

```text
Owner-auditor weekly report                    EXAMPLE: SYNTHETIC NUMBERS
Owner time          3.5 h
Interventions       14 (6 corrections, 5 approvals, 3 unblocks)
Repeated work       3 sessions explaining the release checklist
Top fix             Attach the checklist to the release task before it starts.
```

</details>

## Proof, not claims

To qualify as stable, a skill needs at least 0.80 with the skill enabled and a gain of at least 0.20 over the same tasks without it, with three or more runs per arm. [Read the evaluation rules](site/qualify-a-skill.md).

<!-- proof:start (generated by tools/repo/site/build.py from the committed eval summaries; edit those, not this block) -->

No eval summaries are committed yet, so this section makes no claims. Each skill appears here with its with-skill score and its Δ against a no-skill baseline once its first redacted eval summary is committed.

See the [eval dashboard](site/evals/index.html) and [how a skill qualifies](site/qualify-a-skill.md).

<!-- proof:end -->

## Inside the project

[Overview](site/index.md) · [Quickstart](site/quickstart.md) · [How roles and memory work](site/concepts.md) · [FAQ](site/faq.md) · [Skills](REGISTRY.md) · [Agent index](site/llms.txt)

[Contribute](CONTRIBUTING.md) · [Report a security issue privately](SECURITY.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

Built by [Kevin Orosz](https://github.com/KevinOrosz). Distributed under [Apache 2.0](LICENSE). Keep the [NOTICE](NOTICE) attribution in redistributions.

<!-- cta -->
