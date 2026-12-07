# /soul-init — history

**Source:** Built by the Artificer as the Soul System's bootstrap command (the
`@import` installer). Brought into the repo under [[SOUL-F029]]; the root derives
from the skill's own location since SOUL-A022. **Adopted:** 2026-05-19
(repo-canonical 2026-05-22). **Status:** active.
**Amended:** 2026-10-19 (mining pass 2, SOUL-202) — repo visibility before the
tracking question; an existing store outside root/`.soul/`; the Mind import relative
to the importing file (F068).
**Amended:** 2026-10-20 (v2.10.0, SOUL-I070) — the experimental secret guard:
private names, optional hand-commit hooks (own hooks directory, never overwriting,
failing open loudly), the history sweep, push-protection status.
**Amended:** 2026-10-22 (v3.4.0, SOUL-I079) — the vault: check, re-link, the third
record answer, the move.
**Amended:** 2026-10-26 (v3.5.0, SOUL-218/219) — line endings (`tools/eol.py`); the
outside-files dialog in the bottom line.
**Amended:** 2026-10-26 (v3.6.0, SOUL-I082, SOUL-A030) — rebuilt as status →
questions → carrying out over `tools/init-status.py`: fixed wording, answers remembered
in `.soul/init.md`, a `no` final until `revisit`; the register question dropped.
**Amended:** 2026-11-06 (v3.11.0, mining pass 3, SOUL-234) — `vault.py sync` and
`link --also`; wiring in `CLAUDE.local.md`; `triaged` history scans; the hand pre-push
chains to Git LFS and a merged hook keeps its other lines; `.ai/` ignored by `layout`.
**Amended:** 2026-11-12 (v3.12.0, SOUL-A032) — the `upkeep` answer: on unless the
owner says off, asked once.
**Amended:** 2026-11-13 (v3.13.0, SOUL-I092) — a plan first: one dialog with the whole
setup (use, modify, explain, not now), answers held until go; the public question
dropped; the vault as two steps with no labels, a new vault made here, tags in
Obsidian's form (SOUL-I090 weighed one written round and did not take it).
**Amended:** 2026-12-07 (v3.14.1) — one closing line when plugin updates are off:
how to turn on Claude Code auto-update (Codex refreshes Git marketplaces at start, so
nothing there). The Body asked for it: the owner turns updates on; a plugin cannot.
