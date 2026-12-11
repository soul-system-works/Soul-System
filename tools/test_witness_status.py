"""Behaviour test for tools/witness-status.py, the open witness entries (SOUL-I100).

FENCE: the record grows by entries that are opened and never closed, so a session
needs to see which entries are still Open without reading the whole log. An entry is
the `ID:` field block of operations/witness-log-format.md (inside ``` fences in real
stores). Open is the STATUS value's first word, case ignored ("Open.", "open:",
"Open — building" are open; "Opened" is not). Open entries list oldest first by
their WHEN date, the rest are counted by their first word, and an entry with no
STATUS is flagged. An entry with two STATUS lines is flagged and the last one counts
(an "Open: PR #13 …" line followed by "Closed …" was listed Open). The older shape,
a heading per entry (`## HL-W001 — title`) with `- **FIELD:**` bullets, is read too
(v3.20.0, SENSOR-BED). A log in another layout reads "no entries read", so the skills
fall back to reading the file. It is a report: exit 0 always. A first word that is
neither a known open nor a known closed word is listed as not recognised (v3.19.0,
PL16), never guessed into either class.

Entries dated from the cut-over on (FORMAT_SINCE, v3.18.0, SOUL-I103) are checked for
the shape a reporting pipeline reads: WHEN starts with a date, TYPE with one of eight
words, a headline under 150 characters, MATTERS on the three highlight words, sourced.
Older entries are never rewritten, so they are never checked.

Each case writes a log to a temp folder and runs the script as a session does.

Run: python3 tools/test_witness_status.py  (exit 0 = PASS)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

_TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "witness-status.py")

HEADER = """# Witness Log — HEATLAB

Format (operations/witness-log-format.md):

```
ID:           [project-code]-[sequential number]
STATUS:       [Open / Resolved / Escalated to Council]
```

## Entries
"""


def entry(eid, when, what, status=None, extra=""):
    lines = ["```", "ID:           " + eid, "WHEN:         " + when,
             "WHERE:        heater.py", "WHAT:         " + what, "TYPE:         Felt Wrong"]
    if extra:
        lines.append(extra)
    if status is not None:
        lines.append("STATUS:       " + status)
    return "\n".join(lines + ["```", ""]) + "\n"


LOG = HEADER + "".join([
    entry("HEATLAB-001", "2026-10-01 / first rig run", "The heater overshoots by ten "
          "kelvin at start-up.\n              It settles after a minute.", "Open"),
    entry("HEATLAB-002", "2026-10-05", "The drain tank level reads negative.", "Resolved"),
    entry("HEATLAB-003", "2026-11-20", "Two runs give different warm-up times.",
          "open: follow-up, not started"),
    entry("HEATLAB-004", "2026-09-15", "An entry written late about an old event.",
          "Open — owner to decide"),
    entry("HEATLAB-005", "2026-11-21", "An entry with its status line missing."),
    entry("HEATLAB-006", "2026-11-22", "Escalated one.", "Escalated to Council"),
    entry("HEATLAB-007", "2026-11-23", "Replaced one.", "Superseded by HEATLAB-009"),
    entry("HEATLAB-008", "2026-11-24", "Opened a ticket upstream.", "Opened a ticket"),
    entry("HEATLAB-009", "2026-11-25", "Closed with a dot.", "Resolved."),
])


class WitnessStatus(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="soul-witness-status-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def write(self, text, rel="witness.md"):
        p = os.path.join(self.dir, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)
        return p

    def run_tool(self, *args):
        r = subprocess.run([sys.executable, _TOOL, *args], capture_output=True, text=True)
        return r.returncode, r.stdout, r.stderr

    def report(self, text, *extra):
        code, out, err = self.run_tool(self.write(text), "--json", *extra)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def test_open_entries_oldest_first(self):
        rep = self.report(LOG, "--today", "2026-11-26")
        self.assertEqual([(e["id"], e["when"]) for e in rep["open"]], [
            ("HEATLAB-004", "2026-09-15"), ("HEATLAB-001", "2026-10-01"),
            ("HEATLAB-003", "2026-11-20")])
        self.assertEqual(rep["found"], 9)

    def test_what_is_its_first_words(self):
        rep = self.report(LOG, "--today", "2026-11-26")
        self.assertEqual(rep["open"][1]["what"], "The heater overshoots by ten kelvin at "
                                                 "start-up.")
        long_log = entry("HEATLAB-010", "2026-11-01", "word " * 30, "Open")
        what = self.report(long_log)["open"][0]["what"]
        self.assertEqual(len(what), 60)
        self.assertTrue(what.endswith("…"), what)

    def test_the_rest_counted_by_first_word(self):
        rep = self.report(LOG, "--today", "2026-11-26")
        self.assertEqual(rep["counts"], {"Resolved": 2, "Escalated": 1, "Superseded": 1,
                                         "Opened": 1})

    def test_part_superseded_entry_stays_open(self):
        # v3.16.1 (SIM-LAB's migration): one numbered part replaced, the rest standing.
        log = entry("HEATLAB-011", "2026-11-02", "(1) solver A (2) step 0.1 s",
                    "Open; superseded in part: (2) step size by HEATLAB-012")
        rep = self.report(log)
        self.assertEqual([e["id"] for e in rep["open"]], ["HEATLAB-011"])

    def test_superseded_in_part_forms(self):
        # v3.16.1: the part named by number or in words, several parts in one line,
        # an entry's own word first; only the first word decides open or not.
        log = (entry("HEATLAB-020", "2026-11-03", "(1) a (2) b",
                     "Open; superseded in part: (2) the step size by HEATLAB-021")
               + entry("HEATLAB-021", "2026-11-04", "Words, no numbers.",
                       "Open; superseded in part: the pump pin by HEATLAB-022; "
                       "the solver by HEATLAB-023")
               + entry("HEATLAB-022", "2026-11-05", "Resolved, one part replaced.",
                       "Resolved; superseded in part: the fallback by HEATLAB-023")
               + entry("HEATLAB-023", "2026-11-06", "The replacing entry.", "Open"))
        rep = self.report(log)
        self.assertEqual([e["id"] for e in rep["open"]],
                         ["HEATLAB-020", "HEATLAB-021", "HEATLAB-023"])
        self.assertEqual(rep["counts"], {"Resolved": 1})
        self.assertEqual(rep["bad_superseded"], [])

    def test_superseded_by_a_missing_id_is_flagged(self):
        # A shortened id or a file path points at nothing a later session can find.
        log = (entry("HEATLAB-030", "2026-11-03", "One.",
                     "Open; superseded in part: (3) pin by -031")
               + entry("HEATLAB-031", "2026-11-04", "Two.",
                       "Superseded by .ai/plans/model.md")
               + entry("HEATLAB-032", "2026-11-05", "Three.",
                       "Superseded by HEATLAB-099, fixed by hand"))
        rep = self.report(log)
        self.assertEqual(rep["bad_superseded"], ["HEATLAB-030 -> -031",
                                                 "HEATLAB-031 -> .ai/plans/model.md",
                                                 "HEATLAB-032 -> HEATLAB-099"])
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("Superseded by an id not in this log (3", out)

    def test_every_id_in_a_by_clause_is_checked(self):
        # Review of v3.16.1: only the first id after "by" was checked.
        log = (entry("HEATLAB-050", "2026-11-03", "One.",
                     "Open; superseded in part: the pin by HEATLAB-051, -9; "
                     "the step BY HEATLAB-051 to -8 and plan.md")
               + entry("HEATLAB-051", "2026-11-04", "Two.", "Open"))
        self.assertEqual(self.report(log)["bad_superseded"],
                         ["HEATLAB-050 -> -9", "HEATLAB-050 -> -8", "HEATLAB-050 -> plan.md"])

    def test_words_numbers_and_marked_ids_are_not_flagged(self):
        log = (entry("HEATLAB-060", "2026-11-03", "One.",
                     "Superseded by `HEATLAB-061` (5) on 2026-12-01, fixed by hand "
                     "in cfb53ba at 5e-3 m2/s")
               + entry("HEATLAB-061", "2026-11-04", "Two.",
                       "Open; superseded in part: the gain by **HEATLAB-060**'s rule"))
        rep = self.report(log)
        self.assertEqual(rep["bad_superseded"], [])
        self.assertEqual(rep["superseded_form"], [])

    def test_other_spellings_of_the_mark_are_flagged(self):
        log = (entry("HEATLAB-070", "2026-11-03", "One.",
                     "Open; parts superseded: (1) a by HEATLAB-072")
               + entry("HEATLAB-071", "2026-11-04", "Two.",
                       "Open; numbers superseded by HEATLAB-072")
               + entry("HEATLAB-072", "2026-11-05", "Three.", "Open"))
        rep = self.report(log)
        self.assertEqual(rep["superseded_form"], ["HEATLAB-070", "HEATLAB-071"])
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("Superseded in neither form (2", out)

    def test_wrapped_status_line_is_read_for_the_id_check(self):
        log = entry("HEATLAB-040", "2026-11-03", "One.",
                    "Open; superseded in part: (1) the pin by",
                    extra="").replace(
            "STATUS:       Open; superseded in part: (1) the pin by\n",
            "STATUS:       Open; superseded in part: (1) the pin by\n"
            "              -041\n")
        self.assertIn("-041", log)
        self.assertEqual(self.report(log)["bad_superseded"], ["HEATLAB-040 -> -041"])

    def test_entry_with_no_status_is_flagged(self):
        rep = self.report(LOG, "--today", "2026-11-26")
        self.assertEqual(rep["no_status"], ["HEATLAB-005"])
        # A stray STATUS after the entry's closing fence is not its.
        rep = self.report(HEADER + entry("HEATLAB-011", "2026-11-01", "No status.")
                          + "STATUS: Open\n")
        self.assertEqual((rep["no_status"], rep["open"]), (["HEATLAB-011"], []))
        # An empty STATUS value counts as none.
        rep = self.report(entry("HEATLAB-012", "2026-11-01", "Empty.", ""))
        self.assertEqual(rep["no_status"], ["HEATLAB-012"])

    def test_two_status_lines_the_last_counts_and_is_flagged(self):
        # A STATUS line is updated by editing or appending; the latest is current. A
        # real entry read "Open: PR #13 …" then "Closed 2026-10-22 …" and was listed Open.
        log = entry("HEATLAB-040", "2026-10-01", "A PR waits for review.",
                    "Closed 2026-10-22, merged",
                    extra="STATUS:       Open: PR #13 waits for the owner")
        rep = self.report(HEADER + log + entry("HEATLAB-041", "2026-10-02", "One line.",
                                               "Open"), "--today", "2026-11-26")
        self.assertEqual([e["id"] for e in rep["open"]], ["HEATLAB-041"])
        self.assertEqual(rep["counts"], {"Closed": 1})
        self.assertEqual(rep["duplicate"], ["HEATLAB-040"])
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("Two STATUS lines (1): HEATLAB-040", out.splitlines())
        # Reopened: the later Open wins.
        rep = self.report(entry("HEATLAB-042", "2026-10-03", "Reopened.", "Open — again",
                                extra="STATUS:       Resolved."))
        self.assertEqual(([e["id"] for e in rep["open"]], rep["counts"]),
                         (["HEATLAB-042"], {}))

    def test_heading_inside_a_fence_does_not_end_the_entry(self):
        text = ("```\nID:           HEATLAB-043\nWHEN:         2026-10-04\n"
                "WHAT:         A shell note.\n# a comment line in the pasted output\n"
                "STATUS:       Open\n```\n")
        rep = self.report(text)
        self.assertEqual(([e["id"] for e in rep["open"]], rep["no_status"]),
                         (["HEATLAB-043"], []))

    def test_bold_status_is_read(self):
        text = ("ID:  HEATLAB-044\nWHEN: 2026-10-05\nWHAT: Bold status.\n"
                "**STATUS:** Resolved\n\nID:  HEATLAB-045\nWHEN: 2026-10-06\n"
                "WHAT: Bold open.\n**STATUS:** Open\n")
        rep = self.report(text)
        self.assertEqual(([e["id"] for e in rep["open"]], rep["counts"], rep["no_status"]),
                         (["HEATLAB-045"], {"Resolved": 1}, []))

    def test_open_over_thirty_days(self):
        rep = self.report(LOG, "--today", "2026-11-26")
        # 2026-09-15 and 2026-10-01 are more than 30 days before 2026-11-26.
        self.assertEqual(rep["old_open"], 2)
        self.assertEqual(self.report(LOG, "--today", "2026-10-10")["old_open"], 0)

    def test_text_report(self):
        code, out, err = self.run_tool(self.write(LOG), "--today", "2026-11-26")
        self.assertEqual(code, 0, err)
        lines = out.splitlines()
        self.assertTrue(lines[0].endswith(": 9 entries · 3 open (2 over 30 days) · "
                                          "Resolved 2, Escalated 1, Opened 1, "
                                          "Superseded 1"), out)
        self.assertEqual(lines[1].split()[:3], ["HEATLAB-004", "2026-09-15", "An"])
        self.assertEqual([ln.split()[0] for ln in lines[1:4]],
                         ["HEATLAB-004", "HEATLAB-001", "HEATLAB-003"])
        self.assertEqual(lines[4], "No STATUS (1): HEATLAB-005")
        # "Opened" is neither an open nor a closed word (v3.19.0, PL16).
        self.assertEqual(lines[5], "Status not recognised (1; HEATLAB-008 Opened): read "
                                   "and close or mark Open")
        self.assertEqual(len(lines), 6, out)

    def test_undated_entry_keeps_its_place(self):
        log = (entry("HEATLAB-020", "2026-10-01", "First.", "Open")
               + entry("HEATLAB-021", "Session 3 / review", "Undated.", "Open")
               + entry("HEATLAB-022", "2026-09-01", "Late, older.", "Open"))
        rep = self.report(log, "--today", "2026-10-02")
        self.assertEqual([(e["id"], e["when"]) for e in rep["open"]], [
            ("HEATLAB-022", "2026-09-01"), ("HEATLAB-020", "2026-10-01"),
            ("HEATLAB-021", "Session 3 / review")])

    def test_other_layout_reads_no_entries(self):
        text = ("# Witness\n\n## HEATLAB-001 — the heater overshoots\nSTATUS: Open\n\n"
                "## HEATLAB-002 — the tank\nStatus: Resolved\n")
        code, out, err = self.run_tool(self.write(text))
        self.assertEqual((code, err), (0, ""))
        self.assertTrue(out.strip().endswith(": no entries read (expected ID: field "
                                             "blocks, operations/witness-log-format.md)"),
                        out)
        self.assertEqual(self.report(HEADER)["found"], 0)

    # v3.20.0 (SENSOR-BED's log of 391 entries read "no entries read"): the older shape,
    # one heading per entry with `- **FIELD:**` bullets, is read too.
    HEADED = ("# Witness log — HEATLAB\n\nAppend-only, sequential IDs.\n\n"
              "## HL-W001 — The heater overshoots at start-up\n"
              "- **WHEN:** 2026-10-01 / Session 1\n"
              "- **WHERE:** `heater.py`\n"
              "- **WHAT:** Ten kelvin over for a minute, then it settles.\n"
              "- **TYPE:** Council Note — first run\n"
              "- **STATUS:** Open — owner to decide\n\n"
              "## HL-W002 — The drain tank level reads negative\n"
              "- **WHEN:** 2026-09-15 / Session 0\n"
              "- **STATUS:** Resolved (sensor offset fixed 2026-09-16). The rest\n"
              "  checked at the rig.\n\n"
              "## HL-W003 — An entry with no STATUS bullet\n"
              "- **WHEN:** 2026-10-03\n"
              "STATUS: Open (prose under a heading entry is not a field)\n\n"
              "## HL-W004 — Wrapped status\n"
              "- **WHEN:** 2026-10-04\n"
              "- **STATUS:** Resolved, and later\n"
              "  superseded by HL-W002\n\n"
              "## Notes, not an entry\n"
              "- **STATUS:** Open\n\n"
              "## HL-W005 — A heading with no bullet field is not an entry\n"
              "Just prose.\n")

    def test_heading_shaped_log_is_read(self):
        rep = self.report(self.HEADED, "--today", "2026-10-20")
        self.assertEqual(rep["found"], 4)
        # Id and title from the heading; the title is what is shown, not the WHAT bullet.
        self.assertEqual(rep["open"], [{"id": "HL-W001", "when": "2026-10-01",
                                        "what": "The heater overshoots at start-up"}])
        self.assertEqual(rep["counts"], {"Resolved": 2})
        self.assertEqual(rep["no_status"], ["HL-W003"])
        # The wrapped STATUS bullet is read for the superseded check, like a block's:
        # "superseded" stands only on the wrapped line.
        self.assertEqual(rep["superseded_form"], ["HL-W004"])
        self.assertEqual(rep["heading_shape"], [])   # all before the cut-over
        code, out, _ = self.run_tool(self.write(self.HEADED), "--today", "2026-10-20")
        self.assertEqual(out.splitlines()[0].split(": ", 1)[1],
                         "4 entries · 1 open (0 over 30 days) · Resolved 2")

    def test_heading_entries_from_the_cut_over_are_flagged(self):
        # New entries are written as field blocks (v3.18.0): a heading-shaped one dated
        # on or after the cut-over is checked like any other and flagged as well.
        log = self.HEADED + ("\n## HL-W010 — Written after the cut-over\n"
                             "- **WHEN:** 2026-12-10 / Session 9\n"
                             "- **TYPE:** Work\n"
                             "- **STATUS:** Resolved\n")
        rep = self.report(log)
        self.assertEqual(rep["heading_shape"], ["HL-W010"])
        self.assertEqual(rep["type_word"], [])
        rep = self.report(log.replace("- **TYPE:** Work", "- **TYPE:** Council Note"))
        self.assertEqual((rep["heading_shape"], rep["type_word"]), (["HL-W010"], ["HL-W010"]))
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("Entry written as a heading (1 since 2026-12-09; write new entries as "
                      "ID: field blocks, operations/witness-log-format.md): HL-W010",
                      out.splitlines())

    def test_headings_in_a_block_log_are_prose(self):
        # Review of v3.20.0: in a log with ID: blocks, a heading that starts like an id
        # (`## UTF-8 notes`, `## HEATLAB-001 follow-up`) with bold bullets is not an entry.
        log = ("# Witness\n\n## UTF-8 notes for this log\n- **STATUS:** standing rule\n\n"
               + entry("HEATLAB-001", "2026-10-01", "First.", "Open")
               + "\n## HEATLAB-001 follow-up checklist\n- **STATUS:** Open — two items\n\n"
               + entry("HEATLAB-002", "2026-10-02", "Second.", "Resolved"))
        rep = self.report(log, "--today", "2026-10-20")
        self.assertEqual(rep["found"], 2)
        self.assertEqual([e["id"] for e in rep["open"]], ["HEATLAB-001"])
        self.assertEqual((rep["counts"], rep["unclassified"]), ({"Resolved": 1}, []))

    def test_mixed_log_reads_dated_headings_and_both_block_ids(self):
        # Second review of v3.20.0: a heading log whose next capture is a block stopped
        # being read. In a log with blocks, a heading with a dated WHEN bullet is still an
        # entry; a block id may carry letters before its number (HL-W004), the style
        # such a log moves on with.
        log = (self.HEADED.split("## HL-W003")[0]
               .replace("Resolved (sensor offset fixed 2026-09-16)", "Open (offset unknown)")
               + entry("HL-003", "2026-10-05", "The first block entry.", "Open")
               + entry("HL-W004", "2026-10-06", "A block in the heading id style.", "Open"))
        rep = self.report(log, "--today", "2026-10-20")
        self.assertEqual(rep["found"], 4)
        self.assertEqual([e["id"] for e in rep["open"]],
                         ["HL-W002", "HL-W001", "HL-003", "HL-W004"])
        # Third review: the date may come anywhere in WHEN (`Session 1 / 2026-10-01`).
        rep = self.report(log.replace("2026-10-01 / Session 1", "Session 1 / 2026-10-01"),
                          "--today", "2026-10-20")
        self.assertEqual(rep["found"], 4)

    def test_block_log_report_has_no_heading_line(self):
        code, out, _ = self.run_tool(self.write(LOG + self.new("HEATLAB-100")))
        self.assertNotIn("heading", out)
        self.assertEqual(self.report(LOG + self.new("HEATLAB-100"))["heading_shape"], [])

    def test_missing_and_unreadable(self):
        code, out, err = self.run_tool(self.dir)
        self.assertEqual((code, err, out.strip()), (0, "", "no witness.md"))
        p = self.write("", "bad/witness.md")
        with open(p, "wb") as f:
            f.write(b"ID: X-1\n\xff\xfe\n")
        code, out, err = self.run_tool(p)
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("witness-status: cannot read "), out)
        code, out, err = self.run_tool(self.write(LOG), "--today", "not-a-date")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("witness-status: --today wants YYYY-MM-DD"), out)

    # v3.18.0 (SOUL-I103): entries from the cut-over on carry the shape a reporting
    # pipeline reads. Entries before it are never rewritten, so they are not checked.
    def new(self, eid, when="2026-12-10 / rig trial", what="The heater settles in 40 s.",
            type_="Work", files=None, matters=None, status="Resolved", extra=()):
        lines = ["```", "ID:           " + eid, "WHEN:         " + when,
                 "WHERE:        heater.py", "WHAT:         " + what, "TYPE:         " + type_]
        if files is not None:
            lines.append("FILES:        " + files)
        if matters is not None:
            lines.append("MATTERS:      " + matters)
        lines += list(extra) + ["STATUS:       " + status, "```", ""]
        return "\n".join(lines) + "\n"

    def test_when_must_start_with_a_date(self):
        log = (self.new("HEATLAB-100", when="Session 4 / 2026-12-10")
               + self.new("HEATLAB-101", when="2026-12-10 / Session 4")
               + self.new("HEATLAB-102", when="2026-12-11T09:00")
               + self.new("HEATLAB-103", when="Session 5, after the review"))
        # HEATLAB-103 has no date: it takes the date of the entry before it.
        self.assertEqual(self.report(log)["when_not_iso"], ["HEATLAB-100", "HEATLAB-103"])
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("WHEN: does not start with a date (2 since 2026-12-09; "
                      "YYYY-MM-DD first): HEATLAB-100, HEATLAB-103", out.splitlines())

    def test_type_must_start_with_one_of_eight_words(self):
        words = ["Result", "Milestone — v2 released", "Outside — talk at the lab",
                 "Decision", "Finding?", "Problem — Failure Mode: Premature Sophistication",
                 "Concern — Felt Wrong", "Work"]
        ok = "".join(self.new("HEATLAB-{}".format(110 + i), type_=w, matters="unknown")
                     for i, w in enumerate(words))
        bad = (self.new("HEATLAB-120", type_="Failure Mode — Partial Domain Coverage")
               + self.new("HEATLAB-121", type_="result")
               + self.new("HEATLAB-122", type_="Council Note — Archivist"))
        self.assertEqual(self.report(ok)["type_word"], [])
        self.assertEqual(self.report(ok + bad)["type_word"],
                         ["HEATLAB-120", "HEATLAB-121", "HEATLAB-122"])
        code, out, _ = self.run_tool(self.write(bad))
        self.assertIn("TYPE: not one of the eight words (3 since 2026-12-09; Result, "
                      "Milestone, Outside, Decision, Finding, Problem, Concern, Work): "
                      "HEATLAB-120, HEATLAB-121, HEATLAB-122", out.splitlines())

    def test_headline_over_150_characters(self):
        first = "The layer-stack block cut the riser's warm-up error " + "a" * 99 + "."
        self.assertEqual(len(first), 152)
        log = (self.new("HEATLAB-130", what=first + " Tried on the riser only.")
               # The first sentence may wrap onto the next line.
               + self.new("HEATLAB-131", what="The pump trips at 80 % load\n"
                          "              " + "b" * 130 + ". Short second sentence.")
               + self.new("HEATLAB-132", what="Short headline. " + "c" * 200 + "."))
        self.assertEqual(self.report(log)["headline_long"], ["HEATLAB-130", "HEATLAB-131"])
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("Headline over 150 characters (2 since 2026-12-09; WHAT's first "
                      "sentence): HEATLAB-130, HEATLAB-131", out.splitlines())

    def test_highlight_without_matters(self):
        log = (self.new("HEATLAB-140", type_="Result")
               + self.new("HEATLAB-141", type_="Milestone — v2 released", matters="")
               + self.new("HEATLAB-142", type_="Outside — talk at the lab",
                          matters="unknown")
               + self.new("HEATLAB-143", type_="Finding — a slow start"))
        self.assertEqual(self.report(log)["matters_missing"], ["HEATLAB-140", "HEATLAB-141"])
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("Highlight with no MATTERS: (2 since 2026-12-09; one plain sentence "
                      "with its source, or unknown): HEATLAB-140, HEATLAB-141",
                      out.splitlines())

    def test_matters_needs_a_source_or_unknown(self):
        log = (self.new("HEATLAB-150", type_="Result",
                        matters="Operators can now start calibrating against test data. "
                                "(plan PL31; the owner, HEATLAB-057)")
               # Wrapped onto a second line, a source with brackets of its own.
               + self.new("HEATLAB-151", type_="Result",
                          matters="Operators can now trust the warm-up curve\n"
                                  "              (the owner's words (Q3), 2026-12-10)")
               + self.new("HEATLAB-152", type_="Result", matters="Unknown.")
               + self.new("HEATLAB-153", type_="Result",
                          matters="Operators can now calibrate the model.")
               + self.new("HEATLAB-154", type_="Milestone",
                          matters="(plan PL31) operators can now calibrate the model.")
               + self.new("HEATLAB-155", type_="Outside",
                          matters="Operators can now calibrate the model; see plan PL31."))
        self.assertEqual(self.report(log)["matters_unsourced"],
                         ["HEATLAB-153", "HEATLAB-154", "HEATLAB-155"])
        code, out, _ = self.run_tool(self.write(log))
        self.assertIn("MATTERS: with no source (3 since 2026-12-09; end it with the source "
                      "in parentheses, or write unknown): HEATLAB-153, HEATLAB-154, "
                      "HEATLAB-155", out.splitlines())

    def test_entries_before_the_cut_over_are_not_checked(self):
        old = (self.new("HEATLAB-160", when="Session 3 / 2026-12-08", type_="Felt Wrong",
                        what="x" * 200 + ".")
               + self.new("HEATLAB-161", when="2026-12-08", type_="Result")
               # Undated, after an old entry: old too.
               + self.new("HEATLAB-162", when="Session 3", type_="Council Note"))
        rep = self.report(old)
        self.assertEqual([rep[k] for k in ("when_not_iso", "type_word", "headline_long",
                                           "matters_missing", "matters_unsourced")],
                         [[], [], [], [], []])
        code, out, _ = self.run_tool(self.write(old))
        self.assertEqual(len(out.splitlines()), 1, out)
        # The cut-over moves with --format-since; the same entries are then checked.
        rep = self.report(old, "--format-since", "2026-12-01")
        self.assertEqual((rep["when_not_iso"], rep["type_word"], rep["headline_long"],
                          rep["matters_missing"]),
                         (["HEATLAB-160", "HEATLAB-162"], ["HEATLAB-160", "HEATLAB-162"],
                          ["HEATLAB-160"], ["HEATLAB-161"]))
        code, out, _ = self.run_tool(self.write(old), "--format-since", "12/01/2026")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("witness-status: --format-since wants YYYY-MM-DD"),
                        out)

    def test_the_example_entry_passes(self):
        # The example entry of operations/witness-log-format.md, as written.
        log = self.new(
            "HEATLAB-170", when="2026-12-10 / riser trial",
            what="The layer-stack block cut the riser's warm-up error from 6 K to 1 K. "
                 "Tried on the riser only.",
            type_="Result", files="docs/media/riser-warmup.png",
            matters="The simulator now tracks the real plant's warm-up closely enough to "
                    "start calibrating it against test data. (plan PL31; the owner, "
                    "HEATLAB-057)",
            extra=["CONSEQUENCE:  Stack goes to the other pools next."])
        rep = self.report(log)
        self.assertEqual([rep[k] for k in ("when_not_iso", "type_word", "headline_long",
                                           "matters_missing", "matters_unsourced")],
                         [[], [], [], [], []])
        self.assertEqual(rep["counts"], {"Resolved": 1})

    def test_free_text_statuses_are_listed_not_guessed(self):
        # v3.19.0 (PL16): a first word outside the known open and closed words is counted
        # under itself as before, and also listed, so a free-text open status (this
        # repo's "Raw", "Pending") is not silently out of the open list. No class is
        # guessed for it.
        log = HEADER + "".join([
            entry("HEATLAB-060", "2026-11-01", "Raw note.", "Raw — not looked at yet"),
            entry("HEATLAB-061", "2026-11-02", "Waiting.", "pending the rig data"),
            entry("HEATLAB-062", "2026-11-03", "Fixed one.", "Fixed in 1a2b3c"),
            entry("HEATLAB-063", "2026-11-04", "Built one.", "Built — v2"),
            entry("HEATLAB-064", "2026-11-05", "Declined one.", "Declined by the owner"),
            entry("HEATLAB-065", "2026-11-06", "Escalated.", "Escalated to Council"),
            entry("HEATLAB-066", "2026-11-07", "Done one.", "Done."),
            entry("HEATLAB-067", "2026-11-08", "Dropped one.", "Dropped, not needed"),
            entry("HEATLAB-068", "2026-11-09", "Closed one.", "Closed"),
            entry("HEATLAB-069", "2026-11-10", "Filed one.", "Filed upstream"),
            entry("HEATLAB-070", "2026-11-11", "Open one.", "Open"),
        ])
        rep = self.report(log, "--today", "2026-11-26")
        self.assertEqual(rep["unclassified"], [
            {"id": "HEATLAB-060", "word": "Raw"}, {"id": "HEATLAB-061", "word": "Pending"},
            {"id": "HEATLAB-069", "word": "Filed"}])
        # Counts and the open list are what they were.
        self.assertEqual([e["id"] for e in rep["open"]], ["HEATLAB-070"])
        self.assertEqual(rep["counts"], {
            "Built": 1, "Closed": 1, "Declined": 1, "Done": 1, "Dropped": 1,
            "Escalated": 1, "Filed": 1, "Fixed": 1, "Pending": 1, "Raw": 1})
        code, out, _ = self.run_tool(self.write(log), "--today", "2026-11-26")
        self.assertIn("Status not recognised (3; HEATLAB-060 Raw, HEATLAB-061 Pending, "
                      "HEATLAB-069 Filed): read and close or mark Open", out.splitlines())
        # Only known words: no key entries, no line.
        rep = self.report(entry("HEATLAB-071", "2026-11-12", "Done.", "Resolved"))
        self.assertEqual(rep["unclassified"], [])
        code, out, _ = self.run_tool(self.write(entry("HEATLAB-071", "2026-11-12", "Done.",
                                                      "Resolved")))
        self.assertNotIn("not recognised", out)

    def test_directory_prefers_dot_soul(self):
        self.write(LOG, "proj/witness.md")
        self.write(entry("HEATLAB-030", "2026-11-01", "Soul copy.", "Open"),
                   "proj/.soul/witness.md")
        code, out, err = self.run_tool(os.path.join(self.dir, "proj"), "--json")
        rep = json.loads(out)
        self.assertEqual(rep["path"], os.path.join(self.dir, "proj", ".soul", "witness.md"))
        self.assertEqual([e["id"] for e in rep["open"]], ["HEATLAB-030"])


if __name__ == "__main__":
    unittest.main()
