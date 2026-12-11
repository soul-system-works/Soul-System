#!/usr/bin/env python3
"""Wire a project to its installed Soul System Codex plugin.

Only this managed block is replaced. Record scaffolding and tracking preferences
remain in soul-init's owner-facing workflow; this helper never chooses them.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- soul-system:codex:start -->"
END = "<!-- soul-system:codex:end -->"
CONTRACT = "operations/CLAUDE.md"
PORTABLE = "Soul contract: supplied by the installed Soul System plugin."


def instruction_file(project):
    override = project / "AGENTS.override.md"
    # An empty override is skipped by Codex. Filling it would unexpectedly hide
    # all existing AGENTS.md rules, so keep wiring in the file already active.
    return override if override.is_file() and override.read_text(encoding="utf-8").strip() else project / "AGENTS.md"


def contract_reference(text):
    for line in text.splitlines():
        if line.startswith("Soul contract: `") and line.endswith("`."):
            return Path(line[len("Soul contract: `"):-2]).expanduser()
    return None


def is_source_repo(project):
    """The Soul System source repo, recognised by content, not by path.

    Comparing against ROOT did nothing when the helper ran from the installed
    cache copy. Same rule as /soul-next step 2b and the secret guard, by public,
    tracked files only: operations/CLAUDE.md, SYSTEM-VERSION.md and
    .claude-plugin/plugin.json named soul-system, all at the checkout root.
    Never by the record: it is private, under .soul/ (a link to the maintainer's
    vault). The first form keyed on findings/open/, and review of v3.24.0
    (2026-12-11) showed it failed whenever that link was missing or broken and
    in every clone — and then wire() wrote a block into this repo's own
    hand-authored AGENTS.md. An unreadable or malformed plugin.json means not
    the source repo.
    """
    if not ((project / "operations" / "CLAUDE.md").is_file()
            and (project / "SYSTEM-VERSION.md").is_file()):
        return False
    try:
        manifest = json.loads((project / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(manifest, dict) and manifest.get("name") == "soul-system"


def block_bounds(text):
    if START not in text and END not in text:
        return None
    if text.count(START) != 1 or text.count(END) != 1:
        raise ValueError("Malformed or duplicate Soul block; review before retrying.")
    start = text.index(START)
    end = text.index(END)
    if start > end:
        raise ValueError("Reversed Soul block markers; review before retrying.")
    return start, end + len(END)


def wire(project, dry_run=False):
    """Write (or with dry_run, only print) the managed block. dry_run exists so the
    owner sees the exact block BEFORE anything is written: without it, the first
    live Codex init (2026-10-19) wrote AGENTS.md, then deleted it to ask consent."""
    (ROOT / CONTRACT).read_text(encoding="utf-8")
    if is_source_repo(project):
        raise ValueError("This is the Soul System source repo; it keeps its hand-authored "
                         "AGENTS.md. Initialize an adopting project.")
    target = instruction_file(project)
    if target.is_symlink():
        raise ValueError("Instruction file is a symlink; review its target before changing it.")
    # Preserve surrounding CRLF and arbitrary spacing: only the managed block
    # belongs to this helper, even on Windows checkouts.
    text = target.read_bytes().decode("utf-8") if target.exists() else ""
    bounds = block_bounds(text)
    block = f"""{START}
## Soul System — Codex

{PORTABLE}
Before working, use the Soul contract supplied by the SessionStart hook. If it
is absent, ask the user to run $soul-system:soul-resume to load it explicitly.
Read the existing mind.md (project root or .soul/), and the witness.md tail in its
existing layout. If both copies of a store exist, resolve the ambiguity first.
Read project CLAUDE.md, if present, for local Register and Stage declarations;
its @imports are not automatically loaded. Keep existing project instructions.
Use the same records and .soul/handoff.md as Claude. Invoke skills with $soul-system:soul-….
The completion hook requires a supported local client and explicit hook trust;
project scoping alone does not prove the gate is armed.
{END}"""
    newline = "\r\n" if "\r\n" in text else "\n"
    block = block.replace("\n", newline)
    if bounds:
        start, end = bounds
        updated = text[:start] + block + text[end:]
    else:
        updated = text + (newline * 2 if text and not text.endswith(newline * 2) else "") + block + newline
    if dry_run:
        if updated == text:
            print(f"Soul wiring is current in {target}.")
        else:
            print(f"Would {'refresh' if bounds else 'add'} this block in {target}.\n\n{block}")
        return target
    if updated != text:
        target.write_bytes(updated.encode("utf-8"))
    return target


def status(project):
    target = instruction_file(project)
    text = target.read_text(encoding="utf-8") if target.exists() else ""
    bounds = block_bounds(text)
    block = text[slice(*bounds)] if bounds else ""
    current = ROOT / CONTRACT
    installed = current.read_bytes()
    portable = PORTABLE in block.splitlines()
    legacy = contract_reference(block)
    reference = current if portable else legacy
    try:
        referenced = installed if portable else legacy.read_bytes() if legacy else None
    except OSError:
        referenced = None
    return {
        "instruction_file": str(target),
        "wiring": "portable" if portable else "legacy" if legacy else "missing",
        "contract": str(reference) if reference else None,
        "contract_readable": referenced is not None,
        "contract_matches_installed": referenced == installed,
        "instruction_file_bytes": target.stat().st_size if target.exists() else 0,
        "instruction_budget": "check host project_doc_max_bytes and the whole instruction chain",
        "installed_contract_sha256": hashlib.sha256(installed).hexdigest(),
        "gate": "unknown: verify this session's hook context and a live edit/Stop exercise",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("show", "wire", "status"))
    parser.add_argument("--project", required=True, type=Path)
    args = parser.parse_args()
    try:
        project = args.project.expanduser().resolve(strict=True)
        if not project.is_dir():
            parser.error("--project must name an existing directory")
        if args.action == "show":
            wire(project, dry_run=True)
        elif args.action == "wire":
            print(wire(project))
        else:
            print(json.dumps(status(project), indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Soul Codex wiring: {exc}\n")


if __name__ == "__main__":
    main()
