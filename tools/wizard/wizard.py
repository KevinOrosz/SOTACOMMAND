#!/usr/bin/env python3
"""WIZARD: set SOTACOMMAND up in a project, for any agent harness.

This is the deterministic half of the one-word ``WIZARD`` boot. An agent that
reads ``WIZARD.md`` runs these commands; a person can run them by hand.

Usage (from a clone of this repository)::

    python3 tools/wizard/wizard.py doctor
    python3 tools/wizard/wizard.py demo
    python3 tools/wizard/wizard.py install --target PROJECT_DIR [--create] [--harness HARNESS ...] [--include-labs] [--dry-run]
    python3 tools/wizard/wizard.py check --target PROJECT_DIR [--json]
    python3 tools/wizard/wizard.py memory --target PROJECT_DIR (--save | --find WORDS)
    python3 tools/wizard/wizard.py update --target PROJECT_DIR [--dry-run]
    python3 tools/wizard/wizard.py uninstall --target PROJECT_DIR [--dry-run]
    python3 tools/wizard/wizard.py questions [--json]
    python3 tools/wizard/wizard.py interview --target PROJECT_DIR [--answers FILE] [--redo] [--dry-run]

``interview`` asks who the owner is and which helpers they want, in plain
words: on the terminal, or from an agent's ``--answers`` JSON file. It writes
``profile/owner.md``, ``profile/answers.json`` and ``TEAM.md`` (the owner's
team card), and never replaces them without ``--redo``. ``questions`` prints
the interview for an agent to ask in chat.

``HARNESS`` is ``claude``, ``codex``, ``copilot``, ``cursor``, ``gemini``,
``hermes``, ``flat`` or ``generic`` (repeatable; default ``generic``). ``generic`` is the
harness-neutral install: ``AGENTS.md`` plus skills in ``.agents/skills/``,
which Codex, Cursor, Gemini CLI and any harness that reads ``AGENTS.md`` pick
up.

What ``install`` writes into ``PROJECT_DIR``, never overwriting a file that is
already there:

* ``os.config.json``, ``memory/HANDOFF.md`` and ``memory/lessons.md`` from the
  engine templates (every harness);
* ``generic`` and ``codex``: ``AGENTS.md`` (only when absent) and the pack
  skills in ``.agents/skills/``;
* ``copilot``: one ``.github/agents/<role>.agent.md`` per role;
* ``cursor``: the generic install plus ``.cursor/rules/sotacommand.mdc``;
* ``gemini``: the generic install plus ``GEMINI.md``, which imports
  ``AGENTS.md``;
* ``hermes``: the generic install. Hermes Agent reads ``AGENTS.md`` and, once
  the project is trusted, the skills in ``.agents/skills/``; ``install`` prints
  the one command that trusts it and warns about files that would hide
  ``AGENTS.md`` from Hermes;
* ``flat``: ``SOTACOMMAND.prompt.md``, one self-contained prompt with the
  roles, boot, close and every skill inlined, for any chat assistant or wrapper;
* ``claude``: nothing extra. The plugin installs through Claude Code itself;
  ``install`` prints the two commands to run.

``update`` brings an installed project up to this copy's version. A file the
wizard wrote and the owner hasn't changed is replaced; one the owner edited is
kept, with the new version written beside it as ``<name>.new``. ``TEAM.md`` is
rebuilt from the saved interview answers. ``os.config.json`` is only added to:
settings and protected paths the template has and the project lacks, after a
backup to ``os.config.json.bak``. ``profile/`` and ``memory/`` are never
touched.

Every file ``install`` writes is recorded, with its SHA-256, in
``.sotacommand/install.json``. ``uninstall`` removes only recorded files that
are unchanged since the install, so a memory file or config the owner has
edited is always kept, and nothing the owner wrote is ever removed.

Exit codes: 0 ok, 1 a check failed or something was skipped or kept, 2 usage error.

Standard library only, Python 3.9+. No network calls or model calls.
``demo`` uses a disposable project under the operating system's temp directory.

Windows, macOS and Linux all run it: CI runs its tests on each.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from typing import Dict, List, Optional, Sequence, Tuple

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import interview as interview_mod  # noqa: E402  (sibling module, found via the line above)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENGINE_DIR = os.path.join(REPO_ROOT, "engine")
sys.path.insert(0, os.path.join(ENGINE_DIR, "tools"))
import project_files

TEMPLATES = os.path.join(ENGINE_DIR, "templates")
ADAPTERS_DIR = os.path.join(REPO_ROOT, "adapters")
COPILOT_AGENTS = os.path.join(REPO_ROOT, ".github", "agents")

HARNESSES = ("claude", "codex", "copilot", "cursor", "gemini", "hermes", "flat", "generic")
#: Harnesses that read AGENTS.md and .agents/skills/, so they get the generic install too.
AGENTS_MD_HARNESSES = ("generic", "codex", "cursor", "gemini", "hermes")
#: Files Hermes Agent reads before AGENTS.md (its docs: first match wins), so they would hide the team.
HERMES_OVERRIDES = (".hermes.md", "HERMES.md", "AGENTS.override.md")
RECORD = ".sotacommand/install.json"
#: Files a tool rewrites on every install; uninstall removes them even when changed.
TOOL_OWNED = (".agents/skills/.sotacommand-install.json", RECORD)
PROJECT_FILES = (
    ("os.config.json", os.path.join(TEMPLATES, "os.config.json")),
    ("memory/HANDOFF.md", os.path.join(TEMPLATES, "memory", "HANDOFF.template.md")),
    ("memory/lessons.md", os.path.join(TEMPLATES, "memory", "lessons.template.md")),
)
REQUIRED_PYTHON = (3, 9)

EXIT_OK = 0
EXIT_PROBLEMS = 1
EXIT_USAGE = 2


def current_version() -> str:
    """This copy's version: the engine plugin's, so there is one number to bump."""
    with open(os.path.join(ENGINE_DIR, ".claude-plugin", "plugin.json"), encoding="utf-8") as handle:
        return str(json.load(handle).get("version", "0.0.0"))


def installed_version(target: str) -> Optional[str]:
    """The version stamped into the project's install record, or None."""
    try:
        with open(_native(target, RECORD), encoding="utf-8") as handle:
            value = json.load(handle).get("version")
    except (OSError, ValueError, AttributeError):
        return None
    return value if isinstance(value, str) else None


def _plugin_names() -> Tuple[str, str]:
    """(engine plugin name, marketplace name) from the committed files."""
    with open(os.path.join(ENGINE_DIR, ".claude-plugin", "plugin.json"), encoding="utf-8") as handle:
        plugin = json.load(handle)["name"]
    with open(os.path.join(REPO_ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as handle:
        market = json.load(handle)["name"]
    return plugin, market


# --------------------------------------------------------------------------- doctor


def doctor() -> Tuple[List[str], bool]:
    """Facts about this machine. Returns (lines, ok)."""
    lines = []
    ok = sys.version_info[:2] >= REQUIRED_PYTHON
    lines.append(
        "%s python %d.%d (needs %d.%d or later)"
        % ("OK  " if ok else "FAIL", sys.version_info[0], sys.version_info[1], REQUIRED_PYTHON[0], REQUIRED_PYTHON[1])
    )
    if shutil.which("git"):
        lines.append("OK   git found")
    else:
        lines.append("INFO git not found (only needed to clone and update)")
    for name, harness in (("claude", "Claude Code"), ("codex", "Codex"), ("hermes", "Hermes Agent"), ("gh", "GitHub CLI (Copilot)")):
        found = shutil.which(name)
        lines.append("%s %s %s" % ("OK  " if found else "INFO", harness, "found" if found else "not found"))
    lines.append("INFO any other harness works through AGENTS.md (use --harness generic)")
    return lines, ok


# --------------------------------------------------------------------------- record


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def _native(target: str, relative: str) -> str:
    return os.path.join(target, *relative.split("/"))


def read_record(target: str) -> dict:
    path = _native(target, RECORD)
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        raise ValueError("%s is unreadable (%s); remove it to start a fresh record" % (RECORD, exc))
    return _uninstall_record(json.dumps(data).encode("utf-8"))


def write_record(target: str, written: Sequence[str]) -> None:
    """Add the files this install wrote, with their current hashes."""
    files = read_record(target)
    for relative in written:
        path = _native(target, relative)
        if os.path.isfile(path):
            files[relative] = _sha256(path)
    _save_record(target, files)


def _save_record(target: str, files: dict) -> None:
    with project_files.open_regular(target, RECORD, "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"installer": "tools/wizard/wizard.py", "version": current_version(),
                   "files": dict(sorted(files.items()))}, handle, indent=2)
        handle.write("\n")


def _files_under(target: str, relative_dir: str) -> List[str]:
    found = []
    for folder, dirs, files in os.walk(_native(target, relative_dir)):
        dirs.sort()
        for name in sorted(files):
            found.append(os.path.relpath(os.path.join(folder, name), target).replace(os.sep, "/"))
    return found


# --------------------------------------------------------------------------- install


def _copy_if_absent(source: str, target: str, relative: str, dry_run: bool) -> bool:
    destination = project_files.checked(target, relative)
    if os.path.exists(destination):
        return False
    if not dry_run:
        try:
            with open(source, "rb") as src, project_files.open_regular(target, relative, "xb") as dst:
                shutil.copyfileobj(src, dst)
        except FileExistsError:
            return False
    return True


PRIVATE_PATHS = (".sotacommand/", "profile/answers.json", "profile/owner.md", "TEAM.md", "TEAM.md.new*",
                 "memory/HANDOFF.md", "memory/lessons.md", "memory/owner-ledger.md", "os.config.json.bak*")


def _exposed_files(target: str, include_untracked: bool) -> Optional[int]:
    """Count exposed files, never their contents. None means Git could not check."""
    if not shutil.which("git"):
        return None
    command = ["git", "-c", "core.fsmonitor=false", "ls-files", "--cached", "-z"]
    if include_untracked:
        command.extend(["--others", "--exclude-standard"])
    try:
        result = subprocess.run(command + ["--", *PRIVATE_PATHS], cwd=target, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, check=False, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.count(b"\0") if result.returncode == 0 else None


def _private_git_files(target, dry_run):
    """Persist ignores in a Git project; warn separately about files already in the index."""
    if not interview_mod.is_git_project(target):
        return []
    ignore = project_files.checked(target, ".gitignore")
    existing = _read(ignore) if os.path.exists(ignore) else ""
    if existing is None:
        raise ValueError("cannot read project ignore file")
    missing = ["/" + rel for rel in PRIVATE_PATHS if "/" + rel not in existing.splitlines()]
    if missing and not dry_run:
        with project_files.open_regular(target, ".gitignore", "a", encoding="utf-8", newline="\n") as handle:
            handle.write(("\n" if existing and not existing.endswith("\n") else "") +
                         "# Local SOTACOMMAND owner data\n" + "\n".join(missing) + "\n")
    messages = ["private project paths: " + ("would add Git exclusions" if dry_run and missing else "Git exclusions present")]
    exposed = _exposed_files(target, include_untracked=False)
    if exposed is None:
        messages.append("WARNING: could not inspect the Git index. Review tracked files before sharing.")
    elif exposed:
        messages.append("WARNING: %d private file(s) are already tracked. Review the Git index and history." % exposed)
    return messages


def _preflight_install(target):
    # Include potential write destinations, before changing the first component.
    paths = _uninstall_catalog() | {RECORD, ".gitignore"}
    for relative in paths:
        project_files.checked(target, relative)
    if os.path.isfile(_native(target, RECORD)):
        for relative in read_record(target):
            project_files.checked(target, relative)


def _install_project_files(target: str, dry_run: bool, report: List[str], written: List[str]) -> None:
    for relative, source in PROJECT_FILES:
        if _copy_if_absent(source, target, relative, dry_run):
            report.append("%s %s" % ("would write" if dry_run else "wrote", relative))
            written.append(relative)
        else:
            report.append("kept existing %s" % relative)


def _osgen():
    if ADAPTERS_DIR not in sys.path:
        sys.path.insert(0, ADAPTERS_DIR)
    from osgen import codex, harnesses, roles  # noqa: E402  (adapters/ is put on the path above)

    roles_dir = os.path.join(ENGINE_DIR, "roles")
    if not os.path.isdir(roles_dir):
        roles_dir = os.path.join(REPO_ROOT, "fixtures", "roles-sample")
    return codex, harnesses, roles.load_roles(roles_dir)


def _install_agents_md_and_skills(
    target: str, include_labs: bool, dry_run: bool, report: List[str], written: List[str]
) -> List[str]:
    """The harness-neutral install, through the Codex adapter. Returns skipped skills."""
    codex, _, roles = _osgen()
    lines, skipped = codex.install(REPO_ROOT, roles, target, include_labs=include_labs, dry_run=dry_run)
    report.extend(lines)
    if dry_run:
        return skipped
    if "wrote AGENTS.md" in lines:
        written.append("AGENTS.md")
    for line in lines:
        if line.startswith("installed skill "):
            written.extend(_files_under(target, ".agents/skills/" + line[len("installed skill "):]))
    written.append(TOOL_OWNED[0])
    return skipped


def _install_copilot(target: str, dry_run: bool, report: List[str], written: List[str]) -> None:
    for name in sorted(os.listdir(COPILOT_AGENTS)):
        if not name.endswith(".agent.md"):
            continue
        if _copy_if_absent(os.path.join(COPILOT_AGENTS, name), target, ".github/agents/" + name, dry_run):
            report.append("%s .github/agents/%s" % ("would write" if dry_run else "wrote", name))
            written.append(".github/agents/" + name)
        else:
            report.append("kept existing .github/agents/%s" % name)


def _hermes_notes(target: str) -> List[str]:
    """What a Hermes Agent user still has to do, and what would get in the way."""
    lines = [
        "Hermes Agent: it reads AGENTS.md in this folder on its own. To load the team's skills too, run once:",
        "  hermes skills trust %s" % interview_mod.quoted_path(target),
    ]
    if not interview_mod.is_git_project(target):
        lines.append("  Hermes finds project skills from the nearest git project, and this folder isn't one yet: run `git init` in it first.")
    hiding = [name for name in HERMES_OVERRIDES if os.path.isfile(_native(target, name))]
    if hiding:
        lines.append("  Heads up: %s is in this folder, and Hermes reads it INSTEAD of AGENTS.md. Your team won't load until it is "
                     "removed or says to follow AGENTS.md." % " and ".join(hiding))
    lines.append("  On Hermes the helpers' limits are rules the Lead follows; Hermes's own command approval and sandbox are the hard boundary.")
    return lines


def _claude_commands() -> List[str]:
    plugin, market = _plugin_names()
    return [
        "claude plugin marketplace add %s" % interview_mod.cd_argument(REPO_ROOT),
        "claude plugin install %s@%s" % (plugin, market),
    ]


def install(
    target: str, harnesses: Sequence[str], include_labs: bool = False, dry_run: bool = False,
    *, preview_new_folder: Optional[str] = None,
) -> Tuple[List[str], List[str]]:
    """Install SOTACOMMAND into ``target``. Returns (report lines, skipped items)."""
    if not os.path.isdir(target):
        raise ValueError("target folder does not exist: %s" % target)
    if os.path.realpath(target) == os.path.realpath(REPO_ROOT):
        raise ValueError("install into your own project folder, not into the SOTACOMMAND clone itself")
    report = []  # type: List[str]
    skipped = []  # type: List[str]
    written = []  # type: List[str]
    _preflight_install(target)
    if preview_new_folder is not None:
        if not dry_run:
            raise ValueError("an uncreated target is only valid for a dry run")
        if interview_mod.is_git_project(preview_new_folder):
            report.append("private project paths: would add Git exclusions")
    else:
        report.extend(_private_git_files(target, dry_run))
    _install_project_files(target, dry_run, report, written)
    if any(h in harnesses for h in AGENTS_MD_HARNESSES):
        skipped += _install_agents_md_and_skills(target, include_labs, dry_run, report, written)
    if "copilot" in harnesses:
        _install_copilot(target, dry_run, report, written)
    for harness in ("cursor", "gemini", "flat"):
        if harness in harnesses:
            _, adapters, roles = _osgen()
            lines, files = adapters.install(harness, REPO_ROOT, roles, target, include_labs, dry_run)
            report.extend(lines)
            written.extend(files)
    if not dry_run:
        write_record(target, written)
    else:
        report.append("would write " + RECORD)
    if "hermes" in harnesses:
        report.extend(_hermes_notes(preview_new_folder or target))
    if "claude" in harnesses:
        report.append("Claude Code: run these two commands, then start a new session in the project:")
        report.extend("  " + command for command in _claude_commands())
    return report, skipped


# --------------------------------------------------------------------------- update

SETTING_NOTES = {
    "shell_guard": "commands that are always blocked, and commands that need your OK each time",
    "ledger": "a local count of sessions, refusals and failed closes for the Time-Keeper",
    "close_gate": "a check that must pass before a session can finish",
    "memory_caps": "size limits for the team's daily notes",
    "role_write_paths": "extra folders a helper may write to",
    "protected_paths": "files no helper may change",
}


def _text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _read(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8", newline="") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def _write(target: str, relative: str, text: str) -> None:
    with project_files.open_regular(target, relative, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def merge_config(current: "Dict[str, object]", template: "Dict[str, object]") -> List[str]:
    """Add to ``current`` what the template has and it lacks. Returns one line per addition."""
    added = []
    for key, value in template.items():
        if key.startswith("$") or key in current:
            continue
        current[key] = value
        added.append("added setting %s: %s" % (key, SETTING_NOTES.get(key, "new in this version")))
    paths, wanted = current.get("protected_paths"), template.get("protected_paths")
    if isinstance(paths, list) and isinstance(wanted, list):
        for path in wanted:
            if path not in paths:
                paths.append(path)
                added.append("added protected path %s" % path)
    return added


def _managed_files(target: str, files: dict) -> "Dict[str, str]":
    """The current text of every file the wizard manages in this project, by relative path."""
    codex, adapters, roles = _osgen()
    from osgen.text import read_template  # noqa: E402  (adapters/ is on the path after _osgen)

    fresh = {}  # type: Dict[str, str]
    skills = codex.find_skills(REPO_ROOT, include_labs=False)
    has_skills = any(rel.startswith(".agents/skills/") for rel in files)
    if "AGENTS.md" in files or has_skills:
        if "AGENTS.md" in files:
            fresh["AGENTS.md"] = codex.render_agents_md(roles, [name for name, _ in skills])
        for name, source in skills:
            for folder, dirs, names in os.walk(source):
                dirs[:] = sorted(d for d in dirs if not (folder == source and d in codex.SKIPPED_SKILL_DIRS) and not d.startswith("."))
                for filename in sorted(names):
                    text = _read(os.path.join(folder, filename))
                    if text is not None and not filename.startswith("."):
                        relative = os.path.relpath(os.path.join(folder, filename), source).replace(os.sep, "/")
                        fresh[".agents/skills/%s/%s" % (name, relative)] = text
    if adapters.GEMINI_FILE in files:
        fresh[adapters.GEMINI_FILE] = read_template("harnesses", "GEMINI.md")
    if adapters.CURSOR_RULE in files:
        fresh[adapters.CURSOR_RULE] = read_template("harnesses", "sotacommand.mdc")
    if adapters.FLAT_FILE in files:
        fresh[adapters.FLAT_FILE] = adapters.render_flat(REPO_ROOT, roles)
    if any(rel.startswith(".github/agents/") for rel in files):
        for name in sorted(os.listdir(COPILOT_AGENTS)):
            text = _read(os.path.join(COPILOT_AGENTS, name))
            if name.endswith(".agent.md") and text is not None:
                fresh[".github/agents/" + name] = text
    answers_text = _read(_native(target, "profile/answers.json"))
    if "TEAM.md" in files and answers_text is not None:
        try:
            script = interview_mod.load_script()
            answers = interview_mod.normalize(script, json.loads(answers_text))
            fresh["TEAM.md"] = interview_mod.render_team(script, answers, interview_mod.display_folder(target))
        except (ValueError, KeyError):
            pass  # answers from an older interview that no longer validate: leave the card alone
    return fresh


def _skill_hashes(record: "Dict[str, str]") -> "Dict[str, str]":
    """The skills installer's per-file hashes, from the wizard's own record."""
    prefix = ".agents/skills/"
    return dict(sorted((rel[len(prefix):], sha) for rel, sha in record.items()
                       if rel.startswith(prefix) and rel.count("/") >= 3 and not re.search(r"\.new\d*$", rel)))


def _review_copy(target: str, relative: str, files: dict) -> str:
    """Reuse a review file only when it still matches its last recorded contents."""
    number = 1
    while True:
        beside = relative + (".new" if number == 1 else ".new%d" % number)
        if not os.path.lexists(_native(target, beside)):
            return beside
        if beside in files and _sha256(project_files.checked(target, beside)) == files[beside]:
            return beside
        number += 1


def update(target: str, dry_run: bool = False) -> Tuple[List[str], List[str]]:
    """Bring ``target`` up to this copy's version. Returns (report lines, files kept with a .new beside them)."""
    if not os.path.isdir(target):
        raise ValueError("target folder does not exist: %s" % target)
    if not os.path.isfile(_native(target, RECORD)):
        raise ValueError("no install record in %s; run install first" % target)
    _preflight_install(target)
    files = read_record(target)
    before = installed_version(target)
    report = []  # type: List[str]
    kept = []  # type: List[str]
    writes = []  # type: List[Tuple[str, str, str]]
    record = dict(files)

    # The settings file first: if it is broken, stop before anything is written.
    config_path = _native(target, "os.config.json")
    config_text = _read(config_path)
    config_plan = None
    if config_text is not None:
        from collections import OrderedDict
        try:
            config = json.loads(config_text, object_pairs_hook=OrderedDict)
            if not isinstance(config, dict):
                raise ValueError("it must hold a JSON object")
        except ValueError as exc:
            raise ValueError("os.config.json can't be read (%s); fix it, then run update again" % exc)
        with open(os.path.join(TEMPLATES, "os.config.json"), encoding="utf-8") as handle:
            template = json.load(handle, object_pairs_hook=OrderedDict)
        added = merge_config(config, template)
        if added:
            config_plan = (json.dumps(config, indent=2, ensure_ascii=False) + "\n", config_text)
            backup = "os.config.json.bak"
            stamp = 1
            while os.path.lexists(_native(target, backup)):
                stamp += 1
                backup = "os.config.json.bak%d" % stamp  # never replace an earlier backup
            report.append("os.config.json: %d addition(s); your existing settings are unchanged%s" % (
                len(added), "" if dry_run else "; backup in %s" % backup))
            report += ["  " + line for line in added]
        else:
            report.append("os.config.json: nothing to add")

    for relative, text in sorted(_managed_files(target, files).items()):
        path = _native(target, relative)
        current = _read(path)
        new_hash = _text_hash(text)
        if current is None and os.path.lexists(path):
            current = ""  # present but not readable as text: never treat it as missing
        if current is None:
            if relative in files:
                report.append("left alone: %s (you removed it)" % relative)
            elif relative.startswith(".agents/skills/"):
                writes.append((relative, text, "x"))
                record[relative] = new_hash
                report.append("%s %s (new)" % ("would add" if dry_run else "added", relative))
            continue
        if _text_hash(current) == new_hash:
            # Matching bytes alone do not transfer ownership to the installer.
            continue
        if relative in files and _sha256(path) == files[relative]:
            writes.append((relative, text, "w"))
            record[relative] = new_hash
            report.append("%s %s" % ("would update" if dry_run else "updated", relative))
        else:
            beside = _review_copy(target, relative, files)
            present = os.path.lexists(_native(target, beside))
            if not present or files.get(beside) != new_hash:
                writes.append((beside, text, "w" if present else "x"))
            record[beside] = new_hash
            kept.append(relative)
            report.append("kept your %s (you changed it); the new version is beside it as %s" % (relative, beside))

    for relative, _, _ in writes:
        project_files.checked(target, relative)
    if config_plan:
        project_files.checked(target, backup)
    privacy = _private_git_files(target, dry_run)
    if not dry_run:
        if config_plan is not None:
            unchanged = files.get("os.config.json") == _sha256(config_path)
            with project_files.open_regular(target, backup, "x", encoding="utf-8", newline="\n") as handle:
                handle.write(config_plan[1])
            _write(target, "os.config.json", config_plan[0])
            if unchanged:
                record["os.config.json"] = _sha256(config_path)
        for relative, text, mode in writes:
            with project_files.open_regular(target, relative, mode, encoding="utf-8", newline="\n") as handle:
                handle.write(text)
        state_path = _native(target, TOOL_OWNED[0])
        if os.path.isfile(state_path):
            names = sorted({rel.split("/")[2] for rel in record if rel.startswith(".agents/skills/") and rel.count("/") >= 3})
            try:
                state = json.loads(_read(state_path) or "{}")
                listed, listed_hashes = sorted(state.get("managed", [])), state.get("hashes", {})
            except (ValueError, AttributeError):
                listed, listed_hashes = [], {}
            if names != listed or listed_hashes != _skill_hashes(record):
                _write(target, TOOL_OWNED[0], json.dumps({"installer": "tools/wizard/wizard.py update", "managed": names,
                                               "hashes": _skill_hashes(record)}, indent=2) + "\n")
                record[TOOL_OWNED[0]] = _sha256(state_path)
        if record != files or before != current_version() or config_plan is not None:
            _save_record(target, record)
    now = current_version()
    if len(report) == 1 and report[0].endswith("nothing to add") and before == now:
        report.append("everything is already up to date")
    report.extend(privacy)
    report.append("version: %s -> %s" % (before or "not recorded", now))
    plugin, market = _plugin_names()
    report.append("Claude Code users: also run `claude plugin marketplace update %s` and `claude plugin update %s@%s`." % (market, plugin, market))
    return report, kept


# --------------------------------------------------------------------------- uninstall


def _uninstall_catalog() -> set:
    """Names this distribution can install, independent of the target's editable record."""
    codex, adapters, _ = _osgen()
    from osgen.outputs import IGNORED_NAMES, IGNORED_SUFFIXES

    names = {name for name, _ in PROJECT_FILES}
    names.update(interview_mod.OUTPUTS)
    names.update(("AGENTS.md", adapters.GEMINI_FILE, adapters.CURSOR_RULE, adapters.FLAT_FILE, TOOL_OWNED[0]))
    names.update(".github/agents/" + name for name in os.listdir(COPILOT_AGENTS) if name.endswith(".agent.md"))
    for skill, source in codex.find_skills(REPO_ROOT, include_labs=True):
        for folder, dirs, filenames in os.walk(source):
            dirs[:] = [d for d in dirs if d not in IGNORED_NAMES and not d.endswith(IGNORED_SUFFIXES)
                       and not (folder == source and d in codex.SKIPPED_SKILL_DIRS)]
            for name in filenames:
                if name in IGNORED_NAMES or name.endswith(IGNORED_SUFFIXES):
                    continue
                path = os.path.relpath(os.path.join(folder, name), source).replace(os.sep, "/")
                names.add(".agents/skills/%s/%s" % (skill, path))
    return names


def _uninstall_record(data: bytes) -> dict:
    record = json.loads(data)
    files = record.get("files") if isinstance(record, dict) else None
    if not isinstance(files, dict):
        raise ValueError("uninstall requires a valid files table in the install record")
    catalog = _uninstall_catalog()
    for relative, digest in files.items():
        # Update writes numbered .new copies only for generated adapters, skills and the team card.
        base = re.sub(r"\.new(?:[2-9]|[1-9][0-9]+)?$", "", relative)
        updatable = (base in {"AGENTS.md", "TEAM.md", "GEMINI.md", "SOTACOMMAND.prompt.md"}
                     or base.startswith((".cursor/rules/", ".github/agents/", ".agents/skills/"))
                     and base != TOOL_OWNED[0])
        if relative not in catalog and not (base != relative and base in catalog and updatable):
            raise ValueError("unrecognized managed file %r; uninstall stopped before removing files" % relative)
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("invalid recorded digest for %r" % relative)
    return files


def _uninstall_plan(tree, files):
    kept, remove, report = [], [], []
    for relative in sorted(files):
        actual = tree.read(relative, digest=True)
        if actual is None:
            continue
        if relative != TOOL_OWNED[0] and actual != files[relative]:
            kept.append(relative)
            report.append("kept %s (changed since install)" % relative)
        else:
            remove.append(relative)
    skills = sorted({rel.split("/")[2] for rel in kept if rel.startswith(".agents/skills/")})
    if skills:
        # Preflight even if a previous record omitted the adapter's bookkeeping file.
        tree.read(TOOL_OWNED[0], digest=True)
    return kept, remove, report, skills


def _uninstall_from_tree(tree, target: str, dry_run: bool) -> Tuple[List[str], List[str]]:
    raw = tree.read(RECORD)
    if raw is None:
        return ["nothing to uninstall: no %s in %s" % (RECORD, target)], []
    files = _uninstall_record(raw)
    kept, remove, report, skills = _uninstall_plan(tree, files)
    if skills and TOOL_OWNED[0] in remove:
        remove.remove(TOOL_OWNED[0])
    if not kept:
        remove.append(RECORD)
    verb = "would remove" if dry_run else "removed"
    report.extend("%s %s" % (verb, rel) for rel in remove)
    if dry_run:
        return report, kept
    # Keep the original record through removal. If interrupted, missing entries are safe to retry.
    for rel in remove:
        if rel != RECORD:
            tree.remove(rel)
    if kept:
        remaining = {rel: files[rel] for rel in kept}
        if skills:
            state = {"installer": "tools/wizard/wizard.py uninstall", "managed": skills, "hashes": _skill_hashes(remaining)}
            encoded = (json.dumps(state, indent=2) + "\n").encode("utf-8")
            tree.replace(TOOL_OWNED[0], encoded)
            remaining[TOOL_OWNED[0]] = hashlib.sha256(encoded).hexdigest()
        record = {"installer": "tools/wizard/wizard.py", "version": current_version(), "files": dict(sorted(remaining.items()))}
        tree.replace(RECORD, (json.dumps(record, indent=2) + "\n").encode("utf-8"))
    else:
        tree.remove(RECORD)
    tree.prune(list(files) + [RECORD])
    return report, kept


def uninstall(target: str, dry_run: bool = False) -> Tuple[List[str], List[str]]:
    """Remove only cataloged, in-project files and keep owner edits."""
    from uninstall_tree import UninstallTree

    if not os.path.isdir(target):
        raise ValueError("target folder does not exist: %s" % target)
    try:
        with UninstallTree(target) as tree:
            return _uninstall_from_tree(tree, target, dry_run)
    except OSError as exc:
        raise ValueError("uninstall could not safely access the project: %s" % exc) from exc


# --------------------------------------------------------------------------- check


def diagnose(target: str) -> Tuple[List[str], dict]:
    """Return local details and a shareable summary built only from fixed strings."""
    import os_config
    import protect_team
    import session_open

    lines = []
    checks = {}

    def record(name, status, action=""):
        checks[name] = {"status": status}
        if action:
            checks[name]["action"] = action

    def result():
        ready = all(item["status"] != "error" for item in checks.values())
        return lines, {"schema_version": 1, "ready": ready, "checks": checks}

    if not os.path.isdir(target):
        lines.append("MISSING project folder")
        record("target", "error", "Choose an existing project folder or run install with --create.")
        return result()

    try:
        for relative in [name for name, _ in PROJECT_FILES] + list(interview_mod.OUTPUTS) + [RECORD]:
            project_files.checked(target, relative)
    except (OSError, ValueError):
        lines.append("INVALID project entry. Check for links or unexpected file types in the project.")
        record("project_files", "error", "Use regular project files and directories without links.")
        return result()

    missing = []
    for relative, _ in PROJECT_FILES:
        present = os.path.isfile(_native(target, relative))
        lines.append("%s %s" % ("OK     " if present else "MISSING", relative))
        if not present:
            missing.append(relative)
    if missing:
        record("project_files", "error", "Run install with --dry-run to preview restoring the missing files.")
        checks["project_files"]["missing"] = missing
    else:
        record("project_files", "ok")

    files = {}
    if os.path.isfile(_native(target, RECORD)):
        try:
            files = read_record(target)
        except (OSError, ValueError):
            lines.append("INVALID %s. Restore a valid install record before updating or uninstalling." % RECORD)
            record("record", "error", "Review the install record before updating or uninstalling.")
        else:
            stamped, now = installed_version(target), current_version()
            if stamped == now:
                lines.append("OK      version %s" % now)
                record("record", "ok")
            else:
                lines.append("INFO    installed with version %s. This copy is %s. Preview an update with --dry-run." % (
                    stamped or "(not recorded)", now))
                record("record", "info", "Preview the version change with update --dry-run.")
    else:
        record("record", "info", "No install record. Run install to manage updates.")

    for relative, label in (("profile/owner.md", "who you are and your rules"), ("TEAM.md", "your team card")):
        present = os.path.isfile(_native(target, relative))
        lines.append("%s %s (%s%s)" % ("OK     " if present else "INFO   ", relative, label,
                                       "" if present else "; not written yet: run the interview"))
    try:
        helpers = protect_team.helpers_on(target)
        choices = {helper["id"] for helper in interview_mod.load_script()["helpers"]}
        if helpers is not None and not set(helpers).issubset(choices):
            raise protect_team.TeamError("unknown helper")
        if helpers is None and ("profile/answers.json" in files or os.path.isfile(_native(target, "profile/owner.md"))):
            raise protect_team.TeamError("missing choices")
    except protect_team.TeamError:
        lines.append("INVALID profile/answers.json. Restore the saved helper choices or review the interview again.")
        record("interview", "error", "Restore profile/answers.json or review the interview with the owner.")
        helpers = None
    else:
        if helpers is None:
            record("interview", "info", "Run interview to personalize the team.")
        else:
            record("interview", "ok")

    git = interview_mod.is_git_project(target)
    if helpers and "builder" in helpers:
        lines.append("%s git project (the Builder needs one%s)" % (
            "OK     " if git else "INFO   ", "" if git else ". See the setup instructions before staging files"))
    if not git:
        record("privacy", "info", "After git init, run update before staging any files.")
    else:
        exposed = _exposed_files(target, include_untracked=True)
        if exposed is None:
            lines.append("INFO    Git index could not be checked. Review private files before sharing.")
            record("privacy", "info", "Check Git exclusions and tracked files manually.")
        elif exposed:
            lines.append("WARNING %d private file(s) tracked or visible to Git. Check exclusions and history." % exposed)
            record("privacy", "error", "Review tracked files and exclusions before sharing. Updates cannot erase history.")
        else:
            record("privacy", "ok")

    hiding = [name for name in HERMES_OVERRIDES if os.path.isfile(_native(target, name))]
    if hiding:
        lines.append("INFO    %s present: Hermes Agent reads it instead of AGENTS.md, so the team won't load there" % " and ".join(hiding))
    agents_md = os.path.isfile(os.path.join(target, "AGENTS.md"))
    lines.append("%s AGENTS.md (harness-neutral entry point)" % ("OK     " if agents_md else "INFO   "))
    try:
        config, _ = os_config.load_config(target)
        caps = (config or {}).get("memory_caps")
        if isinstance(caps, list):
            for entry in caps:
                if isinstance(entry, dict) and isinstance(entry.get("path"), str):
                    project_files.checked(target, entry["path"].strip().replace("\\", "/"))
        report, problems, _ = session_open.build_report({}, target)
        lines.extend(report)
    except (OSError, ValueError, os_config.ConfigError):
        problems = True
        lines.append("INVALID configuration or memory path. Check os.config.json and use regular project files.")
    if problems:
        record("session", "error", "Run check without --json locally to inspect memory, configuration and boot details.")
    else:
        record("session", "ok")
    return result()


def check(target: str) -> Tuple[List[str], bool]:
    """Retain the original Python API for callers that only need the local report."""
    lines, summary = diagnose(target)
    return lines, summary["ready"]


# --------------------------------------------------------------------------- interview

GIT_HINT = (
    "wizard: note: the Builder works in its own copy of your project, which it makes with git. This folder isn't a\n"
    "wizard: git project yet. After git init, run wizard.py update for this folder to add privacy exclusions.\n"
    "wizard: Review git status before staging individual files. The Builder needs a first commit."
)



def run_interview(target: str, answers_file: Optional[str], redo: bool, dry_run: bool) -> int:
    if not os.path.isdir(target):
        sys.stderr.write("wizard: error: target folder does not exist: %s\n" % target)
        return EXIT_USAGE
    if os.path.realpath(target) == os.path.realpath(REPO_ROOT):
        sys.stderr.write("wizard: error: run the interview for your own project folder, not the SOTACOMMAND clone itself\n")
        return EXIT_USAGE
    script = interview_mod.load_script()
    try:
        existing = [rel for rel in interview_mod.OUTPUTS if os.path.exists(_native(target, rel))]
        if existing and not redo:
            raise interview_mod.InterviewError(
                "%s already exist(s). Your answers are safe. To replace them with new answers, add --redo" % ", ".join(existing))
        if answers_file:
            try:
                with open(os.path.expanduser(answers_file), encoding="utf-8") as handle:
                    raw = json.load(handle)
            except (OSError, ValueError) as exc:
                sys.stderr.write("wizard: error: can't read the answers file: %s\n" % exc)
                return EXIT_USAGE
        else:
            try:
                raw = interview_mod.ask_in_terminal(script, input, print)
            except (EOFError, KeyboardInterrupt):
                sys.stderr.write("\nwizard: interview stopped; nothing was written\n")
                return EXIT_PROBLEMS
        answers = interview_mod.normalize(script, raw)
        _preflight_install(target)
        private_status = _private_git_files(target, dry_run)
        lines, written = interview_mod.write_outputs(script, answers, target, redo, dry_run)
        lines += private_status
    except (interview_mod.InterviewError, ValueError, OSError) as exc:
        sys.stderr.write("wizard: %s\n" % exc)
        return EXIT_PROBLEMS
    if written:
        write_record(target, written)
        # An agent's temporary answers file: profile/answers.json now holds the copy.
        scratch = _native(target, ".sotacommand/answers.json")
        if answers_file and os.path.isfile(scratch) and os.path.realpath(os.path.expanduser(answers_file)) == os.path.realpath(scratch):
            os.remove(scratch)
            lines.append("removed the temporary .sotacommand/answers.json (your answers are in profile/answers.json)")
    print("\n".join(lines))
    names = ", ".join(answers["helpers"]) or "none"
    print("wizard: %s for %s (%s). Helpers on: %s." % (
        "dry run, nothing written" if dry_run else "interview saved", answers["project"], answers["name"], names))
    if not dry_run:
        print("wizard: open TEAM.md in your project: it is your team card.")
        if "builder" in answers["helpers"] and not interview_mod.is_git_project(target):
            print(GIT_HINT)
        harness = interview_mod.HARNESS_FOR_TOOL[answers["tool"]]
        print("wizard: your tool uses --harness %s. If you haven't installed for it yet: "
              "python3 tools/wizard/wizard.py install --target %s --harness %s" % (
                  harness, interview_mod.quoted_path(target), harness))
    return EXIT_OK


# --------------------------------------------------------------------------- memory


def memory(target: str, query: Optional[str]) -> int:
    """Give every harness the same handoff history and source lines as the plugin."""
    import os_config
    import recall

    try:
        project_files.checked(target, "os.config.json")
        config, _ = os_config.load_config(target)
        if config is None:
            raise ValueError("no os.config.json in this folder. Choose an installed project")
        if query is not None:
            hits = recall.search(target, query)
            if not hits:
                sys.stderr.write("wizard: no matching passages in this project's memory\n")
                return EXIT_PROBLEMS
            print(recall.render(hits), end="")
        else:
            name, created = recall.save_handoff(target)
            print("wizard: %s .sotacommand/history/%s" % ("saved" if created else "unchanged", name))
    except (OSError, ValueError, os_config.ConfigError) as exc:
        sys.stderr.write("wizard: memory: %s\n" % exc)
        return EXIT_PROBLEMS
    return EXIT_OK


# --------------------------------------------------------------------------- demo


def demo() -> int:
    """Exercise the real installer, policy hook and memory search without a user project."""
    import io
    import tempfile
    import protect_team
    import recall

    script = interview_mod.load_script()
    answers = interview_mod.normalize(script, {
        "name": "Studio lead", "project": "Night School", "kind": "artist",
        "what": "We host evening printmaking workshops.",
        "helpers": ["researcher", "repurposer"],
        "focus": {"researcher": "Compare two rooms for our printmaking workshop."},
    })
    print("SOTACOMMAND  /  Night School  /  Offline demo")
    print("Sample interview and hook events. No agent or API key needed.\n")
    with tempfile.TemporaryDirectory(prefix="sotacommand-demo-") as target:
        _, skipped = install(target, ["generic"])
        if skipped:
            raise ValueError("could not install all sample skills")
        _, written = interview_mod.write_outputs(script, answers, target)
        write_record(target, written)
        card = _read(_native(target, "TEAM.md")) or ""
        prompt = "Researcher: " + answers["focus"]["researcher"]
        if prompt not in card:
            raise ValueError("the sample team card is missing its first assignment")
        print("1  TEAM.md")
        print("   " + prompt)

        print("2  Check who can take the job")
        for role, expected in (("researcher", "allowed"), ("builder", "denied")):
            event = {"tool_name": "Agent", "tool_input": {"subagent_type": role}}
            output = io.StringIO()
            code = protect_team.main(["--root", target], stdin=io.StringIO(json.dumps(event)), stdout=output)
            response = json.loads(output.getvalue() or "{}")
            decision = response.get("hookSpecificOutput", {}).get("permissionDecision")
            actual = "allowed" if not response else "denied" if decision == "deny" else "unknown"
            if code or actual != expected:
                raise ValueError("unexpected team policy result for " + role)
            print("   %s %s" % (role, actual))

        print("3  Recall a decision after the handoff changes")
        _write(target, "memory/HANDOFF.md", "We booked the courtyard studio. It has 24 seats.\n")
        archived = recall.archive_handoff(target)
        _write(target, "memory/HANDOFF.md", "Next job: prepare the invitation.\n")
        hits = recall.search(target, "courtyard", limit=1)
        if not archived or not hits or not hits[0][0].endswith("/" + archived):
            raise ValueError("could not recall the previous handoff")
        print("   " + hits[0][2])
        print("   Source: %s:%d" % hits[0][:2])
        _, ready = check(target)
        if not ready:
            raise ValueError("the sample project failed its health check")
    print("\nwizard: ready (demo project removed)")
    print("Next: open the SOTACOMMAND folder in your AI tool and type WIZARD.")
    return EXIT_OK


# --------------------------------------------------------------------------- cli


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wizard.py",
        description="Set SOTACOMMAND up in a project, for any agent harness. The agent-facing procedure is WIZARD.md.",
        epilog="Exit codes: 0 ok, 1 a check failed or something was skipped, 2 usage error.",
    )
    sub = parser.add_subparsers(dest="command")
    sub.required = True
    sub.add_parser("doctor", help="check this machine")
    sub.add_parser("demo", help="try a temporary team, a policy decision and memory recall offline")
    inst = sub.add_parser("install", help="install SOTACOMMAND into a project folder")
    inst.add_argument("--target", required=True, help="your project folder")
    inst.add_argument("--harness", action="append", choices=HARNESSES,
                      help="claude, codex, copilot, cursor, gemini, hermes, flat or generic (repeatable; default generic)")
    inst.add_argument("--create", action="store_true", help="make the project folder if it doesn't exist yet")
    inst.add_argument("--include-labs", action="store_true", help="also install experimental skills from labs/")
    inst.add_argument("--dry-run", action="store_true", help="say what would be written, write nothing")
    qst = sub.add_parser("questions", help="print the interview questions, for an agent to ask in chat")
    qst.add_argument("--json", action="store_true", help="print the raw question script as JSON")
    itv = sub.add_parser("interview", help="answer a few plain questions; writes your profile and team card")
    itv.add_argument("--target", required=True, help="your project folder")
    itv.add_argument("--answers", help="a JSON file of answers (from an agent); without it, you are asked on the terminal")
    itv.add_argument("--redo", action="store_true", help="replace the profile and team card from an earlier interview")
    itv.add_argument("--dry-run", action="store_true", help="check the answers and say what would be written")
    chk = sub.add_parser("check", help="check that a project is set up")
    chk.add_argument("--target", required=True, help="your project folder")
    chk.add_argument("--json", action="store_true", help="return status and next actions without project paths or answers")
    mem = sub.add_parser("memory", help="save a handoff or find a decision in local project notes")
    mem.add_argument("--target", required=True, help="your installed project folder")
    choice = mem.add_mutually_exclusive_group(required=True)
    choice.add_argument("--save", action="store_true", help="archive the current memory/HANDOFF.md if it changed")
    choice.add_argument("--find", metavar="WORDS", help="search private notes and show matching passages with file and line")
    upd = sub.add_parser("update", help="bring an installed project up to this version, keeping every file you changed")
    upd.add_argument("--target", required=True, help="your project folder")
    upd.add_argument("--dry-run", action="store_true", help="say what would change, change nothing")
    uni = sub.add_parser("uninstall", help="remove what install wrote, keeping every file you changed")
    uni.add_argument("--target", required=True, help="your project folder")
    uni.add_argument("--dry-run", action="store_true", help="say what would be removed, remove nothing")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "demo":
        try:
            return demo()
        except (OSError, ValueError) as exc:
            sys.stderr.write("wizard: demo failed: %s\n" % exc)
            return EXIT_PROBLEMS
    if args.command == "doctor":
        lines, ok = doctor()
        print("\n".join(lines))
        return EXIT_OK if ok else EXIT_PROBLEMS
    if args.command == "questions":
        script = interview_mod.load_script()
        print(json.dumps(script, indent=2, ensure_ascii=False) if args.json else interview_mod.render_questions(script), end="" if not args.json else "\n")
        return EXIT_OK
    target = os.path.abspath(os.path.expanduser(args.target))
    if args.command == "memory":
        return memory(target, args.find)
    if args.command == "interview":
        return run_interview(target, args.answers, args.redo, args.dry_run)
    if args.command == "install":
        try:
            create = args.create and not os.path.exists(target)
            if create and args.dry_run:
                import tempfile
                print("would create the folder %s" % target)
                with tempfile.TemporaryDirectory(prefix="wizard-preview-") as preview:
                    lines, skipped = install(preview, args.harness or ["generic"], args.include_labs,
                                             True, preview_new_folder=target)
            else:
                if create:
                    os.makedirs(target)
                    print("created the folder %s" % target)
                lines, skipped = install(target, args.harness or ["generic"], args.include_labs, args.dry_run)
        except (OSError, ValueError) as exc:
            sys.stderr.write("wizard: error: %s\n" % exc)
            return EXIT_USAGE
        print("\n".join(lines))
        print("wizard: %s" % ("dry run, nothing written" if args.dry_run else "install finished in %s" % target))
        return EXIT_PROBLEMS if skipped else EXIT_OK
    if args.command == "update":
        try:
            lines, kept = update(target, args.dry_run)
        except (OSError, ValueError) as exc:
            sys.stderr.write("wizard: error: %s\n" % exc)
            return EXIT_USAGE
        print("\n".join(lines))
        print("wizard: %s" % ("dry run, nothing changed" if args.dry_run else "update finished in %s%s" % (
            target, "; %d file(s) of yours kept, new versions beside them" % len(kept) if kept else "")))
        return EXIT_PROBLEMS if kept else EXIT_OK
    if args.command == "uninstall":
        try:
            lines, kept = uninstall(target, args.dry_run)
        except ValueError as exc:
            sys.stderr.write("wizard: error: %s\n" % exc)
            return EXIT_USAGE
        print("\n".join(lines))
        if args.dry_run:
            print("wizard: dry run, nothing removed")
        else:
            print("wizard: uninstalled from %s%s" % (target, "; kept %d changed file(s)" % len(kept) if kept else ""))
        return EXIT_PROBLEMS if kept else EXIT_OK
    lines, summary = diagnose(target)
    if args.json:
        print(json.dumps(summary, sort_keys=True, indent=2))
        if "target" in summary["checks"]:
            return EXIT_USAGE
        return EXIT_OK if summary["ready"] else EXIT_PROBLEMS
    if "target" in summary["checks"]:
        sys.stderr.write("wizard: error: target folder does not exist: %s\n" % target)
        return EXIT_USAGE
    ok = summary["ready"]
    print("\n".join(lines))
    print("wizard: %s" % ("ready" if ok else "needs attention (see the lines above)"))
    return EXIT_OK if ok else EXIT_PROBLEMS


if __name__ == "__main__":
    sys.exit(main())
