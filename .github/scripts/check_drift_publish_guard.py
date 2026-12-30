#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Play the guards of the model-drift workflow against made-up templates, days and issues.

WHY THIS CHECK EXISTS
---------------------
"LiteLLM_model_drift.yml" has two jobs, and the one that writes holds the only token that can: it
takes the template the other job made, which ran a script and two libraries nobody has reviewed yet,
and pushes it only if it is the template on main with lines taken out and the rows of its "head"
table written again, in one form that names only entries and providers the file already has.
Nothing else ever runs that rule, so a comparison turned the wrong way would be found on the day it
should have refused. This extracts the function between the "BEGIN/END template guard" markers of the
script the step runs and runs it with Node on templates that must pass and templates that must not.

WHAT IT RUNS
------------
A miniature template, and the real one, each with: nothing changed; lines deleted; a row written
again; a row written again together with a deletion; and every change the guard must refuse -- a line
added or changed, a row naming something that is no entry of the file, one testing a provider the
template does not declare, one with a condition the form does not have, one with Jinja in it, rows
exchanged, a row moved, a row repeated, a table the base did not have.

The same step keeps the pull request of the sheet corrections, whose template the other job writes and the step
pushes only if the function between the "BEGIN/END sheet guard" markers finds it equal to main's but for the value
of lines of a sheet. The gate, "dependabot-auto-merge.yml", asks the same question of that pull request before it
merges it: both load the block from ".github/scripts/steps/drift_guards.js", so this check plays it once, after
refusing a step whose block is not that one. That function is played on a miniature template and on the real one:
one value, several and one before a comment rewritten, accepted; a line added or removed, another key, an entry's
name or a comment changed, a value that is no number or flag, is zero or has too many digits, a key, a spacing, an
indentation or a comment after the value changed, a carriage return, and a sheet line outside the "model_info" of an
entry refused.

The same step keeps the two pull requests of additions, and builds the template each carries from a
provider, an id and a name per model, between the "BEGIN/END additions builder" markers. That builder
is played on the real template and on a miniature one: what it must build -- every provider, active
and commented-out anchors, a run shared by two providers -- has to be, character for character, what
the drift script's own build_additions() builds, and has to read back as the file plus those entries;
a keyless gateway's entry, written with its literal marker and, for the one whose gateway refuses a
placeholder token, the header that blanks Authorization, active or commented out; the tables of the issue step and of the builder naming exactly the providers the
script reads, as text, since a table missing one fails only on the day it is needed;
what it must refuse -- an id or a name of another spelling (a newline, a quote, Jinja, a trailing
colon), a name that is a word of the file, a provider that is no key of its table ("__proto__"
included), an item of another shape, an id already an entry or set aside, an entry with a literal key
or an "http" base other than the OVHcloud relay's to model one on, a date, a kind or a number of items out of bounds -- the script
must refuse too. Then the whole step is played against a made-up GitHub: both opened, the one to
verify as a draft and ready for review where drafts are refused; a run with the same proposals that
writes nothing; a run with others that rewrites both, keeping a ticked box and the draft; closing
when nothing is left, and not when a catalogue was not read, a provider failed or the report was not
trusted; a run that changes nothing but the days of the comments, which pushes nothing; a person's
commit with the pull request open (left alone) and without (the step fails); the script's template
differing from the one built; proposals of another shape or a status the step does not know; a failing
deletion that leaves the additions done; a commit of the other job that is not on main. The deletions,
which share the step's code with them, are played the same way: pushed and opened ready for review, a
line added refused, a person's commit failing the step, closed when nothing is left. So are the sheet
corrections: pushed with the catalogue and the figures handed over beside the template, as the others are, and opened
ready for review, a template that is not main's with sheet values rewritten refused, a catalogue or figures that are
empty, too large or not JSON refused with nothing pushed, a branch with a stale catalogue or figures moved, the same
ones again pushing nothing, other values moving the branch, closed only when no difference is
left and every catalogue it draws on was read and the report trusted, a person's commit leaving the open pull
request alone, and sheets of another shape refused.

Each pull request may carry the history of the catalogue, "docs/catalog_history.json", which the other job hands over
only when a measure changed. The step pushes it only if the function between the "BEGIN/END history guard" markers
finds every day of main's history but the newest unchanged, and the newest either rewritten or kept with one day added
after it, no later than the day after the run; the gate loads the same block. This check plays it, with a fixed day,
on both sides as text and as the objects they parse into: the newest rewritten, the day of the run or the next one
added, and the keys of a point in another order accepted; a day before the newest changed, even in type alone, or
taken out, the newest taken out, two days added, a day before the newest, a day added with the newest rewritten, a
day past the next one, a text that is not JSON or not a mapping of days, and a key that is not a day refused.

Each pull request may also carry the data the ladder page draws, "docs/ladder.json", which the other job hands over
only when one of its points moved. The step bounds it and asks a JSON object, as of the figures, and pushes it in the
template's tree; its content is the generator's, which the check that runs on the pull request holds. This check plays
it in the three pull requests: handed over, pushed in the one tree; empty or an array, refused with nothing pushed.

The deletions may take out of "docs/ROUTING.md", ".github/LiteLLM_router_contracts.yaml" and the compose check the
lines that speak only of an entry they delete, and the step pushes those files only if the function between the
"BEGIN/END companion guard" markers finds each the repository's own with whole lines taken out and nothing added,
changed or moved, each line taken naming an entry the template lost: a table row that names no other entry, the
whole mapping of such an entry under "models:" or "speech:", its whole item of a list, its placement, a router of
"placements:" left with no item, its whole declaration of LITELLM_CALLED_BY_NAME and its whole row of
LITELLM_WINDOW_UNPUBLISHED. The gate loads the same block, so this check plays it once on the drift script's own
deletion of entries of the real files -- an entry of each kind of line, two at once -- and on what they must refuse: a
row of an entry that stays, a line of prose, the placement of another entry anchored on the deleted one, a line added or
a row changed, a file that loses nothing, a mapping or an item cut short or taken without its head, a list or
"placements:" emptied, a router's contract, a line of the header, a declaration outside those two tables, a carriage
return and a file that is none of the three. The additions write, beside their template, a row of the table of each text
router a slot is given in and, for a member whose catalogue states no window, a row of LITELLM_WINDOW_UNPUBLISHED; a
specialised model, written in the pull request to verify, or in the ready one once a person kept it, gets no slot but a
row of the section of the entries called by name and one of LITELLM_CALLED_BY_NAME, in the words of the script's
SPECIALISED_KINDS and SPECIALISED_USAGES and of its reasons, to verify or kept, which this compares with the builder's.
The builder's "additionCompanions" is held to the script's addition_companions() on every scenario, and the step's
commit to holding the five files.

The order of the cascades is written by "generate_cascade_order.py", and the pull requests of the drift run carry it: the
function between the "BEGIN/END order guard" markers, held equal in this workflow and in the gate, reads the template and the
routing document of the base and of the head and accepts a head in which nothing but the order moved (the same members under the
same conditions, less those a deletion takes out; each cascade written the way the generator writes it; the rows of the "head"
table written again in the one form; the rows of a table the base's, whole, but for their rank) and answers, with it, the
head put back in the base's order, which the guards that already stood are asked of. It is played on the real template and the
real routing document, with the orders the generator writes, on what it must accept and on each thing it must refuse, and the
step is played with the ordered files the other job hands over beside the template of the additions, of the sheet corrections
and of the deletions.

The gate, "dependabot-auto-merge.yml", merges the pull request of the ready additions when its "additions guard",
between the "BEGIN/END additions guard" markers, finds the head to be the template with lines put in, each of a shape
the builder writes. It cannot load the builder, so it carries its own tables of provider labels, of the provider cells, of the cells of a row of
the routing document and of the modes, which this check compares with the builder's, and plays the guard on everything the
builder writes for the ready models in the scenarios of the additions, which it must accept, template and files beside it,
and on what it writes for the models to verify, which it must refuse. "--selftest" breaks the guard seven ways and requires
a scenario to notice each. "check_auto_merge_gate.py" plays the guard's refusals.

The workflow keeps an issue for one thing, a catalogue still unreadable at the day's last attempt, and
two more scripts decide it. The gate's, between "BEGIN/END gate", is played on made-up days: a run
started by hand and the first attempt read without asking anything; a retry reads only when the latest
earlier scheduled attempt of the same day that left an outcome left "unreadable", passing over one that
left none, a run started by hand, a run of another day, a run listed after it, an artifact of another
outcome and a run with two; the third attempt alone is the last, with the times of the earlier ones in
order; a cron it does not number fails. Its SCHEDULES are held to the crons of "on.schedule", in their
order. The gate's step that finds the answers Artificial Analysis gave earlier the same day, between "BEGIN/END day
answers", is played on made-up days too: the latest earlier run of the day on the same branch with that artifact,
whatever started it, passing over a run of another day or branch, one listed after the current run, an artifact
expired or of another name, and no run at all; the name it looks for, the one the "read" job downloads and uploads,
the file the script is given and the permission the download needs are held to one another. The issue step's, between "BEGIN/END issue", is played on made-up issues: opened at the last
attempt only, with the providers, the class of each failure and the earlier times; nothing written at an
earlier attempt or by a run started by hand; the issue the workflow kept while it reported every drift
taken over rather than doubled; closed, with a comment, by any run that reads every catalogue, a day of
deletions or of additions alone included; somebody else's issue, or one without the marker or under
another title, never written; and what the "read" job hands over refused, with nothing written, when a
word is no provider and class it knows, when the status and the catalogues named disagree, or when an
earlier time is no time.

"--selftest" proves the scenarios can fail: it breaks the function one guard at a time and requires
some scenario to notice each, then does the same to the sheet guard, the builder and the step, to the gate and to the
issue step, and reorders the crons without the gate. A guard no scenario notices is one this check
cannot vouch for. The breaks of one guard are played on every core at once and reported in their order; "--selftest
--workers 1" plays them one after the other. A break of the additions plays the builder only when it reaches the
builder, and the step only when nothing noticed it before: one notice is all a break asks for.

WHAT IT DOES NOT PROVE
----------------------
That the step calls the function on what it reads from GitHub: the wiring is checked as text. Nor that
GitHub fires a cron with "github.event.schedule" spelt as "on.schedule" writes it, holds a retry behind
the attempt before it, or lists the runs and artifacts as the made-up one does; no scheduled run can be
played here. Nor
that "the rows of the table written again" are right -- "check_compose_template.py" holds each alias
to the first member of its cascade for each of its sets of keys. Nor that GitHub answers as the made-up one
does: its answers are octokit's as the documentation gives them, not recorded, and the refusal of a
draft is matched on its status and the word "draft" alone. Node is needed on the PATH, and PyYAML
and Jinja2, since the drift script is imported to compare its build with the step's.
"""

import atexit
import base64
import concurrent.futures
import copy
import functools
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_workflow_step_files as step_files  # noqa: E402

# Where the guards both steps ask stand, one text that both scripts load.
SHARED_GUARDS = "%s/drift_guards.js" % step_files.DIRECTORY

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "LiteLLM_model_drift.yml"
GATE_WORKFLOW = ROOT / ".github" / "workflows" / "dependabot-auto-merge.yml"
TEMPLATE = ROOT / "templates" / "LiteLLM_config.yaml.j2"
STEP = "Open, update or close the drift pull requests"
BEGIN, END = "// BEGIN template guard", "// END template guard"

HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const templateProblem = new Function(input.guard + '\nreturn templateProblem;')();
process.stdout.write(JSON.stringify(input.cases.map((c) => templateProblem(c.base, c.new))));
"""

MINIATURE = """\
{% set has = {
  'Gemini': Artificial_Intelligence_LiteLLM_Gemini_API_key is string,
  'Groq': Artificial_Intelligence_LiteLLM_Groq_API_key is string,
  'OpenRouter': Artificial_Intelligence_LiteLLM_OpenRouter_API_key is string
} %}
{% set head = {
  'router': 'alpha' if has.Gemini else 'beta' if has.Groq else 'omega',
  'lite': 'tiny' if has.OpenRouter else false
} %}
model_list:
  - model_name: alpha
    litellm_params:
      model: gemini/one
  - model_name: beta
    litellm_params:
      model: groq/two
  - model_name: gamma
    litellm_params:
      model: groq/three
  - model_name: tiny
    litellm_params:
      model: openrouter/four
  - model_name: omega
    litellm_params:
      model: openai/auto/five
router_settings:
  fallbacks:
    - router:
        - alpha
        - beta
        - gamma
        - omega
"""

ROUTER_ROW = "  'router': 'alpha' if has.Gemini else 'beta' if has.Groq else 'omega',\n"
LITE_ROW = "  'lite': 'tiny' if has.OpenRouter else false\n"


def real_rows():
    text = TEMPLATE.read_text(encoding="utf-8")
    flash = next(line for line in text.splitlines(keepends=True) if line.startswith("  'flash':"))
    pro = next(line for line in text.splitlines(keepends=True) if line.startswith("  'pro':"))
    return text, flash, pro


def scenarios():
    """[(name, base, new, expected)], expected being None (accepted) or a text the reason contains."""
    real, flash, pro = real_rows()
    out = []

    def add(name, base, new, expected):
        out.append((name, base, new, expected))

    def swap(text, old, new):
        assert text.count(old) == 1, old
        return text.replace(old, new, 1)

    for label, base, router_row, lite_row, deletable in (
            ("miniature", MINIATURE, ROUTER_ROW, LITE_ROW, "  - model_name: gamma\n    litellm_params:\n      model: groq/three\n"),
            ("real template", real, flash, pro, None)):
        if deletable is None:
            gemini, groq = entry_of(real, "gemini"), entry_of(real, "groq")
            deletable = entry_block(real, next(name for name in documented_entries() if name not in (gemini, groq)))
        gone = swap(base, deletable, "")
        router = router_row.split("'")[1]
        # A row that uses only names and providers the file has.
        if label == "miniature":
            rewritten = "  'router': 'alpha' if has.Gemini else 'omega',\n"
            drifted_names = "  'router': 'alpha' if has.Gemini else 'nowhere',\n"
            other_provider = "  'router': 'alpha' if has.Cerebras else 'omega',\n"
            extra_condition = "  'router': 'alpha' if has.Gemini and 1 else 'omega',\n"
            jinja = "  'router': '{{ 1 }}',\n"
        else:
            rewritten = "  'flash': '%s' if has.Gemini else '%s' if has.Groq else false,\n" % (gemini, groq)
            drifted_names = "  'flash': '%s' if has.Gemini else 'nowhere' if has.Groq else false,\n" % gemini
            other_provider = "  'flash': '%s' if has.Cerebras else false,\n" % gemini
            extra_condition = "  'flash': '%s' if has.Gemini and 1 else false,\n" % gemini
            jinja = "  'flash': '{{ 1 }}',\n"
        tag = label + ": "
        add(tag + "nothing changed", base, base, None)
        add(tag + "lines deleted", base, gone, None)
        add(tag + "a row written again with names and providers the file has", base,
            swap(base, router_row, rewritten), None)
        add(tag + "a row written again, and lines deleted", base,
            swap(swap(base, router_row, rewritten), deletable, ""), None)
        add(tag + "a line added", base, swap(base, router_row, router_row + "  # a new comment\n"),
            "does not hold")
        add(tag + "a line changed outside the table", base,
            swap(base, "model_list:\n", "model_list:  # changed\n"), "does not hold")
        add(tag + "a row naming something that is no entry of the file", base,
            swap(base, router_row, drifted_names), "is no entry of the file")
        add(tag + "a row testing a provider the template does not declare", base,
            swap(base, router_row, other_provider), "does not declare")
        add(tag + "a row with a condition the form does not have", base,
            swap(base, router_row, extra_condition), "does not hold")
        add(tag + "a row with Jinja in it, which is no name of an entry", base,
            swap(base, router_row, jinja), "is no entry of the file")
        add(tag + "a row for a router the table does not have", base,
            swap(base, router_row, router_row.replace("'%s'" % router, "'elsewhere'", 1)), "does not hold")
        add(tag + "a row written again, then repeated", base,
            swap(base, router_row, rewritten + rewritten), "does not hold")
        add(tag + "a row written again, then moved to the end of the file", base,
            swap(base, router_row, "") + rewritten, "does not hold")
    add("miniature: rows exchanged", MINIATURE,
        swap(swap(MINIATURE, ROUTER_ROW, "@@ROUTER@@"), LITE_ROW, ROUTER_ROW.rstrip(",\n") + "\n")
        .replace("@@ROUTER@@", LITE_ROW.rstrip("\n") + ",\n"), "does not hold")
    add("a table the base did not have", swap(MINIATURE, ROUTER_ROW, "").replace(LITE_ROW, ""),
        MINIATURE.replace(ROUTER_ROW + LITE_ROW, ROUTER_ROW + LITE_ROW), "does not hold")
    return out


def load_guard():
    script = step_document()[1]["with"]["script"]
    if script.count(BEGIN) != 1 or script.count(END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each" % (BEGIN, END))
    guard = script.split(BEGIN, 1)[1].split(END, 1)[0]
    # The wiring: the step calls the function on what it reads, and a problem stops the push.
    if not re.search(r"const baseTemplate = Buffer\.from\(original\.content, 'base64'\)\.toString\('utf8'\);\s*"
                     r"const ordered = orderProblem\(baseTemplate, content\.toString\('utf8'\), true\);\s*"
                     r"const problem = ordered\.problem \|\| templateProblem\(baseTemplate, ordered\.rebuilt\);", script):
        raise SystemExit("the step does not call templateProblem on the base it read from GitHub, the head put back in the "
                         "base's order")
    if not re.search(r"if \(problem\) \{\s*core\.setFailed\([^;]*\);\s*return;\s*\}", script):
        raise SystemExit("the step does not stop when templateProblem finds a problem")
    return guard


def play(guard, cases):
    if shutil.which("node") is None:
        raise SystemExit("node is not on the PATH: this check runs the guard with it.")
    payload = {"guard": guard, "cases": [{"base": base, "new": new} for _, base, new, _ in cases]}
    done = subprocess.run(["node", "-e", HARNESS], input=json.dumps(payload), capture_output=True,
                          text=True, check=False)
    if done.returncode != 0:
        raise SystemExit("node failed:\n%s" % (done.stderr or done.stdout)[-1500:])
    results = json.loads(done.stdout)
    if len(results) != len(cases):
        raise SystemExit("node answered %d scenario(s) out of %d." % (len(results), len(cases)))
    return results


def judge(cases, results):
    wrong = []
    for (name, _, _, expected), got in zip(cases, results):
        if expected is None and got is not None:
            wrong.append((name, "refused, and it should have been accepted: %s" % got))
        elif expected is not None and got is None:
            wrong.append((name, "accepted, and it should have been refused (%r)" % expected))
        elif expected is not None and expected not in got:
            wrong.append((name, "refused for another reason: %s" % got))
    return wrong


# What breaks, one guard at a time: (what it stops doing, the text of the function, its replacement).
MUTATIONS = [
    ("check that a row names entries of the file",
     'if (!names.has(term[1])) return', 'if (false) return'),
    ("check that a row tests declared providers",
     "if (term[2] !== undefined && !providers.has(term[2])) return", "if (false) return"),
    ("refuse a line the base does not hold",
     "if (at === baseLines.length) return", "if (false) return"),
    ("keep a rewritten row at the place of the original",
     "wanted = original;", "wanted = line;"),
    ("read a row in the one form only",
     "(?:'[^']+'[ \\t]+if[ \\t]+has\\.\\w+[ \\t]+else[ \\t]+)*(?:'[^']+'|false))", ".*)"),
]


def run_selftest():
    guard = load_guard()
    cases = scenarios()
    wrong = judge(cases, play(guard, cases))
    if wrong:
        print("the guard fails its own scenarios before anything is broken:")
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    failures = 0
    noticed_each = breaks_noticed(guard, MUTATIONS, lambda broken: judge(cases, play(broken, cases)))
    for (label, old, _), noticed in zip(MUTATIONS, noticed_each):
        if noticed is None:
            failures += 1
            print("selftest: the text of the guard that should %s has moved: %r" % (label, old))
            continue
        if isinstance(noticed, SystemExit):
            failures += 1
            print("selftest: breaking the guard that should %s left a script that does not run: %s"
                  % (label, str(noticed)[:200]))
            continue
        if noticed:
            print("selftest: ok -- some scenario notices a guard that stops: %s" % label)
        else:
            failures += 1
            print("selftest: FAILED -- no scenario notices a guard that stops: %s" % label)
    if failures:
        return 1
    print("check_drift_publish_guard selftest: %d scenario(s) judged as expected, %d broken guard(s) noticed."
          % (len(cases), len(MUTATIONS)))
    return 0


# ---------------------------------------------------------------------------------------------------
# The sheet corrections: the guard on the template the other job hands over
# ---------------------------------------------------------------------------------------------------

SHEET_BEGIN, SHEET_END = "// BEGIN sheet guard", "// END sheet guard"

SHEET_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const sheetProblem = new Function(input.guard + '\nreturn sheetProblem;')();
process.stdout.write(JSON.stringify(input.cases.map((c) => sheetProblem(c.base, c.new))));
"""


def load_sheet_guard():
    _, step = step_document()
    script = step["with"]["script"]
    if script.count(SHEET_BEGIN) != 1 or script.count(SHEET_END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each" % (SHEET_BEGIN, SHEET_END))
    # The wiring: the step calls the function on the base it read and on the file the other job handed over, and
    # a problem stops the push.
    if not re.search(r"const problem = sheetProblem\(baseText, content\);", script):
        raise SystemExit("the step does not call sheetProblem on the base it read and the file it was handed")
    if not re.search(r"if \(problem\) \{\s*core\.setFailed\([^;]*\);\s*return;\s*\}\s*if \(body\.length", script):
        raise SystemExit("the step does not stop when sheetProblem finds a problem")
    return script.split(SHEET_BEGIN, 1)[1].split(SHEET_END, 1)[0]


def load_gate_sheet_guard():
    """The same block as the step's, as the gate holds it, after checking that the gate calls it on the two
    files it read: the merge base and the head."""
    document = step_files.load(GATE_WORKFLOW)
    steps = [step for step in document["jobs"]["merge"]["steps"] if step.get("id") == "merge"]
    if len(steps) != 1:
        raise SystemExit("%s holds %d step(s) with the id 'merge', expected one." % (GATE_WORKFLOW.name, len(steps)))
    script = steps[0]["with"]["script"]
    if script.count(SHEET_BEGIN) != 1 or script.count(SHEET_END) != 1:
        raise SystemExit("the gate's script must hold the markers %r and %r once each" % (SHEET_BEGIN, SHEET_END))
    if not re.search(r"sheetProblem\(baseTemplate, ordered\.rebuilt\)", script):
        raise SystemExit("the gate does not call sheetProblem on the merge base and the head it read, put back in the base's order")
    return script.split(SHEET_BEGIN, 1)[1].split(SHEET_END, 1)[0]


def sheet_guards(publish=None, gate=None):
    """[(where it stands, its text)] for the block both steps load, after refusing a pair that is not the same text,
    which only a script holding a copy of its own instead could make."""
    publish = load_sheet_guard() if publish is None else publish
    gate = load_gate_sheet_guard() if gate is None else gate
    if publish != gate:
        mine, theirs = publish.split("\n"), gate.split("\n")
        at = next((n for n, (a, b) in enumerate(zip(mine, theirs)) if a != b), min(len(mine), len(theirs)))
        raise SystemExit("the sheet guard of %s is not the one of %s, character for character (the first difference is "
                         "on its line %d): both load it from %s."
                         % (GATE_WORKFLOW.name, WORKFLOW.name, at + 1, SHARED_GUARDS))
    return [(SHARED_GUARDS, publish)]


def sheet_scenarios():
    """[(name, base, new, expected)], expected being None (accepted) or a text the reason contains."""
    miniature = drift_selftest_module().SHEET_TEMPLATE
    real = TEMPLATE.read_text(encoding="utf-8")
    out = []

    def swap(text, old, new):
        assert old in text, old
        return text.replace(old, new, 1)

    def exchange(text):
        """The values of the first two windows written the other way round."""
        lines = text.split("\n")
        places = [number for number, line in enumerate(lines) if re.fullmatch(r"      max_input_tokens: [0-9]+", line)]
        first, second = places[0], places[1]
        lines[first], lines[second] = lines[second], lines[first]
        return "\n".join(lines)

    for label, base, window, output, vision, litellm in (
            ("miniature", miniature, "      max_input_tokens: 131072\n", "      max_output_tokens: 8192\n",
             "      supports_vision: false\n", "      model: openrouter/vendor/one:free\n"),
            ("real template", real, "      max_input_tokens: 1048576\n", "      max_output_tokens: 65536\n",
             "      supports_vision: true\n", "      model: gemini/gemini-4-hydrogen\n")):
        tag = label + ": "
        flag = "      supports_vision: %s\n" % ("true" if "false" in vision else "false")
        add = lambda name, new, expected, base=base, tag=tag: out.append((tag + name, base, new, expected))
        add("nothing changed", base, None)
        add("a window rewritten", swap(base, window, "      max_input_tokens: 7\n"), None)
        add("a longest answer rewritten", swap(base, output, "      max_output_tokens: 4096\n"), None)
        add("an image flag turned over", swap(base, vision, flag), None)
        add("several values, of several entries",
            swap(swap(swap(base, window, "      max_input_tokens: 7\n"), output, "      max_output_tokens: 9\n"),
                 vision, flag), None)
        add("two entries given each other's window", exchange(base), None)
        commented = swap(base, window, window.rstrip("\n") + "  # read on the page\n")
        was_commented = window.rstrip("\n") + "  # read on the page\n"
        out.append((tag + "a value rewritten before its comment", commented,
                    swap(commented, was_commented, "      max_input_tokens: 7  # read on the page\n"), None))
        add("a line added", swap(base, window, window + "      max_input_tokens: 7\n"), "a line was added or removed")
        add("a line removed", swap(base, window, ""), "a line was added or removed")
        add("a blank line added", base + "\n", "a line was added or removed")
        add("another key changed", swap(base, litellm, litellm.replace("model:", "model_name:")),
            "is not a sheet line")
        add("an entry renamed", swap(base, "  - model_name: ", "  - model_name: x"), "is not a sheet line")
        add("a comment changed", swap(base, "model_list:\n", "model_list:  # x\n"), "is not a sheet line")
        add("a value that is no number", swap(base, window, "      max_input_tokens: lots\n"), "is not a sheet line")
        add("a value that is a decimal", swap(base, window, "      max_input_tokens: 1.5\n"), "is not a sheet line")
        add("a negative value", swap(base, window, "      max_input_tokens: -5\n"), "is not a sheet line")
        add("a value of zero", swap(base, window, "      max_input_tokens: 0\n"), "no positive whole number")
        add("a value too long to be a count", swap(base, window, "      max_input_tokens: 1%s\n" % ("0" * 12)),
            "no positive whole number")
        add("a flag in a count", swap(base, window, "      max_input_tokens: true\n"), "no positive whole number")
        add("a number in the image flag", swap(base, vision, "      supports_vision: 1\n"), "no positive whole number")
        add("a value written through Jinja", swap(base, window, "      max_input_tokens: {{ window }}\n"),
            "is not a sheet line")
        add("a key changed to another", swap(base, window, "      max_output_tokens: 1048576\n"),
            "changes more than the value")
        add("an indentation changed", swap(base, window, "    max_input_tokens: 7\n"), "changes more than the value")
        add("a spacing changed", swap(base, window, "      max_input_tokens:  7\n"), "changes more than the value")
        out.append((tag + "a comment after the value changed", commented,
                    swap(commented, was_commented, "      max_input_tokens: 7  # elsewhere\n"),
                    "changes more than the value"))
        out.append((tag + "a comment after the value dropped", commented,
                    swap(commented, was_commented, "      max_input_tokens: 7\n"), "changes more than the value"))
        add("a line with a carriage return", swap(base, window, "      max_input_tokens: 7\r\n"), "carriage return")
        outside = swap(base, litellm, litellm + "      max_input_tokens: 5\n")
        out.append((tag + "a window written in litellm_params, left as it is", outside, outside, None))
        out.append((tag + "a window rewritten in litellm_params", outside,
                    swap(outside, "      max_input_tokens: 5\n", "      max_input_tokens: 6\n"),
                    "is not in a model_info"))
        loose = base.replace("model_list:\n", "model_list:\nrouter_settings:\n  model_info:\n    max_input_tokens: 5\n", 1)
        out.append((tag + "a window rewritten under a model_info that is no entry's", loose,
                    swap(loose, "    max_input_tokens: 5\n", "    max_input_tokens: 6\n"),
                    "is in a model_info that is no entry's"))
    out.append(("a template that is no text", "model_list:\n", None, "is no text"))
    return out


def play_sheet_guard(guard, cases):
    if shutil.which("node") is None:
        raise SystemExit("node is not on the PATH: this check runs the guard with it.")
    payload = {"guard": guard, "cases": [{"base": base, "new": new} for _, base, new, _ in cases]}
    results = node(SHEET_HARNESS, payload)
    if len(results) != len(cases):
        raise SystemExit("node answered %d sheet scenario(s) out of %d." % (len(results), len(cases)))
    return results


# What breaks in the sheet guard, one at a time: (what it stops doing, the text of the function, its replacement).
SHEET_GUARD_MUTATIONS = [
    ("refuse a line added or removed", "if (before.length !== after.length) return", "if (false) return"),
    ("refuse a changed line that is no sheet line", "if (!was || !now) return", "if (!was || !now) continue; if (false) return"),
    ("keep the indentation", "was[1] !== now[1] ||", ""),
    ("keep the key", "|| was[2] !== now[2] ||", "||"),
    ("keep the spacing", "|| was[3] !== now[3] ||", "||"),
    ("keep the comment after the value", "|| was[5] !== now[5]) return", ") return"),
    ("refuse a value that is no positive whole number, or no flag where the key is the image flag",
     "if (!sheetValueFits(was[2], was[4]) || !sheetValueFits(now[2], now[4])) return", "if (false) return"),
    ("refuse a count of more than twelve digits", "[1-9][0-9]{0,11}", "[1-9][0-9]*"),
    ("refuse a count that is zero", "[1-9][0-9]{0,11}", "[0-9]{1,12}"),
    ("refuse a line outside a model_info", "if (!info || !/^\\s*model_info:\\s*(?:#.*)?$/.test(info.line)) return", "if (!info) return"),
    ("refuse a model_info that is no entry's", "if (!entry || !/^\\s*-\\s+model_name:\\s*\\S+\\s*$/.test(entry.line)) return", "if (!entry) return"),
    ("refuse a carriage return", "if (baseText.includes('\\r') || newText.includes('\\r')) return", "if (false) return"),
]


def sheet_guard_wrong(guard=None):
    guard = load_sheet_guard() if guard is None else guard
    cases = sheet_scenarios()
    return judge(cases, play_sheet_guard(guard, cases)), len(cases)


def run_sheet_guard_selftest():
    guards = sheet_guards()
    for where, guard in guards:
        wrong, _ = sheet_guard_wrong(guard)
        if wrong:
            print("the sheet guard of %s fails its own scenarios before anything is broken:" % where)
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
    failures = 0
    for where, guard in guards:
        noticed_each = breaks_noticed(guard, SHEET_GUARD_MUTATIONS, lambda broken: sheet_guard_wrong(broken)[0])
        for (label, old, _), noticed in zip(SHEET_GUARD_MUTATIONS, noticed_each):
            if noticed is None:
                failures += 1
                print("selftest: the text of the sheet guard of %s that should %s has moved: %r" % (where, label, old))
                continue
            if isinstance(noticed, SystemExit):
                failures += 1
                print("selftest: breaking the sheet guard of %s that should %s left a script that does not run: %s"
                      % (where, label, str(noticed)[:200]))
                continue
            if noticed:
                print("selftest: ok -- some scenario notices a sheet guard that stops, in %s: %s" % (where, label))
            else:
                failures += 1
                print("selftest: FAILED -- no scenario notices a sheet guard that stops, in %s: %s" % (where, label))
    # A step whose block differs from the other's, by one character, is refused.
    for where, guard in guards:
        try:
            sheet_guards(guard + " ", guard)
        except SystemExit:
            print("selftest: ok -- a pair of blocks that differs is refused (%s changed)" % where)
        else:
            failures += 1
            print("selftest: FAILED -- a pair of blocks that differs is accepted")
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the sheet guard both workflows load, as expected, %d broken "
          "guard(s) noticed." % len(SHEET_GUARD_MUTATIONS))
    return 0


# ---------------------------------------------------------------------------------------------------
# The deletions: the guard on the routing document and the router contracts they take rows out of
# ---------------------------------------------------------------------------------------------------

COMPANION_BEGIN, COMPANION_END = "// BEGIN companion guard", "// END companion guard"
ROUTING_DOCUMENT = ROOT / "docs" / "ROUTING.md"
CONTRACTS_FILE = ROOT / ".github" / "LiteLLM_router_contracts.yaml"
COMPOSE_CHECK = ROOT / ".github" / "scripts" / "check_compose_template.py"
ROUTING_PATH, CONTRACTS_PATH = "docs/ROUTING.md", ".github/LiteLLM_router_contracts.yaml"
COMPOSE_PATH = ".github/scripts/check_compose_template.py"

# The texts of the cases are sent once, in "texts", and each case names the ones it reads: the real files are large,
# and the cases are played again for each broken guard.
COMPANION_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const { companionProblem, companionNames } = new Function(input.guard + '\nreturn { companionProblem, companionNames };')();
const names = new Map();
const namesOf = (key) => { if (!names.has(key)) names.set(key, companionNames(input.texts[key])); return names.get(key); };
process.stdout.write(JSON.stringify(input.cases.map((c) => {
  const kept = namesOf(c.newTemplate);
  const gone = new Set([...namesOf(c.baseTemplate)].filter((name) => !kept.has(name)));
  return companionProblem(c.path, input.texts[c.base], input.texts[c.new], gone, kept);
})));
"""


def load_companion_guard():
    """The block of the step, after checking that the step asks it of each file the other job handed over, against
    the file on the commit it worked on, the entries the template lost and those it keeps, and that a problem stops
    the push."""
    _, step = step_document()
    script = step["with"]["script"]
    if script.count(COMPANION_BEGIN) != 1 or script.count(COMPANION_END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each" % (COMPANION_BEGIN, COMPANION_END))
    for pattern, what in (
            (r"for \(const \[path, file\] of \[\[routingDocument, process\.env\.ROUTING_FILE\], \[contracts, process\.env\.CONTRACTS_FILE\],"
             r"\s*\[composeCheck, process\.env\.COMPOSE_FILE\]\]\)", "read the three files the other job may hand over"),
            (r"const flaw = asked === baseText && path === routingDocument \? null : companionProblem\(path, baseText, asked, gone, kept\);\s*"
             r"if \(flaw\) \{\s*core\.setFailed\([^;]*\);\s*return;\s*\}\s*companionFiles\.push\(\[path, handedText\]\);",
             "ask the companion guard of each file it was handed, and stop at a problem"),
            (r"\[scores, scoresText\], \.\.\.historyHanded\.files, \.\.\.ladderHanded\.files, \.\.\.companionFiles\], message,",
             "push the files the guard passed")):
        if not re.search(pattern, script):
            raise SystemExit("the step does not %s" % what)
    return script.split(COMPANION_BEGIN, 1)[1].split(COMPANION_END, 1)[0]


def load_gate_companion_guard():
    """The same block, as the gate holds it, after checking that the gate asks it of each companion file of a
    deletion, on the merge base and the head it read."""
    document = step_files.load(GATE_WORKFLOW)
    script = next(step for step in document["jobs"]["merge"]["steps"] if step.get("id") == "merge")["with"]["script"]
    if script.count(COMPANION_BEGIN) != 1 or script.count(COMPANION_END) != 1:
        raise SystemExit("the gate's script must hold the markers %r and %r once each" % (COMPANION_BEGIN, COMPANION_END))
    if not re.search(r"const baseText = await read\(mergeBase, each\.filename\);\s*let headText = await read\(headSha, each\.filename\);"
                     r"[\s\S]*?const problem = companionProblem\(each\.filename, baseText, headText, gone, kept\);", script):
        raise SystemExit("the gate does not ask the companion guard of each file, on the merge base and the head")
    return script.split(COMPANION_BEGIN, 1)[1].split(COMPANION_END, 1)[0]


def companion_guards(publish=None, gate=None):
    """[(where it stands, its text)] for the block both steps load, after refusing a pair that is not the same text,
    which only a script holding a copy of its own instead could make."""
    publish = load_companion_guard() if publish is None else publish
    gate = load_gate_companion_guard() if gate is None else gate
    if publish != gate:
        mine, theirs = publish.split("\n"), gate.split("\n")
        at = next((n for n, (a, b) in enumerate(zip(mine, theirs)) if a != b), min(len(mine), len(theirs)))
        raise SystemExit("the companion guard of %s is not the one of %s, character for character (the first difference "
                         "is on its line %d): both load it from %s."
                         % (GATE_WORKFLOW.name, WORKFLOW.name, at + 1, SHARED_GUARDS))
    return [(SHARED_GUARDS, publish)]


def active_entries(text):
    """The names of the entries a template writes active, in its order. A scenario that needs a real entry takes it from
    here and never by its name: the drift run deletes models every day, and a name written in a scenario fails the pull
    request that deletes that model."""
    return re.findall(r"^  - model_name: (\S+)$", text, re.M)


def entry_block(text, name):
    """The lines of the active entry "name" of a template, from its header to the line before what follows it."""
    lines = text.split("\n")
    start = lines.index("  - model_name: %s" % name)
    end = start + 1
    while lines[end].startswith("    "):
        end += 1
    return "\n".join(lines[start:end]) + "\n"


def entry_of(text, provider):
    """The first active entry of a template whose model is written "<provider>/..."."""
    return next(name for name in active_entries(text)
                if re.search(r"^      model: %s/" % re.escape(provider), entry_block(text, name), re.M))


def documented_entries():
    """The active entries that have a row of the routing document and a mapping of the contracts of their own, and no line of
    the compose check: what the deletion of an ordinary model takes lines of."""
    routing, contracts, compose = (path.read_text(encoding="utf-8") for path in (ROUTING_DOCUMENT, CONTRACTS_FILE, COMPOSE_CHECK))
    return [name for name in active_entries(TEMPLATE.read_text(encoding="utf-8"))
            if "\n  %s:\n    " % name in contracts and re.search(r"^\| .*`%s`" % re.escape(name), routing, re.M)
            and '"%s"' % name not in compose]


def entries_without_a_record(contracts):
    """The entries whose mapping says why no record can describe them, in words the daily relinking never writes over."""
    return re.findall(r'^  ([a-z0-9-]+):\n    no_record: "(?!No Artificial|Artificial Analysis lists no|Linked by the daily)', contracts, re.M)


def planted_files():
    """(template, {path: text}): the real files with entries of our own written into them, one or more for each kind of line
    a deletion takes out. The scenarios delete these and no real model, so that the deletion of a real one breaks none."""
    template = TEMPLATE.read_text(encoding="utf-8")
    files = {ROUTING_PATH: ROUTING_DOCUMENT.read_text(encoding="utf-8"),
             CONTRACTS_PATH: CONTRACTS_FILE.read_text(encoding="utf-8"),
             COMPOSE_PATH: COMPOSE_CHECK.read_text(encoding="utf-8")}

    def after(text, pattern, added):
        """"text" with "added" written after the first line that matches "pattern", "added" being what follows the line or a
        function of that line."""
        found = re.search(pattern, text, re.M)
        assert found, "no line to plant after: %s" % pattern
        return text[:found.end()] + (added(found[0]) if callable(added) else added) + text[found.end():]

    everywhere = ("planted-one", "planted-two", "planted-stays", "planted-called", "planted-behind", "planted-anchor",
                  "planted-candidate", "planted-last-resort")
    names = everywhere + ("planted-called-stays", "planted-window", "planted-window-stays", "planted-window-other", "planted-speech")
    template = after(template, r"^model_list:\n", "".join("  - model_name: %s\n" % name for name in names))
    files[ROUTING_PATH] = after(files[ROUTING_PATH], r"^\| Rang \|.*\n\| ---.*\n",
                                "".join("| 1 | `%s` | un modèle |\n" % name for name in everywhere))
    contracts = after(files[CONTRACTS_PATH], r"^models:\n",
                      "".join("  %s:\n    slug: %s\n    level: unknown\n" % (name, name) for name in everywhere))
    contracts = after(contracts, r"^speech:\n", '  planted-speech: {id: "Planted", kind: stt}\n')
    contracts = after(contracts, r"^placements:\n",
                      "  planted-ladder:\n    - entry: planted-behind\n      after: planted-anchor\n"
                      '      reason: "Planted."\n      source: "Planted"\n'
                      "  planted-router:\n    - entry: planted-speech\n      rank: 1\n"
                      '      reason: "Planted."\n      source: "Planted"\n')
    contracts = after(contracts, r"^ +- \{entry: [^}]+\}\n", lambda line: re.sub(r"entry: [^}]+", "entry: planted-candidate", line))
    files[CONTRACTS_PATH] = after(contracts, r"^      members:\n", "        - planted-last-resort\n")
    compose = after(files[COMPOSE_PATH], r"^LITELLM_CALLED_BY_NAME = \{\n",
                    '    "planted-called": "a reason planted here, "\n                      "over two lines",\n'
                    '    "planted-called-stays": "a reason planted here",\n')
    files[COMPOSE_PATH] = after(compose, r"^LITELLM_WINDOW_UNPUBLISHED = \{\n",
                                "".join('    "%s": "a reason planted here",\n' % name
                                        for name in ("planted-window", "planted-window-stays", "planted-window-other")))
    return template, files


def companion_scenarios():
    """({key: text}, [(name, case, expected)]), a case naming the base and new template and the base and new file of a
    path among the texts, and expected None (accepted) or a text the reason contains. The deletions accepted are the
    drift script's own, of entries planted in the real files for the kinds of lines they take, so that the guard is held
    to what the script takes out; what must be refused is made from the same files where they hold the shape, and from
    files in miniature where they hold it nowhere stable."""
    drift = drift_module()
    real, files = planted_files()
    kinds = {ROUTING_PATH: "routing", CONTRACTS_PATH: "contracts", COMPOSE_PATH: "compose"}
    texts, keys, out = {}, {}, []

    def key(text):
        if text not in keys:
            keys[text] = "t%d" % len(keys)
            texts[keys[text]] = text
        return keys[text]

    def without(*names):
        """The real template without the header lines of the entries "names", which is what the guard reads of it."""
        lines = real.split("\n")
        for name in names:
            lines.remove("  - model_name: %s" % name)
        return "\n".join(lines)

    def case(name, base_template, new_template, path, base, new, expected):
        out.append((name, {"baseTemplate": key(base_template), "newTemplate": key(new_template), "path": path,
                           "base": key(base), "new": key(new)}, expected))

    def taking(text, *indexes):
        lines = text.split("\n")
        return "\n".join(line for number, line in enumerate(lines) if number not in indexes)

    def line_of(text, line, after=0):
        return text.split("\n").index(line, after)

    # What the script takes out, one deletion per kind of line: the rows of the router tables and a mapping under
    # "models:"; two entries at once; a row of a table that is no router's and a declaration of LITELLM_CALLED_BY_NAME
    # over two lines; the placements of an entry, the keys of the routers of "placements:" it was the only item of
    # with them; a mapping of "speech:" on one line; a candidate in flow form; a member of a list in block form.
    made = {}
    for label, names, takes in (
            ("one entry", ("planted-one",), (ROUTING_PATH, CONTRACTS_PATH)),
            ("two entries", ("planted-one", "planted-two"), (ROUTING_PATH, CONTRACTS_PATH)),
            ("an entry called by name", ("planted-called",), (ROUTING_PATH, CONTRACTS_PATH, COMPOSE_PATH)),
            ("an entry with a row of the windows", ("planted-window",), (COMPOSE_PATH,)),
            ("an entry placed by hand", ("planted-behind",), (ROUTING_PATH, CONTRACTS_PATH)),
            ("an entry of the speech section", ("planted-speech",), (CONTRACTS_PATH,)),
            ("an entry that is a candidate of a threshold", ("planted-candidate",), (ROUTING_PATH, CONTRACTS_PATH)),
            ("an entry of a last resort", ("planted-last-resort",), (ROUTING_PATH, CONTRACTS_PATH))):
        new_template = without(*names)
        made[label] = drift.deletion_companions(real, new_template, files[ROUTING_PATH], files[CONTRACTS_PATH],
                                                files[COMPOSE_PATH])
        for path in takes:
            assert made[label][kinds[path]] != files[path], "the drift script takes nothing of %s out of %s" % (label, path)
            case("the lines of %s deleted, taken out of %s" % (label, path), real, new_template, path, files[path],
                 made[label][kinds[path]], None)
    one, routing, contracts, compose = without("planted-one"), files[ROUTING_PATH], files[CONTRACTS_PATH], files[COMPOSE_PATH]
    taken_routing = made["one entry"]["routing"]
    row = "is no table row that names deleted entries and no other"
    own = "is no line of a deleted entry's own"

    # The routing document.
    kept_row = next(line for line in routing.split("\n") if line.startswith("| ") and "`planted-stays`" in line)
    case("a row of an entry that stays taken out", real, one, ROUTING_PATH, routing,
         taken_routing.replace(kept_row + "\n", "", 1), row)
    case("a line of prose taken out", real, one, ROUTING_PATH, routing, taken_routing.replace("## Les routeurs\n", "", 1), row)
    header = next(line for line in routing.split("\n") if line.startswith("| Rang |"))
    case("the header of a table taken out", real, one, ROUTING_PATH, routing, taken_routing.replace(header + "\n", "", 1), row)
    case("a line added to the routing document", real, one, ROUTING_PATH, routing,
         taken_routing + "\n| 1 | `planted-one` | x |", "holds a line its base does not hold")
    case("a row changed rather than taken out", real, one, ROUTING_PATH, routing,
         taken_routing.replace(kept_row, kept_row.replace("|", "| ", 1), 1), "holds a line its base does not hold")
    case("the routing document with nothing taken out", real, one, ROUTING_PATH, routing, routing, "takes out no line")
    case("a row of an entry the template did not lose", real, real, ROUTING_PATH, routing, taken_routing, row)
    case("a routing document with a carriage return", real, one, ROUTING_PATH, routing,
         taken_routing.replace("\n", "\r\n", 1), "carriage return")
    # A row names an entry where the name stands alone, as the drift script reads it: not inside a longer id, though a
    # full stop or a colon that ends a clause does not make it part of one, and not inside a page address; a name that
    # is a plain word only quoted or in backticks.
    pair, single = "model_list:\n  - model_name: a\n  - model_name: b\n", "model_list:\n  - model_name: b\n"
    named_pair = "model_list:\n  - model_name: a1\n  - model_name: b1\n  - model_name: auto\n"
    named_single = "model_list:\n  - model_name: b1\n  - model_name: auto\n"
    rows = "| Entrée | Raison |\n| --- | --- |\n| `a1` | un modèle |\n| `b1` | comme `a1` |\n| `xa1` | un modèle |\n" \
           "| `a1-turbo` | un modèle |\n| `a1.5` | un modèle |\n| un modèle nommé a1. |\nUne ligne de prose qui cite `a1`.\n" \
           "| `a1` | auto, en prose |\n| `a1` | comme `auto` |\n| `a1` | lu sur example.invalid/models/b1 |\n" \
           "| `a1` | lu sur https://example.invalid/b1, comme b1 |\n| `a1` | le modèle \"auto\" |\n"
    case("a row of the entry deleted, in miniature", named_pair, named_single, ROUTING_PATH, rows, taking(rows, 2), None)
    case("a row that names the entry deleted at the end of a clause", named_pair, named_single, ROUTING_PATH, rows,
         taking(rows, 7), None)
    case("a row that names the entry deleted and an entry that stays", named_pair, named_single, ROUTING_PATH, rows,
         taking(rows, 3), row)
    case("a line of prose that names the entry deleted alone", named_pair, named_single, ROUTING_PATH, rows,
         taking(rows, 8), row)
    case("a row of a name that only ends like the entry deleted", named_pair, named_single, ROUTING_PATH, rows,
         taking(rows, 4), row)
    case("a row of a name that only starts like the entry deleted", named_pair, named_single, ROUTING_PATH, rows,
         taking(rows, 5), row)
    case("a row of a name that holds the entry deleted before a full stop", named_pair, named_single, ROUTING_PATH, rows,
         taking(rows, 6), row)
    case("a row that holds an entry that stays, a plain word, unquoted", named_pair, named_single, ROUTING_PATH, rows,
         taking(rows, 9), None)
    case("a row that names an entry that stays, a plain word, in backticks", named_pair, named_single, ROUTING_PATH,
         rows, taking(rows, 10), row)
    case("a row that names an entry that stays, a plain word, in double quotes", named_pair, named_single, ROUTING_PATH,
         rows, taking(rows, 13), row)
    case("a row that holds an entry that stays only inside a page address", named_pair, named_single, ROUTING_PATH,
         rows, taking(rows, 11), None)
    case("a row that names an entry that stays outside a page address too", named_pair, named_single, ROUTING_PATH,
         rows, taking(rows, 12), row)

    # The router contracts.
    taken_contracts = made["one entry"]["contracts"]
    kept_head = line_of(taken_contracts, "  planted-stays:")
    kept_end = kept_head + 1
    while taken_contracts.split("\n")[kept_end].startswith("    "):
        kept_end += 1
    case("the mapping of an entry that stays taken out", real, one, CONTRACTS_PATH, contracts,
         taking(taken_contracts, *range(kept_head, kept_end)), "which the template keeps")
    deleted_head = line_of(contracts, "  planted-one:")
    case("a mapping of a deleted entry cut short", real, one, CONTRACTS_PATH, contracts,
         taking(contracts, deleted_head, deleted_head + 1), "are not taken whole")
    case("the line under a mapping taken without its head", real, one, CONTRACTS_PATH, contracts,
         taking(contracts, deleted_head + 1), "are not taken whole")
    case("a router's contract taken out", real, one, CONTRACTS_PATH, contracts,
         contracts.replace("  code-agent:\n    derives_from: code\n", "", 1), own)
    case("a line of the header comment taken out", real, one, CONTRACTS_PATH, contracts, taking(contracts, 5), own)
    case("a contracts file with nothing taken out", real, one, CONTRACTS_PATH, contracts, contracts, "takes out no line")
    # The placement of an entry that stays, written after the entry deleted, is that entry's and stays.
    anchored = without("planted-anchor")
    placement = line_of(contracts, "    - entry: planted-behind", line_of(contracts, "placements:"))
    case("the placement of an entry that stays, written after the entry deleted, taken out", real, anchored,
         CONTRACTS_PATH, contracts, taking(contracts, *range(placement, placement + 4)), "which the template keeps")
    case("the line of that placement that names the entry deleted, taken out alone", real, anchored, CONTRACTS_PATH,
         contracts, taking(contracts, placement + 1), "which the template keeps")
    speech = without("planted-speech")
    alone_at = line_of(contracts, "  planted-router:", line_of(contracts, "placements:"))
    case("the key of a router of placements taken without the item under it", real, speech, CONTRACTS_PATH,
         contracts, taking(contracts, alone_at), "goes without every line under it")
    case("the key of a router of placements taken without a line of its item", real, speech, CONTRACTS_PATH,
         contracts, taking(contracts, alone_at, alone_at + 1, alone_at + 2, alone_at + 3), "goes without every line under it")
    case("a placement taken without its key, which would hold no item", real, speech, CONTRACTS_PATH, contracts,
         taking(contracts, alone_at + 1, alone_at + 2, alone_at + 3, alone_at + 4), "is left with no item")
    # Shapes the real file holds nowhere stable, in miniature.
    little = ("routers:\n  pro:\n    shared_with: [a, b]\n    last_resort:\n      members:\n        - a\n  flash:\n"
              "    last_resort:\n      members:\n        - a\n        - b\nranked_by:\n  pro:\n    - a\n    - b\n"
              "inputs:\n  a:\n    quota: 1\nplacements:\n  pro:\n  code:\n    - entry: a\n      rank: 1\n"
              "      reason: \"r\"\n    - entry: b\n      rank: 2\n")
    case("the member of a list that keeps one taken out", pair, single, CONTRACTS_PATH, little,
         taking(little, little.split("\n").index("        - a", 9)), None)
    case("the only member of a list taken out", pair, single, CONTRACTS_PATH, little, taking(little, 5), "is left with no item")
    case("a list in flow form with the entry deleted cut out of its line", pair, single, CONTRACTS_PATH, little,
         little.replace("[a, b]", "[b]"), "holds a line its base does not hold")
    case("an item of a list outside the routers and the placements", pair, single, CONTRACTS_PATH, little,
         taking(little, 13), own)
    case("a mapping outside the models and the speech section", pair, single, CONTRACTS_PATH, little,
         taking(little, 16, 17), own)
    case("a placement cut short", pair, single, CONTRACTS_PATH, little, taking(little, 21, 22), "are not taken whole")
    case("the key of a router of placements that holds no item", pair, single, CONTRACTS_PATH, little, taking(little, 19),
         "holds no item")
    alone = "placements:\n  code:\n    - entry: a\n      rank: 1\n"
    case("the key of the last router of placements taken out", pair, single, CONTRACTS_PATH, alone, taking(alone, 1, 2, 3),
         "is left with no router")

    # The compose check: the declarations of LITELLM_CALLED_BY_NAME, and no other line of it.
    called = without("planted-called")
    declaration, summary = (next(number for number, line in enumerate(compose.split("\n")) if line.startswith('    "%s":' % name))
                            for name in ("planted-called", "planted-called-stays"))
    case("the declaration of an entry that stays taken out", real, called, COMPOSE_PATH, compose,
         taking(compose, declaration, declaration + 1, summary), "which the template keeps")
    case("a declaration cut short", real, called, COMPOSE_PATH, compose, taking(compose, declaration), "are not taken whole")
    case("the comment above LITELLM_CALLED_BY_NAME taken out", real, called, COMPOSE_PATH, compose,
         taking(compose, declaration, declaration + 1, line_of(compose, "LITELLM_CALLED_BY_NAME = {") - 1), own)
    # The row of an entry in LITELLM_WINDOW_UNPUBLISHED, whole, and only an entry the template lost.
    windowed = without("planted-window")
    row_at, kept_row_at = (line_of(compose, '    "%s": "a reason planted here",' % name)
                           for name in ("planted-window", "planted-window-stays"))
    case("the window row of an entry that stays taken out", real, windowed, COMPOSE_PATH, compose,
         taking(compose, row_at, kept_row_at), "which the template keeps")
    case("a window row changed rather than taken out", real, windowed, COMPOSE_PATH, compose,
         taking(compose, row_at).replace("    \"planted-window-other\": ", "    \"planted-window-other\":  ", 1), "holds a line its base does not hold")
    case("a window row of an entry the template did not lose", real, real, COMPOSE_PATH, compose, taking(compose, row_at),
         "which the template keeps")
    windows = 'A = {\n    "a": 1,\n}\nLITELLM_WINDOW_UNPUBLISHED = {\n    "a": "x"\n          "y",\n    "b": "z",\n}\n'
    case("the window row of the entry deleted, over two lines, in miniature", pair, single, COMPOSE_PATH, windows,
         taking(windows, 4, 5), None)
    case("a window row cut short", pair, single, COMPOSE_PATH, windows, taking(windows, 4), "are not taken whole")
    case("a line of a table before LITELLM_WINDOW_UNPUBLISHED", pair, single, COMPOSE_PATH, windows, taking(windows, 1), own)
    tables = 'A = {\n    "a": 1,\n}\nLITELLM_CALLED_BY_NAME = {\n    "a": "x",\n    "b": "y",\n}\nB = {\n    "a": 2,\n}\n'
    case("the declaration of the entry deleted, in miniature", pair, single, COMPOSE_PATH, tables, taking(tables, 4), None)
    case("a line of a table before LITELLM_CALLED_BY_NAME", pair, single, COMPOSE_PATH, tables, taking(tables, 1), own)
    case("a line of a table after LITELLM_CALLED_BY_NAME", pair, single, COMPOSE_PATH, tables, taking(tables, 8), own)
    case("a compose check with no LITELLM_CALLED_BY_NAME", pair, single, COMPOSE_PATH, 'A = {\n    "a": 1,\n}\n',
         'A = {\n}\n', own)
    case("a file that is none of the three", real, one, "docs/PROVIDERS.md", contracts, taken_contracts,
         "is no file a deletion may change")
    return texts, out


def play_companion_guard(guard, scenarios):
    texts, cases = scenarios
    payload = {"guard": guard, "texts": texts, "cases": [case for _, case, _ in cases]}
    results = node(COMPANION_HARNESS, payload)
    if len(results) != len(cases):
        raise SystemExit("node answered %d companion scenario(s) out of %d." % (len(results), len(cases)))
    return results


@functools.lru_cache(maxsize=None)
def shared_companion_scenarios():
    """The companion scenarios, built once for every break: they depend on the real files and the drift script alone,
    and the drift script's deletion of each entry is the slow part of them."""
    return companion_scenarios()


def companion_guard_wrong(guard=None):
    guard = load_companion_guard() if guard is None else guard
    scenarios = shared_companion_scenarios()
    results = play_companion_guard(guard, scenarios)
    wrong = []
    for (name, _, expected), got in zip(scenarios[1], results):
        if expected is None and got is not None:
            wrong.append((name, "refused: %s" % got))
        elif expected is not None and (got is None or expected not in got):
            wrong.append((name, "accepted" if got is None else "refused for another reason: %s" % got))
    return wrong, len(scenarios[1])


# What breaks in the companion guard, one at a time: (what it stops doing, the text of the function, its replacement).
COMPANION_GUARD_MUTATIONS = [
    ("refuse a line added or moved", "if (at === before.length) return", "if (at === before.length) break; if (false) return"),
    ("refuse a file with nothing taken out", "if (removed.size === 0) return", "if (false) return"),
    ("refuse a carriage return", "if (baseText.includes('\\r') || newText.includes('\\r')) return", "if (false) return"),
    ("refuse a row that names an entry that stays", "named.some((name) => !gone.has(name))", "false"),
    ("refuse a line of the routing document that is no table row", "!before[index].startsWith('|') || ", ""),
    ("refuse a table row that names no entry", "named.length === 0 || ", ""),
    ("read no name inside a longer id that ends with it", "if (at > 0 && /[A-Za-z0-9_.-]/.test(read[at - 1])) continue;", ""),
    ("read no name inside a longer id that starts with it", "/[A-Za-z0-9_-]/.test(read[end]) || ", ""),
    ("read no name followed by a full stop or a colon inside an id",
     "('.:'.includes(read[end]) && /[A-Za-z0-9]/.test(read[end + 1] ?? ''))", "false"),
    ("read a name at the end of a clause", "('.:'.includes(read[end]) && /[A-Za-z0-9]/.test(read[end + 1] ?? ''))",
     "'.:'.includes(read[end])"),
    ("read no name inside a page address", "(address) => ' '.repeat(address.length)", "(address) => address"),
    ("read a plain word as a name only quoted", "if (/^\\p{L}+$/u.test(name)) {", "if (false) {"),
    ("read a plain word as a name quoted", "if (at > 0 && '\"\\'`'.includes(read[at - 1]) && end < read.length && "
     "'\"\\'`'.includes(read[end])) return true;", ""),
    ("refuse a file that is none of the three", "return `${path} is no file a deletion may change beside the template`;",
     "return null;"),
    ("refuse a line of an entry the template keeps", "if (!gone.has(unit.subject)) return", "if (false) return"),
    ("refuse the lines of an entry not taken whole", "if (!removed.has(each)) return `the lines of",
     "if (false) return `the lines of"),
    ("refuse the key of a router of placements taken without every line under it",
     "if (!removed.has(each)) return `the router of", "if (false) return `the router of"),
    ("refuse the key of a router of placements that holds no item", "if (last === index) return", "if (false) return"),
    ("refuse a line that is no line of a deleted entry's own",
     "return `${quoted(index)} is no line of a deleted entry's own: ${before[index].slice(0, 120)}`;", "continue;"),
    ("refuse a list left with no item", "!removed.has(parent) && items.every((unit) => removed.has(unit.first))", "false"),
    ("refuse placements left with no router", "[...read.routers].every((index) => removed.has(index))", "false"),
    ("read a mapping only under the models and the speech section", "['models', 'speech'].includes(section)", "true"),
    ("read an item only under the routers and the placements", "['routers', 'placements'].includes(section)", "true"),
    ("read a declaration only from the line that opens its table", "const open = lines.indexOf(opening);",
     "const open = 0;"),
    ("read a declaration only up to the brace that closes its table", "lines.indexOf('}', open + 1)",
     "lines.length"),
    ("read the rows of LITELLM_WINDOW_UNPUBLISHED", "['LITELLM_CALLED_BY_NAME = {', 'LITELLM_WINDOW_UNPUBLISHED = {']",
     "['LITELLM_CALLED_BY_NAME = {']"),
    ("hold the lines under a mapping to it", "lines[last + 1].startsWith('    ')) last += 1;",
     "lines[last + 1].startsWith('      ')) last += 1;"),
    ("hold the lines under an item to it", "companionIndent(lines[last + 1]) > dash) last += 1;", "false) last += 1;"),
    ("hold the lines under a declaration to it", "companionIndent(lines[last + 1]) > 4) last += 1;", "false) last += 1;"),
]


def run_companion_guard_selftest():
    guards = companion_guards()
    for where, guard in guards:
        wrong, _ = companion_guard_wrong(guard)
        if wrong:
            print("the companion guard of %s fails its own scenarios before anything is broken:" % where)
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
    failures = 0
    for where, guard in guards:
        noticed_each = breaks_noticed(guard, COMPANION_GUARD_MUTATIONS, lambda broken: companion_guard_wrong(broken)[0])
        for (label, old, _), noticed in zip(COMPANION_GUARD_MUTATIONS, noticed_each):
            if noticed is None:
                failures += 1
                print("selftest: the text of the companion guard of %s that should %s has moved: %r" % (where, label, old))
                continue
            if isinstance(noticed, SystemExit):
                failures += 1
                print("selftest: breaking the companion guard of %s that should %s left a script that does not run: %s"
                      % (where, label, str(noticed)[:200]))
                continue
            if noticed:
                print("selftest: ok -- some scenario notices a companion guard that stops, in %s: %s" % (where, label))
            else:
                failures += 1
                print("selftest: FAILED -- no scenario notices a companion guard that stops, in %s: %s" % (where, label))
    for where, guard in guards:
        try:
            companion_guards(guard + " ", guard)
        except SystemExit:
            print("selftest: ok -- a pair of companion guards that differs is refused (%s changed)" % where)
        else:
            failures += 1
            print("selftest: FAILED -- a pair of companion guards that differs is accepted")
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the companion guard both workflows load, as expected, %d broken "
          "guard(s) noticed." % len(COMPANION_GUARD_MUTATIONS))
    return 0


# ---------------------------------------------------------------------------------------------------
# The order of the cascades: what a pull request may do to it, in both workflows
# ---------------------------------------------------------------------------------------------------

ORDER_BEGIN, ORDER_END = "// BEGIN order guard", "// END order guard"
ORDER_GENERATOR = ROOT / ".github" / "scripts" / "generate_cascade_order.py"
ORDER_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const { orderProblem, routingOrderProblem } = new Function(input.guard + '\nreturn { orderProblem, routingOrderProblem };')();
process.stdout.write(JSON.stringify(input.cases.map((c) => {
  const found = c.kind === 'routing' ? routingOrderProblem(c.base, c.new, c.deletions, c.fresh ? new Set(c.fresh) : null)
    : orderProblem(c.base, c.new, c.deletions, c.additions === true);
  return { problem: found.problem ?? null, rebuilt: found.rebuilt ?? null, moved: found.moved ?? null };
})));
"""


def load_order_guard():
    """The block of the step, after checking that the step asks it of the template and of the routing document the other job
    handed over, and stops at a problem."""
    _, step = step_document()
    script = step["with"]["script"]
    if script.count(ORDER_BEGIN) != 1 or script.count(ORDER_END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each" % (ORDER_BEGIN, ORDER_END))
    for pattern, what in (
            (r"const ordered = orderProblem\(baseTemplate, content\.toString\('utf8'\), true\);",
             "ask the order guard of the template the deletion hands over"),
            (r"const rows = routingOrderProblem\(baseText, handedText, true\);\s*if \(rows\.problem\) \{\s*core\.setFailed\([^;]*\);\s*return;\s*\}",
             "ask the order guard of the routing document the deletion hands over, and stop at a problem"),
            (r"const moved = orderProblem\(built\.text, text, false\);\s*if \(moved\.problem \|\| moved\.rebuilt !== built\.text\) \{\s*core\.setFailed",
             "ask that the ordered template of the additions be the one it built, with nothing moved but the order"),
            (r"const movedRows = routingOrderProblem\(companions\.routing, rows, false\);\s*if \(movedRows\.problem \|\| movedRows\.rebuilt !== companions\.routing\)",
             "ask that the ordered routing document of the additions be the one it built, with nothing moved but its rows"),
            (r"const moved = orderProblem\(baseText, text, false\);\s*if \(moved\.problem \|\| moved\.rebuilt !== content\) \{\s*core\.setFailed",
             "ask that the ordered template of the sheet corrections be theirs, with nothing moved but the order"),
            (r"const movedRows = routingOrderProblem\(routingBase, rows, false\);\s*if \(movedRows\.problem \|\| movedRows\.rebuilt !== routingBase\)",
             "ask that the ordered routing document of the sheet corrections be main's, with nothing moved but its rows")):
        if not re.search(pattern, script):
            raise SystemExit("the step does not %s" % what)
    return script.split(ORDER_BEGIN, 1)[1].split(ORDER_END, 1)[0]


def load_gate_order_guard():
    """The same block, as the gate holds it, after checking that the gate asks it of the template and of the routing
    document, on the merge base and the head it read."""
    document = step_files.load(GATE_WORKFLOW)
    script = next(step for step in document["jobs"]["merge"]["steps"] if step.get("id") == "merge")["with"]["script"]
    if script.count(ORDER_BEGIN) != 1 or script.count(ORDER_END) != 1:
        raise SystemExit("the gate's script must hold the markers %r and %r once each" % (ORDER_BEGIN, ORDER_END))
    for pattern, what in (
            (r"const ordered = orderProblem\(baseTemplate, headTemplate, removals, adds, adds \? addReplacedNames\(baseTemplate, headTemplate\) : new Set\(\)\);\s*if \(ordered\.problem\) \{",
             "ask the order guard of the template, on the merge base and the head it read, with what an addition is"),
            (r"const rows = routingOrderProblem\(baseText, headText, false, new Set\(found\.slots\), new Set\(found\.replaced\)\);\s*if \(rows\.problem\) \{",
             "ask the order guard of the routing document of an addition, with the slots the additions guard found"),
            (r"const rows = routingOrderProblem\(baseText, headText, removals\);\s*if \(rows\.problem\) \{",
             "ask the order guard of the routing document, on the merge base and the head it read")):
        if not re.search(pattern, script):
            raise SystemExit("the gate does not %s" % what)
    return script.split(ORDER_BEGIN, 1)[1].split(ORDER_END, 1)[0]


def order_guards(publish=None, gate=None):
    """[(where it stands, its text)] for the block both steps load, after refusing a pair that is not the same text,
    which only a script holding a copy of its own instead could make."""
    publish = load_order_guard() if publish is None else publish
    gate = load_gate_order_guard() if gate is None else gate
    if publish != gate:
        mine, theirs = publish.split("\n"), gate.split("\n")
        at = next((n for n, (a, b) in enumerate(zip(mine, theirs)) if a != b), min(len(mine), len(theirs)))
        raise SystemExit("the order guard of %s is not the one of %s, character for character (the first difference is "
                         "on its line %d): both load it from %s."
                         % (GATE_WORKFLOW.name, WORKFLOW.name, at + 1, SHARED_GUARDS))
    return [(SHARED_GUARDS, publish)]


def order_scenarios():
    """[(name, case, expected)], a case being the base and new text, whether a deletion is allowed, and for an accepted one the
    text the guard must put the new one back to ("rebuilt"). The files are the repository's own, and the orders the
    generator's, so that the guard is held to what the generator writes."""
    generator = load_module("generate_cascade_order", ORDER_GENERATOR)
    real = TEMPLATE.read_text(encoding="utf-8")
    routing = ROUTING_DOCUMENT.read_text(encoding="utf-8")
    lines = real.split("\n")
    blocks = generator.cascade_blocks(lines)
    router = "flash"
    first, last, members = blocks[router]
    out = []

    def case(name, new, expected, base=real, deletions=False, rebuilt=None, kind="template", additions=False, fresh=None):
        out.append((name, {"base": base, "new": new, "deletions": deletions, "kind": kind, "rebuilt": rebuilt, "additions": additions,
                           "fresh": fresh}, expected))

    # The line that names the router a cascade falls back on is no member of the generator's blocks: written after them.
    references = [line for line in lines[first:last] if line.strip()[2:] in generator.drift.ROUTER_OF_PUBLIC_NAME]
    assert references, "the cascade of Auto-Flash names no router it falls back on"

    def with_members(changed, block=router):
        start, stop, _ = blocks[block]
        named = [line for line in lines[start:stop] if line.strip()[2:] in generator.drift.ROUTER_OF_PUBLIC_NAME]
        return "\n".join(lines[:start] + generator.cascade_lines(changed) + named + lines[stop:])

    def with_ladder(changes):
        """The real template with the members of several cascades rewritten at once, {router: members}."""
        changed = list(lines)
        for block in sorted(changes, key=lambda name: blocks[name][0], reverse=True):
            start, stop, _ = blocks[block]
            named = [line for line in lines[start:stop] if line.strip()[2:] in generator.drift.ROUTER_OF_PUBLIC_NAME]
            changed[start:stop] = generator.cascade_lines(changes[block]) + named
        return "\n".join(changed)

    turned = list(reversed(members))
    case("a cascade written in another order", with_members(turned), None, rebuilt=real)
    case("the same, the head row written again as it is", with_members(turned).replace(
        "  'flash': 'gemini-4-hydrogen' if has.Gemini", "  'flash': 'gemini-4-hydrogen' if has.Gemini", 1), None, rebuilt=real)
    case("a member deleted, where deletions are allowed", with_members(members[:5] + members[6:]), None, deletions=True,
         rebuilt="\n".join(lines[:first] + [line for line in lines[first:last] if line != "        - %s" % members[5][0]] + lines[last:]))
    case("a member deleted where nothing may be", with_members(members[:5] + members[6:]), "loses a member")
    case("a member and a reordering together", with_members(list(reversed(members[:5] + members[6:]))), None, deletions=True,
         rebuilt="\n".join(lines[:first] + [line for line in lines[first:last] if line != "        - %s" % members[5][0]] + lines[last:]))
    case("a member the base does not hold", with_members(members + [("evil-model", ())]), "does not hold under those conditions")
    case("a member under other conditions than the base's", with_members([(members[0][0], ("Zzz",))] + members[1:]),
         "does not hold under those conditions")
    case("a member written twice", with_members(members + [members[3]]), "twice")
    # Outside the ladder a cascade is held to its own members, one cascade at a time.
    code = blocks["code"][2]
    case("outside the ladder, a member deleted where nothing may be", with_members(code[:2] + code[3:], "code"), "loses a member")
    case("outside the ladder, a member under other conditions than the base's", with_members([(code[0][0], ("Zzz",))] + code[1:], "code"),
         "does not hold under those conditions")
    case("outside the ladder, a member written twice", with_members(code + [code[1]], "code"), "twice")
    # The ladder: the base gives each member of its three cascades one home, and the rules may move one to another, under the same
    # conditions, the line that names the router a cascade falls back on staying in its own.
    lite = blocks["flash-lite"][2]
    pro = blocks["pro"][2]
    mover = next(member for member in members if member[1])
    case("a member of the ladder moved from one cascade to another, under the same conditions",
         with_ladder({"flash": [member for member in members if member != mover], "flash-lite": [mover] + lite}), None, rebuilt=real)
    case("a member of the ladder moved under other conditions",
         with_ladder({"flash": [member for member in members if member != mover], "flash-lite": [(mover[0], ())] + lite}),
         "does not hold under those conditions")
    case("a member of the ladder held in two of its cascades", with_ladder({"flash-lite": [mover] + lite}), "twice")
    case("a member of the ladder lost from all three where nothing may be deleted",
         with_ladder({"flash": [member for member in members if member != mover]}), "loses a member")
    case("a member of the ladder lost from all three, where deletions are allowed",
         with_ladder({"flash": [member for member in members if member != mover]}), None, deletions=True,
         rebuilt="\n".join(lines[:first] + [line for line in lines[first:last] if line != "        - %s" % mover[0]] + lines[last:]))
    # The private twins are a ladder of their own: a member moves among them as among the public routers, and never from
    # one ladder into the other.
    twin, twin_lite = blocks["flash-private"][2], blocks["flash-lite-private"][2]
    twin_mover = next(member for member in twin if member[1] and member[0] not in {name for name, _ in twin_lite + blocks["pro-private"][2]})
    case("a member of the private twins moved from one cascade to another, under the same conditions",
         with_ladder({"flash-private": [member for member in twin if member != twin_mover], "flash-lite-private": [twin_mover] + twin_lite}),
         None, rebuilt=real)
    case("a member of the private twins held in two of their cascades",
         with_ladder({"flash-lite-private": [twin_mover] + twin_lite}), "twice")
    case("a member of the private twins moved into a public router's cascade",
         with_ladder({"flash-private": [member for member in twin if member != twin_mover], "flash-lite": [twin_mover] + lite}),
         "loses a member")
    outsider = next(member for member in blocks["code"][2] if member[0] not in {name for name, _ in pro + members + lite})
    case("a member of another router's cascade moved into the ladder", with_members(members + [outsider]),
         "does not hold under those conditions")
    pro_first = blocks["pro"][0]
    case("a line that names a router, written into another cascade of the ladder",
         "\n".join(lines[:pro_first] + references + lines[pro_first:]), "does not hold under those conditions")
    case("the line that names the router a cascade falls back on, dropped", "\n".join(
        [line for line in lines[:last] if line not in references] + lines[last:]), "loses a member")
    pro_last = blocks["pro"][1]
    case("an addition: a new slot the rules moved into another cascade of the ladder, put back at the tail of that one",
         with_ladder({"pro": [("new-slot", ())] + pro}), None, additions=True,
         rebuilt="\n".join(lines[:pro_last] + ["        - new-slot"] + lines[pro_last:]))
    # An addition: the new slot is where the rules put it, the head put back has the base's cascade and the slot at its tail.
    tail = lambda written: "\n".join(lines[:last] + written + lines[last:])
    case("an addition: a new slot written first, put back at the tail", with_members([("new-slot", ())] + members), None,
         additions=True, rebuilt=tail(["        - new-slot"]))
    case("an addition: a new slot written among the members, under a condition", with_members(
        members[:3] + [("new-slot", ("Gemini",))] + members[3:]), None, additions=True,
         rebuilt=tail(["{% if has.Gemini %}", "        - new-slot", "{% endif %}"]))
    case("an addition: the members in another order beside the new slot", with_members(list(reversed(members)) + [("new-slot", ())]), None,
         additions=True, rebuilt=tail(["        - new-slot"]))
    case("an addition: two new slots under one condition are written one to a condition", with_members(
        members + [("new-slot", ("Gemini",)), ("other-slot", ("Gemini",))]), None, additions=True,
         rebuilt=tail(["{% if has.Gemini %}", "        - new-slot", "{% endif %}", "{% if has.Gemini %}", "        - other-slot", "{% endif %}"]))
    case("an addition: a new slot under two conditions", with_members(members + [("new-slot", ("Gemini", "Groq"))]), "does not hold under those conditions",
         additions=True)
    case("an addition: a new slot spelt like no entry's name", with_members(members + [("New_Slot", ())]), "does not hold under those conditions",
         additions=True)
    case("an addition: a member of the base lost beside a new slot", with_members(members[:5] + members[6:] + [("new-slot", ())]),
         "loses a member", additions=True)
    case("an addition: a member of the base under other conditions beside a new slot", with_members(
        [(members[0][0], ("Zzz",))] + members[1:] + [("new-slot", ())]), "does not hold under those conditions", additions=True)
    case("an addition: a member written twice", with_members(members + [("new-slot", ()), ("new-slot", ())]), "twice", additions=True)
    case("no addition asked: a new slot is a member the base does not hold", with_members(members + [("new-slot", ())]),
         "does not hold under those conditions")
    case("a cascade not written the way the generator writes it", "\n".join(
        lines[:first] + ["{% if has.Groq %}", "{% endif %}"] + lines[first:]), "not written the way the generator writes it")
    case("a line in a cascade that is no member", "\n".join(lines[:first] + ["        # evil"] + lines[first:]),
         "no member and no condition")
    case("a cascade that is not closed", real.replace("{% endfilter %}", "", 1), "")  # judged below
    case("a router's cascade dropped", real.replace("\n    - Auto-Pro:\n", "\n    # Auto-Pro:\n", 1), "are not the base's")
    case("a carriage return", real.replace("\n", "\r\n", 1), "carriage return")
    text = real
    row = next(line for line in lines if line.startswith("  'pro':"))
    # The two models are read off the row, since the figures decide which models it names and change every day.
    named = list(dict.fromkeys(re.findall(r"'([^']+)'", row.split(":", 1)[1])))
    assert len(named) >= 2, "the row of Auto-Pro names fewer than two models, which this case swaps"
    case("a head row written again with the same models", text.replace(row, row.replace("'%s'" % named[0], "'%s'" % named[-1]), 1),
         None, rebuilt=real)
    case("a head row that names what is no entry", text.replace(row, "  'pro': 'zzz-no-entry',", 1), "is no entry of the file")
    case("a head row that tests a provider the template does not declare", text.replace(row, "  'pro': '%s' if has.Zzz else '%s'," % (named[0], named[-1]), 1),
         "does not declare")
    # The extension of the head table an addition writes: a row ending in "false" gains a term for the first new slot of each provider
    # its cascade has no term for, written before the "false", and nothing else moves.
    # The rows of "Auto-Decision" and "Auto-Extraction" are cut back to their first term, as they stood before the run routed any
    # other provider there, so that the cases hold whatever the run has added since; the line count, and so every index, is kept.
    first_term = lambda line: re.sub(r"^(  '[a-z-]+': '[^']+' if has\.\w+ else ).*$", r"\1false,", line)
    d_real = next(line for line in lines if line.startswith("  'decision':"))
    e_real = next(line for line in lines if line.startswith("  'extraction':"))
    d_row, e_row = first_term(d_real), first_term(e_real)
    d_text = real.replace(d_real, d_row, 1).replace(e_real, e_row, 1)
    d_lines = d_text.split("\n")
    d_first, d_last, d_members = blocks["decision"]
    d_tail = lambda written: "\n".join(d_lines[:d_last] + written + d_lines[d_last:])
    d_head, d_key = re.match(r"^  'decision': '([^']+)' if has\.(\w+) else false,$", d_row).groups()
    d_other = next(name for name, keys in d_members if keys == (d_key,) and name != d_head)
    assert d_row.endswith("else false,") and e_row.endswith("else false,") and d_key not in ("Vercel_AI_Gateway", "OpenRouter")
    entry = lambda *names: "\n" + "\n".join("  - model_name: %s" % name for name in names) + "\n"

    def with_d(changed):
        return "\n".join(d_lines[:d_first] + generator.cascade_lines(changed) + d_lines[d_last:])

    def slotted(*pairs):
        return d_members + [(name, (key,)) for name, key in pairs]

    wrapped = lambda key, name: ["{% if has." + key + " %}", "        - " + name, "{% endif %}"]
    extended = lambda terms: d_row[:-len("false,")] + "".join("'%s' if has.%s else " % each for each in terms) + "false,"
    bison = ("new-bison", "Vercel_AI_Gateway")
    judge = ("new-judge", "OpenRouter")
    case("an addition: the row of a router gains the term of the first new slot of a provider",
         with_d(slotted(bison)).replace(d_row, extended([bison])) + entry("new-bison"), None, additions=True, base=d_text,
         rebuilt=d_tail(wrapped("Vercel_AI_Gateway", "new-bison")) + entry("new-bison"))
    case("an addition: the row gains a term for each of two providers, in the order of the slots",
         with_d(slotted(bison, judge)).replace(d_row, extended([bison, judge])) + entry("new-bison", "new-judge"), None, additions=True, base=d_text,
         rebuilt=d_tail(wrapped("Vercel_AI_Gateway", "new-bison") + wrapped("OpenRouter", "new-judge")) + entry("new-bison", "new-judge"))
    case("an addition: the row names the slot under another provider's condition",
         with_d(slotted(bison)).replace(d_row, extended([("new-bison", "OpenRouter")])) + entry("new-bison"),
         "not the first new slot of its cascade", additions=True, base=d_text)
    case("an addition: the row names an entry of the base, no new slot",
         with_d(slotted(bison)).replace(d_row, extended([(d_other, "OpenRouter")])) + entry("new-bison"),
         "not the first new slot of its cascade", additions=True, base=d_text)
    case("an addition: the row names the second new slot of its provider, not the first",
         with_d(slotted(("new-first", "Vercel_AI_Gateway"), bison)).replace(d_row, extended([bison])) + entry("new-first", "new-bison"),
         "not the first new slot of its cascade", additions=True, base=d_text)
    case("an addition: the row gains two terms for one provider",
         with_d(slotted(("new-first", "Vercel_AI_Gateway"), bison)).replace(d_row, extended([("new-first", "Vercel_AI_Gateway"), bison]))
         + entry("new-first", "new-bison"), "gains two terms for one provider", additions=True, base=d_text)
    case("an addition: the row changes the term the base had",
         with_d(slotted(bison)).replace(d_row, d_row.replace("'%s'" % d_head, "'%s'" % d_other).replace(
             "else false", "else 'new-bison' if has.Vercel_AI_Gateway else false")) + entry("new-bison"),
         "is not the base's, ending in \"false\"", additions=True, base=d_text)
    case("an addition: the row ends in a model, not in false",
         with_d(slotted(bison)).replace(d_row, extended([bison]).replace("else false", "else '%s'" % d_head)) + entry("new-bison"),
         "is not the base's, ending in \"false\"", additions=True, base=d_text)
    free, other_free = ("new-free", None), ("new-other-free", None)
    keyless = lambda *pairs: d_members + [(name, (key,) if key else ()) for name, key in pairs]
    case("an addition: the row gains a term and ends in the first new slot that needs no key, which serves the router whatever the keys",
         with_d(keyless(bison, free)).replace(d_row, extended([bison]).replace("else false", "else 'new-free'")) + entry("new-bison", "new-free"),
         None, additions=True, base=d_text,
         rebuilt=d_tail(wrapped("Vercel_AI_Gateway", "new-bison") + ["        - new-free"]) + entry("new-bison", "new-free"))
    case("an addition: the row gains a term and ends in the second new slot that needs no key, not the first",
         with_d(keyless(bison, free, other_free)).replace(d_row, extended([bison]).replace("else false", "else 'new-other-free'"))
         + entry("new-bison", "new-free", "new-other-free"), "is not the base's, ending in \"false\"", additions=True, base=d_text)
    case("an addition: the row gains a term and ends in a new slot that needs a key",
         with_d(slotted(bison, judge)).replace(d_row, extended([bison]).replace("else false", "else 'new-judge'")) + entry("new-bison", "new-judge"),
         "is not the base's, ending in \"false\"", additions=True, base=d_text)
    case("an addition: the term stands before the base's, not after",
         with_d(slotted(bison)).replace(d_row, d_row.replace("'%s' if has.%s else " % (d_head, d_key),
                                                             "'new-bison' if has.Vercel_AI_Gateway else '%s' if has.%s else " % (d_head, d_key))) + entry("new-bison"),
         "is not the base's, ending in \"false\"", additions=True, base=d_text)
    case("an addition: a second row gains the term of a slot of another router's cascade",
         with_d(slotted(bison)).replace(d_row, extended([bison])).replace(e_row, e_row.replace(
             "else false", "else 'new-bison' if has.Vercel_AI_Gateway else false")) + entry("new-bison"),
         "not the first new slot of its cascade", additions=True, base=d_text)
    case("an addition: a term for a provider the template does not declare",
         with_d(slotted(bison)).replace(d_row, extended([("new-bison", "Zzz")])) + entry("new-bison"), "does not declare", additions=True, base=d_text)
    case("a line added outside the cascades is left for the guard that follows", text + "\nevil: 1\n", None,
         rebuilt=text + "\nevil: 1\n")
    # The routing document: the rows of a table in another order, ranked again.
    rows = routing.split("\n")
    heading = rows.index("### `Auto-Flash`")
    start = next(index for index in range(heading, len(rows)) if rows[index].startswith("| ---")) + 1
    end = start
    while rows[end].startswith("|"):
        end += 1
    table = rows[start:end]

    def renumbered(order):
        out_rows = []
        for rank, row_ in enumerate(order, 1):
            cells = row_.split("|", 2)
            out_rows.append("| %s |%s" % ("1 (tête)" if rank == 1 else rank, cells[2]))
        return out_rows

    def with_table(new_rows):
        return "\n".join(rows[:start] + new_rows + rows[end:])

    case("the rows of a table in another order, ranked again", with_table(renumbered(list(reversed(table)))), None,
         base=routing, rebuilt=routing, kind="routing")
    case("a row taken out where deletions are allowed", with_table(renumbered(table[:3] + table[4:])), None, base=routing,
         deletions=True, rebuilt=with_table(table[:3] + table[4:]), kind="routing")
    case("a row taken out where nothing may be deleted", with_table(renumbered(table[:3] + table[4:])), "loses a row",
         base=routing, kind="routing")
    def cell_changed(row_, column, text):
        parts = row_.split("|")
        parts[column] += text
        return "|".join(parts)

    case("a row changed beside its rank", with_table(renumbered(table[:2] + [cell_changed(table[2], 3, "modifié ")] + table[3:])),
         "is not the base's but for its rank", base=routing, kind="routing")
    case("a row whose figures and reason are written again", with_table(renumbered(
        table[:2] + [cell_changed(cell_changed(cell_changed(table[2], 6, "0 "), 7, "1 "), 8, "autre raison ")] + table[3:])),
         None, base=routing, rebuilt=routing, kind="routing")
    case("a row written twice", with_table(renumbered(table + [table[0]])), "twice", base=routing, kind="routing")
    # Outside the ladder a table is held to its own rows, one table at a time.
    code_heading = rows.index("### `Auto-Code`")
    code_start = next(index for index in range(code_heading, len(rows)) if rows[index].startswith("| ---")) + 1
    code_end = code_start
    while rows[code_end].startswith("|"):
        code_end += 1
    code_table = rows[code_start:code_end]
    with_code = lambda new_rows: "\n".join(rows[:code_start] + new_rows + rows[code_end:])
    case("outside the ladder, a row taken out where nothing may be deleted", with_code(renumbered(code_table[:3] + code_table[4:])),
         "loses a row", base=routing, kind="routing")
    case("outside the ladder, a row changed beside its rank",
         with_code(renumbered(code_table[:2] + [cell_changed(code_table[2], 3, "modifié ")] + code_table[3:])),
         "is not the base's but for its rank", base=routing, kind="routing")
    case("outside the ladder, a row written twice", with_code(renumbered(code_table + [code_table[0]])), "twice", base=routing, kind="routing")
    # The ladder's tables: a row moves with its member from one to another, whole, and is held once among the three.
    lite_heading = rows.index("### `Auto-Flash-Lite`")
    lite_start = next(index for index in range(lite_heading, len(rows)) if rows[index].startswith("| ---")) + 1
    lite_end = lite_start
    while rows[lite_end].startswith("|"):
        lite_end += 1
    lite_table = rows[lite_start:lite_end]

    def with_tables(flash_rows, lite_rows):
        return "\n".join(rows[:start] + flash_rows + rows[end:lite_start] + lite_rows + rows[lite_end:])

    case("a row of the ladder moved from one table to another, ranked again",
         with_tables(renumbered(table[:3] + table[4:]), renumbered([table[3]] + lite_table)), None, base=routing, rebuilt=routing, kind="routing")
    case("a row of the ladder moved and changed",
         with_tables(renumbered(table[:3] + table[4:]), renumbered([cell_changed(table[3], 3, "modifié ")] + lite_table)),
         "is not the base's but for its rank", base=routing, kind="routing")
    case("a row of the ladder held in two of its tables",
         with_tables(renumbered(table), renumbered([table[3]] + lite_table)), "twice", base=routing, kind="routing")
    # The tables of the private twins: a ladder of their own, a row moving among them as among the public ones.

    def bounds(title):
        at = rows.index("### `%s`" % title)
        first_row = next(index for index in range(at, len(rows)) if rows[index].startswith("| ---")) + 1
        stop = first_row
        while rows[stop].startswith("|"):
            stop += 1
        return first_row, stop

    (twin_start, twin_end), (twin_lite_start, twin_lite_end) = bounds("Auto-Flash-private"), bounds("Auto-Flash-Lite-private")
    twin_table, twin_lite_table = rows[twin_start:twin_end], rows[twin_lite_start:twin_lite_end]
    with_twin_tables = lambda flash_rows, lite_rows: "\n".join(
        rows[:twin_start] + flash_rows + rows[twin_end:twin_lite_start] + lite_rows + rows[twin_lite_end:])
    case("a row of the private twins moved from one table to another, ranked again",
         with_twin_tables(renumbered(twin_table[:1] + twin_table[2:]), renumbered([twin_table[1]] + twin_lite_table)), None,
         base=routing, rebuilt=routing, kind="routing")
    case("a row of the private twins held in two of their tables",
         with_twin_tables(renumbered(twin_table), renumbered([twin_table[1]] + twin_lite_table)), "twice", base=routing, kind="routing")
    # An addition's rows: a new row for a slot may stand anywhere in its table, where the rules number it, and is put back at the end
    # of the table with the cells the rules write blanked.
    width = len(rows[start - 2].split("|"))
    new_row = "| 9 | `new-slot` |" + " fournisseur |" * (width - 5) + " une raison |"
    blank = new_row.split("|")
    names_ = [cell.strip() for cell in rows[start - 2].split("|")]
    blanked = "|".join(" — " if names_[at] == "Rang" else " à compléter " if names_[at] in ("Indice", "Position de code", "Délai", "Raison") else cell
                       for at, cell in enumerate(blank))
    case("an addition: a new row in the middle of a table, put back at its end", with_table(renumbered(table[:2] + [new_row] + table[2:])), None,
         base=routing, kind="routing", fresh=["new-slot"], rebuilt=with_table(table + [blanked]))
    case("an addition: a new row for what is no slot", with_table(renumbered(table[:2] + [new_row] + table[2:])), "is not the base's but for its rank",
         base=routing, kind="routing", fresh=["other-slot"])
    case("no addition asked: a new row", with_table(renumbered(table + [new_row])), "is not the base's but for its rank", base=routing, kind="routing")
    case("an addition: a new row whose reason carries markup", with_table(renumbered(table + [new_row.replace("une raison", "{{ evil }}")])),
         "is not plain text", base=routing, kind="routing", fresh=["new-slot"])
    case("an addition: a row of the base taken out beside a new row", with_table(renumbered(table[:3] + table[4:] + [new_row])), "loses a row",
         base=routing, kind="routing", fresh=["new-slot"])
    case("an addition: a row of the base changed beside a new row", with_table(renumbered(
        table[:2] + [cell_changed(table[2], 3, "modifié ")] + table[3:] + [new_row])), "is not the base's but for its rank",
         base=routing, kind="routing", fresh=["new-slot"])
    case("a rank that is no rank", with_table([table[0].replace("| 1 (tête) |", "| premier |", 1)] + table[1:]), "is no rank",
         base=routing, kind="routing")
    case("a line in a table that is no row", with_table(table + ["| 9 | sans entrée |"]), "is no row of an entry", base=routing, kind="routing")
    case("a table dropped", routing.replace("### `Auto-Flash`", "### Auto-Flash", 1), "are not the base's", base=routing,
         kind="routing")
    case("a carriage return in the routing document", routing.replace("\n", "\r\n", 1), "carriage return", base=routing,
         kind="routing")
    return out


def play_order_guard(guard, cases):
    payload = {"guard": guard, "cases": [case for _, case, _ in cases]}
    results = node(ORDER_HARNESS, payload)
    if len(results) != len(cases):
        raise SystemExit("node answered %d order scenario(s) out of %d." % (len(results), len(cases)))
    return results


def order_guard_wrong(guard=None):
    guard = load_order_guard() if guard is None else guard
    cases = order_scenarios()
    results = play_order_guard(guard, cases)
    wrong = []
    for (name, case, expected), got in zip(cases, results):
        if expected is None and got["problem"] is not None:
            wrong.append((name, "refused: %s" % got["problem"]))
        elif expected is None and case["rebuilt"] is not None and got["rebuilt"] != case["rebuilt"]:
            wrong.append((name, "accepted, but not put back to the text the base is read as"))
        elif expected is not None and (got["problem"] is None or expected not in got["problem"]):
            wrong.append((name, "accepted" if got["problem"] is None else "refused for another reason: %s" % got["problem"]))
    return wrong, len(cases)


# What breaks in the order guard, one at a time: (what it stops doing, the text of the function, its replacement).
ORDER_GUARD_MUTATIONS = [
    ("refuse a member the base does not hold", "if (under.get(member.name) !== member.conditions.join(',')) {", "if (false) {"),
    ("refuse a member under other conditions", "if (under.get(member.name) !== member.conditions.join(',')) {",
     "if (!under.has(member.name)) {"),
    ("refuse a member written twice", "if (seen.has(member.name)) return", "if (false) return"),
    ("refuse a member lost where nothing may be deleted", "if (!deletions && own(head.members) - own(fresh) !== own(base.members.filter((member) => !dropped.has(member.name)))) return",
     "if (false) return"),
    ("read the ladder as one pool", "const pools = orderPool(was);", "const pools = orderPool(was).map(() => null);"),
    ("read the private twins as a ladder of their own", "new Set(['Auto-Pro-private', 'Auto-Flash-private', 'Auto-Flash-Lite-private']),",
     "new Set(),"),
    ("keep the two ladders apart", "new Set(['Auto-Pro', 'Auto-Flash', 'Auto-Flash-Lite']),\n  new Set(['Auto-Pro-private',",
     "new Set(['Auto-Pro', 'Auto-Flash', 'Auto-Flash-Lite', 'Auto-Pro-private',"),
    ("refuse a member the ladder holds twice", "if (ladderSeen.has(member.name)) return", "if (false) return"),
    ("refuse a member of the ladder under other conditions", "if (pool.get(member.name) !== member.conditions.join(',')) {", "if (false) {"),
    ("refuse the ladder losing a member where nothing may be deleted", "return { problem: 'the ladder loses a member of its cascades' };",
     "void 0;"),
    ("read a new slot only where an addition is asked", "if (additions && !under.has(member.name) && !(pool !== null", "if (!under.has(member.name) && !(pool !== null"),
    ("refuse a new slot spelt like no entry's name", "&& ORDER_SLOT.test(member.name) && member.name.length <= 80", ""),
    ("refuse a new slot under two conditions", "&& member.conditions.length <= 1) {", ") {"),
    ("write the new slots at the tail of their cascade", "for (const member of fresh) rebuilt.push(...orderLines([member]));", ""),
    ("read a new row only for a slot", "fresh !== null && fresh.has(row[3]) &&", "fresh !== null &&"),
    ("refuse a new row whose generated cell is not plain text", "!/^[^{}<>\\[\\]]{0,1500}$/.test(cell)", "false"),
    ("blank the generated cells of a new row", "ORDER_GENERATED.has(names[at]) ? ' à compléter ' : cell", "cell"),
    ("put a new row at the end of its table", "rebuilt.push(...added);", ""),
    ("refuse a cascade not written the way the generator writes it", "if (written.length !== canonical.length ||", "if (false &&"),
    ("refuse a line that is no member and no condition",
     "return `the cascade of ${router[1]} holds a line that is no member and no condition: ${line.slice(0, 120)}`;", "index += 0;"),
    ("refuse a router that gains or loses its cascade",
     "if (was.length !== now.length || was.some((region, n) => region.router !== now[n].router)) {", "if (false) {"),
    ("refuse a head row that names what is no entry", "if (!names.has(term[1])) return { problem", "if (false) return { problem"),
    ("refuse a head row that tests a provider the template does not declare",
     "if (term[2] !== undefined && !providers.has(term[2])) return", "if (false) return"),
    ("put the head rows back as the base has them", "rebuilt.push(original);", "rebuilt.push(line);"),
    ("hold the rows of the head table written again, where an addition is asked", "if (additions) writtenRows.push(", "if (false) writtenRows.push("),
    ("refuse a row that gains a term that is no new slot under its provider's key", "if (!found) return { problem: `the row of \"${written.router}\" gains the term",
     "if (false) return { problem: `the row of \"${written.router}\" gains the term"),
    ("accept a row that ends in the first new slot that needs no key", "(now.last !== 'false' && !keyless)", "now.last !== 'false'"),
    ("refuse a term for the slot of another provider's condition", "where.split('\\u0000')[1] === key && ", ""),
    ("refuse a term for the slot of another router's cascade", "routerOf(where.split('\\u0000')[0]) === written.router.toLowerCase().replace(/_/g, '-')", "true"),
    ("name the first new slot of a provider, not a later one", "if (!firstFresh.has(where)) firstFresh.set(where, member.name);",
     "firstFresh.set(where, member.name);"),
    ("refuse two terms for one provider", "if (new Set(gained.map((term) => term[1])).size !== gained.length) return",
     "if (false) return"),
    ("refuse a row that changes or moves a term the base had", "|| JSON.stringify(now.keyed) !== JSON.stringify(was.keyed.concat(gained))", ""),
    ("refuse a row that ends in anything else than false or that slot", "if (was.last !== 'false' || (now.last !== 'false' && !keyless) ||", "if ("),
    ("put the cascades back as the base writes them",
     "if (!member || (pooled(head.router, member[1]) ? poolHeld[orderLadder(head.router)].has(member[1]) : seen.has(member[1]))) rebuilt.push(line);", "rebuilt.push(line);"),
    ("refuse a carriage return", "if (baseText.includes('\\r') || newText.includes('\\r')) return { problem: 'a template",
     "if (false) return { problem: 'a template"),
    ("refuse a row changed beside its rank", "orderFixed(original, base.header) !== orderFixed(line, head.header)", "false"),
    ("refuse a row changed in a column the generator does not write", "const orderFixed = (line, header) => {",
     "const orderFixed = (line, header) => { return '';"),
    ("refuse a row written twice", "if (seen.has(row[3])) return { problem: `the table", "if (false) return { problem: `the table"),
    ("refuse a rank that is no rank", "if (!ORDER_RANK.test(`${row[1]}`)) return", "if (false) return"),
    ("refuse a table that loses a row where nothing may be deleted",
     "if (poolOf(head.router) === null && !deletions && seen.size - added.length !== [...rest.keys()].filter((name) => !dropped.has(name)).length) return", "if (false) return"),
    ("read the ladder's tables as one pool", "let pool = new Map();", "let pool = null;"),
    ("refuse a row the ladder's tables hold twice", "if (ladderSeen.has(row[3])) return", "if (false) return"),
    ("refuse a row of the ladder changed beside its rank",
     "if (head.header !== kept.header || orderFixed(kept.line, kept.header) !== orderFixed(line, head.header)) {", "if (false) {"),
    ("refuse the ladder losing a row where nothing may be deleted", "return { problem: 'the ladder loses a row of its tables' };", "void 0;"),
    ("refuse a line in a table that is no row", "if (!row) return { problem: `a line of the table", "if (!row) continue; if (false) return { problem: `a line of the table"),
    ("refuse a router that gains or loses its table",
     "if (was.length !== now.length || was.some((table, n) => table.router !== now[n].router)) {", "if (false) {"),
    ("put the rows back as the base has them", "if (!row || (poolOf(head.router) !== null ? poolHeld[orderLadder(head.router)].has(row[3]) : seen.has(row[3]))) rebuilt.push(line);",
     "rebuilt.push(line);"),
]


def run_order_guard_selftest():
    guards = order_guards()
    for where, guard in guards:
        wrong, _ = order_guard_wrong(guard)
        if wrong:
            print("the order guard of %s fails its own scenarios before anything is broken:" % where)
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
    failures = 0
    for where, guard in guards:
        noticed_each = breaks_noticed(guard, ORDER_GUARD_MUTATIONS, lambda broken: order_guard_wrong(broken)[0])
        for (label, old, _), noticed in zip(ORDER_GUARD_MUTATIONS, noticed_each):
            if noticed is None:
                failures += 1
                print("selftest: the text of the order guard of %s that should %s has moved: %r" % (where, label, old))
                continue
            if isinstance(noticed, SystemExit):
                failures += 1
                print("selftest: breaking the order guard of %s that should %s left a script that does not run: %s"
                      % (where, label, str(noticed)[:200]))
                continue
            if noticed:
                print("selftest: ok -- some scenario notices an order guard that stops, in %s: %s" % (where, label))
            else:
                failures += 1
                print("selftest: FAILED -- no scenario notices an order guard that stops, in %s: %s" % (where, label))
    for where, guard in guards:
        try:
            order_guards(guard + " ", guard)
        except SystemExit:
            print("selftest: ok -- a pair of order guards that differs is refused (%s changed)" % where)
        else:
            failures += 1
            print("selftest: FAILED -- a pair of order guards that differs is accepted")
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the order guard both workflows load, as expected, %d broken "
          "guard(s) noticed." % len(ORDER_GUARD_MUTATIONS))
    return 0



# ---------------------------------------------------------------------------------------------------
# The links the daily relinking writes into the router contracts: what a pull request of the sheets may do to them, in both workflows
# ---------------------------------------------------------------------------------------------------

LINKS_BEGIN, LINKS_END = "// BEGIN links guard", "// END links guard"
LINKS_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const { linksProblem } = new Function(input.guard + '\nreturn { linksProblem };')();
process.stdout.write(JSON.stringify(input.cases.map((c) => {
  const found = linksProblem(c.base, c.head, new Set(c.names), c.cap);
  return { problem: found.problem ?? null, added: found.added ?? null };
})));
"""


def load_links_guard():
    """The block of the step that pushes, after checking that the step asks it of the contracts the other job hands over, on the
    contracts of main, with the entries of the template it pushes and the cap."""
    _, step = step_document()
    script = step["with"]["script"]
    if script.count(LINKS_BEGIN) != 1 or script.count(LINKS_END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each" % (LINKS_BEGIN, LINKS_END))
    if not re.search(r"linksProblem\(contractsBase, sheetContracts, companionNames\(content\), SHEETS_MAX_LINKS\);", script):
        raise SystemExit("the step does not ask the links guard of the contracts it hands over, on the contracts of main, with the entries of "
                         "the template and the cap")
    return script.split(LINKS_BEGIN, 1)[1].split(LINKS_END, 1)[0]


def load_gate_links_guard():
    """The same block, as the gate holds it, after checking that the gate asks it of the contracts of a pull request of the sheets."""
    document = step_files.load(GATE_WORKFLOW)
    script = next(step for step in document["jobs"]["merge"]["steps"] if step.get("id") == "merge")["with"]["script"]
    if script.count(LINKS_BEGIN) != 1 or script.count(LINKS_END) != 1:
        raise SystemExit("the gate's script must hold the markers %r and %r once each" % (LINKS_BEGIN, LINKS_END))
    if not re.search(r"linksProblem\(baseText, headText, companionNames\(headTemplate\), Number\(process\.env\.SHEETS_MAX_LINKS\)\);", script):
        raise SystemExit("the gate does not ask the links guard of the contracts of a pull request of the sheets, with the entries of its "
                         "template and the cap")
    return script.split(LINKS_BEGIN, 1)[1].split(LINKS_END, 1)[0]


def links_guards(publish=None, gate=None):
    """[(where it stands, its text)] for the block both steps load, after refusing a pair that is not the same text,
    which only a script holding a copy of its own instead could make."""
    publish = load_links_guard() if publish is None else publish
    gate = load_gate_links_guard() if gate is None else gate
    if publish != gate:
        mine, theirs = publish.split("\n"), gate.split("\n")
        at = next((n for n, (a, b) in enumerate(zip(mine, theirs)) if a != b), min(len(mine), len(theirs)))
        raise SystemExit("the links guard of %s is not the one of %s, character for character (the first difference is on its line %d): "
                         "both load it from %s." % (GATE_WORKFLOW.name, WORKFLOW.name, at + 1, SHARED_GUARDS))
    return [(SHARED_GUARDS, publish)]


def links_scenarios():
    """[(name, case, expected)] on the real contracts: the writer's own output is what the guard must accept, and each refusal is one
    thing wrong with it."""
    drift = load_module("check_LiteLLM_model_drift", DRIFT_SCRIPT)
    base = CONTRACTS_FILE.read_text(encoding="utf-8")
    real = TEMPLATE.read_text(encoding="utf-8")
    names = sorted(set(re.findall(r"^[ \t]*(?:#[ \t]*)?-[ \t]+model_name:[ \t]*(\S+)[ \t]*$", real, re.M)))
    row = next(match.group(1) for match in re.finditer(r"^  ([a-z0-9-]+):\n(?:    .*\n)+", base, re.M)
               if "\n    lmarena:" not in match.group(0) and "\n    eci:" not in match.group(0) and "no_record" not in match.group(0)
               and match.group(1) in names)
    fixed = next(name for name in entries_without_a_record(base) if name in names)
    fresh = "a-new-entry"
    dated = next(match.group(1) for match in re.finditer(r"^  ([a-z0-9-]+):\n(?:    .*\n)+", base, re.M)
                 if re.search(r'no_record: "(?:Artificial Analysis lists no .+|No Artificial Analysis record was matched to .+) on [0-9-]{10}"', match.group(0))
                 and match.group(1) in names)
    other = next(name for name in names if re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) and name != row)
    out = []

    def case(name, head, expected, cap=80, known=names, base_text=base):
        out.append((name, {"base": base_text, "head": head, "names": list(known) + [fresh], "cap": cap}, expected))

    def written(*links):
        return drift.apply_links(base, list(links), "2026-12-02")[0]

    def last(text, old, new):
        at = text.rindex(old)
        return text[:at] + new + text[at + len(old):]

    lm = {"entry": row, "key": "lmarena", "value": "Some Model (High)"}
    case("a link of LMArena under an existing row", written(lm), None)
    case("two links under the same row", written(lm, {"entry": row, "key": "eci", "value": "Some Model"}), None)
    case("a new row at the end of the models", written({"entry": fresh, "key": "lmarena", "value": "Some Model"}), None)
    case("a link of speech at the end of its section", written({"entry": row, "key": "speech", "kind": "stt", "value": "whisper-large-v3"}), None)
    # Every kind the writer links in that section, so that a kind added to the writer and not to the guard fails here and not on
    # the day the daily run first writes one.
    for kind in drift.SPEECH_KINDS:
        case("a link of the %s kind in the speech section" % kind, written({"entry": row, "key": "speech", "kind": kind, "value": "Some Model"}), None)
    case("several links of every kind together", written(lm, {"entry": fresh, "key": "eci", "value": "Other"},
                                                       {"entry": other, "key": "speech", "kind": "tts", "value": "x"}), None)
    record = {"entry": dated, "key": "slug", "value": "some-model-high", "level": "high", "level_source": drift.slug_level_source("high")}
    single = {"entry": dated, "key": "slug", "value": "some-model", "level": "n/a", "level_source": drift.slug_level_source("n/a")}
    case("a record in the place of the dated no_record line", written(record), None)
    case("the only record of a family that has no level", written(single), None)
    case("a record and a link of LMArena under the same row", written(record, {"entry": dated, "key": "lmarena", "value": "Some Model"}), None)
    case("a new row that holds a record, with its level and where it comes from", written(dict(record, entry=fresh)), None)
    case("a person's thumbs down under a row", written({"entry": row, "key": "not_lmarena", "value": "Some Model (High)"}), None)
    case("a thumbs down under a new row", written({"entry": fresh, "key": "not_slug", "value": "some-model-high"}), None)
    first = {"entry": fresh, "key": "eci", "value": "Other"}
    also = {"entry": fresh, "key": "lmarena", "value": "Other"}
    fresh_record = dict(record, entry=fresh)
    case("a new row linked by two sources the same day", written(first, also), None)
    case("a new row whose record was found after a link", written(first, fresh_record), None)
    case("a new row of a record with two links over it", written(fresh_record, first, also), None)
    case("a new row of every kind of link, a record found last", written(first, also, {"entry": fresh, "key": "not_lmarena", "value": "Some Model"},
                                                                       fresh_record), None)
    two = written(first, also)
    tools = "    tools: %s" % drift.RELINK_TOOLS
    case("a new row with a kind written twice over its first link", last(two, '    lmarena: "Other"\n', '    lmarena: "Other"\n    lmarena: "Again"\n'),
         "has a lmarena already")
    case("a new row with the kind of its first link written again over it", last(two, '    lmarena: "Other"\n', '    eci: "Again"\n'),
         "has a eci already")
    case("a new row whose no_record is followed by no link", last(written(first), '    eci: "Other"\n', '    anything: "Other"\n'),
         "neither a line of the base")
    case("a new row whose link stands under its tools line", last(last(two, '    lmarena: "Other"\n', ""), tools, tools + '\n    lmarena: "Other"'),
         "neither a line of the base")
    case("a new row of two links over the cap", two, "more than 1 links", cap=1)
    case("nothing written", base, "writes no link")
    group = "\n".join(drift.link_lines(record))
    case("a record whose level is none of the levels", written(record).replace(group, group.replace("level: high", "level: lofty"), 1),
         "neither a line of the base")
    case("a record whose level says another source", written(record).replace(group, group.replace(
        "static reasoning_effort high in the template", "static reasoning_effort low in the template"), 1), "neither a line of the base")
    case("a record whose slug has a brace", last(written(record), "some-model-high", "some{model"), "neither a line of the base")
    case("a new row of a record whose tools line is not the writer's", last(written(dict(record, entry=fresh)), '{support: "unknown"', '{support: "yes"'),
         "neither a line of the base")
    case("a record in the place of a no_record that says why no record describes the entry",
         re.sub(r'(?<=\n  %s:\n)    no_record: .*\n' % re.escape(fixed),
                '    slug: "some-model-high"\n    level: high\n    level_source: "static reasoning_effort high in the template; the record was linked by the daily relinking"\n', base, count=1),
         "neither a line of the base")
    case("a record twice in a row", last(written(record), '    slug: "some-model-high"\n', '    slug: "some-model-high"\n    slug: "other"\n'), "neither a line of the base")
    case("a thumbs down that names another candidate than its key does", written({"entry": row, "key": "not_lmarena", "value": "Some Model"}).replace(
        "not_lmarena_somemodel", "not_lmarena_othermodel", 1), "neither a line of the base")
    case("a thumbs down twice in a row", written({"entry": row, "key": "not_lmarena", "value": "Some Model"}).replace(
        '    not_lmarena_somemodel: "Some Model"\n', '    not_lmarena_somemodel: "Some Model"\n    not_lmarena_somemodel: "Some Model"\n', 1), "has a not_lmarena_somemodel already")
    case("more links than the cap", written(lm, {"entry": other, "key": "speech", "kind": "tts", "value": "x"}), "more than 1 links", cap=1)
    case("a line of the contracts changed beside a link", written(lm).replace("index_version: 5", "index_version: 6", 1), "neither a line of the base")
    case("a line of the contracts removed beside a link", written(lm).replace("status: validated\n", "", 1), "neither a line of the base")
    case("a link twice in a row", written(lm).replace("    lmarena: \"Some Model (High)\"\n", "    lmarena: \"Some Model (High)\"\n    lmarena: \"Other\"\n", 1),
         "has a lmarena already")
    linked_once = written(lm)
    case("a link in a row that has one already", linked_once.replace("\n  %s:\n" % row, "\n  %s:\n    lmarena: \"Other\"\n" % row, 1),
         "has a lmarena already", base_text=linked_once)
    case("a link in a row that says why no record describes it", written(lm).replace("    lmarena: \"Some Model (High)\"\n", "", 1).replace(
        "\n  %s:\n" % fixed, "\n  %s:\n    lmarena: \"Some Model\"\n" % fixed, 1), "says why no record describes it")
    case("a link with a brace in its name", written(lm).replace("Some Model (High)", "Some {{ Model", 1), "neither a line of the base")
    case("a link with a quote in its name", written(lm).replace("Some Model (High)", 'Some " Model', 1), "neither a line of the base")
    case("a link with a name that is too long", written({"entry": row, "key": "lmarena", "value": "x" * 90}), "neither a line of the base")
    case("a link that is no kind of link", written(lm).replace("    lmarena:", "    slug:", 1), "neither a line of the base")
    case("a link not under the header of its row", base.replace("    level_source:", "    lmarena: \"Some Model\"\n    level_source:", 1),
         "neither a line of the base")
    case("a new row for an entry the template has not", written({"entry": fresh, "key": "lmarena", "value": "Some Model"}).replace(fresh, "x-ghost"),
         "neither a line of the base")
    added_row = written({"entry": fresh, "key": "lmarena", "value": "Some Model"})
    case("a new row with a tools line that is not the writer's", last(added_row, '{support: "unknown"', '{support: "yes"'),
         "neither a line of the base")
    case("a new row whose no_record does not say it was linked", last(added_row, "Linked by the daily relinking on", "Anything on"),
         "neither a line of the base")
    case("a new row for an entry that has one already", written({"entry": row, "key": "lmarena", "value": "Some Model"}).replace(
        "\n  %s:\n    lmarena" % row, "\n  %s:\n    x" % row, 1) if False else last(
            added_row, "  %s:\n" % fresh, "  %s:\n" % row), "neither a line of the base")
    case("the end of the contracts cut short", "\n".join(written(lm).split("\n")[:-4]), "of the contracts is changed, moved or missing")
    case("a speech link of an entry the template has not", written({"entry": "x-ghost", "key": "speech", "kind": "stt", "value": "x"}),
         "neither a line of the base")
    case("a speech link at the end of the placements", base.replace("\nmodels:\n", "\n  %s: {id: \"x\", kind: stt}\nmodels:\n" % row, 1),
         "neither a line of the base")
    case("a new row in the middle of the models", base.replace("\n  %s:\n" % row, "\n  %s:\n    no_record: \"Linked by the daily relinking on 2026-12-02: no Artificial "
                                                            "Analysis record is matched yet\"\n    lmarena: \"Some Model\"\n    tools: %s\n  %s:\n" % (
                                                                fresh, drift.RELINK_TOOLS, row), 1), "neither a line of the base")
    case("a speech link outside the speech section", base.replace("\nplacements:\n", "\nplacements:\n  %s: {id: \"x\", kind: stt}\n" % row, 1),
         "neither a line of the base")
    case("a speech link for an entry twice", written({"entry": row, "key": "speech", "kind": "stt", "value": "x"}).replace(
        "  %s: {id: \"x\", kind: stt}\n" % row, "  %s: {id: \"x\", kind: stt}\n  %s: {id: \"y\", kind: stt}\n" % (row, row), 1), "written twice")
    case("a speech link of a kind that is none", written({"entry": row, "key": "speech", "kind": "stt", "value": "x"}).replace(
        "kind: stt", "kind: evil", 1), "neither a line of the base")
    case("a carriage return", written(lm).replace("\n", "\r\n", 1), "carriage return")
    return out


def play_links_guard(guard, cases):
    results = node(LINKS_HARNESS, {"guard": guard, "cases": [case for _, case, _ in cases]})
    if len(results) != len(cases):
        raise SystemExit("node answered %d links scenario(s) out of %d." % (len(results), len(cases)))
    return results


def links_guard_wrong(guard=None):
    guard = load_links_guard() if guard is None else guard
    cases = links_scenarios()
    wrong = []
    for (name, _, expected), got in zip(cases, play_links_guard(guard, cases)):
        if expected is None and got["problem"] is not None:
            wrong.append((name, "refused: %s" % got["problem"]))
        elif expected is not None and (got["problem"] is None or expected not in got["problem"]):
            wrong.append((name, "accepted" if got["problem"] is None else "refused for another reason: %s" % got["problem"]))
    return wrong, len(cases)


# What breaks in the links guard, one at a time: (what it stops doing, the text of the function, its replacement).
LINKS_GUARD_MUTATIONS = [
    ("refuse a line of the base that is changed or missing", "if (at !== before.length) return fail('a line of the contracts is changed, moved or missing');",
     ""),
    ("refuse a line that is no link", "return fail(`line ${index + 1} is neither a line of the base nor a link the writer gives: ${line.slice(0, 120)}`);",
     "index += 1; continue;"),
    ("refuse a link twice in a row", "if (own.some((each) => each.startsWith(`    ${key}:`)) || rowKeys.has(key)) return fail(`the row of ${row} has a ${key} already`);",
     ""),
    ("refuse a link in a row that says why no record describes it",
     "if (no !== undefined && !LINK_LINKABLE.test(no)) return fail(`the row of ${row} says why no record describes it and is not linked`);", ""),
    ("ask that a link stand right under its row", "if (key !== null && section === 'models' && row !== null && underHeader) {",
     "if (key !== null && section === 'models' && row !== null) {"),
    ("ask that a rejection name its candidate as its key does", ".replace(/[^a-z0-9]/g, '').slice(0, 80) === not[2] ?", ".replace(/[^a-z0-9]/g, '').slice(0, 80) !== '' ?"),
    ("ask that a record replace only the line that said none described the entry", "LINK_LINKABLE.test(before[at]) && recordAt(index) === 3", "recordAt(index) === 3"),
    ("ask that a record come with its level and where it comes from", "return slug && level && after[from + 2] === linkSource(level[1]) ? 3 : 0;", "return slug ? 3 : 0;"),
    ("ask that a new row stand at the end of the models", "restBlank(at) && names.has(header[1])", "names.has(header[1])"),
    ("ask that a new row be of an entry of the template", "restBlank(at) && names.has(header[1])", "restBlank(at)"),
    ("ask that a new row be an entry that has none", "!rowsOf.has(header[1]) &&", ""),
    ("ask that a new row end with the writer's tools line", "if (after[cursor] !== LINK_TOOLS) return null;", ""),
    ("ask that the no_record of a new row say it was linked", "if (LINK_NO_RECORD.test(after[cursor] ?? '') &&", "if (true &&"),
    ("ask that the no_record of a new row be followed by its link", "LINK_NO_RECORD.test(after[cursor] ?? '') && keyOf(after[cursor + 1] ?? '') !== null",
     "LINK_NO_RECORD.test(after[cursor] ?? '')"),
    ("refuse a kind written twice in a new row", "if (fresh.twice !== null) return fail(`the row of ${header[1]} has a ${fresh.twice} already`);", ""),
    ("count every link of a new row", "added += fresh.links;", "added += 1;"),
    ("ask that a speech link stand in the speech section", "if (speech && section === 'speech' && names.has(speech[1])", "if (speech && names.has(speech[1])"),
    ("ask that a speech link be of an entry of the template", "section === 'speech' && names.has(speech[1])", "section === 'speech'"),
    ("refuse a speech link twice", "if (speechOf.has(speech[1])) return fail(`the speech link of ${speech[1]} is written twice`);", ""),
    ("refuse a name with a brace", "const LINK_NAME = '[A-Za-z0-9][A-Za-z0-9 .,:+()/_-]{0,79}';",
     "const LINK_NAME = '[A-Za-z0-9][A-Za-z0-9 .,:+(){}/_-]{0,79}';"),
    ("bound the links", "if (added > cap) return fail(`it writes more than ${cap} links`);", ""),
    ("refuse a pull request with no link", "if (added === 0) return fail('it writes no link');", ""),
    ("refuse a carriage return", "if (baseText.includes('\\r') || headText.includes('\\r')) return fail('a contracts file holds a carriage return');", ""),
]


def run_links_guard_selftest():
    guards = links_guards()
    for where, guard in guards:
        wrong, _ = links_guard_wrong(guard)
        if wrong:
            print("the links guard of %s fails its own scenarios before anything is broken:" % where)
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
    failures = 0
    for where, guard in guards:
        noticed_each = breaks_noticed(guard, LINKS_GUARD_MUTATIONS, lambda broken: links_guard_wrong(broken)[0])
        for (label, old, _), noticed in zip(LINKS_GUARD_MUTATIONS, noticed_each):
            if noticed is None:
                failures += 1
                print("selftest: the text of the links guard of %s that should %s has moved: %r" % (where, label, old))
                continue
            if isinstance(noticed, SystemExit):
                failures += 1
                print("selftest: breaking the links guard of %s that should %s left a script that does not run: %s" % (where, label, str(noticed)[:200]))
                continue
            if noticed:
                print("selftest: ok -- some scenario notices a links guard that stops, in %s: %s" % (where, label))
            else:
                failures += 1
                print("selftest: FAILED -- no scenario notices a links guard that stops, in %s: %s" % (where, label))
    for where, guard in guards:
        try:
            links_guards(guard + " ", guard)
        except SystemExit:
            print("selftest: ok -- a pair of links guards that differs is refused (%s changed)" % where)
        else:
            failures += 1
            print("selftest: FAILED -- a pair of links guards that differs is accepted")
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the links guard both workflows load, as expected, %d broken guard(s) noticed."
          % len(LINKS_GUARD_MUTATIONS))
    return 0

# ---------------------------------------------------------------------------------------------------
# The history of the catalogue: the guard on the days a run hands over
# ---------------------------------------------------------------------------------------------------

HISTORY_BEGIN, HISTORY_END = "// BEGIN history guard", "// END history guard"
HISTORY_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const { historyProblem } = new Function(input.guard + '\nreturn { historyProblem };')();
process.stdout.write(JSON.stringify(input.cases.map((c) => historyProblem(c.base, c.head, new Date(c.today)))));
"""


def history_block(script, where):
    if script.count(HISTORY_BEGIN) != 1 or script.count(HISTORY_END) != 1:
        raise SystemExit("%s must hold the markers %r and %r once each" % (where, HISTORY_BEGIN, HISTORY_END))
    return script.split(HISTORY_BEGIN, 1)[1].split(HISTORY_END, 1)[0]


def load_history_guard():
    """The block of the step that pushes, after checking that the step asks it of the history each pull request is handed,
    on main's, stops at a problem and pushes the history only once it passed."""
    _, step = step_document()
    script = step["with"]["script"]
    stop = r"\s*if \(%s\.problem\) \{\s*core\.setFailed\([^;]*\);\s*return;\s*\}"
    for pattern, what in (
            (r"const days = historyDays\(text, 'handed'\);\s*const flaw = typeof days === 'string' \? days : baseText === null \? null "
             r": historyProblem\(baseText, text, new Date\(\)\);\s*return flaw \? \{ problem: flaw \} : \{ files: \[\[history, text\]\] \};",
             "ask the history guard of the history it is handed, on main's"),
            (r"const historyHanded = await handedHistory\(process\.env\.HISTORY_FILE, base\);" + stop % "historyHanded",
             "stop the deletions at a history the guard refuses"),
            (r"const historyHanded = await handedHistory\(`\$\{folder\}/\$\{kind\}_history\.json`, base\);" + stop % "historyHanded",
             "stop an addition at a history the guard refuses"),
            (r"const sheetHistory = await handedHistory\(`\$\{folder\}/sheets_history\.json`, base\);" + stop % "sheetHistory",
             "stop the sheet corrections at a history the guard refuses"),
            (r"\[scores, sheetScores\], \.\.\.sheetHistory\.files, \.\.\.sheetLadder\.files\];",
             "push the history of the sheet corrections the guard passed")):
        if not re.search(pattern, script):
            raise SystemExit("the step does not %s" % what)
    return history_block(script, "the step's script")


def load_gate_history_guard():
    """The same block, as the gate holds it, after checking that the gate asks it of the history of a pull request, on the
    merge base and the head it read, and leaves the pull request to a person at a problem."""
    document = step_files.load(GATE_WORKFLOW)
    script = next(step for step in document["jobs"]["merge"]["steps"] if step.get("id") == "merge")["with"]["script"]
    if not re.search(r"const historyFlaw = historyProblem\(await read\(mergeBase, historyName\), await read\(headSha, historyName\), new Date\(\)\);"
                     r"\s*if \(historyFlaw\) \{\s*core\.notice\([^;]*\);\s*return;\s*\}", script):
        raise SystemExit("the gate does not ask the history guard of the history of a pull request, on the merge base and the head")
    return history_block(script, "the gate's script")


def history_guards(publish=None, gate=None):
    """[(where it stands, its text)] for the block both steps load, after refusing a pair that is not the same text."""
    publish = load_history_guard() if publish is None else publish
    gate = load_gate_history_guard() if gate is None else gate
    if publish != gate:
        raise SystemExit("the history guard of %s is not the one of %s, character for character: both load it from %s."
                         % (GATE_WORKFLOW.name, WORKFLOW.name, SHARED_GUARDS))
    return [(SHARED_GUARDS, publish)]


def history_scenarios():
    """[(name, case, expected)]: a run's own output, rewriting the newest day or adding the day it runs, is what the guard must
    accept, and each refusal is one thing wrong with it. The day the guard runs is fixed, so that the day after it is tested at
    its edge."""
    today = "2026-12-10T12:00:00Z"
    older = {"models": 9, "cascades": {"Auto-Pro": {"best": 40.5, "members": 4}}}
    newest = {"models": 8, "cascades": {"Auto-Pro": {"best": 40.5, "members": 3}}}
    base = {"2026-12-08": older, "2026-12-09": newest}

    def text(days):
        return json.dumps({"days": days}, indent=1, sort_keys=True) + "\n"

    def days(*changes):
        out = json.loads(json.dumps(base))
        for day, point in changes:
            if point is None:
                out.pop(day, None)
            else:
                out[day] = point
        return out

    out = []

    def case(name, head, expected, base_text=None, when=today):
        """"head" is the days of the head's history, or its whole text."""
        out.append((name, {"base": text(base) if base_text is None else base_text,
                           "head": head if isinstance(head, str) else text(head), "today": when}, expected))

    point = {"models": 7}
    case("the newest rewritten", days(("2026-12-09", point)), None)
    case("nothing changed", base, None)
    case("the day the guard runs added", days(("2026-12-10", point)), None)
    case("the day after it added", days(("2026-12-11", point)), None)
    case("two days after it added", days(("2026-12-12", point)), "is after 2026-12-11")
    case("the day after it in UTC, late in the evening west of Greenwich", days(("2026-12-12", point)), None,
         when="2026-12-10T23:30:00-05:00")
    case("a day before the newest changed", days(("2026-12-08", point)), "before the newest, is changed or gone")
    case("a day before the newest changed in type alone", days(("2026-12-08", dict(older, models="9"))), "before the newest, is changed or gone")
    case("a day before the newest taken out", days(("2026-12-08", None)), "before the newest, is changed or gone")
    case("the newest taken out", days(("2026-12-09", None)), "is gone")
    case("two days added", days(("2026-12-10", point), ("2026-12-11", point)), "where a run adds one")
    case("a day added before the newest", days(("2026-12-01", point)), "is not after the newest")
    case("a day added and the newest rewritten", days(("2026-12-09", point), ("2026-12-10", point)), "also changes the point")
    case("the keys of a point in another order", json.dumps({"days": {
        "2026-12-08": {"cascades": {"Auto-Pro": {"members": 4, "best": 40.5}}, "models": 9}, "2026-12-09": point}}), None)
    case("days written out of order in the base", days(("2026-12-09", point)), None,
         base_text=json.dumps({"days": {"2026-12-09": newest, "2026-12-08": older}}))
    case("a base that is not JSON", base, "the base history is not JSON", base_text="{days:")
    case("a head that is not JSON", "{days:", "the head history is not JSON")
    case("a key beside the days", json.dumps({"days": base, "note": 1}), 'is not a mapping of one key, "days"')
    case("days in a list", json.dumps({"days": [base]}), 'is not a mapping of one key, "days"')
    case("no day", {}, "holds no day")
    case("a key that is not a day", days(("2026-12-10x", point)), "a key that is not a day")
    case("a base with a key that is not a day", days(("2026-12-10", point)), "the base history holds",
         base_text=text(dict(base, later=point)))
    return out


def history_guard_wrong(guard=None):
    guard = load_history_guard() if guard is None else guard
    cases = history_scenarios()
    # The API may hand a JSON file over parsed: every case is played a second time with both sides as the objects they parse
    # into, where they parse.
    parsed = []
    for name, case, expected in cases:
        try:
            parsed.append((name + ", read parsed", dict(case, base=json.loads(case["base"]), head=json.loads(case["head"])), expected))
        except ValueError:
            continue
    cases = cases + parsed
    wrong = []
    results = node(HISTORY_HARNESS, {"guard": guard, "cases": [case for _, case, _ in cases]})
    if len(results) != len(cases):
        raise SystemExit("node answered %d history scenario(s) out of %d." % (len(results), len(cases)))
    for (name, _, expected), got in zip(cases, results):
        if expected is None and got is not None:
            wrong.append((name, "refused: %s" % got))
        elif expected is not None and (got is None or expected not in got):
            wrong.append((name, "accepted" if got is None else "refused for another reason: %s" % got))
    return wrong, len(cases)


# What breaks in the history guard, one at a time: (what it stops doing, the text of the function, its replacement).
HISTORY_GUARD_MUTATIONS = [
    ("keep every day before the newest", "if (changed !== undefined) return `the point of ${changed}, before the newest, is changed or gone`;", ""),
    ("keep the newest day", "if (!Object.hasOwn(head.points, newest)) return `the newest point of the base, that of ${newest}, is gone`;", ""),
    ("add one day at most", "if (added.length > 1) return `it adds ${added.length} days, where a run adds one`;", ""),
    ("add a day after the newest", "if (!(added[0] > newest)) return `the day it adds, ${added[0]}, is not after the newest of the base, ${newest}`;", ""),
    ("keep the newest when a day is added", "if (!same(newest)) return `it adds ${added[0]} and also changes the point of ${newest}`;", ""),
    ("add no day past the day after the run", "if (added[0] > latest) return `the day it adds, ${added[0]}, is after ${latest}`;", ""),
    ("count the day after the run in UTC", "today.getUTCDate() + 1", "today.getUTCDate() + 2"),
    ("compare points whatever the order of their keys", "Object.keys(value).sort().map(", "Object.keys(value).map("),
    ("read the days in their order", "const keys = Object.keys(value.days).sort();", "const keys = Object.keys(value.days);"),
    ("ask a mapping of one key", "Object.keys(value).join() !== 'days' ||", ""),
    ("ask day-shaped keys", "keys.some((day) => !HISTORY_DAY.test(day))", "false"),
    ("ask at least one day", "keys.length === 0 || ", ""),
]


def run_history_guard_selftest():
    guards = history_guards()
    for where, guard in guards:
        wrong, _ = history_guard_wrong(guard)
        if wrong:
            print("the history guard of %s fails its own scenarios before anything is broken:" % where)
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
    failures = 0
    for where, guard in guards:
        noticed_each = breaks_noticed(guard, HISTORY_GUARD_MUTATIONS, lambda broken: history_guard_wrong(broken)[0])
        for (label, old, _), noticed in zip(HISTORY_GUARD_MUTATIONS, noticed_each):
            if noticed is None:
                failures += 1
                print("selftest: the text of the history guard of %s that should %s has moved: %r" % (where, label, old))
            elif isinstance(noticed, SystemExit):
                failures += 1
                print("selftest: breaking the history guard of %s that should %s left a script that does not run: %s"
                      % (where, label, str(noticed)[:200]))
            elif noticed:
                print("selftest: ok -- some scenario notices a history guard that stops, in %s: %s" % (where, label))
            else:
                failures += 1
                print("selftest: FAILED -- no scenario notices a history guard that stops, in %s: %s" % (where, label))
    for where, guard in guards:
        try:
            history_guards(guard + " ", guard)
        except SystemExit:
            print("selftest: ok -- a pair of history guards that differs is refused (%s changed)" % where)
        else:
            failures += 1
            print("selftest: FAILED -- a pair of history guards that differs is accepted")
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the history guard both workflows load, as expected, %d broken guard(s) noticed."
          % len(HISTORY_GUARD_MUTATIONS))
    return 0


# ---------------------------------------------------------------------------------------------------
# The additions: the builder of the template, and the step's handling of the two pull requests
# ---------------------------------------------------------------------------------------------------

DRIFT_SCRIPT = ROOT / ".github" / "scripts" / "check_LiteLLM_model_drift.py"
DRIFT_SELFTEST = ROOT / ".github" / "scripts" / "check_LiteLLM_model_drift_selftest.py"
BUILDER_BEGIN, BUILDER_END = "// BEGIN additions builder", "// END additions builder"
BASE_SHA = "0123456789abcdef0123456789abcdef01234567"

BUILDER_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const guards = require(input.guards);
const { additionsTemplate, additionCompanions } = new Function(...Object.keys(guards), input.builder + '\nreturn { additionsTemplate, additionCompanions };')(...Object.values(guards));
process.stdout.write(JSON.stringify(input.cases.map((c) => {
  const built = additionsTemplate(c.base, c.date, c.kind, c.items);
  if (built.problem !== undefined) return { problem: String(built.problem) };
  const companions = additionCompanions(input.routing, input.compose, built.slotted, c.kind, built.named, built.replaced, built.text);
  return { text: built.text, companions: companions.problem !== undefined ? { problem: String(companions.problem) } : companions };
})));
"""

# Plays the whole step against a made-up GitHub, which keeps the branches and the pull requests a
# scenario starts from and records every call: the same objects github-script hands a script.
STEP_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const crypto = require('crypto');
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const fail = (message, status) => Object.assign(new Error(message), { status });

async function play(scenario) {
  const run = new AsyncFunction('github', 'context', 'core', 'process', 'require', 'getOctokit', input.script);
  const calls = [];
  const notices = [];
  const warnings = [];
  const failures = [];
  const outputs = {};
  const refs = JSON.parse(JSON.stringify(scenario.refs));
  const pulls = JSON.parse(JSON.stringify(scenario.pulls));
  const issueList = JSON.parse(JSON.stringify(scenario.issues ?? []));
  let next = 101;
  let commits = 1;
  // "via" is the client a call went through: the step's own, or one getOctokit made, named by its token.
  const record = (name, args, via = 'step') => calls.push({ name, args, via });
  const tree = (base64) => 'tree-' + crypto.createHash('sha1').update(base64).digest('hex');
  // The modes of the base's paths: an executable script, and a plain file, among those a pull request writes.
  const BASE_MODES = [['.github/scripts/check_compose_template.py', '100755'], ['templates/LiteLLM_config.yaml.j2', '100644']];
  // A comment that names an issue or a pull request is listed on that one alone; one that names none, on every one.
  const issuesFor = (via) => ({
    // The comment a model of the pull request to verify carries is told from the one that says why a pull request is closed.
    createComment: async (args) => {
      record(/^<!-- LiteLLM-model-drift-decision: /.test(args.body) ? 'issues.createDecisionComment' : 'issues.createComment', args, via);
      return { data: {} };
    },
    listComments: async (args) => {
      record('issues.listComments', args, via);
      return { data: JSON.parse(JSON.stringify((scenario.comments ?? []).filter((comment) => comment.issue === undefined || comment.issue === args.issue_number))) };
    },
    updateComment: async (args) => { record('issues.updateComment', args, via); return { data: {} }; },
    deleteComment: async (args) => { record('issues.deleteComment', args, via); return { data: {} }; },
    listForRepo: async (args) => {
      record('issues.listForRepo', args, via);
      if (scenario.broken === 'issues') throw fail('made-up failure', 500);
      return { data: JSON.parse(JSON.stringify(issueList.filter((issue) => args.state === 'all' || issue.state === args.state))) };
    },
    create: async (args) => {
      record('issues.create', args, via);
      const issue = { number: next++, title: args.title, body: args.body, state: 'open', user: { login: 'github-actions[bot]' } };
      issueList.push(issue);
      return { data: issue };
    },
    update: async (args) => {
      record('issues.update', args, via);
      const issue = issueList.find((each) => each.number === args.issue_number);
      if (!issue) throw fail('Not Found', 404);
      for (const key of ['title', 'body', 'state']) if (args[key] !== undefined) issue[key] = args[key];
      return { data: issue };
    },
  });
  const getOctokit = (token) => {
    record('getOctokit', { token });
    return { paginate: async (method, args) => (await method(args)).data, rest: { issues: issuesFor(`token:${token}`) } };
  };
  const github = { paginate: async (method, args) => (await method(args)).data, rest: {
    pulls: {
      list: async (args) => {
        record('pulls.list', args);
        const branch = args.head.split(':')[1];
        if (scenario.broken === branch) throw fail('made-up failure', 500);
        return { data: pulls.filter((pull) => pull.state === 'open' && pull.head.ref === branch) };
      },
      create: async (args) => {
        record('pulls.create', args);
        if (args.draft && scenario.noDrafts) throw fail('Validation Failed: Draft pull requests are not supported in this repository.', 422);
        const pull = { number: next++, title: args.title, body: args.body, draft: args.draft, state: 'open', head: { ref: args.head } };
        pulls.push(pull);
        return { data: pull };
      },
      update: async (args) => {
        record('pulls.update', args);
        const pull = pulls.find((each) => each.number === args.pull_number);
        for (const key of ['title', 'body', 'state']) if (args[key] !== undefined) pull[key] = args[key];
        return { data: pull };
      },
    },
    issues: issuesFor('step'),
    git: {
      getRef: async (args) => {
        record('git.getRef', args);
        const ref = refs[args.ref.replace(/^heads\//, '')];
        if (!ref) throw fail('Not Found', 404);
        return { data: { object: { sha: ref.sha } } };
      },
      getCommit: async (args) => {
        record('git.getCommit', args);
        if (args.commit_sha === input.base) return { data: { tree: { sha: 'base-tree' } } };
        const ref = Object.values(refs).find((each) => each.sha === args.commit_sha);
        if (!ref) throw fail('unexpected commit ' + args.commit_sha, 500);
        return { data: { tree: { sha: ref.tree } } };
      },
      getTree: async (args) => {
        record('git.getTree', args);
        if (args.tree_sha !== 'base-tree' || args.recursive !== 'true') throw fail('unexpected tree ' + args.tree_sha, 500);
        return { data: { tree: BASE_MODES.map(([path, mode]) => ({ path, mode, type: 'blob' })), truncated: false } };
      },
      createBlob: async (args) => { record('git.createBlob', args); return { data: { sha: tree(args.content) } }; },
      createTree: async (args) => {
        record('git.createTree', args);
        const sha = args.tree.length === 1 ? args.tree[0].sha
          : 'tree-' + crypto.createHash('sha1').update(args.tree.map((entry) => entry.sha).join('+')).digest('hex');
        return { data: { sha } };
      },
      createCommit: async (args) => { record('git.createCommit', args); return { data: { sha: 'commit-' + commits++ } }; },
      updateRef: async (args) => { record('git.updateRef', args); refs[args.ref.replace(/^heads\//, '')].sha = args.sha; return { data: {} }; },
      createRef: async (args) => { record('git.createRef', args); refs[args.ref.replace(/^refs\/heads\//, '')] = { sha: args.sha, tree: null, commits: [] }; return { data: {} }; },
    },
    repos: {
      compareCommitsWithBasehead: async (args) => {
        record('repos.compare', args);
        const [left, right] = args.basehead.split('...');
        if (left === 'main') {
          const ref = Object.values(refs).find((each) => each.sha === right);
          const commits = (ref?.commits ?? []).map((each) => ({ sha: each.sha, commit: { author: { name: each.author } }, parents: each.parents }));
          return { data: { commits, total_commits: commits.length } };
        }
        return { data: { status: scenario.ancestry } };
      },
      getContent: async (args) => {
        record('repos.getContent', args);
        const ref = Object.values(refs).find((each) => each.sha === args.ref);
        if (!ref && args.ref !== input.base) throw fail('unexpected ref ' + args.ref, 500);
        // The template of a branch or of the base; any other file is the base's, the scenario's own where it has one.
        const text = args.path === 'templates/LiteLLM_config.yaml.j2' ? (ref ? ref.text : scenario.baseText ?? input.baseText)
          : (scenario.baseFiles ?? {})[args.path] ?? input.baseFiles[args.path];
        if (text === undefined) throw fail('no file ' + args.path, 404);
        return { data: { type: 'file', encoding: 'base64', content: Buffer.from(text).toString('base64') } };
      },
    },
    actions: {
      listWorkflowRuns: async (args) => { record('actions.listWorkflowRuns', args); return { data: { total_count: 0 } }; },
      createWorkflowDispatch: async (args) => { record('actions.createWorkflowDispatch', args); return {}; },
    },
  } };
  const core = {
    notice: (message) => notices.push(String(message)),
    warning: (message) => warnings.push(String(message)),
    error: (message) => failures.push(String(message)),
    setFailed: (message) => failures.push(String(message)),
    setOutput: (name, value) => { outputs[name] = value; },
  };
  const context = { repo: { owner: 'o', repo: 'r' } };
  let crashed = null;
  try {
    await run(github, context, core, { env: scenario.env }, require, getOctokit);
  } catch (error) {
    crashed = String(error && error.stack || error);
  }
  return { calls, notices, warnings, failures, outputs, refs, pulls, issues: issueList, crashed };
}

(async () => {
  const out = [];
  for (const scenario of input.scenarios) out.push(await play(scenario));
  process.stdout.write(JSON.stringify(out));
})();
"""


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@functools.lru_cache(maxsize=None)
def drift_module():
    """The drift script, imported once: its build_additions is what the builder of the step must agree with."""
    return load_module("check_LiteLLM_model_drift", DRIFT_SCRIPT)


@functools.lru_cache(maxsize=None)
def drift_selftest_module():
    """The module of the drift script's verification cases, imported once: it holds the miniature template."""
    return load_module("check_LiteLLM_model_drift_selftest", DRIFT_SELFTEST)


@functools.lru_cache(maxsize=None)
def workflow_document():
    """The drift workflow, parsed once: every break reads it again, and the file does not change during a run."""
    return step_files.load(WORKFLOW)


def step_document():
    document = copy.deepcopy(workflow_document())
    steps = document["jobs"]["publish"]["steps"]
    step = next((step for step in steps if step.get("name") == STEP), None)
    if step is None:
        raise SystemExit("the step %r is not in %s" % (STEP, WORKFLOW.name))
    return document, step


def load_builder():
    _, step = step_document()
    script = step["with"]["script"]
    if script.count(BUILDER_BEGIN) != 1 or script.count(BUILDER_END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each"
                         % (BUILDER_BEGIN, BUILDER_END))
    # The wiring: the step builds the template from the items, and pushes only that text, and only
    # when the script's own build is the same.
    for pattern, what in (
            (r"const built = additionsTemplate\(baseText, proposals\.date, kind, part\.items\);",
             "build the template from the validated items"),
            (r"if \(handed !== built\.text\) \{\s*core\.setFailed\([^;]*\);\s*return;\s*\}",
             "stop when the script's build is another text"),
            (r"const content = kept !== null && onlyDaysDiffer\(kept, \{ text: orderedText, notes: built\.notes \}\) \? kept : orderedText;",
             "push the text it built, in the rules' order, or the branch's own where only the days differ"),
            (r"const companions = additionCompanions\(await templateAt\(base, routingDocument\), await templateAt\(base, composeCheck\), "
             r"built\.slotted, kind, built\.named, built\.replaced, built\.text\);\s*if \(companions\.problem\) \{\s*core\.setFailed\([^;]*\);\s*return;\s*\}",
             "build the rows the slots and the specialised entries call for on the files of the commit it builds on, and stop "
             "when it cannot"),
            (r"if \(kind === 'to_verify' && pr\) await syncDecisionComments\(pr, part\.items\);",
             "give every model of the pull request to verify, a specialised one included, its comment to react to"),
            (r"publish\(spec\.branch, head, \[\[template, content\], \[catalog, handedCatalog\], \[scores, handedScores\],\s*"
             r"\.\.\.historyHanded\.files, \.\.\.ladderHanded\.files, \[routingDocument, orderedRouting\], \[composeCheck, companions\.compose\]\], message,",
             "push that text, the catalogue generated from it, the figures it shows and the rows its slots call for")):
        if not re.search(pattern, script):
            raise SystemExit("the step does not %s" % what)
    return script.split(BUILDER_BEGIN, 1)[1].split(BUILDER_END, 1)[0]


def node(harness, payload):
    if shutil.which("node") is None:
        raise SystemExit("node is not on the PATH: this check runs the step's script with it.")
    done = subprocess.run(["node", "-e", harness], input=json.dumps(payload), capture_output=True,
                          text=True, check=False, timeout=300)
    if done.returncode != 0:
        raise SystemExit("node failed:\n%s" % (done.stderr or done.stdout)[-1500:])
    return json.loads(done.stdout)


# How many breaks are played at once: "--workers" sets it, every core by default.
WORKERS = os.cpu_count() or 1


def breaks_noticed(text, mutations, wrong_of):
    """For each (label, old, new) of "mutations", in their order: None when "old" is not in "text" exactly once, the
    SystemExit "wrong_of" raised on the text broken by it, or the list of what it found wrong in that text. A break
    spends most of its time in Node, a process of its own outside Python's lock, so threads play WORKERS of them at
    once."""
    def notice(mutation):
        _, old, new = mutation
        if text.count(old) != 1:
            return None
        try:
            return wrong_of(text.replace(old, new, 1))
        except SystemExit as error:
            return error
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        return list(pool.map(notice, mutations))


def item(provider, identifier, name, usage=None, paid=None, limits=None, unmeasured=False, uncallable=None, verified=None, dropped=None):
    return dict({"provider": provider, "id": identifier, "name": name}, **({"usage": usage} if usage else {}),
                **({"paid": paid} if paid else {}), **({"limits": limits} if limits else {}),
                **({"uncallable": uncallable} if uncallable else {}),
                **({"unmeasured": True} if unmeasured else {}), **({"verified": verified} if verified is not None else {}),
                **({"dropped": dropped} if dropped is not None else {}))


# What a person's decision on a model to verify makes of its item: kept, by the maintainer on a day, or set aside on a day.
KEPT = {"by": "tigerblue77", "on": "2026-11-30"}
SET_ASIDE = {"by": "tigerblue77", "on": "2026-11-30"}


# What a row of LITELLM_FREE_API_TIER becomes in the comment above the entry of a model of a provider with no free tier.
# What LiteLLM's dispatch refusing a kind of model under a provider's prefix becomes in the same comment.
UNCALLABLE = "litellm.image_generation refuses the openrouter prefix (read 2026-11-23)"
PAID = "no free access, a key needs billing activated; it answered 402 'Insufficient Balance' (the pricing page, 2026-11-29)"


# Kilo's free ids are flagged by its catalogue, and some are spelt without ":free": both are written. Vercel's free
# tier is flagged on its models page, and its ids carry no suffix either.
READY_ITEMS = [item("openrouter", "vendor/fresh-one:free", "fresh-one-free"),
            item("openrouter", "vendor/fresh-two.5:free", "fresh-two-5-free"),
            item("kilo", "vendor/fresh-three:free", "fresh-three-kilo"),
            item("kilo", "vendor/fresh-four", "fresh-four-kilo"),
            item("requesty", "vendor/fresh-six", "fresh-six-requesty"),
            item("vercel", "vendor/fresh-eleven", "fresh-eleven-vercel")]
# One model of every provider the real template holds an entry of: an addition is written after an entry of its
# provider, so a provider the drift run has emptied (Cent AI, once its last model was retired) has none to ask for
# here, and "entries_to_model_on" says so by name when a provider of these lists goes the same way.
TO_VERIFY = [item("gemini", "gemini-9-pro", "gemini-9-pro"), item("groq", "vendor/fast-9", "fast-9-groq"),
             item("mistral", "magistral-9", "magistral-9"), item("deepseek", "deepseek-v9", "deepseek-v9-direct"),
             item("cerebras", "zai-glm-9", "zai-glm-9-cerebras"),
             item("sambanova", "DeepSeek-V9", "deepseek-v9-sambanova"),
             item("cloudflare", "@cf/vendor/model-9", "model-9-cloudflare"),
             item("kilo", "vendor/fresh-five:free", "fresh-five-kilo"),
             item("nvidia", "vendor/fresh-seven", "fresh-seven-nvidia"),
             item("ovhcloud", "Fresh-Eight.1", "fresh-eight-1-ovh"),
             item("requesty", "vendor/fresh-nine", "fresh-nine-requesty"),
             item("zai", "glm-9-flash", "glm-9-flash-zai"),
             item("aionlabs", "aion-labs/aion-9", "aion-9-aion-labs"),
             item("vercel", "vendor/fresh-ten", "fresh-ten-vercel"),
             item("anthropic", "claude-fresh-9", "claude-fresh-9-anthropic"),
             item("voyageai", "voyage-9", "voyage-9-voyage", "embeddings"),
             item("axforge", "axforge-9", "axforge-9-axforge"),
             # A specialised model is to verify like any other, and is decided by a reaction to its comment like any other.
             dict(item("openrouter", "vendor/turn-8:free", "turn-8-free"), specialised="translation")]


# One model of every usage other than chat, each of a provider that can have it and none of which has to be
# first of its kind: the real template has entries of each mode.
USAGE_ITEMS = [item("gemini", "gemini-9-embed", "gemini-9-embed", "embeddings"),
               item("mistral", "voxtral-9-transcribe", "voxtral-9-transcribe", "transcription"),
               item("groq", "whisper-9", "whisper-9-groq", "transcription"),
               item("gemini", "gemini-9-tts", "gemini-9-tts", "speech"),
               item("gemini", "gemini-9-transcribe", "gemini-9-transcribe", "transcription"),
               item("mistral", "mistral-embed-9", "mistral-embed-9", "embeddings"),
               item("cloudflare", "@cf/cloudflare/clef-9", "clef-9-cloudflare", "decision"),
               item("cloudflare", "@cf/cloudflare/clairic-9", "clairic-9-cloudflare", "extraction"),
               item("cloudflare", "@cf/vendor/embed-8", "embed-8-cloudflare", "embeddings"),
               item("openrouter", "vendor/embed-two:free", "embed-two-free", "embeddings"),
               item("nvidia", "vendor/embed-nine", "embed-nine-nvidia", "embeddings"),
               item("openrouter", "vendor/paint-nine:free", "paint-nine-free", "image"),
               item("gemini", "gemini-9-video", "gemini-9-video", "video"),
               item("mistral", "mistral-rerank-9", "mistral-rerank-9", "rerank"),
               item("groq", "vendor/guard-nine", "guard-nine-groq", "moderation"),
               item("mistral", "mistral-ocr-9", "mistral-ocr-9", "ocr"),
               item("cloudflare", "@cf/vendor/paint-8", "paint-8-cloudflare", "image")]


def entries_to_model_on(real, drift):
    """Refuses, naming them, the providers of the lists of items above that the real template holds no entry of,
    active or commented out, where the builder would answer that it has none to model on and the scenarios that
    write the real template would crash on that answer."""
    template, _ = drift.read_template(real)
    held = {(drift.attribute(entry["model"], entry["api_base"]) or (None,))[0]
            for entry in template["active"] + template["commented"]} if template else set()
    missing = sorted({each["provider"] for items in (READY_ITEMS, TO_VERIFY, USAGE_ITEMS) for each in items} - held)
    if missing:
        raise SystemExit("the real template holds no entry of %s, so the additions of that provider have nothing to be "
                         "modelled on: take its items out of READY_ITEMS, TO_VERIFY and USAGE_ITEMS" % ", ".join(missing))


def held_identifiers(real, drift):
    """{provider: the ids it holds}, read off the real template, active and commented-out entries alike.

    The scenarios about an id the real template holds, or does not, take it from here rather than from a list written
    in this file: the daily run deletes the models their providers retire and adds the new ones, and a written id is
    made false by the next of its pull requests, whose own check then fails on the template and not on the builder.
    """
    template, _ = drift.read_template(real)
    held = {}
    for entry in (template["active"] + template["commented"]) if template else []:
        attributed = drift.attribute(entry["model"], entry["api_base"])
        if attributed:
            held.setdefault(attributed[0], set()).add(attributed[1])
    return held


def held_identifier(held, provider, unheld_by=None, spelt=lambda identifier: True):
    """The first id, in sorted order, that `provider` holds, that `unheld_by` does not and that `spelt` accepts.

    Refused when there is none, as "entries_to_model_on" refuses a provider with no entry, since the scenario would
    then judge nothing.
    """
    candidates = sorted(identifier for identifier in held.get(provider, set()) - held.get(unheld_by, set())
                        if spelt(identifier))
    if not candidates:
        raise SystemExit("the real template holds no id of %s%s that a scenario about one can take: take the scenario out"
                         % (provider, " that %s does not hold too" % unheld_by if unheld_by else ""))
    return candidates[0]


REPOINT = dict(item("vercel", "vendor/mint-2.1", "mint-2-1-vercel"), repoint="mint-2-5-vercel")
AGAIN = dict(item("vercel", "vendor/sage-3-mini", "sage-3-mini-vercel"), reactivate="replaced")


HEAD_REPLACED = "real template: a paid model takes the place of the head of its router"


def replaced_version_scenarios(real, add):
    """The scenarios of a comment that names, as what replaces its model, a version the file no longer has: the comment
    pointed at another version, or its entry written active again, on made-up entries put in the real template."""
    selftest = drift_selftest_module()
    base = selftest.with_replaced_versions(real)
    mint, sage = selftest.REPLACED_MINT, selftest.REPLACED_SAGE

    def varied(old, new):
        """The base with one text changed, which has to be there once."""
        if base.count(old) != 1:
            raise SystemExit("the made-up entries of the replaced versions hold %r %d time(s)" % (old, base.count(old)))
        return base.replace(old, new)

    sheet = {"max_input_tokens": 200000, "max_output_tokens": 100000, "supports_vision": False}
    fresh = item("openrouter", "vendor/fresh-one:free", "fresh-one-free")
    twin = mint.replace("mint-2-1", "mint-2").replace("mint-2.1", "mint-2")
    add("real template: the comment of an older version is pointed at another version, and nothing else changes", [REPOINT], base=base)
    add("real template: an older version is written active again, with its sheet and its slot",
        [dict(AGAIN, sheet=sheet, unmeasured=True)], base=base)
    add("real template: an older version is written active again with no sheet", [AGAIN], base=base)
    add("real template: a new model, an older version written again and a comment pointed elsewhere", [fresh, AGAIN, REPOINT], base=base)
    add("real template: two comments that named the same version are pointed at one",
        [REPOINT, dict(item("vercel", "vendor/mint-2", "mint-2-vercel"), repoint="mint-2-5-vercel")], base=varied(sage, twin))
    pointed, problem = drift_module().build_additions(base, "2026-11-20", "ready", [REPOINT])
    if problem:
        raise SystemExit("the template of the replaced versions does not build: %s" % problem)
    gone = pointed.replace("mint-2-5-vercel\n    model_info", "mint-3-vercel\n    model_info")
    add("real template: a comment this run wrote is pointed elsewhere once the version it names is gone",
        [dict(REPOINT, repoint="mint-3-vercel")], base=gone)
    add("real template: an entry under a comment this run wrote is written active again once the version it names is gone",
        [dict(item("vercel", "vendor/mint-2.1", "mint-2-1-vercel"), reactivate="replaced")], base=gone)

    for label, more in (("limits", {"limits": {"rpm": 5}}), ("a paid reason", {"paid": PAID}), ("a reason", {"uncallable": UNCALLABLE}),
                        ("a usage", {"usage": "embeddings"}), ("a version to name", {"repoint": "mint-2-5-vercel"})):
        add("real template: an older version is not written active again with %s" % label, [dict(AGAIN, **more)],
            "with no more than its usage" if label != "a reason" else "no more than its usage", base=base)
    for mark in ("uncallable", "", False, None, 1, ["replaced"], {"replaced": True}):
        add("real template: a re-activation of no kind the run knows is refused: %r" % (mark,), [dict(AGAIN, reactivate=mark)],
            "a reactivated model goes", base=base)
    add("real template: an older version is not re-activated as an uncallable model is", [dict(AGAIN, reactivate=True)],
        "not one this run wrote as uncallable", base=base)
    uncallable, problem = drift_module().build_additions(real, "2026-11-20", "ready", [
        dict(item("openrouter", "vendor/chat-nine:free", "chat-nine-free"), uncallable=UNCALLABLE)])
    if problem:
        raise SystemExit("the template of an uncallable chat model does not build: %s" % problem)
    add("real template: a model written as uncallable is not re-activated as an older version is",
        [dict(item("openrouter", "vendor/chat-nine:free", "chat-nine-free"), reactivate="replaced")],
        "does not name a version the template no longer has", base=uncallable)
    for each, needle in ((REPOINT, "a comment is pointed at another version in the ready pull request"), (AGAIN, "a reactivated model goes")):
        add("real template: %s is refused in the pull request to verify" % each["name"], [each], needle, base=base, kind="to_verify")
    for label, more in (("a sheet", {"sheet": sheet}), ("limits", {"limits": {"rpm": 5}}), ("a usage", {"usage": "embeddings"}),
                        ("the mark of no ranking", {"unmeasured": True})):
        add("real template: a comment is not pointed elsewhere with %s" % label, [dict(REPOINT, **more)], "with nothing else", base=base)
    for name in ('x", which', "Mint 3", "mint-2-5-vercel\n", "", 5, None, True, ["mint-2-5-vercel"]):
        add("real template: a comment is not pointed at what is no name: %r" % (name,), [dict(REPOINT, repoint=name)], "with nothing else", base=base)
    active = "  - model_name: mint-2-5-vercel\n    model_info:\n"
    nowhere = "would name no active chat model of its provider"
    add("real template: a comment is not pointed at an absent entry", [dict(REPOINT, repoint="mint-9-vercel")], nowhere, base=base)
    add("real template: a comment is not pointed at a commented-out entry", [dict(REPOINT, repoint="sage-3-mini-vercel")], nowhere, base=base)
    add("real template: a comment is not pointed at an entry of another kind", [REPOINT], nowhere,
        base=varied(active, active + "      mode: embedding\n"))
    add("real template: a comment is not pointed at another provider's entry", [REPOINT], nowhere,
        base=varied("vercel_ai_gateway/vendor/mint-2.5", "groq/vendor/mint-2.5"))
    add("real template: a comment is not pointed elsewhere for a provider whose catalogue does not state what is compared",
        [dict(item("groq", "vendor/mint-2.1", "mint-2-1-vercel"), repoint="mint-2-5-vercel")], "only where the catalogue states",
        base=varied("vercel_ai_gateway/vendor/mint-2.1", "groq/vendor/mint-2.1"))
    add("real template: a comment pointed elsewhere twice is refused", [REPOINT, REPOINT], "already another item's", base=base)
    add("real template: a new model does not take the name of an entry whose comment is pointed elsewhere",
        [REPOINT, item("openrouter", "vendor/fresh-one:free", "mint-2-1-vercel")], "is already a word of the template or another item's", base=base)

    # A new version that takes the place of an active one, whose comment is its own.
    newest = "  - model_name: mint-2-5-vercel\n"
    held = varied("\n\n" + newest, "\n\n  # The newest of the Mint line.\n" + newest)
    replace = dict(item("vercel", "vendor/mint-3", "mint-3-vercel"), replaces=["mint-2-5-vercel"])
    add("real template: a new version takes the place of an active one", [replace], base=held)
    alone = "only a ready chat model of a provider with one quota"
    add("real template: a model takes no place in the pull request to verify", [replace], alone, base=held, kind="to_verify")
    add("real template: a model takes no place with a usage", [dict(replace, usage="embeddings")], alone, base=held)
    for names in ([], "mint-2-5-vercel", [5], ["mint-2-5-vercel"] * 2):
        add("real template: what is replaced is a list of names: %r" % (names,), [dict(replace, replaces=names)], alone, base=held)
    add("real template: a higher price is one a person accepted", [dict(replace, dearer=True)], "a higher price is one a person accepted",
        base=held)
    absent = "is no active chat model of the provider"
    add("real template: an absent entry is not replaced", [dict(replace, replaces=["mint-9-vercel"])], absent, base=held)
    add("real template: a commented-out entry is not replaced", [dict(replace, replaces=["sage-3-mini-vercel"])], absent, base=held)
    add("real template: an entry with no comment of its own is not replaced", [replace], "is not certainly its own", base=base)
    add("real template: two models do not take the place of one entry",
        [replace, dict(item("vercel", "vendor/mint-4", "mint-4-vercel"), replaces=["mint-2-5-vercel"])], "take the place of one entry",
        base=held)
    real_head = re.search(r"'paid':\s+'([a-z0-9-]+)' if has\.Anthropic", real)
    if real_head:
        add(HEAD_REPLACED,
            [dict(item("anthropic", "claude-next-9", "claude-next-9-anthropic"), replaces=[real_head.group(1)])], base=real)

    first = mint.split("\n")[0] + "\n"
    told = "does not name a version the template no longer has"
    for label, text in (
            ("the version it names is an active entry", varied('"mint-2-7-vercel"', '"reed-1-vercel"')),
            ("the version it names is a commented-out entry", varied('"mint-2-7-vercel"', '"sage-3-mini-vercel"')),
            ("the version it names is an entry spelt otherwise than the run spells one", varied(
                '"mint-2-7-vercel"', '"mint:9-vercel"').replace("model_name: reed-1-vercel", "model_name: mint:9-vercel")),
            ("it names the entry itself", varied('"mint-2-7-vercel"', '"mint-2-1-vercel"')),
            ("it names no version", varied('replaced by "mint-2-7-vercel"', 'replaced by its next version')),
            ("it names two", varied(first, first + '  # And replaced by "mint-2-8-vercel" too.\n')),
            ("it opens otherwise", varied("an older version of the Mint line", "a twin of the Mint line")),
            ("it opens as another reason does", varied("  # Served, but not routed to: an older version of the Mint", "  # Paid only, an older version of the Mint")),
            ("it sets a model aside", varied(first, first + "  # drift-ignore: vercel/vendor/mint-1 -- an older one\n")),
            ("it names another entry", varied(first, first + "  # It stands beside reed-1-vercel.\n")),
            ("another entry follows its own with no blank line", varied(mint, mint + "  # A word on what follows.\n")),
            ("no blank line stands before it", varied("\n\n" + first, "\n" + first)),
            ("another entry has the same name", varied("model_name: reed-1-vercel", "model_name: mint-2-1-vercel")),
            ("the entry has a mode", varied("  # - model_name: mint-2-1-vercel\n",
                                            "  # - model_name: mint-2-1-vercel\n  #   model_info:\n  #     mode: embedding\n"))):
        add("real template: a comment is not pointed elsewhere when %s" % label, [REPOINT], told, base=text)
    add("real template: an entry with no comment is not written active again", [AGAIN], told,
        base=varied(sage, sage[sage.index("  # - model_name"):]))
    kilo = 'openai/vendor/mint-2.1\n  #     api_base: "http://egress_relay:8080/kilo/api/v1"'
    add("real template: an older version is not written active again for another provider that shares its prefix",
        [dict(item("axforge", "vendor/mint-2.1", "mint-2-1-vercel"), reactivate="replaced")], "no commented-out entry of that name",
        base=varied("vercel_ai_gateway/vendor/mint-2.1", kilo))
    add("real template: an active entry is not written active again", [dict(AGAIN, id="vendor/reed-1", name="reed-1-vercel")],
        "no commented-out entry of that name", base=base)
    add("real template: an older version is not written active again under another model", [dict(AGAIN, id="vendor/sage-2-mini")],
        "no commented-out entry of that name", base=base)


def builder_scenarios(real, drift):
    """[(name, base, date, kind, items, expected)], "expected" None for a file both builders must write
    alike, or a text the step's reason for refusing contains (the script must refuse it too)."""
    out = []
    date = "2026-11-23"
    miniature = drift_selftest_module().ADDITIONS_TEMPLATE
    held = held_identifiers(real, drift)

    def free(identifier):
        return identifier.endswith(":free")

    def add(name, items, expected=None, base=real, kind="ready", day=date):
        out.append((name, base, day, kind, items, expected))

    add("real template: models of which everything is known", READY_ITEMS)
    add("real template: one model of every other provider", TO_VERIFY, kind="to_verify")
    add("real template: a model of every usage other than chat, each after the last entry of its mode",
        USAGE_ITEMS, kind="to_verify")
    add("real template: the models of providers with no free tier are ready, written commented out and paid",
        [item("mistral", "magistral-9", "magistral-9", paid=PAID), item("deepseek", "deepseek-v9", "deepseek-v9-direct", paid=PAID),
         item("mistral", "voxtral-9-transcribe", "voxtral-9-transcribe", "transcription", paid=PAID),
         item("mistral", "mistral-embed-9", "mistral-embed-9", "embeddings", paid=PAID)])
    limits = {"rpm": 30, "tpm": 15000, "rpd": 14400, "tpd": 500000}
    add("real template: models whose free tier a page states are ready, one with the limits of its row, one of a kind with "
        "no router in no cascade, and a chat model no ranking measures is marked and its row says so",
        [item("groq", "vendor/guard-nine", "guard-nine-groq", "moderation", limits=limits),
         item("groq", "vendor/hear-nine", "hear-nine-groq", "transcription", limits={"rpm": 20, "rpd": 2000}),
         item("openrouter", "vendor/fresh-one:free", "fresh-one-free", unmeasured=True),
         item("kilo", "vendor/fresh-four", "fresh-four-kilo")])
    add("real template: a model of Z AI that its pricing page tables free is ready",
        [item("zai", "glm-9-flash", "glm-9-flash-zai", unmeasured=True)])
    for label, bad in (("empty", {}), ("with a field no page states", {"rpm": 5, "ash": 7}), ("a count of zero", {"rpm": 0}),
                       ("a count of thirteen digits", {"tpd": 1000000000000}), ("a count that is a text", {"rpm": "5"}),
                       ("a count that is a flag", {"rpd": True}), ("a count that is a fraction", {"tpm": 1.5}),
                       ("a list", [5]), ("no object", "5")):
        add("limits %s are refused" % label, [dict(item("groq", "vendor/guard-nine", "guard-nine-groq", "moderation"), limits=bad)],
            "limits are not")
    for label, bad in (("false", False), ("a text", "true"), ("a count", 1)):
        add("the mark of a model no ranking measures is refused when it is %s" % label,
            [dict(item("openrouter", "vendor/fresh-one:free", "fresh-one-free"), unmeasured=bad)], "marked as measured by no ranking")
    add("the mark of a model no ranking measures is refused in the pull request to verify",
        [item("gemini", "gemini-9-pro", "gemini-9-pro", unmeasured=True)], "marked as measured by no ranking", kind="to_verify")
    add("real template: a paid model beside free ones, and one with its sheet",
        [item("openrouter", "vendor/fresh-one:free", "fresh-one-free"),
         dict(item("mistral", "magistral-9", "magistral-9", paid=PAID), sheet={"max_input_tokens": 131072})])
    add("real template: models a person kept are ready, written active under the note that says who verified them and when, "
        "in the cascade their kind has, with no free tier to read",
        [item("gemini", "gemini-9-pro", "gemini-9-pro", verified=KEPT), item("groq", "vendor/fast-9", "fast-9-groq", verified=KEPT),
         item("gemini", "gemini-9-flash", "gemini-9-flash", unmeasured=True, verified=KEPT),
         item("nvidia", "vendor/embed-nine", "embed-nine-nvidia", "embeddings", verified=KEPT),
         dict(item("groq", "vendor/fast-8", "fast-8-groq", verified=KEPT), sheet={"max_input_tokens": 131072}),
         item("openrouter", "vendor/fresh-one:free", "fresh-one-free")])
    add("real template: models a person set aside are one line each, where their entry would have gone, and add no entry",
        [item("gemini", "gemini-9-pro", "gemini-9-pro", dropped=SET_ASIDE), item("mistral", "magistral-9", "magistral-9", dropped=SET_ASIDE),
         item("openrouter", "vendor/fresh-one:free", "fresh-one-free", dropped=SET_ASIDE),
         item("cloudflare", "@cf/vendor/model-9", "model-9-cloudflare", dropped=SET_ASIDE),
         item("kilo", "vendor/fresh-four", "fresh-four-kilo")])
    add("miniature: a model a person kept and one a person set aside, beside a ready one",
        [item("gemini", "gem-kept", "gem-kept", verified=KEPT), item("gemini", "gem-aside", "gem-aside", dropped=SET_ASIDE),
         item("openrouter", "vendor/or-ready:free", "or-ready-free")], base=miniature)
    add("a model a person kept follows an active entry: a provider with commented-out entries only is refused",
        [item("mistral", "magistral-9", "magistral-9", verified=KEPT)], "follows an active entry")
    add("a model a person kept is refused in the pull request to verify",
        [item("gemini", "gemini-9-pro", "gemini-9-pro", verified=KEPT)], "ready pull request, and only there", kind="to_verify")
    add("a model a person set aside is refused in the pull request to verify",
        [item("gemini", "gemini-9-pro", "gemini-9-pro", dropped=SET_ASIDE)], "ready pull request, and only there", kind="to_verify")
    add("a decided model is refused when it is a paid one",
        [item("mistral", "magistral-9", "magistral-9", paid=PAID, verified=KEPT)], "ready pull request, and only there")
    for label, bad in (("somebody else", {"by": "mallory", "on": "2026-11-30"}), ("no day", {"by": "tigerblue77", "on": "today"}),
                       ("a day with a newline", {"by": "tigerblue77", "on": "2026-11-30\n"}), ("no author", {"on": "2026-11-30"}),
                       ("a field more", {"by": "tigerblue77", "on": "2026-11-30", "why": "x"}), ("a text", "tigerblue77"),
                       ("a list", [KEPT])):
        add("a model kept is refused with a decision of %s" % label, [item("gemini", "gemini-9-pro", "gemini-9-pro", verified=bad)],
            "decision is not one a person of DECIDERS")
    for label, bad in (("a day that is no day", {"by": "tigerblue77", "on": "30/11/2026"}), ("no author", {"on": "2026-11-30"}),
                       ("somebody else", {"by": "mallory", "on": "2026-11-30"}), ("nothing", {}), ("a text", "2026-11-30"),
                       ("a field more", {"by": "tigerblue77", "on": "2026-11-30", "why": "x"})):
        add("a model set aside is refused with a decision of %s" % label, [item("gemini", "gemini-9-pro", "gemini-9-pro", dropped=bad)],
            "decision is not one a person of DECIDERS")
    add("a model both kept and set aside is refused",
        [item("gemini", "gemini-9-pro", "gemini-9-pro", verified=KEPT, dropped=SET_ASIDE)], "decision is not one a person of DECIDERS")
    for label, extra in (("a sheet", {"sheet": {"max_input_tokens": 1000}}), ("a usage", {"usage": "embeddings"}),
                         ("limits", {"limits": {"rpm": 5}}), ("the mark of a model no ranking measures", {"unmeasured": True})):
        add("a model set aside is refused when it carries %s" % label,
            [dict(item("gemini", "gemini-9-pro", "gemini-9-pro", dropped=SET_ASIDE), **extra)], "decision is not one a person of DECIDERS")
    add("a model a person set aside, whose id a drift-ignore line already sets aside, is refused",
        [item("gemini", "gemini-pro-latest", "gemini-pro-latest-new", dropped=SET_ASIDE)], "set aside by a drift-ignore line")
    add("real template: a paid model is refused in the pull request to verify",
        [item("mistral", "magistral-9", "magistral-9", paid=PAID)], "ready pull request, and only there", kind="to_verify")
    add("real template: a paid model of a provider whose entries are active is written commented out, in no cascade",
        [item("gemini", "gemini-9-pro", "gemini-9-pro", paid=PAID)])
    add("real template: models LiteLLM's dispatch refuses are ready, written commented out in no cascade, whichever provider's "
        "entries are active and whether or not the provider's API states its free tier",
        [item("openrouter", "vendor/paint-nine:free", "paint-nine-free", "image", uncallable=UNCALLABLE),
         item("mistral", "voxtral-9-hear", "voxtral-9-hear", "transcription", uncallable=UNCALLABLE),
         item("groq", "vendor/hear-nine", "hear-nine-groq", "transcription", uncallable=UNCALLABLE),
         item("openrouter", "vendor/fresh-one:free", "fresh-one-free")])
    # The row of "Auto-Decision" cut back to its first term and its cascade to the members of that term's key, as they stood
    # before the run routed any other provider there, and made-up names: the cases hold whatever decision models the run has
    # added to the template since.
    real_lines = real.split("\n")
    real_row = next(line for line in real_lines if line.startswith("  'decision':"))
    decision_row = re.sub(r"^(  'decision': '[^']+' if has\.\w+ else ).*$", r"\1false,", real_row)
    decision_key = re.match(r"^  'decision': '[^']+' if has\.(\w+) else false,$", decision_row).group(1)
    assert decision_key == "Cloudflare", decision_row
    cascade_first = real_lines.index("    - Auto-Decision:") + 1
    cascade_last = real_lines.index("{% endfilter %}", cascade_first)
    opened = real_lines.index("{%% if has.%s %%}" % decision_key, cascade_first)
    closed = real_lines.index("{% endif %}", opened)
    assert cascade_first <= opened < closed < cascade_last and all(
        line.startswith("        - ") for line in real_lines[opened + 1:closed]), real_lines[cascade_first:cascade_last]
    decision_base = "\n".join(real_lines[:cascade_first] + real_lines[opened:closed + 1] + real_lines[cascade_last:]).replace(
        real_row, decision_row, 1)
    add("real template: decision models of providers that are not the router's own key are written under their key, and the row of "
        "the head table gains a term for the first of each provider, a model a person kept included",
        [item("vercel", "baseten/bison-9", "bison-9-vercel", "decision"),
         item("openrouter", "vendor/judge-nine:free", "judge-nine-free", "decision"),
         item("vercel", "baseten/elephant-9", "elephant-9-vercel", "decision"),
         item("gemini", "gemini-decision-9", "gemini-decision-9", "decision", verified=KEPT)], base=decision_base)
    add("real template: a decision model of the provider the row already has a term for adds none",
        [item("cloudflare", "@cf/vendor/judge-nine", "judge-nine-cloudflare", "decision")], base=decision_base)
    add("real template: a row of the head table that cannot be read is refused where it has to be completed",
        [item("vercel", "baseten/bison-9", "bison-9-vercel", "decision")], "head table of the template cannot be read",
        base=decision_base.replace(decision_row, "  'decision': evil(),", 1))
    add("real template: a head table with no row for the router is refused where it has to be completed",
        [item("vercel", "baseten/bison-9", "bison-9-vercel", "decision")], "has no row for decision",
        base=decision_base.replace(decision_row + "\n", "", 1))
    add("real template: a row that ends in a model needs no term, and the slot is written all the same",
        [item("vercel", "vendor/chat-nine", "chat-nine-vercel")])
    add("real template: a model LiteLLM refuses is refused in the pull request to verify",
        [item("openrouter", "vendor/paint-nine:free", "paint-nine-free", "image", uncallable=UNCALLABLE)],
        "ready pull request, and only there", kind="to_verify")
    for label, more in (("a sheet", {"sheet": {"max_input_tokens": 131072}}), ("limits", {"limits": {"rpm": 5}}),
                        ("a paid reason", {"paid": PAID}), ("the mark of no ranking", {"unmeasured": True})):
        add("real template: a model LiteLLM refuses with %s more than its usage is refused" % label,
            [dict(item("openrouter", "vendor/paint-nine:free", "paint-nine-free", None if "sheet" in more else "image",
                       uncallable=UNCALLABLE), **more)],
            "no more than its usage")
    for reason in ("a {{ brace }}", "two\nlines", "", " padded", "padded ", "non-ascii é", "x" * 1001, 7, None):
        add("real template: an uncallable reason that is no plain line is refused: %r" % (reason,),
            [dict(item("openrouter", "vendor/paint-nine:free", "paint-nine-free", "image"), uncallable=reason)],
            "uncallable reason is not one plain line")
    # Re-activation: the template a run wrote an uncallable entry in, and the same models re-asked and now supported.
    written, problem = drift.build_additions(real, date, "ready", [
        item("openrouter", "vendor/paint-nine:free", "paint-nine-free", "image", uncallable=UNCALLABLE),
        item("groq", "vendor/hear-nine", "hear-nine-groq", "transcription", uncallable=UNCALLABLE),
        item("mistral", "voxtral-9-hear", "voxtral-9-hear", "transcription", uncallable=UNCALLABLE)])
    if problem:
        raise SystemExit("the template of the re-activation scenarios does not build: %s" % problem)

    def again(provider, identifier, name, usage=None, **more):
        return dict(item(provider, identifier, name, usage), reactivate=True, **more)

    add("real template: entries this run wrote as uncallable and LiteLLM now supports are re-activated, written as an addition "
        "is, with the slot an active entry of their kind has",
        [again("openrouter", "vendor/paint-nine:free", "paint-nine-free", "image"),
         again("groq", "vendor/hear-nine", "hear-nine-groq", "transcription")], base=written)
    add("real template: a re-activated model beside a new one",
        [again("groq", "vendor/hear-nine", "hear-nine-groq", "transcription"),
         item("openrouter", "vendor/fresh-one:free", "fresh-one-free")], base=written)
    # Written as a person writes one, right behind the entry above it: no blank line, and a reason in words of their own.
    above = entry_block(written, entry_of(written, "openrouter"))
    add("real template: a commented-out entry this run did not write as uncallable is not re-activated",
        [again("openrouter", "vendor/sort-nine:free", "sort-nine-free", "rerank")],
        "not one this run wrote as uncallable", base=written.replace(above, above + """  # Not routed to: LiteLLM has no rerank route for this provider.
  # - model_name: sort-nine-free
  #   model_info:
  #     mode: rerank
  #     access_groups: ["Rerank", "Public-Data-Only"]
  #   litellm_params:
  #     model: openrouter/vendor/sort-nine:free
  #     litellm_credential_name: "openrouter"
""", 1))
    by_hand = written.replace(", LiteLLM cannot call it: litellm.image_generation", ", written by hand: litellm.image_generation")
    add("real template: an entry written commented out by hand, with a blank line above its comment, is not re-activated",
        [again("openrouter", "vendor/paint-nine:free", "paint-nine-free", "image")], "not one this run wrote as uncallable",
        base=by_hand)
    add("real template: an entry the template does not hold is not re-activated",
        [again("openrouter", "vendor/none-nine:free", "none-nine-free", "image")], "no commented-out entry of that name", base=written)
    add("real template: a model is not re-activated under another model's name",
        [again("openrouter", "vendor/other-nine:free", "paint-nine-free", "image")], "no commented-out entry of that name", base=written)
    add("real template: an entry of a provider whose API does not state its free tier is not re-activated",
        [again("mistral", "voxtral-9-hear", "voxtral-9-hear", "transcription")], "free tier, and only", base=written)
    add("real template: a re-activation is refused in the pull request to verify",
        [again("groq", "vendor/hear-nine", "hear-nine-groq", "transcription")], "ready pull request, and only there",
        base=written, kind="to_verify")
    for label, more in (("a sheet", {"sheet": {"max_input_tokens": 131072}}), ("limits", {"limits": {"rpm": 5}}),
                        ("the mark of no ranking", {"unmeasured": True}), ("a paid reason", {"paid": PAID}),
                        ("a reason of its own", {"uncallable": UNCALLABLE})):
        add("real template: a re-activation with %s more than its usage is refused" % label,
            [dict(again("groq", "vendor/hear-nine", "hear-nine-groq", None if "sheet" in more else "transcription"), **more)],
            "no more than its usage", base=written)
    add("real template: a re-activation that is not true is refused",
        [dict(again("groq", "vendor/hear-nine", "hear-nine-groq", "transcription"), reactivate=1)],
        "no more than its usage", base=written)
    replaced_version_scenarios(real, add)
    add("real template: a model of a provider with no free tier, not marked paid, is refused when ready",
        [item("mistral", "magistral-9", "magistral-9")], "free tier, and only")
    for reason in ("a {{ brace }}", "two\nlines", "", " padded", "padded ", "non-ascii é", "x" * 1001, 7, None):
        add("real template: a paid reason that is no plain line is refused: %r" % (reason,),
            [dict(item("mistral", "magistral-9", "magistral-9"), paid=reason)], "paid reason is not one plain line")
    add("real template: an embedding model free on OpenRouter is ready, with the mode and the group of its usage",
        [item("openrouter", "vendor/embed-one:free", "embed-one-free", "embeddings")])
    add("real template: Cloudflare's embedding goes through the OpenAI-compatible endpoint, its base read from the "
        "environment", [item("cloudflare", "@cf/vendor/embed-9", "embed-9-cloudflare", "embeddings")],
        kind="to_verify")
    add("real template: a chat model of Cloudflare is not written after its embedding entry or a typed one",
        [item("cloudflare", "@cf/vendor/chat-9", "chat-9-cloudflare")], kind="to_verify")
    add("miniature: an embedding model of a provider with no entry of the mode follows its chat entry",
        [item("gemini", "gem-embed", "gem-embed", "embeddings")], base=miniature, kind="to_verify")
    add("miniature: a speech model of a provider with commented-out entries only is followed commented out",
        [item("cerebras", "cb-voice", "cb-voice-cerebras", "speech")], base=miniature, kind="to_verify")
    for usage, provider, identifier, router in (
            ("decision", "groq", "vendor/decide-9", "Auto-Decision"), ("extraction", "groq", "vendor/extract-9", "Auto-Extraction"),
            ("speech", "cloudflare", "@cf/vendor/say-9", "Auto-TTS"), ("speech", "groq", "vendor/say-9", "Auto-TTS"),
            ("speech", "openrouter", "vendor/say-9:free", "Auto-TTS"),
            ("transcription", "cloudflare", "@cf/vendor/hear-9", "Auto-STT")):
        add("a %s model of %s is refused: the %s router does not route to it" % (usage, provider, router),
            [item(provider, identifier, "fresh-" + provider, usage)], "is not one of the providers of the %s router" % router,
            kind="to_verify")
    add("a Gemini decision model is written at the tail of the decision router, which holds it without Gemini being its key",
        [item("gemini", "gemini-9-decide", "gemini-9-decide", "decision")], kind="to_verify")
    add("a Vercel image model is written through the openai/ route on Vercel's base",
        [item("vercel", "bfl/flux-9", "flux-9-vercel", "image")], kind="to_verify")
    add("a Vercel reranker is written through the cohere/ route on Vercel's bare host, at the tail of the rerank router",
        [item("vercel", "voyage/rank-9", "rank-9-vercel", "rerank")], kind="to_verify")
    # A specialised model is a chat entry called by name: no slot, a row of the section of the entries called by name and one of
    # LITELLM_CALLED_BY_NAME, in the pull request to verify alone. Every kind is played, so that both tables of words are.
    def specialised(provider, identifier, name, kind, **more):
        return dict(item(provider, identifier, name), specialised=kind, **more)

    providers = ("openrouter", "vercel", "gemini", "kilo", "requesty", "nvidia")
    add("real template: a specialised model of every kind is written after an active entry of its provider, in no cascade, "
        "beside a model to verify that has its slot",
        [specialised(providers[index % len(providers)], "vendor/special-%d%s" % (index, ":free" if index % len(providers) == 0 else ""),
                     "special-%d-%s" % (index, kind), kind)
         for index, kind in enumerate(sorted(set(drift.SPECIALISED_KINDS) - set(drift.SPECIALISED_ROUTERS)))]
        + [item("groq", "vendor/fast-9", "fast-9-groq")], kind="to_verify")
    # A role-play model of a provider that keeps only some of its models apart is written in the group of the router of Fiction,
    # modelled on the provider's last active entry of that group, and given its slot in that cascade and its row of that table.
    # Its kind is its provider's own tag and a router holds it, so it is a ready model like any other whose free tier is read:
    # under the plain free-tier note, with no person's decision, and the gate that merges the pull request accepts it.
    add("real template: a role-play model its provider's catalogue tags is ready at once, in the group of the router of Fiction, "
        "with a slot and a row in it",
        [specialised("meganova", "vendor/role-9", "role-9-meganova", "role-play", sheet={"max_input_tokens": 65536})])
    add("real template: a role-play model the run lacks a fact of waits in the pull request to verify, with a slot and a row in it",
        [specialised("meganova", "vendor/role-9", "role-9-meganova", "role-play", sheet={"max_input_tokens": 65536})],
        kind="to_verify")
    add("real template: a role-play model a person kept is ready, in the group of the router of Fiction, with a slot and a row in it",
        [specialised("meganova", "vendor/role-9", "role-9-meganova", "role-play", verified=KEPT,
                     sheet={"max_input_tokens": 65536})])
    add("a role-play model of a provider with no entry of the group of Fiction is refused",
        [specialised("openrouter", "vendor/role-9:free", "role-9-free", "role-play")], "no entry of openrouter to model one on",
        kind="to_verify")
    add("real template: a specialised model keeps its sheet and the limits its provider's page states",
        [specialised("groq", "vendor/translate-9", "translate-9-groq", "translation", limits={"rpm": 30, "rpd": 1000},
                     sheet={"max_input_tokens": 131072})], kind="to_verify")
    add("miniature: a specialised model of a provider with an active entry",
        [specialised("gemini", "gem-translate", "gem-translate", "translation")], base=miniature, kind="to_verify")
    add("a specialised model nobody kept is refused in the ready pull request",
        [specialised("openrouter", "vendor/turn-9:free", "turn-9-free", "translation")],
        "or in the ready one once a person kept it")
    add("real template: specialised models a person kept are ready, active under the note of the decision, in no cascade, with "
        "the rows that say so, beside a kept model that has its slot",
        [specialised("openrouter", "vendor/turn-9:free", "turn-9-free", "translation", verified=KEPT),
         specialised("groq", "vendor/translate-9", "translate-9-groq", "summary", verified=KEPT, limits={"rpm": 30},
                     sheet={"max_input_tokens": 131072}),
         item("gemini", "gemini-9-pro", "gemini-9-pro", verified=KEPT)])
    add("a specialised model a person kept is refused in the pull request to verify",
        [specialised("openrouter", "vendor/turn-9:free", "turn-9-free", "translation", verified=KEPT)],
        "ready pull request, and only there", kind="to_verify")
    add("a specialised model a person kept follows an active entry: a provider with commented-out entries only is refused",
        [specialised("mistral", "mistral-translate-9", "mistral-translate-9", "translation", verified=KEPT)],
        "follows an active entry")
    # What only the ready pull request carries is refused by the rule of its own before the one of a specialised model.
    for label, more, why in (("a usage", {"usage": "embeddings"}, "or in the ready one once a person kept it"),
                             ("a paid reason", {"paid": PAID}, "ready pull request, and only there"),
                             ("the reason LiteLLM cannot call it", {"uncallable": UNCALLABLE}, "ready pull request, and only there"),
                             ("the mark of no ranking", {"unmeasured": True}, "marked as measured by no ranking"),
                             ("a person's decision", {"verified": KEPT}, "ready pull request, and only there")):
        add("a specialised model with %s is refused" % label,
            [dict(specialised("openrouter", "vendor/turn-9:free", "turn-9-free", "translation"), **more)], why, kind="to_verify")
    for label, bad in (("a kind it does not know", "poetry"), ("no text", 7), ("nothing", None), ("a list", ["translation"])):
        add("a specialised model of %s is refused" % label,
            [specialised("openrouter", "vendor/turn-9:free", "turn-9-free", bad)], "or in the ready one once a person kept it",
            kind="to_verify")
    add("a specialised model follows an active entry: a provider with commented-out entries only is refused",
        [specialised("mistral", "mistral-translate-9", "mistral-translate-9", "translation")], "follows an active entry",
        kind="to_verify")

    def without_entries(text, needles, commented=False):
        """The template with every entry holding all of "needles" taken out, its comments and slots left; with
        "commented", the commented-out ones too, since the builder models an entry on those as well."""
        out, block, inner = [], None, "    "

        def flush():
            if block is not None and not all(any(needle in line for line in block) for needle in needles):
                out.extend(block)

        for line in text.split("\n"):
            if line.startswith("  - model_name: ") or (commented and line.startswith("  # - model_name: ")):
                flush()
                block, inner = [line], "  #   " if line.startswith("  # ") else "    "
            elif block is not None and line.startswith(inner):
                block.append(line)
            else:
                flush()
                block = None
                out.append(line)
        flush()
        return "\n".join(out)

    # With no image entry of Vercel to follow, the base comes from the route Vercel documents, not from a text entry.
    add("a Vercel image model with no image entry of Vercel to follow is written on Vercel's OpenAI-compatible base",
        [item("vercel", "bfl/flux-9", "flux-9-vercel", "image")],
        base=without_entries(real, ('api_base: "https://ai-gateway.vercel.sh/v1"', "mode: image_generation")),
        kind="to_verify")
    # The same for a reranker: with no reranker of Vercel to follow, the bare host comes from the route Vercel documents.
    add("a Vercel reranker with no reranker of Vercel to follow is written on Vercel's bare host",
        [item("vercel", "voyage/rank-9", "rank-9-vercel", "rerank")],
        base=without_entries(real, ('api_base: "https://ai-gateway.vercel.sh"', "mode: rerank"), commented=True),
        kind="to_verify")
    add("a typed model of Aion Labs with no router is written in the group of its own",
        [item("aionlabs", "aion-labs/embed-9", "embed-9-aion-labs", "embeddings")], kind="to_verify")
    cascaded = miniature.replace("    - flash:\n", "    - Auto-Flash-Lite:\n")
    assert cascaded != miniature
    add("miniature: a text model is written at the tail of the Auto-Flash-Lite cascade, under its provider's key",
        [item("openrouter", "vendor/tail:free", "tail-free"), item("gemini", "gem-tail", "gem-tail")],
        base=cascaded, kind="to_verify")
    add("miniature: a keyless gateway's entry is written at the tail with no condition",
        [item("kilo", "vendor/tail:free", "tail-kilo")], base=cascaded)
    add("miniature: a cascade closed by its own block is written at its tail, inside the block",
        [item("gemini", "gem-tail", "gem-tail")], kind="to_verify",
        base=cascaded.replace("router_settings:\n  fallbacks:\n    - Auto-Flash-Lite:\n",
                              "router_settings:\n  fallbacks:\n{% if has.OpenRouter %}\n    - Auto-Flash-Lite:\n")
        .replace("        - free-one\n", "        - free-one\n{% endif %}\n    - other:\n        - gem-one\n"))
    add("miniature: a cascade with an else branch is refused, since a slot would land in one branch only",
        [item("gemini", "gem-tail", "gem-tail")], "has an else branch", kind="to_verify",
        base=cascaded.replace("        - gem-one\n", "{% if has.Gemini %}\n        - gem-one\n{% else %}\n        - free-one\n{% endif %}\n", 1))
    add("a typed model of a router whose cascade the template lacks is written with no slot",
        [item("gemini", "gem-voice", "gem-voice", "speech")], base=miniature, kind="to_verify")
    add("an embedding model of Cloudflare is refused where the template has no embedding entry of it",
        [item("cloudflare", "@cf/vendor/embed-9", "embed-9-cloudflare", "embeddings")],
        "has no embedding entry of cloudflare", kind="to_verify",
        base=real.replace("os.environ/CLOUDFLARE_EMBEDDINGS_API_BASE", "https://upstream-host/v1"))
    # Every Cloudflare embedding entry, since a base read from the environment on any one of them is an entry to model on.
    plain_base = real.replace('      model: openai/@cf/baai/bge-m3\n      max_retries: 0\n      api_base: "os.environ/CLOUDFLARE_EMBEDDINGS_API_BASE"',
                              '      model: cloudflare/@cf/baai/bge-m3\n      api_base: "https://upstream-host/v1"'
                              ).replace("os.environ/CLOUDFLARE_EMBEDDINGS_API_BASE", "https://upstream-host/v1")
    assert plain_base != real
    add("an embedding model of Cloudflare modelled on an entry whose base is a plain address is refused",
        [item("cloudflare", "@cf/vendor/embed-9", "embed-9-cloudflare", "embeddings")],
        "has no embedding entry of cloudflare", kind="to_verify", base=plain_base)
    for usage in ("chat", "unclassified", "audio", "", "Embeddings", "embedding", None, ["speech"]):
        add("a usage the template has no mode for is refused: %r" % (usage,),
            [dict(item("openrouter", "vendor/a:free", "a-free"), usage=usage)], "usage is none")
    # The sheet a catalogue states of a text model is written in its model_info, and nothing else is.
    sheet = {"max_input_tokens": 262144, "max_output_tokens": 32768, "supports_vision": True}
    add("real template: a text model is written with the sheet its catalogue states, a row of its router's table "
        "beside it, and none of the rows a window it states makes needless",
        [dict(item("openrouter", "vendor/seen-9:free", "seen-9-free"), sheet=sheet),
         dict(item("vercel", "vendor/seen-ten", "seen-ten-vercel"), sheet={"supports_vision": False}),
         item("kilo", "vendor/unseen:free", "unseen-kilo")])
    add("real template: Aion Labs' and Anthropic's text models get the rows of the routers of their own",
        [item("aionlabs", "aion-labs/aion-9", "aion-9-aion-labs"),
         dict(item("anthropic", "claude-fresh-9", "claude-fresh-9-anthropic"), sheet={"max_input_tokens": 1000000})],
        kind="to_verify")
    add("real template: a Live API model is written in the mode of a session and the group of the text models, in no "
        "cascade", [item("gemini", "gemini-9-native-audio", "gemini-9-native-audio", "realtime")], kind="to_verify")
    for label, bad in (("empty", {}), ("with a field no sheet has", {"max_tokens": 5}), ("a count of zero", {"max_input_tokens": 0}),
                       ("a count of thirteen digits", {"max_input_tokens": 1000000000000}),
                       ("a count that is a text", {"max_input_tokens": "5"}), ("a count that is a flag", {"max_output_tokens": True}),
                       ("an image flag that is a count", {"supports_vision": 1}), ("a list", [5]), ("no object", "5")):
        add("a sheet %s is refused" % label, [dict(item("openrouter", "vendor/a:free", "a-free"), sheet=bad)], "sheet is not")
    add("a typed item with a sheet is refused",
        [dict(item("openrouter", "vendor/a:free", "a-free", "embeddings"), sheet={"max_input_tokens": 5})], "an item is not")
    add("a typed item with a key more is refused",
        [dict(item("openrouter", "vendor/a:free", "a-free", "embeddings"), api_base="https://x")], "an item is not")
    add("a ready typed model of a provider whose API does not state its free tier is refused",
        [item("gemini", "gemini-9-embed", "gemini-9-embed", "embeddings")], "free tier, and only")
    add("a typed id already an entry is refused",
        [item("cloudflare", "@cf/baai/bge-m3", "fresh-embed-cloudflare", "embeddings")], "is already an entry",
        kind="to_verify")
    add("a typed id set aside is refused", [item("openrouter", "vendor/set-aside:free", "fresh-free", "embeddings")],
        "set aside by a drift-ignore line", base=miniature)
    add("miniature: a provider with commented-out entries only is followed commented out, after its run",
        [item("cerebras", "cb-three", "cb-three-cerebras")], base=miniature, kind="to_verify")
    add("miniature: a commented-out entry with a base is followed with that base",
        [item("sambanova", "sn-two", "sn-two-sambanova")], base=miniature, kind="to_verify")
    add("miniature: a provider with both follows its last active entry",
        [item("gemini", "gem-two", "gem-two")], base=miniature, kind="to_verify")
    add("miniature: a keyless gateway's entries follow its last one, with the literal marker and the blanked header",
        [item("kilo", "vendor/gw-two:free", "gw-two-kilo"), item("kilo", "vendor/gw-three", "gw-three-kilo")],
        base=miniature)
    kilo_commented = miniature.replace(
        "  - model_name: gw-one\n    litellm_params:\n      model: openai/vendor/gw-one:free\n"
        '      api_base: "http://egress_relay:8080/kilo/api/v1"\n      api_key: "gw-no-key"\n'
        '      extra_headers:\n        Authorization: ""\n',
        "  # Served, but not routed to: a test.\n  # - model_name: gw-one\n  #   litellm_params:\n"
        '  #     model: openai/vendor/gw-one:free\n  #     api_base: "http://egress_relay:8080/kilo/api/v1"\n'
        '  #     api_key: "gw-no-key"\n  #     extra_headers:\n  #       Authorization: ""\n')
    assert kilo_commented != miniature
    add("miniature: a keyless gateway with a commented-out entry only is followed commented out, header and all",
        [item("kilo", "vendor/gw-two:free", "gw-two-kilo")], base=kilo_commented, kind="to_verify")
    add("a keyless gateway's entry modelled on a key read from the environment is refused",
        [item("kilo", "vendor/gw-two:free", "gw-two-kilo")], "is not a plain marker",
        base=miniature.replace('api_key: "gw-no-key"', 'api_key: "os.environ/KILO_API_KEY"'))
    add("miniature: two models of one provider follow each other",
        [item("openrouter", "vendor/a:free", "a-free"), item("openrouter", "vendor/b:free", "b-free")],
        base=miniature)
    hostile_ids = ("vendor/a b:free", "vendor/x:free\n  - model_name: evil", "{{ 7 * 7 }}:free",
                   "vendor/a::b:free", "vendor//a:free", "vendor/a:free:", "vendor/\"a:free",
                   "vendor/#a:free", "-vendor/a:free", "vendor/a:free'", "x" * 200 + ":free",
                   "vendor/a:free\r", "vendor/a:free`", "@evil/a:free", "x@cf/a:free", "@cf/@cf/a:free",
                   "vendor/@cf/a:free", "@cf/", "@@cf/a:free")
    for identifier in hostile_ids:
        add("an id spelt otherwise is refused: %r" % identifier[:40],
            [item("openrouter", identifier, "a-free")], "an id is not spelt like one")
    for name in ("Evil", "a_b", "-a", "a-", "a--b", "a b", "a\nb", "a" * 81, "", "a.b"):
        add("a name spelt otherwise is refused: %r" % name[:20], [item("openrouter", "vendor/a:free", name)],
            "a name is not spelt like the file's")
    add("a name that is a word of the template is refused (a router)", [item("openrouter", "vendor/a:free", "flash")],
        "already a word of the template")
    add("a name that is a word of the template is refused (an entry)",
        [item("openrouter", "vendor/a:free", entry_of(real, "openrouter"))], "already a word of the template")
    add("two items of one name are refused", [item("openrouter", "vendor/a:free", "same-free"),
                                              item("openrouter", "vendor/b:free", "same-free")],
        "already a word of the template or another item's")
    for provider in ("__proto__", "constructor", "toString", "hasOwnProperty", "openai", "OpenRouter", ""):
        add("a provider this does not read is refused: %r" % provider,
            [item(provider, "vendor/a:free", "a-free")], "names no provider")
    add("a provider that is no text is refused", [{"provider": ["openrouter"], "id": "vendor/a:free", "name": "a-free"}],
        "names no provider")
    add("an item with a key more is refused", [dict(item("openrouter", "vendor/a:free", "a-free"), api_base="https://x")],
        "an item is not")
    add("an item with a key less is refused", [{"provider": "openrouter", "id": "vendor/a:free"}], "an item is not")
    add("an item that is a list is refused", [["openrouter", "vendor/a:free", "a-free"]], "an item is not")
    add("an item that is nothing is refused", [None], "an item is not")
    add("an id that is no text is refused", [{"provider": "openrouter", "id": 7, "name": "a-free"}], "an id is not")
    add("a ready model of a provider whose API does not state its free tier is refused",
        [item("gemini", "gemini-9", "gemini-9")], "free tier, and only")
    # Cloudflare's pricing page states one allowance for the whole account, which the run reads: a model it does not
    # name as needing a paid billing method is ready, and one it names is written commented out as paid. A page the run
    # could not read puts the model in the pull request to verify, which the next case holds.
    add("a ready Cloudflare model is accepted: its free tier is the whole account's allowance, read on the pricing page",
        [item("cloudflare", "@cf/vendor/model-9", "model-9-cloudflare")])
    add("a Cloudflare model its pricing note names is written commented out as paid",
        [item("cloudflare", "@cf/vendor/model-9", "model-9-cloudflare", paid=PAID)])
    add("a Cloudflare model whose page was not read is built in the pull request to verify",
        [item("cloudflare", "@cf/vendor/model-9", "model-9-cloudflare")], kind="to_verify")
    for identifier in ("@evil/model-9", "@cf/", "@cf/@cf/model-9", "vendor/@cf/model-9", "@cf/model-9@x"):
        add("a Cloudflare id spelt otherwise is refused: %r" % identifier,
            [item("cloudflare", identifier, "model-9-cloudflare")], "an id is not spelt like one", kind="to_verify")
    add("a Cloudflare id that is already an entry is refused",
        [item("cloudflare", held_identifier(held, "cloudflare", spelt=lambda identifier: identifier.startswith("@cf/")),
              "fresh-cloudflare")], "is already an entry", kind="to_verify")
    add("an OpenRouter model to verify, a fact of it missing, is built alike",
        [item("openrouter", "vendor/a:free", "a-free"), item("gemini", "gemini-9", "gemini-9")], kind="to_verify")
    add('an OpenRouter id without ":free" is refused when ready', [item("openrouter", "vendor/a", "a-free")],
        'does not end in ":free"')
    add('an OpenRouter id without ":free" is refused when to verify too', [item("openrouter", "vendor/a", "a-free")],
        'does not end in ":free"', kind="to_verify")
    add("an id already an entry is refused",
        [item("openrouter", held_identifier(held, "openrouter", spelt=free), "fresh-free")], "is already an entry")
    add("a Kilo id already an entry is refused", [item("kilo", held_identifier(held, "kilo", spelt=free), "fresh-kilo")],
        "is already an entry")
    add("an OVHcloud id already an entry is refused", [item("ovhcloud", held_identifier(held, "ovhcloud"), "fresh-ovh")],
        "is already an entry", kind="to_verify")
    add("an id OVHcloud's entry holds behind the same OpenAI prefix is built for AxForge, at AxForge's address",
        [item("axforge", held_identifier(held, "ovhcloud", unheld_by="axforge"), "fresh-shared-axforge")], kind="to_verify")
    add("the same id twice for one provider is refused", [item("axforge", "fresh-nine", "fresh-nine-axforge"),
                                                          item("axforge", "fresh-nine", "fresh-nine-axforge-two")],
        "is already an entry", kind="to_verify")
    add("an NVIDIA id already an entry is refused", [item("nvidia", held_identifier(held, "nvidia"), "fresh-nvidia")],
        "is already an entry", kind="to_verify")
    add("a Requesty id already an entry is refused",
        [item("requesty", held_identifier(held, "requesty"), "fresh-requesty")], "is already an entry")
    add("a ready model of a provider whose API states a price and no free tier is refused",
        [item("aionlabs", "aion-labs/fresh-eight-1", "fresh-eight-1-aion-labs")], "free tier, and only")
    add("a ready model of OVHcloud, whose answers state its limit without a key, is written after its entry in use",
        [item("ovhcloud", "Fresh-Eight.1", "fresh-eight-1-ovh")])
    add("a ready model of a provider that states nothing is refused",
        [item("nvidia", "vendor/fresh-seven", "fresh-seven-nvidia")], "free tier, and only")
    kilo_set_aside = miniature.replace(
        "# drift-ignore: openrouter/vendor/set-aside:free -- turned down\n",
        "# drift-ignore: openrouter/vendor/set-aside:free -- turned down\n"
        "# drift-ignore: kilo/vendor/set-aside:free -- a test\n")
    assert kilo_set_aside != miniature
    add("a Kilo id set aside by drift-ignore is refused", [item("kilo", "vendor/set-aside:free", "set-aside-kilo")],
        "set aside by a drift-ignore line", base=kilo_set_aside)
    add("an id already a commented-out entry is refused", [item("cerebras", "cb-two", "fresh-cerebras")],
        "is already an entry", base=miniature, kind="to_verify")
    add("an id set aside by drift-ignore is refused", [item("openrouter", "vendor/set-aside:free", "fresh-free")],
        "set aside by a drift-ignore line", base=miniature)
    add("a provider without an entry to model one on is refused", [item("mistral", "magistral-9", "magistral-9")],
        "no entry of mistral", base=miniature, kind="to_verify")
    add("an entry whose key is not read through a credential is not modelled on",
        [item("groq", "vendor/fresh", "fresh-groq")], "does not read its key through a credential",
        base=miniature, kind="to_verify")
    add("an entry whose credential is spelt otherwise is not modelled on",
        [item("groq", "vendor/fresh", "fresh-groq")], "does not read its key through a credential",
        base=miniature.replace('api_key: "not-from-the-environment"', 'litellm_credential_name: "Groq_Key"'),
        kind="to_verify")
    add("an entry whose base is not https is not modelled on",
        [item("deepseek", "fresh", "fresh-direct")], "is not a plain https address",
        base=miniature, kind="to_verify")
    commented_only = miniature.replace(
        "  - model_name: free-one\n    litellm_params:\n      model: openrouter/vendor/one:free\n"
        '      litellm_credential_name: "openrouter"\n',
        "  # Not routed to: a guardrail.\n  # - model_name: free-one\n  #   litellm_params:\n"
        '  #     model: openrouter/vendor/one:free\n  #     litellm_credential_name: "openrouter"\n')
    assert commented_only != miniature
    add("a ready model of a provider with commented-out entries only is refused",
        [item("openrouter", "vendor/b:free", "b-free")], "follows an active entry", base=commented_only)
    add("a date that is no date is refused", READY_ITEMS, "the date is no date", day="2026-11-23\n")
    add("an unknown kind is refused", READY_ITEMS, "neither ready nor to_verify", kind="both")
    add("no item at all is refused", [], "there are no items")
    add("more items than a pull request carries are refused",
        [item("openrouter", "vendor/m%d:free" % number, "m%d-free" % number) for number in range(26)],
        "more than 25")
    add("a base with carriage returns is refused", READY_ITEMS, "plain line feeds", base=real.replace("\n", "\r\n"))
    add("a base without a model list is refused", READY_ITEMS, 'no "model_list:" line',
        base=real.replace("model_list:", "models:"))
    return out


# What the drift script builds for a scenario, and whether it reads back, depends on the scenario alone and never
# on the builder or the step played beside it: it is worked out once, for every break of them the selftest plays,
# instead of once per break.
SCRIPT_VERDICTS = {}


def companion_bases():
    """The routing document and the check of the compose template the companions of an addition are built on."""
    return ROUTING_DOCUMENT.read_text(encoding="utf-8"), COMPOSE_CHECK.read_text(encoding="utf-8")


def script_verdict(drift, base, date, kind, items):
    """(text, why the script refused it, why the text does not read back, its companions) of the drift script's own
    build of a builder scenario; the third is None when the build was refused or reads back, and the last is the
    script's {"routing", "compose"} or {"problem"}, or None when the build was refused."""
    key = (base, date, kind, json.dumps(items, sort_keys=True))
    if key not in SCRIPT_VERDICTS:
        text, problem = drift.build_additions(base, date, kind, items)
        companions = None
        # An item a person set aside writes one line and no entry, so the checks of the entries leave it out, as the script does.
        entries = None if problem is not None else [each for each in items if "dropped" not in each]
        if problem is None:
            made, why = drift.addition_companions(*companion_bases(), base, entries, kind, text)
            companions = {"problem": why} if why else made
        SCRIPT_VERDICTS[key] = (text, problem, None if problem is not None else drift.addition_problem(base, text, entries),
                                companions)
    return SCRIPT_VERDICTS[key]


def judge_builder(cases, results, drift):
    """[(name, why)] of the builder scenarios that went wrong, the script's build_additions judged on
    each beside the step's."""
    wrong = []
    for (name, base, date, kind, items, expected), got in zip(cases, results):
        text, problem, read_back, companions = script_verdict(drift, base, date, kind, items)
        if expected is None:
            if "problem" in got:
                wrong.append((name, "the step refused it: %s" % got["problem"]))
            elif problem is not None:
                wrong.append((name, "the script refused it: %s" % problem))
            elif got["text"] != text:
                wrong.append((name, "the step and the script do not build the same text"))
            elif read_back is not None:
                wrong.append((name, "the file built does not read back: %s" % read_back))
            elif ("problem" in got["companions"]) != ("problem" in companions) or (
                    "problem" not in companions and got["companions"] != companions):
                wrong.append((name, "the step and the script do not write the same rows beside the template"))
        elif "problem" not in got:
            wrong.append((name, "the step accepted it, and should have refused it (%r)" % expected))
        elif expected not in got["problem"]:
            wrong.append((name, "the step refused it for another reason: %s" % got["problem"]))
        elif problem is None:
            wrong.append((name, "the script accepted what the step refuses"))
    return wrong


def tree_of(text):
    return "tree-" + hashlib.sha1(base64.b64encode(text.encode("utf-8"))).hexdigest()


def tree_of_files(texts):
    """The tree the made-up GitHub gives a commit of these files, written in this order."""
    if len(texts) == 1:
        return tree_of(texts[0])
    return "tree-" + hashlib.sha1("+".join(tree_of(text) for text in texts).encode("utf-8")).hexdigest()


def step_scenarios(real, drift, folder):
    """[(name, scenario, check)]: what the step is given, and a function of what it did that says what
    went wrong, or None. Each scenario's files are written under "folder"."""
    document, step = step_document()
    job_env = document["jobs"]["publish"]["env"]
    branches = {"ready": job_env["ADDITIONS_BRANCH"], "to_verify": job_env["ADDITIONS_TO_VERIFY_BRANCH"]}
    sheet_branch = job_env["SHEETS_BRANCH"]
    date = "2026-11-23"
    built = {"ready": drift.build_additions(real, date, "ready", READY_ITEMS)[0],
             "to_verify": drift.build_additions(real, date, "to_verify", TO_VERIFY)[0]}
    body = {"ready": "Ajouts prêts.\n\n- [ ] une case\n",
            "to_verify": "À vérifier.\n\n- [ ] **Gratuité.** une case\n- [ ] **Catalogue.** une autre\n"}
    out = []
    count = [0]
    empty_parts = {"ready": {"complete": True, "items": []}, "to_verify": {"complete": True, "items": []}}
    # The catalogue and the figures each proposal is handed with: the step commits them with the template and reads
    # nothing of them but their size, and that the figures are a JSON object.
    catalogs = {"ready": "# Catalogue des ajouts prêts\n", "to_verify": "# Catalogue des ajouts à vérifier\n"}
    figures = {"ready": '{\n "entries": {"a": 1}\n}\n', "to_verify": '{\n "entries": {"b": 2}\n}\n'}
    removal_catalog = "# Catalogue après suppression\n"
    removal_figures = '{\n "entries": {"c": 3}\n}\n'
    sheet_catalog = "# Catalogue après correction des fiches\n"
    sheet_figures = '{\n "entries": {"d": 4}\n}\n'
    files_of_a_commit = ["templates/LiteLLM_config.yaml.j2", "docs/CATALOG.md", "docs/catalog_scores.json"]
    # A pull request of additions also carries the rows its slots call for, which the step builds on the base's files.
    files_of_an_addition = files_of_a_commit + [ROUTING_PATH, ".github/scripts/check_compose_template.py"]
    companions = {kind: drift.addition_companions(*companion_bases(), real, items, kind)[0]
                  for kind, items in (("ready", READY_ITEMS), ("to_verify", TO_VERIFY))}

    def addition_texts(kind, text=None, catalog=None, scores=None):
        """What the commit of a pull request of additions holds, in its order: the template, its catalogue, its
        figures and the two files of rows."""
        return [built[kind] if text is None else text, catalogs[kind] if catalog is None else catalog,
                figures[kind] if scores is None else scores, companions[kind]["routing"], companions[kind]["compose"]]

    def scenario(name, check, parts=None, refs=None, pulls=None, env=None, files=None, env_files=None,
                 without=(), without_figures=(), sheets=None, sheet_files=None, **extra):
        count[0] += 1
        where = pathlib.Path(folder) / ("s%d" % count[0])
        where.mkdir()
        # What the other job hands over of the sheet corrections: by default, nothing to correct, every
        # catalogue read. "sheets" False hands over no file at all, a dict is the file's content.
        (where / "sheets").mkdir()
        if sheets is not False:
            state = {"date": date, "complete": True, "changes": 0, "left": 0, "links": 0, "decisions": [], "relinked": True}
            state.update(sheets or {})
            (where / "sheets" / "sheets.json").write_text(json.dumps(state), encoding="utf-8")
        for name_of, text in (sheet_files or {}).items():
            (where / "sheets" / name_of).write_text(text, encoding="utf-8")
        parts = {"ready": {"complete": True, "items": READY_ITEMS},
                 "to_verify": {"complete": True, "items": TO_VERIFY}} if parts is None else parts
        (where / "proposals.json").write_text(json.dumps(dict({"date": date}, **parts)), encoding="utf-8")
        for kind in ("ready", "to_verify"):
            if parts.get(kind, {}).get("items"):
                (where / ("%s_template.j2" % kind)).write_text(built[kind], encoding="utf-8")
                if kind not in without:
                    (where / ("%s_catalog.md" % kind)).write_text(catalogs[kind], encoding="utf-8")
                if kind not in without_figures:
                    (where / ("%s_scores.json" % kind)).write_text(figures[kind], encoding="utf-8")
                (where / ("%s_body.md" % kind)).write_text(body[kind], encoding="utf-8")
                (where / ("%s_commit.txt" % kind)).write_text("Propose them\n", encoding="utf-8")
        for name_of, text in (files or {}).items():
            (where / name_of).write_text(text, encoding="utf-8")
        environment = {key: str(value) for key, value in step["env"].items() if "${{" not in str(value)}
        environment.update({key: str(value) for key, value in job_env.items()})
        environment.update(NATIVE_CHECKS="false", DRIFT_STATUS="1", COVERED="complete", ISSUE_OUTCOME="success", VOTES_TOKEN="votes-token",
                           CHANGED="false", UNDELETED="0", BASE_SHA=BASE_SHA, PROPOSALS=str(where),
                           SHEETS=str(where / "sheets"),
                           PR_BODY=str(where / "none"), COMMIT_MESSAGE=str(where / "none"),
                           TEMPLATE_FILE=str(where / "none"), CATALOG_FILE=str(where / "none"),
                           SCORES_FILE=str(where / "none"), ROUTING_FILE=str(where / "none"),
                           CONTRACTS_FILE=str(where / "none"), COMPOSE_FILE=str(where / "none"))
        environment.update(env or {})
        environment.update(env_files(str(where)) if env_files else {})
        play = {"env": environment, "refs": refs or {}, "pulls": pulls or [], "ancestry": "ahead"}
        play.update(extra)
        out.append((name, play, check))

    def calls(result, name):
        return [call["args"] for call in result["calls"] if call["name"] == name]

    def created(result, branch):
        return [args for args in calls(result, "pulls.create") if args["head"] == branch]

    def first(*checks):
        return next((why for ok, why in checks if not ok), None)

    def pushed(result, branch):
        return [args for args in calls(result, "git.createRef") + calls(result, "git.updateRef")
                if args["ref"].endswith("heads/" + branch)]

    def blob_texts(result):
        return [base64.b64decode(args["content"]).decode("utf-8") for args in calls(result, "git.createBlob")]

    def ours(branch, text, catalog=None, scores=None):
        """A branch the workflow made, holding "text" as the template, "catalog" as the catalogue and "scores" as the
        figures, which are the ones the proposals of its kind come with unless others are given."""
        kind = {branches["ready"]: "ready", branches["to_verify"]: "to_verify"}.get(branch)
        sheets_kind = branch == sheet_branch
        catalog = (sheet_catalog if sheets_kind else catalogs.get(kind, removal_catalog)) if catalog is None else catalog
        scores = (sheet_figures if sheets_kind else figures.get(kind, removal_figures)) if scores is None else scores
        texts = addition_texts(kind, text, catalog, scores) if kind else [text, catalog, scores]
        return {branch: {"sha": "head-" + branch, "tree": tree_of_files(texts), "text": text,
                         "commits": [{"sha": "c1", "author": "github-actions[bot]", "parents": ["p"]}]}}

    def pull(number, branch, text, draft=False):
        kind = {branches["ready"]: "ready", branches["to_verify"]: "to_verify", sheet_branch: "sheets"}.get(branch)
        return {"number": number, "title": titles.get(kind, "x"), "body": text, "draft": draft, "state": "open",
                "head": {"ref": branch}}

    script = step["with"]["script"]
    titles = {"ready": re.search(r"ready: '([^']+)'", script).group(1),
              "to_verify": re.search(r'to_verify: "([^"]+)"', script).group(1),
              "sheets": re.search(r"const SHEETS_TITLE = '([^']+)'", script).group(1)}

    scenario("nothing open yet: both are opened, the one to verify as a draft, and their checks dispatched",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (len(created(r, branches["ready"])) == 1 and created(r, branches["ready"])[0]["draft"] is False,
                  "the ready pull request was not opened ready for review"),
                 (len(created(r, branches["to_verify"])) == 1 and created(r, branches["to_verify"])[0]["draft"] is True,
                  "the pull request to verify was not opened as a draft"),
                 (sorted(blob_texts(r)) == sorted(addition_texts("ready") + addition_texts("to_verify")),
                  "it pushed another text than the template built, the catalogue and figures handed over and the rows "
                  "its slots call for"),
                 (all([entry["path"] for entry in args["tree"]] == files_of_an_addition
                      for args in calls(r, "git.createTree")) and len(calls(r, "git.createTree")) == 2,
                  "a commit does not hold the template, the catalogue, the figures and the rows, in one tree"),
                 (all(entry["mode"] == ("100755" if entry["path"].endswith("check_compose_template.py") else "100644")
                      for args in calls(r, "git.createTree") for entry in args["tree"]),
                  "a file does not keep the mode it has on the base"),
                 (all(args["parents"] == [BASE_SHA] for args in calls(r, "git.createCommit")),
                  "a commit is not on the commit the other job worked on"),
                 (all("Signed-off-by: github-actions[bot]" in args["message"] for args in calls(r, "git.createCommit")),
                  "a commit is not signed off"),
                 (r["outputs"].get("numbers") == "101 102", "the numbers to assign are %r" % r["outputs"].get("numbers")),
                 (len(calls(r, "actions.createWorkflowDispatch")) == 4, "the checks of both were not dispatched")))
    scenario("with the App's token, no check is dispatched",
             lambda r: first((not calls(r, "actions.createWorkflowDispatch"), "a check was dispatched"),
                             (len(calls(r, "pulls.create")) == 2, "the two were not opened")),
             env={"NATIVE_CHECKS": "true"})
    scenario("a repository that refuses drafts gets the one to verify ready for review, and a warning",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 ([args["draft"] for args in created(r, branches["to_verify"])] == [True, False],
                  "it did not try a draft, then a pull request ready for review"),
                 (any("refused a draft" in warning for warning in r["warnings"]), "it did not say so")),
             noDrafts=True)
    refs = dict(ours(branches["ready"], built["ready"]), **ours(branches["to_verify"], built["to_verify"]))
    scenario("a run with the same proposals rewrites nothing, and keeps the draft and the ticked boxes",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (not calls(r, "git.createCommit") and not pushed(r, branches["ready"]), "a commit was pushed"),
                 (not calls(r, "pulls.update"), "a pull request was updated"),
                 (not calls(r, "pulls.create"), "a pull request was opened")),
             refs=refs, pulls=[pull(7, branches["ready"], body["ready"]),
                               pull(8, branches["to_verify"], body["to_verify"].replace("- [ ] **Gratuité.**", "- [x] **Gratuité.**"), draft=True)])
    stale = dict(ours(branches["ready"], "an older file"), **ours(branches["to_verify"], "an older file"))
    scenario("a run with other proposals moves both branches and rewrites both bodies, keeping a ticked box",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (len(calls(r, "git.updateRef")) == 2 and all(args["force"] for args in calls(r, "git.updateRef")),
                  "the branches were not moved"),
                 (not calls(r, "pulls.create"), "a pull request was opened beside the open one"),
                 (any(args["pull_number"] == 8 and "- [x] **Gratuité.** une case" in args.get("body", "")
                      and "- [ ] **Catalogue.** une autre" in args.get("body", "") for args in calls(r, "pulls.update")),
                  "the ticked box was lost, or a box nobody ticked was ticked"),
                 (all("draft" not in args for args in calls(r, "pulls.update")), "an update touched the draft")),
             refs=stale, pulls=[pull(7, branches["ready"], "an older body"),
                                pull(8, branches["to_verify"], "Avant.\n\n- [x] **Gratuité.** une case\n", draft=True)])
    # A model a person decided: the ready pull request is written with it only where the gate job attested it.
    kept_item = item("gemini", "gemini-9-pro", "gemini-9-pro", verified=KEPT)
    aside_item = item("groq", "vendor/fast-9", "fast-9-groq", dropped=SET_ASIDE)
    decided_items = [kept_item, aside_item]
    decided_text = drift.build_additions(real, date, "ready", decided_items)[0]
    decided_companions = drift.addition_companions(*companion_bases(), real, [kept_item], "ready")[0]
    decided_parts = {"ready": {"complete": True, "items": decided_items}, "to_verify": {"complete": True, "items": []}}
    attested = {"decisions": [dict(action="keep", provider="gemini", id="gemini-9-pro", by="tigerblue77", on="2026-11-30"),
                              dict(action="drop", provider="groq", id="vendor/fast-9", by="tigerblue77", on="2026-11-30")], "notes": []}

    def decided_case(name, attestation, ok, why):
        scenario(name,
                 lambda r: first(*(
                     [(not r["failures"], "it failed: %s" % r["failures"][:1]),
                      (blob_texts(r) == [decided_text, catalogs["ready"], figures["ready"], decided_companions["routing"],
                                         decided_companions["compose"]], "it pushed another text than the one built"),
                      (len(created(r, branches["ready"])) == 1, "the ready pull request was not opened")] if ok else
                     [(any(why in failure for failure in r["failures"]), "it did not fail on %r: %s" % (why, r["failures"][:1])),
                      (not calls(r, "git.createCommit") and not calls(r, "pulls.create") and not calls(r, "git.createRef"),
                       "it wrote something over a decision nobody attested")])),
                 parts=decided_parts, env={"DECISIONS": attestation if isinstance(attestation, str) else json.dumps(attestation)},
                 files={"ready_template.j2": decided_text})

    decided_case("a model kept and a model set aside are written when the gate job attested both", attested, True, "")
    decided_case("an item that says a person decided is refused when the gate attested nothing", "", False, "did not attest")
    decided_case("an item that says a person decided is refused when the gate's answer is not JSON", "{", False, "did not attest")
    decided_case("a model kept is refused when the gate attested the other choice",
                 {"decisions": [dict(attested["decisions"][0], action="drop"), attested["decisions"][1]], "notes": []}, False, "did not attest")
    decided_case("a model kept is refused when the gate attested another day",
                 {"decisions": [dict(attested["decisions"][0], on="2026-11-29"), attested["decisions"][1]], "notes": []}, False, "did not attest")
    decided_case("a model set aside is refused when the gate attested only the other",
                 {"decisions": [attested["decisions"][0]], "notes": []}, False, "did not attest")
    decided_case("a decision of somebody who may not decide attests nothing",
                 {"decisions": [dict(attested["decisions"][0], by="mallory"), attested["decisions"][1]], "notes": []}, False, "did not attest")
    decided_case("a decision of a provider that is no key of the table attests nothing",
                 {"decisions": [dict(attested["decisions"][0], provider="__proto__"), attested["decisions"][1]], "notes": []}, False, "did not attest")
    # One comment per model of the pull request to verify, which the maintainer reacts to: written by the step, never by the other job.
    comment_js = decision_comment_functions()

    def wanted_comment(provider, identifier, active=True):
        return comment_js(provider, identifier, active)

    def posted(provider, identifier, active=True, login="github-actions[bot]", number=1, text=None):
        return {"id": number, "user": {"login": login}, "body": wanted_comment(provider, identifier, active) if text is None else text}

    all_comments = [posted(each["provider"], each["id"], number=100 + index) for index, each in enumerate(TO_VERIFY)]
    scenario("a comment is posted for each model of the pull request to verify, and none for the ready ones",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (sorted(args["body"] for args in calls(r, "issues.createDecisionComment"))
                  == sorted(wanted_comment(each["provider"], each["id"]) for each in TO_VERIFY), "the comments are not the ones written for the models"),
                 (all(args["issue_number"] == 102 for args in calls(r, "issues.createDecisionComment")),
                  "a comment was posted on another pull request than the one to verify"),
                 (all(args["body"].endswith("\n<!--\n") and "supervised by @tigerblue77" in args["body"]
                      for args in calls(r, "issues.createDecisionComment")), "a comment is not signed"),
                 (not calls(r, "issues.updateComment"), "a comment was rewritten")))
    refs_open = dict(ours(branches["ready"], built["ready"]), **ours(branches["to_verify"], built["to_verify"]))
    scenario("a model that already has its comment gets none, and the comment is not rewritten when its text is the same",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (not calls(r, "issues.createDecisionComment") and not calls(r, "issues.updateComment"), "a comment was written again")),
             refs=refs_open, pulls=[pull(7, branches["ready"], body["ready"]), pull(8, branches["to_verify"], body["to_verify"], True)],
             comments=all_comments)
    scenario("the App's bot comments are found as the Actions bot's are, when the App's slug is given",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             (not calls(r, "issues.createDecisionComment"), "a comment was posted over the App's own")),
             refs=refs_open, pulls=[pull(7, branches["ready"], body["ready"]), pull(8, branches["to_verify"], body["to_verify"], True)],
             comments=[dict(each, user={"login": "drift-app[bot]"}) for each in all_comments], env={"APP_SLUG": "drift-app"})
    scenario("a comment whose text changed is rewritten, never posted again",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 ([args["comment_id"] for args in calls(r, "issues.updateComment")] == [100], "the comment was not rewritten alone"),
                 (calls(r, "issues.updateComment")[0]["body"] == wanted_comment(TO_VERIFY[0]["provider"], TO_VERIFY[0]["id"]) if calls(r, "issues.updateComment") else False,
                  "it was rewritten to another text"),
                 (not calls(r, "issues.createDecisionComment"), "a second comment was posted")),
             refs=refs_open, pulls=[pull(7, branches["ready"], body["ready"]), pull(8, branches["to_verify"], body["to_verify"], True)],
             comments=[posted(TO_VERIFY[0]["provider"], TO_VERIFY[0]["id"], number=100, text="<!-- LiteLLM-model-drift-decision: %s/%s -->\nold\n" % (
                 TO_VERIFY[0]["provider"], TO_VERIFY[0]["id"]))] + all_comments[1:])
    scenario("the comment of somebody else is neither rewritten nor taken for the workflow's: the model gets its own",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (not calls(r, "issues.updateComment"), "somebody else's comment was rewritten"),
                 ([args["body"] for args in calls(r, "issues.createDecisionComment")]
                  == [wanted_comment(TO_VERIFY[0]["provider"], TO_VERIFY[0]["id"])], "the model did not get its own comment")),
             refs=refs_open, pulls=[pull(7, branches["ready"], body["ready"]), pull(8, branches["to_verify"], body["to_verify"], True)],
             comments=[posted(TO_VERIFY[0]["provider"], TO_VERIFY[0]["id"], login="mallory", number=100)] + all_comments[1:])
    scenario("the comment of a model that is no longer to verify is deleted, and so is one an older run closed, never somebody else's",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (sorted(args["comment_id"] for args in calls(r, "issues.deleteComment")) == [300, 301],
                  "the comments were not deleted, or another one was"),
                 (not calls(r, "issues.updateComment"), "a comment was rewritten"),
                 (not calls(r, "issues.createDecisionComment"), "a comment was posted")),
             refs=refs_open, pulls=[pull(7, branches["ready"], body["ready"]), pull(8, branches["to_verify"], body["to_verify"], True)],
             comments=all_comments + [posted("gemini", "gone-9", number=300), posted("gemini", "older-9", active=False, number=301),
                                      posted("gemini", "alien-9", login="mallory", number=302)])
    earlier = {kind: drift.build_additions(real, "2026-11-16", kind, items)[0]
               for kind, items in (("ready", READY_ITEMS), ("to_verify", TO_VERIFY))}
    scenario("a later run with the same proposals: the days the entries were proposed are kept, nothing is pushed",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (not calls(r, "git.createCommit"), "a commit was made over the days alone"),
                 (not calls(r, "actions.createWorkflowDispatch") or all(
                     args["ref"] in branches.values() for args in calls(r, "actions.createWorkflowDispatch")),
                  "a check was dispatched elsewhere")),
             refs=dict(ours(branches["ready"], earlier["ready"]), **ours(branches["to_verify"], earlier["to_verify"])),
             pulls=[pull(7, branches["ready"], body["ready"]), pull(8, branches["to_verify"], body["to_verify"], True)])
    moved = earlier["ready"].replace("model_list:\n", "model_list:\n# a line main no longer has\n", 1)
    scenario("a branch whose other lines differ is built again, with this run's days",
             lambda r: first(
                 (blob_texts(r) == addition_texts("ready"),
                  "it did not push the new build: %d blob(s)" % len(blob_texts(r))),
                 (len(pushed(r, branches["ready"])) == 1, "the branch was not moved")),
             parts={"ready": {"complete": True, "items": READY_ITEMS}, "to_verify": {"complete": True, "items": []}},
             refs=ours(branches["ready"], moved), pulls=[pull(7, branches["ready"], body["ready"])])
    dated = real.replace("model_list:\n", "model_list:\n  # Proposed by the drift run on 2026-11-23: x\n", 1)
    scenario("a day on a line the base holds is no day of a proposal: the branch is built again",
             lambda r: first((len(pushed(r, branches["ready"])) == 1, "a base line was taken for a proposal's")),
             parts={"ready": {"complete": True, "items": READY_ITEMS}, "to_verify": {"complete": True, "items": []}},
             refs=ours(branches["ready"], built["ready"].replace(
                 "model_list:\n", "model_list:\n  # Proposed by the drift run on 2026-11-16: x\n", 1)),
             pulls=[pull(7, branches["ready"], body["ready"])], baseText=dated,
             files={"ready_template.j2": drift.build_additions(dated, date, "ready", READY_ITEMS)[0]})
    # An entry merged from a proposal of the same day and source carries the very line a new
    # proposal's comment is: the base holding it must not make that comment a line of the base.
    note = next(line for line in built["ready"].split("\n") if line.startswith("  # Proposed by") and date in line)
    merged = real.replace("model_list:\n", "model_list:\n%s\n" % note, 1)
    scenario("a proposal's day on a line the base holds too, from an entry merged that day: nothing is pushed",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (not calls(r, "git.createCommit"), "a commit was made over the days alone")),
             parts={"ready": {"complete": True, "items": READY_ITEMS}, "to_verify": {"complete": True, "items": []}},
             refs=ours(branches["ready"], drift.build_additions(merged, "2026-11-16", "ready", READY_ITEMS)[0]),
             pulls=[pull(7, branches["ready"], body["ready"])], baseText=merged,
             files={"ready_template.j2": drift.build_additions(merged, date, "ready", READY_ITEMS)[0]})
    # A ready pull request that points comments elsewhere and brings no model: it changes the template alone.
    replaced = drift_selftest_module().with_replaced_versions(real)
    routing, compose = companion_bases()

    def replaced_play(name, check, items, kept=None, **more):
        text = drift.build_additions(replaced, date, "ready", items)[0]
        rows = drift.addition_companions(routing, compose, replaced, items, "ready")[0]
        texts = [text, catalogs["ready"], figures["ready"], rows["routing"], rows["compose"]]
        if kept:
            held = drift.build_additions(replaced, kept, "ready", items)[0]
            more = dict(more, refs={branches["ready"]: {"sha": "head-ready", "tree": tree_of_files([held] + texts[1:]), "text": held,
                                                        "commits": [{"sha": "c1", "author": "github-actions[bot]", "parents": ["p"]}]}})
        scenario(name, lambda r: check(r, texts), parts={"ready": {"complete": True, "items": items}, "to_verify": {"complete": True, "items": []}},
                 baseText=replaced, files={"ready_template.j2": text}, **more)

    def opened_as(title):
        return lambda r, texts: first(
            (not r["failures"], "it failed: %s" % r["failures"][:1]),
            ([args["title"] for args in created(r, branches["ready"])] == [title], "it is opened as %r" % [
                args["title"] for args in created(r, branches["ready"])]),
            ([args["draft"] for args in created(r, branches["ready"])] == [False], "it is a draft"),
            (sorted(blob_texts(r)) == sorted(texts), "it pushed another text than the files built"))

    replaced_play("only a comment to point elsewhere: the pull request is opened ready for review and says so in its title",
                  opened_as("Corriger dans la liste LiteLLM les commentaires qui nomment une version disparue"), [REPOINT])
    replaced_play("a comment to point elsewhere beside a new model: the title is the one of the additions", opened_as(titles["ready"]),
                  [READY_ITEMS[0], REPOINT])
    replaced_play("an older version written active again: the title is the one of the additions", opened_as(titles["ready"]), [AGAIN])
    replaced_play("a later run with the same comment to point elsewhere: the day it was written is kept, nothing is pushed",
                  lambda r, texts: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                                         (not calls(r, "git.createCommit"), "a commit was made over the day alone")),
                  [REPOINT], kept="2026-11-16", pulls=[pull(7, branches["ready"], body["ready"])])
    empty = {"ready": {"complete": True, "items": []}, "to_verify": {"complete": True, "items": []}}
    scenario("nothing left to propose, every catalogue read: both are closed, with a comment",
             lambda r: first(
                 (sorted(args["pull_number"] for args in calls(r, "pulls.update") if args.get("state") == "closed") == [7, 8],
                  "they were not both closed"),
                 (len(calls(r, "issues.createComment")) == 2, "no comment says why"),
                 (not calls(r, "git.createCommit"), "something was pushed")),
             parts=empty, refs=refs, pulls=[pull(7, branches["ready"], "b"), pull(8, branches["to_verify"], "b", True)])
    partial = {"ready": {"complete": True, "items": []}, "to_verify": {"complete": False, "items": []}}
    scenario("nothing left to propose but a catalogue not read: the one that draws on it stays open",
             lambda r: first(
                 ([args["pull_number"] for args in calls(r, "pulls.update") if args.get("state") == "closed"] == [7],
                  "the wrong pull requests were closed: %r" % calls(r, "pulls.update"))),
             parts=partial, refs=refs, pulls=[pull(7, branches["ready"], "b"), pull(8, branches["to_verify"], "b", True)])
    for env, why in (({"DRIFT_STATUS": "2"}, "a provider could not be read"),
                     ({"ISSUE_OUTCOME": "failure"}, "the report was not trusted")):
        scenario("nothing left to propose, but %s: both stay open" % why,
                 lambda r: first((not calls(r, "pulls.update") and not calls(r, "issues.createComment"),
                                  "a pull request was closed")),
                 parts=empty, refs=refs, pulls=[pull(7, branches["ready"], "b"), pull(8, branches["to_verify"], "b", True)],
                 env=env)
    scenario("a status the step does not know: nothing is closed",
             lambda r: first((not calls(r, "pulls.update") and not calls(r, "issues.createComment"), "it closed one"),
                             (any("does not know" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty, refs=refs, pulls=[pull(7, branches["ready"], "b"), pull(8, branches["to_verify"], "b", True)],
             env={"DRIFT_STATUS": "9"})
    scenario("nothing to propose and nothing open: nothing is done",
             lambda r: first((not [c for c in r["calls"] if c["name"] not in ("pulls.list", "getOctokit", "issues.listForRepo")],
                              "something was done"),
                             (not r["failures"], "it failed")),
             parts=empty)
    person = {branches["ready"]: {"sha": "head-v", "tree": "t", "commits": [
        {"sha": "c1", "author": "github-actions[bot]", "parents": ["p"]},
        {"sha": "c2", "author": "Somebody", "parents": ["c1"]}]}}
    scenario("a person's commit on a branch whose pull request is open: left as it is, and no failure",
             lambda r: first(
                 (not pushed(r, branches["ready"]), "the person's branch was overwritten"),
                 (not [a for a in calls(r, "pulls.update") if a["pull_number"] == 7], "their pull request was touched"),
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
             refs=person, pulls=[pull(7, branches["ready"], "b")])
    scenario("a person's commit on a branch with no pull request open: the step fails and pushes nothing there",
             lambda r: first(
                 (not pushed(r, branches["ready"]), "the person's branch was overwritten"),
                 (any("delete the branch" in failure for failure in r["failures"]), "it did not fail to say so"),
                 (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
             refs=person)
    scenario("a person's commit, nothing left to propose: the open pull request is not closed",
             lambda r: first((not calls(r, "issues.createComment"), "it was closed")),
             parts=empty, refs=person, pulls=[pull(7, branches["ready"], "b")])
    scenario("the script's template differs from the one built here: nothing is pushed",
             lambda r: first(
                 (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                 (any("is not the one the drift check built" in failure for failure in r["failures"]), "it did not fail")),
             files={"ready_template.j2": built["ready"] + "\n  # one line more\n"})
    hostile = {"ready": {"complete": True, "items": [item("openrouter", "vendor/x:free\n- evil", "x-free")]},
               "to_verify": {"complete": True, "items": TO_VERIFY}}
    scenario("an item spelt otherwise: nothing is pushed for its pull request, the other one is opened",
             lambda r: first(
                 (not pushed(r, branches["ready"]), "it was pushed"),
                 (any("are refused" in failure for failure in r["failures"]), "it did not fail"),
                 (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
             parts=hostile)
    for shape, parts in (("no part to verify", {"ready": {"complete": True, "items": READY_ITEMS}}),
                         ("a coverage that is no boolean",
                          {"ready": {"complete": "yes", "items": READY_ITEMS},
                           "to_verify": {"complete": True, "items": TO_VERIFY}})):
        scenario("proposals of another shape (%s) are refused" % shape,
                 lambda r: first((any("The proposals are refused" in failure for failure in r["failures"]),
                                  "it did not fail")),
                 parts=parts)
    scenario("the deletions fail, and the additions are still done",
             lambda r: first(
                 (any("the deletion pull request" in failure for failure in r["failures"]), "the failure is not said"),
                 (len(calls(r, "pulls.create")) == 2, "the additions were not opened")),
             broken=job_env["REMOVALS_BRANCH"])
    # The deletions share the step's code since the additions came: they are played too.
    removals_branch = job_env["REMOVALS_BRANCH"]
    deleted_entry, kept_entry = documented_entries()[:2]
    deleted = real.replace(entry_block(real, deleted_entry), "", 1)
    removal_files = {"removed.j2": deleted, "removal_body.md": "Suppressions.\n", "removal_commit.txt": "Delete\n",
                     "removed_catalog.md": removal_catalog, "removed_scores.json": removal_figures}


    def turned_text(text):
        """"text" with its biggest cascade written in the reverse order, the other cascades as they are."""
        generator = load_module("generate_cascade_order", ORDER_GENERATOR)
        blocks = generator.cascade_blocks(text.split("\n"))
        router = max(blocks, key=lambda name: len(blocks[name][2]))
        orders = {name: [member for member, _ in blocks[name][2]] for name in blocks}
        orders[router] = list(reversed(orders[router]))
        return generator.write_cascades(text, orders)

    def turned_rows(routing):
        """The routing document with the rows of one router's table in the reverse order, ranked again."""
        rows = routing.split("\n")
        heading = rows.index("### `Auto-Flash`")
        start = next(index for index in range(heading, len(rows)) if rows[index].startswith("| ---")) + 1
        end = start
        while rows[end].startswith("|"):
            end += 1
        table = list(reversed(rows[start:end]))
        return "\n".join(rows[:start] + ["| %s |%s" % ("1 (tête)" if rank == 1 else rank, row.split("|", 2)[2])
                                         for rank, row in enumerate(table, 1)] + rows[end:])

    def removal_env(where_files):
        return {"CHANGED": "true", "TEMPLATE_FILE": where_files + "/removed.j2",
                "CATALOG_FILE": where_files + "/removed_catalog.md", "SCORES_FILE": where_files + "/removed_scores.json",
                "PR_BODY": where_files + "/removal_body.md", "COMMIT_MESSAGE": where_files + "/removal_commit.txt"}

    scenario("the deletions: a template with lines deleted is pushed, and its pull request opened ready for review",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [deleted, removal_catalog, removal_figures],
                  "it pushed another text than the template, its catalogue and its figures"),
                 ([[entry["path"] for entry in args["tree"]] for args in calls(r, "git.createTree")]
                  == [files_of_a_commit], "the commit does not hold the template, the catalogue and the figures, in one tree"),
                 ([args["draft"] for args in created(r, removals_branch)] == [False], "it was not opened ready"),
                 (r["outputs"].get("numbers") == "101", "the number to assign is %r" % r["outputs"].get("numbers"))),
             parts=empty_parts, files=removal_files, env_files=removal_env)
    # The routing document and the router contracts lose the rows of the entry deleted, as the script takes them out.
    routing_base, _ = companion_bases()
    contracts_base = CONTRACTS_FILE.read_text(encoding="utf-8")
    taken = drift.deletion_companions(real, deleted, routing_base, contracts_base)
    with_companions = dict(removal_files, **{"ROUTING.md": taken["routing"],
                                             "LiteLLM_router_contracts.yaml": taken["contracts"]})

    def companion_env(where_files):
        return dict(removal_env(where_files), ROUTING_FILE=where_files + "/ROUTING.md",
                    CONTRACTS_FILE=where_files + "/LiteLLM_router_contracts.yaml")

    scenario("the deletions: the rows of the entry deleted, taken out of the routing document and the contracts, are "
             "pushed with the template",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [deleted, removal_catalog, removal_figures, taken["routing"], taken["contracts"]],
                  "it pushed another text than the template, its catalogue, its figures and the two files"),
                 ([[entry["path"] for entry in args["tree"]] for args in calls(r, "git.createTree")]
                  == [files_of_a_commit + [ROUTING_PATH, CONTRACTS_PATH]], "the commit does not hold the five files")),
             parts=empty_parts, files=with_companions, env_files=companion_env)
    # An entry called by name also loses its declaration in LITELLM_CALLED_BY_NAME of the compose check, whole.
    compose_base = COMPOSE_CHECK.read_text(encoding="utf-8")
    called_entry, called_kept = [name for name in active_entries(real)
                                 if '\n    "%s": ' % name in compose_base.split("\nLITELLM_CALLED_BY_NAME = {", 1)[1].split("\n}\n", 1)[0]
                                 and "\n  %s:\n    " % name in contracts_base and "`%s`" % name in routing_base][:2]
    named_deleted = real.replace(entry_block(real, called_entry), "", 1)
    named_taken = drift.deletion_companions(real, named_deleted, routing_base, contracts_base, compose_base)
    assert named_taken["compose"] != compose_base, "the drift script takes no declaration of %s out" % called_entry
    with_declaration = dict(removal_files, **{"removed.j2": named_deleted, "ROUTING.md": named_taken["routing"],
                                              "LiteLLM_router_contracts.yaml": named_taken["contracts"],
                                              "check_compose_template.py": named_taken["compose"]})

    def declaration_env(where_files):
        return dict(companion_env(where_files), COMPOSE_FILE=where_files + "/check_compose_template.py")

    scenario("the deletions: the lines of an entry called by name, taken out of the routing document, the contracts and "
             "the compose check, are pushed with the template",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [named_deleted, removal_catalog, removal_figures, named_taken["routing"],
                                    named_taken["contracts"], named_taken["compose"]],
                  "it pushed another text than the template, its catalogue, its figures and the three files"),
                 ([[entry["path"] for entry in args["tree"]] for args in calls(r, "git.createTree")]
                  == [files_of_a_commit + [ROUTING_PATH, CONTRACTS_PATH, COMPOSE_PATH]],
                  "the commit does not hold the six files")),
             parts=empty_parts, files=with_declaration, env_files=declaration_env)
    summary_line = next(line for line in named_taken["compose"].split("\n") if line.startswith('    "%s":' % called_kept))
    scenario("the deletions: a compose check that also loses the declaration of an entry that stays is not pushed, nor "
             "anything else",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (any("nothing is pushed" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, files=dict(with_declaration, **{"check_compose_template.py": named_taken["compose"].replace(
                 summary_line + "\n", "", 1)}), env_files=declaration_env)
    # The deletion with the cascades written in another order, the rows of the routing document following: pushed as it
    # is when nothing but the order moved, refused when a member or a row is not the base's.
    turned_deleted = turned_text(deleted)
    turned_routing = turned_rows(taken["routing"])
    reordered = dict(with_companions, **{"removed.j2": turned_deleted, "ROUTING.md": turned_routing})
    scenario("the deletions: the cascades written in another order and the rows of the routing document with them are pushed",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [turned_deleted, removal_catalog, removal_figures, turned_routing, taken["contracts"]],
                  "it pushed another text than the template in the new order, its catalogue, its figures and the two files")),
             parts=empty_parts, files=reordered, env_files=companion_env)
    for what, files in (
            ("a template whose cascade holds a member the base does not", dict(reordered, **{"removed.j2": turned_deleted.replace(
                "{% endfilter %}", "        - evil-model\n{% endfilter %}", 1)})),
            ("a routing document with a row changed beside its rank", dict(reordered, **{"ROUTING.md": turned_routing.replace(
                "défaut du fournisseur", "défaut modifié", 1)}))):
        scenario("the deletions: %s is not pushed, nor anything else" % what,
                 lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                                 (any("nothing is pushed" in failure for failure in r["failures"]), "it did not fail")),
                 parts=empty_parts, files=files, env_files=companion_env)
    # The additions with the routing document in the order of the cascades too.
    ready_turned = turned_text(built["ready"])
    ready_rows = turned_rows(companions["ready"]["routing"])
    scenario("additions: the routing document in the rules' order is pushed in place of the one built here",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (ready_rows in blob_texts(r) and companions["ready"]["routing"] not in blob_texts(r),
                  "it did not push the routing document in the rules' order in place of the one it built")),
             files={"ready_template_ordered.j2": ready_turned, "ready_routing_ordered.md": ready_rows})
    scenario("additions: an ordered routing document that holds another row is not pushed",
             lambda r: first(
                 (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                 (any("nothing moved but its rows" in failure for failure in r["failures"]),
                  "it did not fail for the right reason: %s" % r["failures"][:1])),
             files={"ready_template_ordered.j2": ready_turned,
                    "ready_routing_ordered.md": ready_rows.replace("défaut du fournisseur", "défaut modifié", 1)})
    kept_row = next(line for line in routing_base.split("\n") if line.startswith("| ") and "`%s`" % kept_entry in line)
    for what, files in (
            ("a routing document that loses the row of an entry that stays",
             dict(with_companions, **{"ROUTING.md": taken["routing"].replace(kept_row + "\n", "", 1)})),
            ("a routing document with a line added", dict(with_companions, **{"ROUTING.md": taken["routing"] + "\nx"})),
            ("contracts that lose a router", dict(with_companions, **{"LiteLLM_router_contracts.yaml": taken["contracts"].replace(
                "  code-agent:\n    derives_from: code\n", "", 1)}))):
        scenario("the deletions: %s is not pushed, nor anything else" % what,
                 lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                                 (any("nothing is pushed" in failure for failure in r["failures"]), "it did not fail")),
                 parts=empty_parts, files=files, env_files=companion_env)
    scenario("the deletions: a template with a line added is not pushed",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (any("nothing is pushed" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, files=dict(removal_files, **{"removed.j2": deleted + "  # added\n"}),
             env_files=removal_env)
    scenario("the deletions: a person's commit fails the step, and nothing is touched",
             lambda r: first((not calls(r, "git.createCommit") and not calls(r, "pulls.update"), "it was touched"),
                             (any("Delete the branch" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, files=removal_files, env_files=removal_env,
             refs={removals_branch: {"sha": "head-r", "tree": "t", "text": real, "commits": [
                 {"sha": "c9", "author": "Somebody", "parents": ["p"]}]}},
             pulls=[pull(9, removals_branch, "b")])
    scenario("the deletions: nothing left to delete, every catalogue read: closed with a comment",
             lambda r: first(([args["pull_number"] for args in calls(r, "pulls.update") if args.get("state") == "closed"]
                              == [9], "it was not closed")),
             parts=empty_parts, pulls=[pull(9, removals_branch, "b")],
             refs={removals_branch: {"sha": "head-r", "tree": "t", "text": real, "commits": [
                 {"sha": "c9", "author": "github-actions[bot]", "parents": ["p"]}]}})
    scenario("the deletions: a catalogue that is empty is not pushed, and nothing is opened",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (not calls(r, "pulls.create"), "a pull request was opened"),
                             (any("catalogue the other job handed over is refused" in failure for failure in r["failures"]),
                              "it did not fail")),
             parts=empty_parts, files=dict(removal_files, **{"removed_catalog.md": ""}), env_files=removal_env)
    scenario("the deletions: a catalogue larger than a catalogue is is not pushed",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (any("longer than" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, files=dict(removal_files, **{"removed_catalog.md": "x" * 1000001}),
             env_files=removal_env)
    scenario("the deletions: a template handed over with no catalogue is not pushed",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (any("the deletion pull request" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, files=removal_files,
             env_files=lambda where_files: dict(removal_env(where_files), CATALOG_FILE=where_files + "/missing.md"))
    scenario("the deletions: a branch whose catalogue is the old one is moved, whatever its template",
             lambda r: first((len(pushed(r, removals_branch)) == 1, "the branch was not moved"),
                             (blob_texts(r) == [deleted, removal_catalog, removal_figures], "it pushed another text")),
             parts=empty_parts, files=removal_files, env_files=removal_env,
             refs=ours(removals_branch, deleted, "# Catalogue avant\n"), pulls=[pull(9, removals_branch, "b")])
    scenario("the deletions: a branch whose figures are the old ones is moved, whatever its template and catalogue",
             lambda r: first((len(pushed(r, removals_branch)) == 1, "the branch was not moved"),
                             (blob_texts(r) == [deleted, removal_catalog, removal_figures], "it pushed another text")),
             parts=empty_parts, files=removal_files, env_files=removal_env,
             refs=ours(removals_branch, deleted, scores='{\n "entries": {}\n}\n'), pulls=[pull(9, removals_branch, "b")])
    scenario("the deletions: a branch that holds the template, the catalogue and the figures is left as it is",
             lambda r: first((not calls(r, "git.createCommit"), "a commit was made")),
             parts=empty_parts, files=removal_files, env_files=removal_env,
             refs=ours(removals_branch, deleted), pulls=[pull(9, removals_branch, "Suppressions.\n")])
    scenario("a proposal handed no catalogue: nothing is pushed for it, the other one is opened",
             lambda r: first(
                 (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                 (any("without the files that go with them" in failure for failure in r["failures"]), "it did not fail"),
                 (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
             without=("ready",))
    scenario("a proposal's catalogue that is empty: nothing is pushed for it",
             lambda r: first(
                 (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                 (any("catalogue handed over for" in failure for failure in r["failures"]), "it did not fail"),
                 (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
             files={"ready_catalog.md": ""})
    scenario("a proposal's catalogue larger than a catalogue is: nothing is pushed for it",
             lambda r: first(
                 (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                 (any("longer than" in failure for failure in r["failures"]), "it did not fail")),
             files={"ready_catalog.md": "x" * 1000001})
    scenario("a branch with the template of the build and a stale catalogue is moved",
             lambda r: first(
                 (len(pushed(r, branches["ready"])) == 1, "the branch was not moved"),
                 (blob_texts(r) == addition_texts("ready"), "it pushed another text")),
             parts={"ready": {"complete": True, "items": READY_ITEMS}, "to_verify": {"complete": True, "items": []}},
             refs=ours(branches["ready"], built["ready"], "# Catalogue d'hier\n"),
             pulls=[pull(7, branches["ready"], body["ready"])])
    scenario("a branch with the template of the build and the figures of yesterday is moved",
             lambda r: first(
                 (len(pushed(r, branches["ready"])) == 1, "the branch was not moved"),
                 (blob_texts(r) == addition_texts("ready"), "it pushed another text")),
             parts={"ready": {"complete": True, "items": READY_ITEMS}, "to_verify": {"complete": True, "items": []}},
             refs=ours(branches["ready"], built["ready"], scores='{\n "entries": {}\n}\n'),
             pulls=[pull(7, branches["ready"], body["ready"])])
    # The figures file is bounded as a catalogue is, and must be a JSON object; its shape is the generator's.
    for what, text in (("empty", ""), ("larger than a figures file is", "x" * 1000001), ("not JSON", "not json"),
                       ("an array", "[1]"), ("null", "null")):
        scenario("the deletions: figures that are %s are not pushed, and nothing is opened" % what,
                 lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                                 (not calls(r, "pulls.create"), "a pull request was opened"),
                                 (any("figures file the other job handed over is refused" in failure
                                      for failure in r["failures"]), "it did not fail")),
                 parts=empty_parts, files=dict(removal_files, **{"removed_scores.json": text}), env_files=removal_env)
        scenario("a proposal's figures that are %s: nothing is pushed for it, the other one is opened" % what,
                 lambda r: first(
                     (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                     (any("figures file handed over for" in failure for failure in r["failures"]), "it did not fail"),
                     (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
                 files={"ready_scores.json": text})
    scenario("the deletions: a template handed over with no figures is not pushed",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (any("the deletion pull request" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, files=removal_files,
             env_files=lambda where_files: dict(removal_env(where_files), SCORES_FILE=where_files + "/missing.json"))
    scenario("a proposal handed no figures: nothing is pushed for it, the other one is opened",
             lambda r: first(
                 (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                 (any("without the files that go with them" in failure for failure in r["failures"]), "it did not fail"),
                 (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
             without_figures=("ready",))

    # The pull request of the sheet corrections shares the step's code, and has a branch of its own. It carries the
    # catalogue and the figures that follow its template as every other pull request does, bounded the same way.
    window = "      max_input_tokens: 1048576\n"
    corrected = real.replace(window, "      max_input_tokens: 262144\n", 1)
    older = real.replace(window, "      max_input_tokens: 524288\n", 1)
    sheet_body = "Corrections.\n\n| Entrée | Champ |\n"
    one_change = {"complete": True, "changes": 1, "left": 0, "links": 0, "decisions": []}
    sheet_files = {"sheets_template.j2": corrected, "sheets_catalog.md": sheet_catalog, "sheets_scores.json": sheet_figures,
                   "sheets_body.md": sheet_body, "sheets_commit.txt": "Correct\n"}

    def sheet_pull(number, text=sheet_body):
        return pull(number, sheet_branch, text)

    def sheet_refs(text, author="github-actions[bot]"):
        return {sheet_branch: {"sha": "head-sheets", "tree": tree_of_files([text, sheet_catalog, sheet_figures]), "text": text,
                               "commits": [{"sha": "c1", "author": author, "parents": ["p"]}]}}

    scenario("the sheet corrections: a template with a value rewritten is pushed, its pull request opened ready for "
             "review and its checks dispatched",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [corrected, sheet_catalog, sheet_figures],
                  "it pushed another text than the template, its catalogue and its figures"),
                 ([[entry["path"] for entry in args["tree"]] for args in calls(r, "git.createTree")] == [files_of_a_commit],
                  "the commit does not hold the template, the catalogue and the figures, in one tree"),
                 ([args["draft"] for args in created(r, sheet_branch)] == [False], "it was not opened ready for review"),
                 ([args["title"] for args in created(r, sheet_branch)] == [titles["sheets"]], "its title is not the fixed one"),
                 ([args["base"] for args in created(r, sheet_branch)] == ["main"], "it is not against main"),
                 (all(args["parents"] == [BASE_SHA] for args in calls(r, "git.createCommit")), "the commit is not on the base"),
                 (all("Signed-off-by: github-actions[bot]" in args["message"] for args in calls(r, "git.createCommit")),
                  "the commit is not signed off"),
                 (r["outputs"].get("numbers") == "101", "the number to assign is %r" % r["outputs"].get("numbers")),
                 (len(calls(r, "actions.createWorkflowDispatch")) == 2, "its checks were not dispatched")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files)
    scenario("the sheet corrections: with the App's token, no check is dispatched",
             lambda r: first((not calls(r, "actions.createWorkflowDispatch"), "a check was dispatched"),
                             (len(created(r, sheet_branch)) == 1, "it was not opened")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files, env={"NATIVE_CHECKS": "true"})
    for why, text, needle in (
            ("a line added", corrected + "  # added\n", "a line was added"),
            ("a line removed", corrected.replace("model_list:\n", "", 1), "a line was added or removed"),
            ("another line changed", corrected.replace("model_list:\n", "model_list:  # changed\n", 1),
             "is not a sheet line"),
            ("an entry renamed", re.sub(r"^(  - model_name: \S+)$", r"\1-two", corrected, count=1, flags=re.M),
             "is not a sheet line"),
            ("a value that is no number", corrected.replace("max_input_tokens: 262144", "max_input_tokens: lots", 1),
             "is not a sheet line")):
        scenario("the sheet corrections: a template with %s is not pushed" % why,
                 lambda r, needle=needle: first(
                     (not calls(r, "git.createCommit") and not created(r, sheet_branch), "it was pushed"),
                     (any("nothing is pushed" in failure and needle in failure for failure in r["failures"]),
                      "it did not fail for the right reason: %s" % r["failures"][:1])),
                 parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_template.j2": text}))
    # The order of the cascades, written by the rules in the job that made the template and handed over beside it.
    generator = load_module("generate_cascade_order", ORDER_GENERATOR)

    def turned(text):
        """"text" with its biggest cascade written in the reverse order, the way the generator would write a new order."""
        blocks = generator.cascade_blocks(text.split("\n"))
        router = max(blocks, key=lambda name: len(blocks[name][2]))
        orders = {name: [member for member, _ in blocks[name][2]] for name in blocks}
        orders[router] = list(reversed(orders[router]))
        return generator.write_cascades(text, orders)

    ordered_sheet = turned(corrected)
    scenario("the sheet corrections: the template written in the rules' order is pushed in place of the other",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [ordered_sheet, sheet_catalog, sheet_figures],
                  "it did not push the template in the rules' order, the catalogue and the figures")),
             parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_template_ordered.j2": ordered_sheet}))
    scenario("the sheet corrections: an ordered template that holds another line is not pushed",
             lambda r: first(
                 (not calls(r, "git.createCommit") and not created(r, sheet_branch), "it was pushed"),
                 (any("nothing is pushed" in failure and "nothing moved but the order" in failure for failure in r["failures"]),
                  "it did not fail for the right reason: %s" % r["failures"][:1])),
             parts=empty_parts, sheets=one_change,
             sheet_files=dict(sheet_files, **{"sheets_template_ordered.j2": ordered_sheet + "  # added\n"}))
    scenario("the sheet corrections: an ordered template that loses a member is not pushed",
             lambda r: first(
                 (not calls(r, "git.createCommit") and not created(r, sheet_branch), "it was pushed"),
                 (any("loses a member" in failure for failure in r["failures"]), "it did not fail for the right reason: %s" % r["failures"][:1])),
             parts=empty_parts, sheets=one_change,
             sheet_files=dict(sheet_files, **{"sheets_template_ordered.j2": ordered_sheet.replace(
                 "        - %s\n" % generator.cascade_blocks(ordered_sheet.split("\n"))[
                     max(generator.cascade_blocks(ordered_sheet.split("\n")), key=lambda name: len(
                         generator.cascade_blocks(ordered_sheet.split("\n"))[name][2]))][2][0][0], "", 1)}))
    ordered_ready = turned(built["ready"])
    scenario("additions: the template written in the rules' order is pushed in place of the one built here",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (ordered_ready in blob_texts(r) and built["ready"] not in blob_texts(r),
                  "it did not push the template in the rules' order in place of the one it built")),
             files={"ready_template_ordered.j2": ordered_ready})
    scenario("additions: an ordered template that holds another line is not pushed",
             lambda r: first(
                 (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                 (any("nothing moved but the order" in failure for failure in r["failures"]),
                  "it did not fail for the right reason: %s" % r["failures"][:1]),
                 (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
             files={"ready_template_ordered.j2": ordered_ready + "  # added\n"})
    scenario("the sheet corrections: a catalogue that is empty is not pushed, and nothing is opened",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (not calls(r, "pulls.create"), "a pull request was opened"),
                             (any("catalogue handed over for" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_catalog.md": ""}))
    scenario("the sheet corrections: a catalogue larger than a catalogue is is not pushed",
             lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                             (any("longer than" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_catalog.md": "x" * 1000001}))
    for what, text in (("empty", ""), ("larger than a figures file is", "x" * 1000001), ("not JSON", "not json"),
                       ("an array", "[1]"), ("null", "null")):
        scenario("the sheet corrections: figures that are %s are not pushed, and nothing is opened" % what,
                 lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                                 (not calls(r, "pulls.create"), "a pull request was opened"),
                                 (any("figures file handed over for" in failure for failure in r["failures"]),
                                  "it did not fail")),
                 parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_scores.json": text}))
    for missing in ("sheets_catalog.md", "sheets_scores.json"):
        scenario("the sheet corrections: a template handed over with no %s is not pushed" % missing,
                 lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                                 (any("without the files that go with them" in failure for failure in r["failures"]),
                                  "it did not fail")),
                 parts=empty_parts, sheets=one_change,
                 sheet_files={name: text for name, text in sheet_files.items() if name != missing})
    scenario("the sheet corrections: a branch whose catalogue is the old one is moved, whatever its template",
             lambda r: first((len(pushed(r, sheet_branch)) == 1, "the branch was not moved"),
                             (blob_texts(r) == [corrected, sheet_catalog, sheet_figures], "it pushed another text")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files,
             refs=ours(sheet_branch, corrected, "# Catalogue avant\n"), pulls=[sheet_pull(7)])
    scenario("the sheet corrections: a branch whose figures are the old ones is moved, whatever its template",
             lambda r: first((len(pushed(r, sheet_branch)) == 1, "the branch was not moved"),
                             (blob_texts(r) == [corrected, sheet_catalog, sheet_figures], "it pushed another text")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files,
             refs=ours(sheet_branch, corrected, scores='{\n "entries": {}\n}\n'), pulls=[sheet_pull(7)])
    # The ladder page's data is handed over only when one of its points moved, and pushed with the template then. Like
    # the figures, the step bounds it and asks a JSON object; its content is the generator's, which the check holds.
    ladder_data = '{\n "points": [\n  {"name": "a"}\n ]\n}\n'
    ladder_path = "docs/ladder.json"

    def ladder_env(where_files):
        return dict(removal_env(where_files), LADDER_FILE=where_files + "/removed_ladder.json")

    def tree_paths(result):
        return [[entry["path"] for entry in args["tree"]] for args in calls(result, "git.createTree")]

    scenario("the deletions: the ladder data handed over is pushed with their template, in one tree",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [deleted, removal_catalog, removal_figures, ladder_data], "it pushed another text"),
                 (tree_paths(r) == [files_of_a_commit + [ladder_path]], "the ladder data is not in the commit's tree")),
             parts=empty_parts, files=dict(removal_files, **{"removed_ladder.json": ladder_data}), env_files=ladder_env)
    ready_only = {"ready": {"complete": True, "items": READY_ITEMS}, "to_verify": {"complete": True, "items": []}}
    scenario("a proposal handed ladder data: it is pushed with its template, in one tree",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == addition_texts("ready")[:3] + [ladder_data] + addition_texts("ready")[3:],
                  "it pushed another text"),
                 (tree_paths(r) == [files_of_a_commit + [ladder_path] + files_of_an_addition[3:]],
                  "the ladder data is not in the commit's tree")),
             parts=ready_only, files={"ready_ladder.json": ladder_data})
    scenario("the sheet corrections: the ladder data handed over is pushed with their template, in one tree",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [corrected, sheet_catalog, sheet_figures, ladder_data], "it pushed another text"),
                 (tree_paths(r) == [files_of_a_commit + [ladder_path]], "the ladder data is not in the commit's tree")),
             parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_ladder.json": ladder_data}))
    for what, text in (("empty", ""), ("an array", "[1]")):
        scenario("the deletions: ladder data that is %s is not pushed, and nothing is opened" % what,
                 lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                                 (not calls(r, "pulls.create"), "a pull request was opened"),
                                 (any("ladder data the other job handed over is refused" in failure
                                      for failure in r["failures"]), "it did not fail")),
                 parts=empty_parts, files=dict(removal_files, **{"removed_ladder.json": text}), env_files=ladder_env)
        scenario("a proposal's ladder data that is %s: nothing is pushed for it, the other one is opened" % what,
                 lambda r: first(
                     (not pushed(r, branches["ready"]) and not created(r, branches["ready"]), "it was pushed"),
                     (any("ladder data handed over for" in failure for failure in r["failures"]), "it did not fail"),
                     (len(created(r, branches["to_verify"])) == 1, "the other one was not opened")),
                 files={"ready_ladder.json": text})
        scenario("the sheet corrections: ladder data that is %s is not pushed, and nothing is opened" % what,
                 lambda r: first((not calls(r, "git.createCommit"), "it was pushed"),
                                 (not calls(r, "pulls.create"), "a pull request was opened"),
                                 (any("ladder data handed over for" in failure for failure in r["failures"]),
                                  "it did not fail")),
                 parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_ladder.json": text}))
    scenario("the sheet corrections: the same ones again rewrite nothing",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (not calls(r, "git.createCommit") and not pushed(r, sheet_branch), "a commit was pushed"),
                 (not calls(r, "pulls.update") and not calls(r, "pulls.create"), "a pull request was written")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files, refs=sheet_refs(corrected),
             pulls=[sheet_pull(7)])
    scenario("the sheet corrections: other values move the branch and rewrite the body of the open pull request",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (len(pushed(r, sheet_branch)) == 1 and all(args["force"] for args in calls(r, "git.updateRef")),
                  "the branch was not moved"),
                 (not calls(r, "pulls.create"), "a pull request was opened beside the open one"),
                 (any(args["pull_number"] == 7 and args.get("body") == sheet_body for args in calls(r, "pulls.update")),
                  "the body was not written again")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files, refs=sheet_refs(older),
             pulls=[sheet_pull(7, "an older body")])
    scenario("the sheet corrections: no difference left, every catalogue read: closed with a comment",
             lambda r: first(
                 ([args["pull_number"] for args in calls(r, "pulls.update") if args.get("state") == "closed"] == [7],
                  "it was not closed"),
                 (len(calls(r, "issues.createComment")) == 1, "no comment says why"),
                 (not calls(r, "git.createCommit"), "something was pushed")),
             parts=empty_parts, refs=sheet_refs(corrected), pulls=[sheet_pull(7)])
    for why, state, env in (("a catalogue of a provider that declares a sheet was not read", {"complete": False}, None),
                            ("a difference was left to a person", {"left": 2}, None),
                            ("a provider could not be read", {}, {"DRIFT_STATUS": "2"}),
                            ("the report was not trusted", {}, {"ISSUE_OUTCOME": "failure"})):
        scenario("the sheet corrections: nothing rewritten, but %s: the pull request stays open" % why,
                 lambda r: first((not calls(r, "pulls.update") and not calls(r, "issues.createComment"),
                                  "a pull request was closed or written"),
                                 (not calls(r, "git.createCommit"), "something was pushed")),
                 parts=empty_parts, sheets=state, refs=sheet_refs(corrected), pulls=[sheet_pull(7)], env=env)
    scenario("the sheet corrections: a person's commit with the pull request open: left as it is, with no failure",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (not calls(r, "git.createCommit") and not pushed(r, sheet_branch), "the person's branch was overwritten"),
                 (not calls(r, "pulls.update"), "their pull request was touched")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files, refs=sheet_refs(older, "Somebody"),
             pulls=[sheet_pull(7)])
    scenario("the sheet corrections: a person's commit, nothing left to correct: the pull request is not closed",
             lambda r: first((not calls(r, "issues.createComment") and not calls(r, "pulls.update"), "it was closed")),
             parts=empty_parts, refs=sheet_refs(older, "Somebody"), pulls=[sheet_pull(7)])
    scenario("the sheet corrections: a person's commit with no pull request open: the step fails and pushes nothing",
             lambda r: first(
                 (not calls(r, "git.createCommit") and not pushed(r, sheet_branch), "the person's branch was overwritten"),
                 (any("delete the branch" in failure for failure in r["failures"]), "it did not fail to say so")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files, refs=sheet_refs(older, "Somebody"))
    # The links the daily relinking writes into the router contracts ride in this pull request: the contracts the other job hands over
    # are pushed only when they are main's with nothing but links written in.
    contracts_now = CONTRACTS_FILE.read_text(encoding="utf-8")
    unlinkable = entries_without_a_record(contracts_now)[0]
    linkable = next(match.group(1) for match in re.finditer(r"^  ([a-z0-9-]+):\n(?:    .*\n)+", contracts_now, re.M)
                    if "\n    lmarena:" not in match.group(0) and "no_record" not in match.group(0)
                    and "- model_name: %s\n" % match.group(1) in real)
    linked = contracts_now.replace("\n  %s:\n" % linkable, '\n  %s:\n    lmarena: "Some Model"\n' % linkable, 1)
    link_state = {"complete": True, "changes": 0, "left": 0, "links": 1, "decisions": []}
    link_files = dict(sheet_files, **{"sheets_template.j2": real, "sheets_contracts.yaml": linked})
    scenario("the sheet corrections: links alone, in the contracts, are pushed with the template, its catalogue and its figures",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 (blob_texts(r) == [real, sheet_catalog, sheet_figures, linked], "it pushed another text than the four files"),
                 ([[entry["path"] for entry in args["tree"]] for args in calls(r, "git.createTree")] == [files_of_a_commit + [CONTRACTS_PATH]],
                  "the commit does not hold the contracts beside the other three"),
                 ([args["draft"] for args in created(r, sheet_branch)] == [False], "it was not opened ready for review")),
             parts=empty_parts, sheets=link_state, sheet_files=link_files)
    for why, text, needle in (
            ("a line of the contracts changed", linked.replace("index_version: 5", "index_version: 6", 1), "is neither a line of the base"),
            ("the last line of the contracts removed", "\n".join(linked.rstrip("\n").split("\n")[:-1]) + "\n", "is neither a line of the base"),
            ("the end of the contracts cut short", linked.rstrip("\n").rsplit("\n", 1)[0], "of the contracts is changed, moved or missing"),
            ("a line of the contracts removed", linked.replace("status: validated\n", "", 1), "is neither a line of the base"),
            ("a link with a brace in its name", linked.replace('"Some Model"', '"Some {{ Model"', 1), "is neither a line of the base"),
            ("a link in a row that says why no record describes it",
             contracts_now.replace("\n  %s:\n" % unlinkable, '\n  %s:\n    lmarena: "Some Model"\n' % unlinkable, 1),
             "says why no record describes it"),
            ("nothing but the contracts of main", contracts_now, "writes no link")):
        scenario("the sheet corrections: contracts with %s are not pushed" % why,
                 lambda r, needle=needle: first(
                     (not calls(r, "git.createCommit") and not created(r, sheet_branch), "it was pushed"),
                     (any("nothing is pushed" in failure and needle in failure for failure in r["failures"]),
                      "it did not fail for the right reason: %s" % r["failures"][:1])),
                 parts=empty_parts, sheets=link_state, sheet_files=dict(link_files, **{"sheets_contracts.yaml": text}))
    # The doubtful links: one comment each on the issue of the votes, written with GITHUB_TOKEN by the step from an entry, a kind and a
    # name it has checked, which a person reacts to. An issue, since the pull request of the sheets merges itself before a vote is read.
    doubt = {"id": "gemma-4-26b-vercel~lmarena~gemma426ba4b", "entry": "gemma-4-26b-vercel", "key": "lmarena", "name": "Gemma 4 26B A4B"}
    doubt_item = dict(doubt, provider="link")
    doubt_state = dict(link_state, decisions=[doubt])
    doubt_comment = comment_js("link", doubt["id"], True, doubt_item)
    votes_title, votes_marker = job_env["VOTES_ISSUE_TITLE"], job_env["VOTES_ISSUE_MARKER"]
    votes_text = votes_body({"VOTES_ISSUE_MARKER": votes_marker})
    token = "token:votes-token"

    def votes_issue(number=60, text=votes_text, login="github-actions[bot]", state="open", title=votes_title, pull=False):
        issue = {"number": number, "title": title, "body": text, "state": state, "user": {"login": login}}
        return dict(issue, pull_request={"url": "made-up"}) if pull else issue

    def doubt_posted(number=400, issue=60):
        return dict(posted("link", doubt["id"], number=number, text=doubt_comment), issue=issue)

    def through(result, name, via=token):
        return [call["args"] for call in result["calls"] if call["name"] == name and call["via"] == via]

    def opened(result):
        return [issue for issue in result["issues"] if issue["title"] == votes_title]

    scenario("the doubtful links: the first opens the issue of the votes with GITHUB_TOKEN, assigned, and gets its comment there, signed",
             lambda r: first(
                 (not r["failures"], "it failed: %s" % r["failures"][:1]),
                 ([args["token"] for args in calls(r, "getOctokit")] == ["votes-token"], "the issue is not written with GITHUB_TOKEN"),
                 ([(args["title"], args["body"], args.get("assignees")) for args in through(r, "issues.create")]
                  == [(votes_title, votes_text, ["tigerblue77"])], "the issue was not opened as the step writes it, assigned"),
                 (votes_text.startswith(votes_marker + "\n") and votes_text.endswith("\n<!--\n") and "supervised by @tigerblue77" in votes_text
                  and "L'entrée reste dans la liste" in votes_text, "the issue's text does not start with its marker, is not signed, or does not "
                                                                    "say that the entry stays"),
                 ([args["body"] for args in through(r, "issues.createDecisionComment")] == [doubt_comment], "the comment is not the one written for the link"),
                 ([args["issue_number"] for args in through(r, "issues.createDecisionComment")] == [issue["number"] for issue in opened(r)],
                  "the comment was not posted on the issue"),
                 (not through(r, "issues.createDecisionComment", "step"), "a comment was posted with the token of the pull requests"),
                 ("<!-- LiteLLM-model-drift-decision: link/%s -->\n" % doubt["id"] in doubt_comment and "Gemma 4 26B A4B" in doubt_comment
                  and "cette issue" in doubt_comment and "supervised by @tigerblue77" in doubt_comment and doubt_comment.endswith("\n<!--\n"),
                  "the comment does not name the link, its issue, or is not signed")),
             parts=empty_parts, sheets=doubt_state, sheet_files=link_files)
    scenario("the doubtful links: their issue is kept when the sheets have nothing to push",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             (len(through(r, "issues.create")) == 1 and len(through(r, "issues.createDecisionComment")) == 1, "the vote was not put up"),
                             (not calls(r, "git.createCommit"), "something was pushed")),
             parts=empty_parts, sheets=dict(doubt_state, links=0))
    scenario("the doubtful links: one that already has its comment on the open issue gets none, and nothing is rewritten",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             (not calls(r, "issues.createDecisionComment") and not calls(r, "issues.updateComment"), "a comment was written again"),
                             (not calls(r, "issues.create") and not calls(r, "issues.update"), "the issue was opened or rewritten")),
             parts=empty_parts, sheets=doubt_state, sheet_files=link_files, refs=sheet_refs(real), pulls=[sheet_pull(7)],
             issues=[votes_issue()], comments=[doubt_posted()])
    scenario("the doubtful links: an issue of the votes whose text is not the step's own is rewritten, and kept",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             ([(args["issue_number"], args["body"]) for args in through(r, "issues.update")] == [(60, votes_text)],
                              "the issue was not rewritten"),
                             (not calls(r, "issues.create"), "another issue was opened")),
             parts=empty_parts, sheets=doubt_state, sheet_files=link_files, issues=[votes_issue(text=votes_marker + "\n\nold\n")],
             comments=[doubt_posted()])
    scenario("the doubtful links: the comment of one no longer doubtful is deleted, and the issue closed when none is left",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             ([args["comment_id"] for args in through(r, "issues.deleteComment")] == [400], "the comment was not deleted"),
                             ([(args["issue_number"], args.get("state"), args.get("state_reason")) for args in through(r, "issues.update")]
                              == [(60, "closed", "completed")], "the issue was not closed"),
                             (not calls(r, "issues.createDecisionComment") and not calls(r, "issues.create"), "something was posted")),
             parts=empty_parts, sheets=link_state, sheet_files=link_files, refs=sheet_refs(real), pulls=[sheet_pull(7)],
             issues=[votes_issue()], comments=[doubt_posted()])
    scenario("the doubtful links: a comment of the pull request to verify is never deleted from the issue's side",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             ([args["comment_id"] for args in through(r, "issues.deleteComment")] == [400], "the wrong comments were deleted")),
             parts=empty_parts, sheets=link_state, sheet_files=link_files, issues=[votes_issue()],
             comments=[doubt_posted(), dict(posted(TO_VERIFY[0]["provider"], TO_VERIFY[0]["id"], number=401), issue=8)])
    scenario("the doubtful links: a run that did not read every source of a match leaves the issue and its comments as they are",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             (not [call for call in r["calls"] if call["via"] == token] and not calls(r, "getOctokit"), "the issue was touched")),
             parts=empty_parts, sheets=dict(link_state, relinked=False), sheet_files=link_files, issues=[votes_issue()], comments=[doubt_posted()])
    scenario("the doubtful links: an issue of the votes that cannot be kept fails the step, and the sheets are pushed all the same",
             lambda r: first((any("the issue of the doubtful links" in failure for failure in r["failures"]), "the step did not fail over it"),
                             (len(created(r, sheet_branch)) == 1, "the pull request of the sheets was not opened")),
             parts=empty_parts, sheets=doubt_state, sheet_files=link_files, broken="issues")
    scenario("the doubtful links: none and no issue open: nothing is opened",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             (not calls(r, "issues.create") and not calls(r, "issues.update"), "an issue was opened or changed")),
             parts=empty_parts, sheets=link_state, sheet_files=link_files)
    scenario("the doubtful links: an issue somebody else opened, of another title, closed, or a pull request, is not the issue of the votes",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             (len(through(r, "issues.create")) == 1, "the vote was put on an issue that is not the step's"),
                             (not calls(r, "issues.update"), "an issue that is not the step's was changed")),
             parts=empty_parts, sheets=doubt_state, sheet_files=link_files,
             issues=[votes_issue(login="mallory"), votes_issue(61, title="Autre chose"), votes_issue(62, state="closed"),
                     votes_issue(63, text="hello\n" + votes_text), votes_issue(64, pull=True)],
             comments=[doubt_posted(issue=60), doubt_posted(401, 61), doubt_posted(402, 62), doubt_posted(403, 63),
                       doubt_posted(404, 64)])
    scenario("the doubtful links: of two issues of the votes, the oldest is kept",
             lambda r: first((not r["failures"], "it failed: %s" % r["failures"][:1]),
                             (not calls(r, "issues.createDecisionComment"), "a comment was posted over the one of the oldest issue")),
             parts=empty_parts, sheets=doubt_state, sheet_files=link_files, issues=[votes_issue(70), votes_issue(60)],
             comments=[doubt_posted(issue=60)])
    for why, bad in (("an id that is not its entry, kind and name", dict(doubt, id="gemma-4-26b-vercel~lmarena~other")),
                     ("a name with a backtick", dict(doubt, name="Gemma `4`", id="gemma-4-26b-vercel~lmarena~gemma4")),
                     ("a kind that is none", dict(doubt, key="evil", id="gemma-4-26b-vercel~evil~gemma426ba4b")),
                     ("more than forty of them", [dict(doubt, name="Model %d" % number, id="gemma-4-26b-vercel~lmarena~model%d" % number)
                                                   for number in range(41)]),
                     ("something that is no list", 5), ("an entry that is no name", dict(doubt, entry="Gemma 4")),
                     ("a field more", dict(doubt, extra="x"))):
        scenario("the sheet corrections: a doubtful link with %s is refused whole" % why,
                 lambda r: first((not calls(r, "git.createCommit") and not calls(r, "issues.createDecisionComment"), "something was written"),
                                 (any("not of the expected shape" in failure for failure in r["failures"]), "it did not fail for the right reason")),
                 parts=empty_parts, sheets=dict(link_state, decisions=[bad] if isinstance(bad, dict) else bad), sheet_files=link_files)
    scenario("the sheet corrections: links announced and no contracts handed over: nothing is pushed",
             lambda r: first((not calls(r, "git.createCommit"), "something was pushed"),
                             (any("without the files that go with them" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, sheets=link_state, sheet_files={name: text for name, text in link_files.items()
                                                                if name != "sheets_contracts.yaml"})
    for shape, state in (("a coverage that is no boolean", {"complete": "yes"}),
                         ("a count that is negative", {"changes": -1}),
                         ("a count of links that is negative", {"links": -1}),
                         ("a relinking that is no boolean", {"relinked": "yes"}),
                         ("a count that is no number", {"left": "2"}),
                         ("a date that is no date", {"date": "yesterday"}),
                         ("a status of nothing at all", None)):
        scenario("the sheet corrections: sheets of another shape (%s) are refused" % shape,
                 lambda r: first((any("not of the expected shape" in failure or "no sheets this step can read" in failure
                                      for failure in r["failures"]), "it did not fail"),
                                 (not calls(r, "git.createCommit") and not calls(r, "pulls.update"), "something was done")),
                 parts=empty_parts, sheets=False if state is None else state, sheet_files=sheet_files)
    scenario("the sheet corrections: a status the step does not know: nothing is done for them",
             lambda r: first((not calls(r, "git.createCommit") and not calls(r, "pulls.update"), "something was done"),
                             (any("does not know" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files, env={"DRIFT_STATUS": "9"})
    scenario("the sheet corrections: files missing from what the other job handed over: nothing is pushed",
             lambda r: first((not calls(r, "git.createCommit"), "something was pushed"),
                             (any("without the files that go with them" in failure for failure in r["failures"]),
                              "it did not fail")),
             parts=empty_parts, sheets=one_change)
    scenario("the sheet corrections: a body longer than GitHub accepts is not pushed",
             lambda r: first((not calls(r, "git.createCommit"), "something was pushed"),
                             (any("longer than GitHub accepts" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, sheets=one_change, sheet_files=dict(sheet_files, **{"sheets_body.md": "x" * 65001}))
    scenario("the sheet corrections: a commit of the other job that is not on main: nothing is pushed",
             lambda r: first((not calls(r, "git.createCommit"), "a commit was made"),
                             (any("is not on main" in failure for failure in r["failures"]), "it did not fail")),
             parts=empty_parts, sheets=one_change, sheet_files=sheet_files, ancestry="diverged")
    scenario("the sheet corrections fail, and the additions are still done",
             lambda r: first(
                 (any("the pull request of sheet corrections" in failure for failure in r["failures"]), "the failure is not said"),
                 (len(created(r, branches["ready"])) == 1 and len(created(r, branches["to_verify"])) == 1,
                  "the additions were not opened")),
             broken=sheet_branch)
    scenario("a commit of the other job that is not on main: nothing is pushed",
             lambda r: first((not calls(r, "git.createCommit"), "a commit was made"),
                             (any("is not on main" in failure for failure in r["failures"]), "it did not fail")),
             ancestry="diverged")
    return out


def judge_step(cases, results):
    wrong = []
    for (name, _scenario, check), got in zip(cases, results):
        if got["crashed"]:
            wrong.append((name, "the script threw: %s" % got["crashed"].splitlines()[0]))
            continue
        why = check(got)
        if why:
            wrong.append((name, why))
    return wrong


# The tables of the workflow that name the providers, and how to read the names off each: a provider the
# script reads and a table lacks only fails on the day it is needed, an unreadable catalogue or an addition.
PROVIDER_TABLES = {
    "issue": (r"const PROVIDERS = \{(.*?)\};", r"\b([a-z]+):\s*'"),
    "additions": (r"const ADDITION_PROVIDERS = \{(.*?)\n\};", r"^\s+([a-z]+): \{"),
}


def table_problem(script, which, drift):
    """Why the table of "which" ("issue" or "additions") in the step's "script" does not name exactly the
    providers the drift script reads, or None."""
    block, name = PROVIDER_TABLES[which]
    found = re.search(block, script, re.S)
    if not found:
        return "the table of providers of the %s step is not where this reads it" % which
    named = re.findall(name, found.group(1), re.M)
    if sorted(named) != sorted(drift.PROVIDER_NAMES):
        return "the %s step names %s, and the drift script reads %s" % (
            which, ", ".join(sorted(named)), ", ".join(sorted(drift.PROVIDER_NAMES)))
    return None


SPECIALISED_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const b = new Function(input.builder + '\nreturn { ADDITION_SPECIALISED, ADDITION_SPECIALISED_REASON, ADDITION_NAMED_REASON, '
  + 'ADDITION_SPECIALISED_VERIFIED_REASON, ADDITION_NAMED_VERIFIED_REASON };')();
process.stdout.write(JSON.stringify({ kinds: b.ADDITION_SPECIALISED, routing: b.ADDITION_SPECIALISED_REASON, compose: b.ADDITION_NAMED_REASON,
  routingKept: b.ADDITION_SPECIALISED_VERIFIED_REASON(input.day), composeKept: b.ADDITION_NAMED_VERIFIED_REASON(input.day) }));
"""


def specialised_problem(builder, drift):
    """Why the builder's kinds of specialised model, in English and in French, and the reasons of their rows are not the
    drift script's, or None: a kind of one side only is a model the other cannot write, or writes in other words."""
    day = "2026-01-02"
    found = node(SPECIALISED_HARNESS, {"builder": builder, "day": day})
    wanted = {key: {"en": drift.SPECIALISED_KINDS[key], "fr": french} for key, french in drift.SPECIALISED_USAGES.items()}
    if set(drift.SPECIALISED_KINDS) != set(drift.SPECIALISED_USAGES):
        return "the drift script's SPECIALISED_KINDS and SPECIALISED_USAGES name other kinds"
    if found["kinds"] != wanted:
        return "the builder's ADDITION_SPECIALISED is not the drift script's SPECIALISED_KINDS and SPECIALISED_USAGES"
    if found["routing"] != drift.ROUTING_SPECIALISED_REASON or found["compose"] != drift.NAMED_REASON:
        return "the builder's reasons of a specialised entry's rows are not the drift script's"
    if found["routingKept"] != drift.ROUTING_SPECIALISED_VERIFIED_REASON % day or found["composeKept"] != drift.NAMED_VERIFIED_REASON % day:
        return "the builder's reasons of the rows of a specialised entry a person kept are not the drift script's"
    return None


@functools.lru_cache(maxsize=None)
def additions_cases():
    real = TEMPLATE.read_text(encoding="utf-8")
    drift = drift_module()
    entries_to_model_on(real, drift)
    return real, drift, builder_scenarios(real, drift)


def play_builder(builder, cases):
    routing, compose = companion_bases()
    payload = {"builder": builder, "guards": str(ROOT / SHARED_GUARDS), "routing": routing, "compose": compose,
               "cases": [{"base": base, "date": date, "kind": kind, "items": items}
                         for _, base, date, kind, items, _ in cases]}
    results = node(BUILDER_HARNESS, payload)
    if len(results) != len(cases):
        raise SystemExit("node answered %d builder scenario(s) out of %d." % (len(results), len(cases)))
    return results


def play_step(script, real, cases):
    routing, compose = companion_bases()
    payload = {"script": script, "base": BASE_SHA, "baseText": real,
               "baseFiles": {ROUTING_PATH: routing, ".github/scripts/check_compose_template.py": compose,
                             CONTRACTS_PATH: CONTRACTS_FILE.read_text(encoding="utf-8")},
               "scenarios": [scenario for _, scenario, _ in cases]}
    results = node(STEP_HARNESS, payload)
    if len(results) != len(cases):
        raise SystemExit("node answered %d step scenario(s) out of %d." % (len(results), len(cases)))
    return results


def additions_wrong(script=None, builder=None):
    """[(name, why)] of every addition scenario that went wrong, for the step's script and builder as they
    are, or as given."""
    real, drift, cases = additions_cases()
    if builder is None:
        builder = load_builder()
    if script is None:
        script = step_document()[1]["with"]["script"]
    wrong = judge_builder(cases, play_builder(builder, cases), drift)
    problem = table_problem(script, "additions", drift)
    if problem:
        wrong.append(("the providers of the additions are the ones the script reads", problem))
    problem = specialised_problem(builder, drift)
    if problem:
        wrong.append(("the kinds of specialised model are the ones the script writes", problem))
    steps = shared_step_scenarios()
    wrong += judge_step(steps, play_step(script, real, steps))
    return wrong, len(cases)


def additions_break_wrong(broken, unbroken_builder):
    """[(name, why)] of what some addition scenario finds wrong in the step's script "broken" by one change, or [] when
    none does. The builder is played only when the change reaches it, since an unchanged builder answers as it does
    unbroken, and the step only when nothing was found before it, since one notice settles a break."""
    real, drift, cases = additions_cases()
    builder = broken.split(BUILDER_BEGIN, 1)[1].split(BUILDER_END, 1)[0]
    wrong = []
    problem = table_problem(broken, "additions", drift)
    if problem:
        wrong.append(("the providers of the additions are the ones the script reads", problem))
    if builder != unbroken_builder:
        wrong += judge_builder(cases, play_builder(builder, cases), drift)
        problem = specialised_problem(builder, drift)
        if problem:
            wrong.append(("the kinds of specialised model are the ones the script writes", problem))
    if wrong:
        return wrong
    steps = shared_step_scenarios()
    return judge_step(steps, play_step(broken, real, steps))


@functools.lru_cache(maxsize=None)
def shared_step_scenarios():
    """The step scenarios, built once for every break: they depend on the real template and the drift script alone,
    and the step only reads their files, so one folder serves every break, kept until the check exits."""
    real, drift, _ = additions_cases()
    folder = tempfile.mkdtemp(prefix="drift-step-scenarios-")
    atexit.register(shutil.rmtree, folder, ignore_errors=True)
    return step_scenarios(real, drift, folder)


# Breaks of the builder and of the step, one at a time: (what stops being done, text, replacement).
ADDITION_MUTATIONS = [
    ("refuse a specialised model in the ready pull request unless a person kept it",
     "|| ((kind === 'ready') !== Object.hasOwn(item, 'verified') && !(kind === 'ready' && Object.hasOwn(ADDITION_SPECIALISED_ROUTERS, item.specialised))) ||",
     "||"),
    ("make a role-play model its provider's catalogue tags wait for a person in the ready pull request",
     "&& !(kind === 'ready' && Object.hasOwn(ADDITION_SPECIALISED_ROUTERS, item.specialised))) ||", ") ||"),
    ("write the note of a person's decision alone above a specialised model a person kept",
     "if (Object.hasOwn(item, 'specialised') && !Object.hasOwn(item, 'verified') && !(kind === 'ready' && heldGroup !== null)) note =",
     "if (Object.hasOwn(item, 'specialised') && !(kind === 'ready' && heldGroup !== null)) note ="),
    ("write the plain free-tier note above a ready role-play model, not the one that says its kind is a guess",
     "!Object.hasOwn(item, 'verified') && !(kind === 'ready' && heldGroup !== null)) note =", "!Object.hasOwn(item, 'verified')) note ="),
    ("say in the rows of a specialised model a person kept that a person confirmed it", "Raison: `${ADDITION_SPECIALISED[specialised].fr}, ${ADDITION_SPECIALISED_VERIFIED_REASON(kept)}`",
     "Raison: `${ADDITION_SPECIALISED[specialised].fr}, ${ADDITION_SPECIALISED_REASON}`"),
    ("say in LITELLM_CALLED_BY_NAME that a person kept a specialised model", "kept === null ? ADDITION_NAMED_REASON : ADDITION_NAMED_VERIFIED_REASON(kept)",
     "ADDITION_NAMED_REASON"),
    ("refuse a specialised model that follows a commented-out entry",
     "if (Object.hasOwn(item, 'specialised') && anchor.commented) return", "if (false) return"),
    ("say in the comment of a specialised entry what it is and that it is called by name",
     "if (Object.hasOwn(item, 'specialised') && !Object.hasOwn(item, 'verified') && !(kind === 'ready' && heldGroup !== null)) note = ",
     "if (false) note = "),
    ("give a specialised entry no slot, and declare it called by name instead", "if (Object.hasOwn(item, 'specialised') && heldGroup === null) named.push(",
     "if (false) named.push("),
    ("write a role-play model in the group of the router of Fiction", "spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')", "spec.group ?? (usage ? usage.group : 'LLM')"),
    ("model a role-play model on the last active entry of the group of Fiction", "entry.group === heldGroup && !entry.commented",
     "entry.group !== heldGroup && !entry.commented"),
    ("give a role-play model the slot of the router of Fiction", "const router = heldRouter ?? slotRouter(", "const router = slotRouter("),
    ("write a specialised entry's row of the entries called by name", "if (named.length > 0) {", "if (false) {"),
    ("declare a specialised entry in LITELLM_CALLED_BY_NAME", "'LITELLM_CALLED_BY_NAME = {', named.map(", "'LITELLM_CALLED_BY_NAME = {', [].map("),
    ("complete the row of the head table for the first member of a provider", "lines[row.line] = `${row.lead}", "if (false) lines[row.line] = `${row.lead}"),
    ("end the row with the first member that needs no key", "if (key === null) {", "if (key === null) { if (key === null) continue;"),
    ("write one term for a provider, not one for each of its members", "if (present.has(key)) continue;", ""),
    ("leave a row that ends in a model as it is", "if (!row.chain.endsWith('false')) continue;", ""),
    ("write a term under the key of its own provider", "fresh += `'${name}' if has.${key} else `;", "fresh += `'${name}' if has.Gemini else `;"),
    ("refuse a head table that cannot be read where a row has to be completed", "if (unreadable || rows.size === 0) return { problem", "if (false) return { problem"),
    ("refuse a head table with no row for the router", "if (!rows.has(router)) return { problem: `the head table of the template has no row for ${router}` };",
     "if (!rows.has(router)) continue;"),
    ("write the members of a router that has other providers under their key",
     " && ADDITION_ROUTERS[router].members === undefined && router !== 'paid')) return [`        - ${name}`];", " && router !== 'paid')) return [`        - ${name}`];"),
    ("refuse a sheet that is no sheet", "if (Object.hasOwn(item, 'sheet') && !sheetFits(item.sheet)) return", "if (false) return"),
    ("refuse a sheet's count of thirteen digits", "sheet[field] <= 999999999999", "true"),
    ("refuse a sheet's count of zero", "sheet[field] >= 1 &&", ""),
    ("refuse an image flag that is no flag", "typeof sheet[field] === 'boolean'", "true"),
    ("refuse a field no sheet has", "ADDITION_SHEET_FIELDS.includes(field) &&", ""),
    ("refuse an empty sheet", "Object.keys(sheet).length > 0 &&", ""),
    ("refuse a sheet on a typed item", "(Object.hasOwn(item, 'sheet') && Object.hasOwn(item, 'usage'))", "false"),
    ("write the sheet a catalogue states", "if (Object.hasOwn(item, 'sheet') && Object.hasOwn(item.sheet, field)) block.push",
     "if (false) block.push"),
    ("write a Live API model in the mode of a session", "realtime: { mode: 'realtime', group: 'LLM' },", ""),
    ("write the row of a slot in its router's table", "if (members.length === 0) continue;", "continue;"),
    ("number a row after the last of its table", "Number(last) + 1", "Number(last)"),
    ("say a row's level is not set", "const ADDITION_LEVEL = 'non fixé : à compléter';", "const ADDITION_LEVEL = 'à compléter';"),
    ("write the rows of the routers kept apart", "const ADDITION_TABLE_ROUTERS = ['flash-lite', 'flash-lite-private', 'fiction', 'paid'];",
     "const ADDITION_TABLE_ROUTERS = ['flash-lite', 'flash-lite-private'];"),
    ("write the rows of a private twin", "const ADDITION_TABLE_ROUTERS = ['flash-lite', 'flash-lite-private', 'fiction', 'paid'];",
     "const ADDITION_TABLE_ROUTERS = ['flash-lite', 'fiction', 'paid'];"),
    ("give a \"Private-Data\" entry a slot in the private twin of its router",
     "if (twin !== undefined && spec.data === 'Private-Data' && cascadeTail(lines, twin) !== null) {", "if (false) {"),
    ("give an entry of another data group no slot in a private twin",
     "if (twin !== undefined && spec.data === 'Private-Data' && cascadeTail(lines, twin) !== null) {",
     "if (twin !== undefined && cascadeTail(lines, twin) !== null) {"),
    ("write the slot of a private twin under the condition of the router's",
     "slots.set(twin, (slots.get(twin) ?? []).concat(slotLines(provider, router, name)));",
     "slots.set(twin, (slots.get(twin) ?? []).concat([`        - ${name}`]));"),
    ("declare a member of a text cascade whose catalogue states no window", "slotted.filter((each) => each.windowless)",
     "[].filter((each) => each.windowless)"),
    ("declare none whose catalogue states one",
     "!(Object.hasOwn(item, 'sheet') && Object.hasOwn(item.sheet, 'max_input_tokens'))", "true"),
    ("refuse an id spelt otherwise", "!ADDITION_ID.test(id)", "false"),
    ("anchor the id at its end", "[A-Za-z0-9]$/;\n", "[A-Za-z0-9]/;\n"),
    ("refuse two colons in an id", "(?!.*(?:::|\\/\\/))", "(?!.*(?:\\/\\/))"),
    ("refuse a name spelt otherwise", "!ADDITION_NAME.test(name)", "false"),
    ("cap the length of a name", "name.length > 80 ||", ""),
    ("refuse a name that is a word of the template", "words.has(name) ||", ""),
    ("refuse two items of one name", "|| names.has(name)", ""),
    ("refuse a provider this does not read", "!Object.hasOwn(ADDITION_PROVIDERS, provider)",
     "!(provider in ADDITION_PROVIDERS)"),
    ("keep a ready addition to a provider whose API states its free tier or whose row says it is paid",
     "if (kind === 'ready' && spec.free === undefined && !Object.hasOwn(item, 'paid') && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'verified') && !Object.hasOwn(item, 'dropped') && !Object.hasOwn(item, 'replaces'))",
     "if (false)"),
    ("keep a ready addition active",
     "if (kind === 'ready' && anchor.commented && !Object.hasOwn(item, 'paid') && !Object.hasOwn(item, 'uncallable'))", "if (false)"),
    ("keep an uncallable addition commented out",
     "const lead = anchor.commented || Object.hasOwn(item, 'uncallable') || Object.hasOwn(item, 'paid') ? '  # ' : '  ';",
     "const lead = anchor.commented || Object.hasOwn(item, 'paid') ? '  # ' : '  ';"),
    ("keep a paid addition commented out",
     "const lead = anchor.commented || Object.hasOwn(item, 'uncallable') || Object.hasOwn(item, 'paid') ? '  # ' : '  ';",
     "const lead = anchor.commented || Object.hasOwn(item, 'uncallable') ? '  # ' : '  ';"),
    ("keep an uncallable addition out of every cascade",
     "if (!anchor.commented && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'paid')) {",
     "if (!anchor.commented && !Object.hasOwn(item, 'paid')) {"),
    ("keep a paid addition out of every cascade",
     "if (!anchor.commented && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'paid')) {",
     "if (!anchor.commented && !Object.hasOwn(item, 'uncallable')) {"),
    ("keep an uncallable addition to the ready pull request", "(kind !== 'ready' || !Object.keys(item).every(", "(false || !Object.keys(item).every("),
    ("keep an uncallable addition to its usage and its reason", "!Object.keys(item).every((key) => ['id', 'name', 'provider', 'usage', 'uncallable'].includes(key))", "false"),
    ("refuse an uncallable reason that is no plain line", "!(typeof item.uncallable === 'string' && ADDITION_PAID.test(item.uncallable))", "false"),
    ("refuse the re-activation of an entry this run did not write", "!ADDITION_UNCALLABLE_NOTE.test(lines[old.start - 1])", "false"),
    ("take the re-activated entry out of the file", "if (!deleted.has(index)) out.push(rowLines[index]);", "out.push(rowLines[index]);"),
    ("refuse a re-activation of a kind the run does not know", "(ADDITION_REACTIVATED_KEYS.get(item.reactivate) ?? [])", "(ADDITION_REACTIVATED_KEYS.get(item.reactivate) ?? ADDITION_ITEM_KEYS)"),
    ("keep a re-activated model to the ready pull request", "?? []).includes(key)) || kind !== 'ready')", "?? []).includes(key)))"),
    ("keep a re-activated model to its usage",
     "!Object.keys(item).every((key) => (ADDITION_REACTIVATED_KEYS.get(item.reactivate) ?? []).includes(key))", "false"),
    ("keep an older version written again to its sheet and its mark", "[ADDITION_REPLACED, ['id', 'name', 'provider', 'reactivate', 'sheet', 'unmeasured']]",
     "[ADDITION_REPLACED, ADDITION_ITEM_KEYS]"),
    ("keep a comment pointed elsewhere to the ready pull request", "(kind !== 'ready' || Object.keys(item).length !== 4 ||", "(Object.keys(item).length !== 4 ||"),
    ("keep a comment pointed elsewhere to the version it names", "(kind !== 'ready' || Object.keys(item).length !== 4 ||", "(kind !== 'ready' ||"),
    ("refuse a version that is no text", "typeof item.repoint !== 'string' ||", ""),
    ("refuse a version that is no name", "|| !ADDITION_NAME.test(item.repoint)", ""),
    ("follow the comment of a chat model alone", "old.fields.mode === undefined ? additionReplacedComment(lines, entries, old) : null", "additionReplacedComment(lines, entries, old)"),
    ("refuse a comment whose version is still in the template", "else if (first === null) return", "else if (false) return"),
    ("take the whole comment of an older version out with its entry", "for (let at = first - 1; at <= old.end; at++) deleted.add(at);",
     "for (let at = old.start - 2; at <= old.end; at++) deleted.add(at);"),
    ("take the blank line above that comment out", "for (let at = first - 1; at <= old.end; at++) deleted.add(at);",
     "for (let at = first; at <= old.end; at++) deleted.add(at);"),
    ("keep the comments pointed elsewhere to the providers whose catalogue states what is compared",
     "if (!Object.hasOwn(ADDITION_REPLACEMENT_CATALOGUES, provider)) return", "if (false) return"),
    ("point a comment at an active entry alone", "!entry.commented && entry.name === item.repoint", "entry.name === item.repoint"),
    ("point a comment at an entry of the template alone", "entry.name === item.repoint &&", ""),
    ("point a comment at a chat model alone", "entry.name === item.repoint && entry.fields.mode === undefined &&", "entry.name === item.repoint &&"),
    ("point a comment at an entry of its provider alone", "&& providerOf(entry.fields.model, entry.fields.api_base) === provider)) return", ")) return"),
    ("take the old comment out", "for (let at = first; at < old.start; at++) deleted.add(at);", "deleted.add(first);"),
    ("write the comment of the version named now", "rewritten.set(first, additionRepointedNote(provider, item.repoint, date));", ""),
    ("write the day on that comment", "additionRepointedNote(provider, item.repoint, date)", "additionRepointedNote(provider, item.repoint, '2026-01-01')"),
    ("take the name of an entry whose comment it writes", "names.add(name);\n        continue;", "continue;"),
    ("follow a comment of its own alone, with nothing after its entry", "if (entry.last !== entry.end ||", "if ("),
    ("follow a comment after a blank line alone", "|| lines[first - 1] !== '') return null;", ") return null;"),
    ("leave a comment whose version is an entry of the template, however it is spelt", "|| others.has(replaced[0]) ||", "||"),
    ("follow the comment of an older version alone", "!ADDITION_REPLACED_OPENING.test(prose) ||", ""),
    ("read how that comment opens", "/^Served, but not routed to: an older (?:version|snapshot) of /", "/an older (?:version|snapshot) of /"),
    ("leave a comment that sets a model aside", "|| prose.includes('drift-ignore')", ""),
    ("follow a comment that names one version alone", "|| replaced.length !== 1 ||", "|| replaced.length === 0 ||"),
    ("leave a comment that names its own entry", "|| replaced[0] === entry.name", ""),
    ("leave a comment above one of two entries of a name", "|| others.has(entry.name)", ""),
    ("leave a comment that names another entry", "(prose.match(/[A-Za-z0-9_.-]+/g) ?? []).some((word) => others.has(word.replace(/^\\.+|\\.+$/g, '')))", "false"),
    ("keep a re-activation to the model of its entry", "entry.commented && entry.name === name && entry.fields.model === prefix + id &&",
     "entry.commented && entry.name === name &&"),
    ("keep a re-activation to the provider of its entry", "&& providerOf(entry.fields.model, entry.fields.api_base) === provider) ?? null", ") ?? null"),
    ("write the reason of an uncallable model in the comment above its entry", "if (Object.hasOwn(item, 'uncallable')) note =", "if (false) note ="),
    ("keep a paid addition to the ready pull request", "if (Object.hasOwn(item, 'paid') && kind !== 'ready')", "if (false)"),
    ("refuse a paid reason that is no plain line", "!(typeof item.paid === 'string' && ADDITION_PAID.test(item.paid))", "false"),
    ("refuse a paid reason with a brace in it", "(?!.*[{}])", ""),
    ("refuse a paid reason of over a thousand characters", "{0,998}", "{0,99998}"),
    ("write the reason of a paid model in the comment above its entry", "if (Object.hasOwn(item, 'paid')) note =", "if (false) note ="),
    ("ask an id of such a provider for its suffix, where it has one", "spec.freeSuffix !== undefined && !id.endsWith(spec.freeSuffix)", "false"),
    ("refuse an item with a key more", "!Object.keys(item).every((key) => ADDITION_ITEM_KEYS.includes(key))", "false"),
    ("refuse an item with a key less", "!['id', 'name', 'provider'].every((key) => Object.hasOwn(item, key))", "false"),
    ("refuse limits that are no limits", "if (Object.hasOwn(item, 'limits') && !limitsFit(item.limits)) return", "if (false) return"),
    ("refuse a limit of thirteen digits", "limits[field] <= 999999999999", "true"),
    ("refuse a limit of zero", "limits[field] >= 1 &&", ""),
    ("refuse a limit that is no whole number", "Number.isInteger(limits[field]) &&", ""),
    ("refuse a field no page states", "ADDITION_LIMIT_FIELDS.includes(field) &&", ""),
    ("refuse empty limits", "Object.keys(limits).length > 0 &&", ""),
    ("write the limits a page states", "if (Object.hasOwn(item, 'limits') && Object.hasOwn(item.limits, field)) block.push", "if (false) block.push"),
    ("keep the mark of a model no ranking measures to the ready pull request", "(item.unmeasured !== true || kind !== 'ready')",
     "(item.unmeasured !== true)"),
    ("refuse a mark that is not true", "(item.unmeasured !== true || kind !== 'ready')", "(kind !== 'ready')"),
    ("say a ready model's row is read, with no level set", "Object.assign(cells, ADDITION_READY_CELLS);", ""),
    ("say a model no ranking measures is not measured",
     "if (unmeasured) Object.assign(cells, { Indice: ADDITION_UNMEASURED, Délai: ADDITION_UNMEASURED, Raison: ADDITION_UNMEASURED_REASON });", ""),
    ("refuse a usage the template has no mode for", "!Object.hasOwn(ADDITION_USAGES, item.usage)", "false"),
    ("write the mode of a typed entry", "if (usage) block.push(`${lead}    mode: ${usage.mode}`);", ""),
    ("write a typed entry in the group of its usage", "spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')", "spec.group ?? 'LLM'"),
    ("model a typed entry on the last entry of its mode",
     "const anchor = heldGroup !== null ? held[held.length - 1] : same.length > 0 ? lastOf(same) : lastOf(modeless.length > 0 ? modeless : usable);",
     "const anchor = heldGroup !== null ? held[held.length - 1] : lastOf(usable);"),
    ("model a text entry on an entry of no mode first", "lastOf(modeless.length > 0 ? modeless : usable)", "lastOf(usable)"),
    ("write Cloudflare's embeddings through its OpenAI-compatible endpoint",
     "embedsThroughEnv || imageThroughOpenAI ? 'openai/' :", ""),
    ("write a Vercel reranker through LiteLLM's cohere/ route", "rerankThroughCohere ? 'cohere/' : spec.prefix", "spec.prefix"),
    ("write a Vercel reranker on the bare host its documentation gives",
     "if (rerankThroughCohere) apiBase = ADDITION_RERANK_ROUTES[provider];", ""),
    ("attribute a cohere/ entry on Vercel's host to Vercel",
     "if (prefix === 'cohere' && typeof apiBase === 'string' && apiBase.includes('ai-gateway.vercel.sh')) return 'vercel';", ""),
    ("give a Vercel reranker a slot of the rerank router", "providers: ['voyageai', 'axforge'], members: ['vercel'] }",
     "providers: ['voyageai', 'axforge'] }"),
    ("write a Vercel image model on the OpenAI-compatible base its documentation gives",
     "if (imageThroughOpenAI) apiBase = ADDITION_IMAGE_ROUTES[provider];", ""),
    ("refuse an embedding of Cloudflare with no entry to read its base from",
     "!Object.hasOwn(ADDITION_ENV_BASES, envBase)", "false"),
    ("attribute the entries whose base is read from the environment to Cloudflare",
     "Object.hasOwn(ADDITION_ENV_BASES, apiBase)) return ADDITION_ENV_BASES[apiBase];", "false) return null;"),
    ("refuse a provider that the router of the mode does not route to",
     "if (providers !== undefined && !ADDITION_ROUTERS[router].keylessMembers && !providers.includes(provider) && !(ADDITION_ROUTERS[router].members ?? []).includes(provider)) return `",
     "if (false) return `"),
    ("let a provider that LiteLLM calls for the kind be a member of the router without being its key",
     "&& !(ADDITION_ROUTERS[router].members ?? []).includes(provider)) return `", ") return `"),
    ("leave the place of another to a ready chat model", "kind !== 'ready' || !Object.hasOwn(ADDITION_REPLACEMENT_CATALOGUES, provider) || hasUsage ||",
     "!Object.hasOwn(ADDITION_REPLACEMENT_CATALOGUES, provider) ||"),
    ("take a list of names to replace", "new Set(list).size === list.length) ||", "true) ||"),
    ("take a higher price from a person alone", "|| !Object.hasOwn(item, 'verified'))) return { problem: 'a higher price", ")) return { problem: 'a higher price"),
    ("replace an active entry alone", "!each.commented && each.name === old", "each.name === old"),
    ("replace an entry under its own comment alone", "if (first === null) return { problem: `the comment above ${old} is not certainly its own` };", ""),
    ("leave one entry to one model", "if (item.replaces.some((old) => renames.has(old))) return", "if (false) return"),
    ("comment the replaced entry out", "for (let at = entry.start; at <= entry.last; at++) rewritten.push([at, `  # ${lines[at].slice(2)}`]);", ""),
    ("give an entry a slot at the tail of its router", "if (tail === null) continue;", "continue;"),
    ("write a slot under the key of its provider",
     "return [`{% if ${condition} %}`, `        - ${name}`, '{% endif %}'];", "return [`        - ${name}`];"),
    ("write a slot inside the block that closes the cascade", "if (depth === 0) return index;", "if (depth === 99) return index;"),
    ("refuse a cascade with an else branch", r"if (/^\{%-?\s*(else|elif)\b.*%\}$/.test(line)) return -1;", ""),
    ("give an embedding no slot", "chat: 'flash-lite', speech: 'tts'", "chat: 'flash-lite', embeddings: 'flash-lite', speech: 'tts'"),
    ("give Aion Labs' text models the slot of their own router", "if (provider === 'aionlabs') return usage === 'chat' ? 'fiction' : null;", ""),
    ("write a slot only for an active entry",
     "if (!anchor.commented && !Object.hasOwn(item, 'uncallable') && !Object.hasOwn(item, 'paid')) {\n      const heldRouter",
     "if (true) {\n      const heldRouter"),
    ("refuse an id already an entry", "if (old === null && (known.has(`${prefix}${id}\\u0000${provider}`) || known.has(`${prefix}${id}\\u0000`)))", "if (false)"),
    ("refuse an id an entry of the same provider holds", "known.has(`${prefix}${id}\\u0000${provider}`) || ", ""),
    ("refuse an id a second item of the same provider takes", "known.add(`${prefix}${id}\\u0000${provider}`);", ""),
    ("refuse an id set aside by drift-ignore", "if (ignored.has(`${provider}/${id}`))", "if (false)"),
    ("model an entry on a credential", "!ADDITION_CREDENTIAL.test(credential)", "false"),
    ("model a keyless gateway's entry on a plain marker", "!ADDITION_MARKER.test(key)", "false"),
    ("blank the Authorization header of a gateway that refuses a placeholder token", "if (spec.blanksAuthorization) block.push(",
     "if (false) block.push("),
    ("blank the Authorization header of Kilo's entries", "keyless: true, blanksAuthorization: true", "keyless: true"),
    ("attribute the entries served through Kilo's gateway to it", "apiBase.includes('egress_relay:8080/kilo/')) return 'kilo';",
     "apiBase.includes('egress_relay:8080/kilo/')) return null;"),
    ("attribute the entries served through OVHcloud to it",
     "apiBase.includes('egress_relay:8080/ovhcloud/')) return 'ovhcloud';",
     "apiBase.includes('egress_relay:8080/ovhcloud/')) return null;"),
    ("attribute the entries served through Requesty to it", "apiBase.includes('requesty.ai')) return 'requesty';",
     "apiBase.includes('requesty.ai')) return null;"),
    ("model OVHcloud's entries on a plain marker", "keyless: true, data: 'Private-Data', cell: '![OVHcloud", "data: 'Private-Data', cell: '![OVHcloud"),
    ("state Requesty's free tier from its catalogue", "label: 'Requesty', free: 'router.eu.requesty.ai/v1/models'",
     "label: 'Requesty'"),
    ("state Vercel AI Gateway's free tier from its models page",
     "label: 'Vercel AI Gateway', free: 'vercel.com/ai-gateway/models?freeTier=true'", "label: 'Vercel AI Gateway'"),
    ("attribute the entries served through Aion Labs' endpoint to it", "apiBase.includes('api.aionlabs.ai')) return 'aionlabs';",
     "apiBase.includes('api.aionlabs.ai')) return null;"),
    ("attribute the entries of LiteLLM's own Vercel AI Gateway provider to it", "if (prefix === 'vercel_ai_gateway') return 'vercel';",
     "if (prefix === 'vercel_ai_gateway') return null;"),
    ("attribute the entries served through Voyage's provider to it", "if (prefix === 'voyage') return 'voyageai';",
     "if (prefix === 'voyage') return null;"),
    ("attribute the entries served through AxForge's endpoint to it", "apiBase.includes('api.axforge.ai')) return 'axforge';",
     "apiBase.includes('api.axforge.ai')) return null;"),
    ("write the entry of a provider kept out of LLM in the group of its own",
     "[\"${spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')}\", \"${spec.data}\"]",
     "[\"${usage ? usage.group : 'LLM'}\", \"${spec.data}\"]"),
    ("write the entry of a usage in the group of its own",
     "[\"${spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')}\", \"${spec.data}\"]",
     "[\"${spec.group ?? 'LLM'}\", \"${spec.data}\"]"),
    ("write the entry of a provider in the data group of its own",
     "[\"${spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')}\", \"${spec.data}\"]",
     "[\"${spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')}\", \"Public-Data-Only\"]"),
    ("write the data group after the type group",
     "[\"${spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')}\", \"${spec.data}\"]",
     "[\"${spec.data}\", \"${spec.group ?? heldGroup ?? (usage ? usage.group : 'LLM')}\"]"),
    ("name every provider the script reads in the table of additions",
     "  kilo: { prefix: 'openai/', label: 'Kilo Gateway', free: 'ai-gateway.kilo.ai/api/v1/models', keyless: true, blanksAuthorization: true, data: 'Public-Data-Only', cell: '![Kilo Gateway][badge-Kilo]' },\n", ""),
    ("model an entry on an https base", "apiBase !== undefined && !ADDITION_BASE.test(apiBase)", "false"),
    ("follow the last active entry first", "find((entry) => !entry.commented)", "find(() => false)"),
    ("follow a commented-out entry after its run", "while (commented && at < end", "while (false && at < end"),
    ("refuse a date that is no date", "!ADDITION_DATE.test(date)", "false"),
    ("cap the number of items", "|| items.length > ADDITION_LIMIT", ""),
    ("refuse carriage returns", "|| baseText.includes('\\r')", ""),
    ("push only the text the script built too", "if (handed !== built.text) {", "if (false) {"),
    ("commit the catalogue and the figures of an addition with its template",
     "[[template, content], [catalog, handedCatalog], [scores, handedScores],", "[[template, content],"),
    ("commit the figures of an addition with its template",
     "[[template, content], [catalog, handedCatalog], [scores, handedScores],",
     "[[template, content], [catalog, handedCatalog],"),
    ("commit the rows an addition's slots call for with its template",
     "[routingDocument, orderedRouting], [composeCheck, companions.compose]]", "]"),
    ("commit the catalogue and the figures of the deletions with their template",
     "[[template, content], [catalog, catalogText], [scores, scoresText],", "[[template, content],"),
    ("commit the figures of the deletions with their template",
     "[[template, content], [catalog, catalogText], [scores, scoresText],",
     "[[template, content], [catalog, catalogText],"),
    ("commit the rows the deletions took out of the two files",
     "[scores, scoresText], ...historyHanded.files, ...ladderHanded.files, ...companionFiles]",
     "[scores, scoresText], ...historyHanded.files, ...ladderHanded.files]"),
    ("commit the ladder data of the deletions with their template", "...historyHanded.files, ...ladderHanded.files, ...companionFiles]",
     "...historyHanded.files, ...companionFiles]"),
    ("commit the ladder data of an addition with its template", "...historyHanded.files, ...ladderHanded.files, [routingDocument",
     "...historyHanded.files, [routingDocument"),
    ("commit the ladder data of the sheet corrections with their template", "...sheetHistory.files, ...sheetLadder.files]",
     "...sheetHistory.files]"),
    ("refuse ladder data that is not bounded or not a JSON object", "const flaw = scoresProblem(text);", "const flaw = null;"),
    ("stop the deletions at ladder data that is refused",
     "if (ladderHanded.problem) {\n    core.setFailed(`The ladder data the other job", "if (false) {\n    core.setFailed(`The ladder data the other job"),
    ("stop an addition at ladder data that is refused",
     "if (ladderHanded.problem) {\n    core.setFailed(`The ladder data handed over for", "if (false) {\n    core.setFailed(`The ladder data handed over for"),
    ("stop the sheet corrections at ladder data that is refused", "if (sheetLadder.problem) {", "if (false) {"),
    ("read the ladder data of the deletions", "handedLadder(process.env.LADDER_FILE)", "handedLadder('none')"),
    ("read the ladder data each proposal is handed with", "handedLadder(`${folder}/${kind}_ladder.json`)", "handedLadder('none')"),
    ("read the ladder data the sheet corrections are handed with", "handedLadder(`${folder}/sheets_ladder.json`)", "handedLadder('none')"),
    ("refuse a companion file that is not the base's with lines of deleted entries taken out",
     "const flaw = asked === baseText && path === routingDocument ? null : companionProblem(path, baseText, asked, gone, kept);",
     "const flaw = null;"),
    ("read the figures each proposal is handed with", "fs.readFileSync(`${folder}/${kind}_scores.json`, 'utf8')", "''"),
    ("refuse figures that are not JSON", "const parsed = JSON.parse(text);", "const parsed = {};"),
    ("refuse figures that are not an object", "parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)",
     "false"),
    ("refuse the figures of an addition that are refused", "const scoresFlaw = scoresProblem(handedScores);",
     "const scoresFlaw = null;"),
    ("refuse the figures of the deletions that are refused", "const scoresFlaw = scoresProblem(scoresText);",
     "const scoresFlaw = null;"),
    ("read the catalogue each proposal is handed with", "fs.readFileSync(`${folder}/${kind}_catalog.md`, 'utf8')",
     "''"),
    ("refuse a catalogue that is empty", "text.length === 0", "false"),
    ("refuse a catalogue larger than a catalogue is", "Buffer.byteLength(text, 'utf8') > CATALOG_MAX_BYTES",
     "false"),
    ("refuse the catalogue of an addition that is refused", "const catalogFlaw = catalogProblem(handedCatalog);",
     "const catalogFlaw = null;"),
    ("refuse the catalogue of the deletions that is refused", "const catalogFlaw = catalogProblem(catalogText);",
     "const catalogFlaw = null;"),
    ("keep the mode a path has on the base", "mode: modes.get(path) ?? '100644',", "mode: '100644',"),
    ("write both files in one tree", "owner, repo, base_tree: baseCommit.tree.sha, tree: entries,",
     "owner, repo, base_tree: baseCommit.tree.sha, tree: entries.slice(0, 1),"),
    ("open the one to verify as a draft", "branch: process.env.ADDITIONS_TO_VERIFY_BRANCH, draft: true",
     "branch: process.env.ADDITIONS_TO_VERIFY_BRANCH, draft: false"),
    ("keep the title", "title: additionTitle(kind, part.items),", "title: 'x',"),
    ("say in the title that only comments change", "ADDITION_TITLES[items.every((item) => Object.hasOwn(item, 'repoint')) ? 'repointed' : kind]", "ADDITION_TITLES[kind]"),
    ("keep the title of the additions where a model comes with the comments", "ADDITION_TITLES[items.every((item)", "ADDITION_TITLES[items.some((item)"),
    ("know the day of a comment it wrote", ".replace(/^(  # Served, but not routed to: .*, read )[0-9]{4}-[0-9]{2}-[0-9]{2}( by the drift run\\)\\.)$/, '$1$2')", ""),
    ("fall back on a pull request ready for review when drafts are refused",
     "if (!draft || error.status !== 422 || !/draft/i.test(error.message)) throw error;", "throw error;"),
    ("rewrite a body only when it changed", "if (existing.title !== title || !same(existing.body, body)) {", "if (true) {"),
    ("keep a ticked box", "body: keepTicks(body, existing?.body),", "body,"),
    ("post the comment of a model to verify", "await client.rest.issues.createComment({ owner, repo, issue_number: pull.number, body: text });", ""),
    ("post the comment of a specialised model to verify", "await syncDecisionComments(pr, part.items);",
     "await syncDecisionComments(pr, part.items.filter((item) => !Object.hasOwn(item, 'specialised')));"),
    ("rewrite a comment of a model only when its text changed", "} else if (found.body !== text) {", "} else {"),
    ("delete only the comments of a model that is no longer to verify",
     "if (!wanted.has(`${provider}/${id}`)) await client.rest.issues.deleteComment(", "await client.rest.issues.deleteComment("),
    ("put up the doubtful links", "await syncVotesIssue(linkItems(sheets.decisions));", ""),
    ("leave the issue of the votes alone on a run that did not read every source of a match", "if (sheets.relinked) {", "if (true) {"),
    ("say that the issue of the votes failed", "core.setFailed(`the issue of the doubtful links: ${error.message}`);", ""),
    ("refuse a relinking that is no boolean", "typeof sheets.relinked !== 'boolean' || ", ""),
    ("write the issue of the votes with GITHUB_TOKEN", "const client = getOctokit(process.env.VOTES_TOKEN);", "const client = github;"),
    ("open the issue of the votes assigned", "body: VOTES_BODY, assignees: ['tigerblue77'] })", "body: VOTES_BODY })"),
    ("take only the Actions bot's issue for the issue of the votes", "each.user?.login === 'github-actions[bot]' &&", ""),
    ("take only an issue for the issue of the votes", "(each) => !each.pull_request && ", "(each) => "),
    ("take only the issue of its title for the issue of the votes", "each.title === process.env.VOTES_ISSUE_TITLE && ", ""),
    ("take only an issue whose body starts with the marker", "(each.body ?? '').startsWith(process.env.VOTES_ISSUE_MARKER)",
     "(each.body ?? '').includes(process.env.VOTES_ISSUE_MARKER)"),
    ("take the oldest issue of the votes", ".sort((a, b) => a.number - b.number)[0];\n  if (items.length === 0) {",
     ".sort((a, b) => b.number - a.number)[0];\n  if (items.length === 0) {"),
    ("close the issue of the votes once none is left",
     "await client.rest.issues.update({ owner, repo, issue_number: issue.number, state: 'closed', state_reason: 'completed' });", ""),
    ("delete the comments of the issue it closes", "await syncDecisionComments(issue, [], client);", ""),
    ("rewrite the issue of the votes only when its text is not the step's", "} else if (target.body !== VOTES_BODY) {", "} else if (true) {"),
    ("put the votes on the issue", "await syncDecisionComments(target, items, client);", "await syncDecisionComments(target, items);"),
    ("refuse a doubtful link whose id is not its entry, kind and name",
     "id !== `${entry}~${key}~${name.toLowerCase().replace(/[^a-z0-9]/g, '').slice(0, 80)}`) return null;", "false) return null;"),
    ("refuse a doubtful link whose name is not plain", "|| !LINK_ITEM_NAME.test(name) ||", "||"),
    ("refuse a doubtful link of a kind that is none", "!['lmarena', 'eci', 'slug'].includes(key) ||", ""),
    ("refuse a doubtful link with another field", "Object.keys(item).sort().join() !== 'entry,id,key,name'", "false"),
    ("refuse doubtful links that are not a list", "if (!Array.isArray(list) || list.length > 40) return null;", "if (list.length > 40) return null;"),
    ("refuse more than forty doubtful links", "if (!Array.isArray(list) || list.length > 40) return null;", "if (!Array.isArray(list)) return null;"),
    ("refuse sheets whose doubtful links are refused", "|| linkItems(sheets.decisions) === null) {", ") {"),
    ("find the comments of the workflow's own bots only", "bots.includes(comment.user?.login) && DECISION_MARKER.test(comment.body ?? '')", "DECISION_MARKER.test(comment.body ?? '')"),
    ("delete the comment of a model that is no longer to verify", "if (!wanted.has(`${provider}/${id}`)) await client.rest.issues.deleteComment(",
     "if (false && !wanted.has(`${provider}/${id}`)) await client.rest.issues.deleteComment("),
    ("refuse a decision of a person who may not decide", "DECIDERS.includes(verified.by) &&", ""),
    ("refuse a decision with a day that is no day", "&& isDay(verified.on) &&", "&&"),
    ("refuse an item set aside that carries more than the mark", "Object.keys(item).length === 4 &&", ""),
    ("refuse a model both kept and set aside", "if (Object.hasOwn(item, 'verified') && Object.hasOwn(item, 'dropped')) return false;", ""),
    ("keep a decided addition in the ready pull request", "(kind !== 'ready' || Object.hasOwn(item, 'paid'))", "false"),
    ("write the note that says who verified a model", "if (Object.hasOwn(item, 'verified')) note =", "if (false) note ="),
    ("write the line that sets a model aside as the script does", "-- set aside by ${item.dropped.by} on ${item.dropped.on}", "-- set aside by a person on ${item.dropped.on}"),
    ("need no free tier to write a model a person decided", " && !Object.hasOwn(item, 'verified') && !Object.hasOwn(item, 'dropped') && !Object.hasOwn(item, 'replaces')) return", " && !Object.hasOwn(item, 'replaces')) return"),
    ("refuse a decided item the gate did not attest", "if (!said || said.action !== choice", "if (said.action !== choice"),
    ("refuse a decision attested for the other choice", "said.action !== choice ||", ""),
    ("refuse a decision attested on another day", "said.on !== stated.on ||", ""),
    ("leave a pull request a person is working on", "if (foreign && existing)", "if (false)"),
    ("close only when every catalogue the kind draws on was read", "|| !part.complete ||", "||"),
    ("close only on a trusted report", "!part.complete || process.env.ISSUE_OUTCOME !== 'success'", "!part.complete"),
    ("keep open when a provider could not be read", "if (status === '2' || !part.complete", "if (!part.complete"),
    ("hand the numbers to the step that assigns", "numbers.push(pr.number);", ""),
    ("do the additions when the deletions fail", "core.setFailed(`${what}: ${error.message}`);", "throw error;"),
    ("refuse proposals of another shape", "typeof part.complete !== 'boolean' ||", ""),
    ("open the deletions ready for review", "{ title, body, existing, draft: false }", "{ title, body, existing, draft: true }"),
    ("push the deletions only when the template is the base with lines deleted",
     "const problem = ordered.problem || templateProblem(baseTemplate, ordered.rebuilt);",
     "const problem = null;"),
    ("leave the deletions of a person's branch alone", "core.setFailed(`${branch} holds ${foreign}, so neither",
     "if (false) core.setFailed(`${branch} holds ${foreign}, so neither"),
    ("refuse a status it does not know", "if (!['0', '1', '2'].includes(status)) {\n", "if (false) {\n"),
    ("build on main only", "if (!['ahead', 'identical'].includes(ancestry.status))", "if (false)"),
    ("push the sheet corrections only when the template is main's with sheet values rewritten",
     "const problem = sheetProblem(baseText, content);", "const problem = null;"),
    ("leave the sheet pull request a person is working on", "if (existing && foreign) {", "if (false) {"),
    ("close the sheet pull request only when every catalogue it draws on was read", "|| !sheets.complete ||", "||"),
    ("close the sheet pull request only when no difference is left to a person", "|| sheets.left !== 0 ||", "||"),
    ("close the sheet pull request only on a trusted report", "sheets.left !== 0 || process.env.ISSUE_OUTCOME !== 'success'",
     "sheets.left !== 0"),
    ("keep the sheet pull request open when a provider could not be read", "if (status === '2' || !sheets.complete",
     "if (!sheets.complete"),
    ("commit the catalogue and the figures of the sheet corrections with their template",
     "[[template, content], [catalog, sheetCatalog], [scores, sheetScores], ...sheetHistory.files",
     "[[template, content], ...sheetHistory.files"),
    ("commit the figures of the sheet corrections with their template",
     "[[template, content], [catalog, sheetCatalog], [scores, sheetScores], ...sheetHistory.files",
     "[[template, content], [catalog, sheetCatalog], ...sheetHistory.files"),
    ("read the catalogue the sheet corrections are handed with", "fs.readFileSync(`${folder}/sheets_catalog.md`, 'utf8')", "''"),
    ("read the figures the sheet corrections are handed with", "fs.readFileSync(`${folder}/sheets_scores.json`, 'utf8')", "''"),
    ("refuse the catalogue of the sheet corrections that is refused", "const sheetCatalogFlaw = catalogProblem(sheetCatalog);", "const sheetCatalogFlaw = null;"),
    ("refuse the figures of the sheet corrections that are refused", "const sheetScoresFlaw = scoresProblem(sheetScores);", "const sheetScoresFlaw = null;"),
    ("refuse sheets of another shape", "typeof sheets.complete !== 'boolean' ||", ""),
    ("refuse sheets with a date that is no date", "!ADDITION_DATE.test(sheets.date) ||", ""),
    ("refuse sheets of a status it does not know", "if (!known) {", "if (false) {"),
    ("open the sheet pull request ready for review", "{ title: SHEETS_TITLE, existing, draft: false, body }",
     "{ title: SHEETS_TITLE, existing, draft: true, body }"),
    ("keep the title of the sheet pull request", "{ title: SHEETS_TITLE,", "{ title: 'x',"),
    ("refuse a body GitHub would refuse for the sheet pull request", "if (body.length > 65000) {\n    core.setFailed(`The body proposed for ${sheetBranch}",
     "if (false) {\n    core.setFailed(`The body proposed for ${sheetBranch}"),
    ("keep a branch whose days alone differ",
     "kept !== null && onlyDaysDiffer(kept, { text: orderedText, notes: built.notes }) ? kept : orderedText", "orderedText"),
    ("push the template in the rules' order in place of the one built here",
     "const content = kept !== null && onlyDaysDiffer(kept, { text: orderedText, notes: built.notes }) ? kept : orderedText;",
     "const content = kept !== null && onlyDaysDiffer(kept, built) ? kept : built.text;"),
    ("refuse an ordered template of the additions that holds another line",
     "if (moved.problem || moved.rebuilt !== built.text) {", "if (false) {"),
    ("refuse an ordered template of the sheet corrections that holds another line",
     "if (moved.problem || moved.rebuilt !== content) {", "if (false) {"),
    ("refuse an ordered routing document of the additions that holds another row",
     "if (movedRows.problem || movedRows.rebuilt !== companions.routing) {", "if (false) {"),
    ("push the order of the deletions only when nothing but the order moved",
     "const ordered = orderProblem(baseTemplate, content.toString('utf8'), true);",
     "const ordered = { rebuilt: content.toString('utf8') };"),
    ("keep only where the days alone differ", "keptLines.length === builtLines.length && keptLines.every(", "true || ("),
    ("tell a proposal's day from a line of the base", "(notes.has(index) &&", "(true &&"),
]


def run_additions_selftest():
    wrong, _ = additions_wrong()
    if wrong:
        print("the additions fail their own scenarios before anything is broken:")
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    script = step_document()[1]["with"]["script"]
    failures = 0
    unbroken_builder = load_builder()
    noticed_each = breaks_noticed(script, ADDITION_MUTATIONS, lambda broken: additions_break_wrong(broken, unbroken_builder))
    for (label, old, _), noticed in zip(ADDITION_MUTATIONS, noticed_each):
        if noticed is None:
            failures += 1
            print("selftest: the text of the step that should %s has moved: %r" % (label, old))
            continue
        if isinstance(noticed, SystemExit):
            failures += 1
            print("selftest: breaking the step that should %s left a script that does not run: %s"
                  % (label, str(noticed)[:200]))
            continue
        if noticed:
            print("selftest: ok -- some scenario notices a step that stops: %s" % label)
        else:
            failures += 1
            print("selftest: FAILED -- no scenario notices a step that stops: %s" % label)
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the additions as expected, %d broken guard(s) of the "
          "builder and the step noticed." % len(ADDITION_MUTATIONS))
    return 0


# ---------------------------------------------------------------------------------------------------
# The gate that decides whether an attempt runs, and the step that keeps the issue
# ---------------------------------------------------------------------------------------------------

GATE_STEP = "Find what the earlier attempts of the day ended with"
DAY_ANSWERS_STEP = "Find the answers Artificial Analysis gave earlier today"
ISSUE_STEP = "Open, update or close the issue of the unreadable catalogues"
LEGACY_TITLE = "Dérive de la liste de modèles LiteLLM"
MARKER = "<!-- LiteLLM-model-drift -->"
DAY = "2026-11-25"
SCHEDULES = ["17 3 * * *", "17 5 * * *", "17 7 * * *"]

# Plays one step's script against a made-up GitHub that knows runs, their artifacts and issues. It
# filters nothing the real API would filter for the script ("event", "created"), so that the filters
# the script applies itself are what is tested.
ACTIONS_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

async function play(scenario) {
  const run = new AsyncFunction('github', 'context', 'core', 'process', 'require', input.script);
  const calls = [];
  const notices = [];
  const warnings = [];
  const failures = [];
  const outputs = {};
  const record = (name, args) => calls.push({ name, args });
  let next = 500;
  const github = {
    paginate: async (method, args) => (await method(args)).data,
    rest: {
      actions: {
        getWorkflowRun: async (args) => {
          record('actions.getWorkflowRun', args);
          return { data: scenario.runs.find((each) => each.id === args.run_id) };
        },
        listWorkflowRuns: async (args) => {
          record('actions.listWorkflowRuns', args);
          return { data: { workflow_runs: scenario.runs.filter((each) => each.workflow_id === args.workflow_id) } };
        },
        listWorkflowRunArtifacts: async (args) => {
          record('actions.listWorkflowRunArtifacts', args);
          return { data: { artifacts: (scenario.artifacts[String(args.run_id)] ?? [])
            .map((each) => (typeof each === 'string' ? { name: each } : each)) } };
        },
        listJobsForWorkflowRun: async (args) => {
          record('actions.listJobsForWorkflowRun', args);
          return { data: { jobs: (scenario.jobs ?? {})[String(args.run_id)] ?? [] } };
        },
      },
      issues: {
        listForRepo: async (args) => { record('issues.listForRepo', args); return { data: scenario.issues }; },
        create: async (args) => { record('issues.create', args); return { data: { number: next++ } }; },
        update: async (args) => { record('issues.update', args); return { data: {} }; },
        addAssignees: async (args) => { record('issues.addAssignees', args); return { data: {} }; },
        createComment: async (args) => { record('issues.createComment', args); return { data: {} }; },
      },
    },
  };
  const core = {
    notice: (message) => notices.push(String(message)),
    warning: (message) => warnings.push(String(message)),
    error: (message) => failures.push(String(message)),
    setFailed: (message) => failures.push(String(message)),
    setOutput: (name, value) => { outputs[name] = value; },
  };
  const context = Object.assign({ repo: { owner: 'o', repo: 'r' }, serverUrl: 'https://github.com', runId: 4 },
                                scenario.context);
  let crashed = null;
  try {
    await run(github, context, core, { env: scenario.env }, require);
  } catch (error) {
    crashed = String(error && error.stack || error);
  }
  return { calls, notices, warnings, failures, outputs, crashed };
}

(async () => {
  const out = [];
  for (const scenario of input.scenarios) out.push(await play(scenario));
  process.stdout.write(JSON.stringify(out));
})();
"""


def named_step(job, name):
    document = copy.deepcopy(workflow_document())
    step = next((step for step in document["jobs"][job]["steps"] if step.get("name") == name), None)
    if step is None:
        raise SystemExit("the step %r is not in the job %r of %s" % (name, job, WORKFLOW.name))
    return document, step


def schedule_problem(document):
    """Why the gate would number the attempts wrongly, or None: its SCHEDULES must be the crons of
    "on.schedule", in their order, and the day's last attempt the last of them."""
    on = document.get("on", document.get(True)) or {}
    crons = [entry.get("cron") for entry in on.get("schedule") or []]
    gate = next((step for step in document["jobs"]["gate"]["steps"] if step.get("name") == GATE_STEP), None)
    if gate is None:
        return "the gate has no step %r" % GATE_STEP
    listed = [line.strip() for line in gate["env"]["SCHEDULES"].splitlines() if line.strip()]
    if listed != crons:
        return "the gate's SCHEDULES (%s) are not the crons of on.schedule (%s), in their order" % (
            ", ".join(listed), ", ".join(crons))
    # The gate counts the attempts of one day by their date in UTC, which only crons of one time zone keep in order.
    zones = {entry.get("timezone") for entry in on.get("schedule") or []}
    if len(zones) > 1:
        return "the crons of on.schedule are in different time zones (%s)" % ", ".join(sorted(map(str, zones)))
    if "workflow_dispatch" not in on:
        return "the workflow cannot be started by hand any more"
    read = document["jobs"]["read"]
    if gate["env"].get("READ_JOB") != read.get("name"):
        return "the gate's READ_JOB (%r) is not the name of the read job (%r)" % (gate["env"].get("READ_JOB"), read.get("name"))
    if gate["env"].get("MODEL_LIST_STEP") not in [step.get("name") for step in read["steps"]]:
        return "the gate's MODEL_LIST_STEP (%r) is no step of the read job" % gate["env"].get("MODEL_LIST_STEP")
    return cut_off_problem(document)


def cut_off_problem(document):
    """Why the last attempt would end silently after a read job that was cut off, or None: the job that writes the
    issue must run when "read" ended cancelled, timed out or failed before a status, must not try to download an
    artifact that job never uploaded, and must hand the issue step the result of "read"."""
    publish = document["jobs"]["publish"]
    condition = str(publish.get("if"))
    for needle in ("always()", "needs.read.outputs.status == ''", "needs.read.result == 'success'",
                   "needs.read.result != 'skipped'", "needs.gate.result == 'success'"):
        if needle not in condition:
            return "the publish job's condition does not hold %r, so a read job that was cut off ends the day silently" % needle
    steps = {step.get("id"): step for step in publish["steps"] if step.get("id")}
    if "needs.read.result == 'success'" not in str(steps["receive"].get("if")):
        return "the publish job downloads the artifact of a read job that may have been cut off before it uploaded one"
    issue = steps["issue"]
    if "always()" not in str(issue.get("if")) or "needs.read.outputs.status == ''" not in str(issue.get("if")):
        return "the step that keeps the issue does not run after a read job that was cut off"
    if issue.get("env", {}).get("READ_RESULT") != "${{ needs.read.result }}":
        return "the step that keeps the issue is not told how the read job ended"
    return None


def workflow_run(identifier, time, event="schedule", branch="main"):
    """A run of the workflow as the API lists it: GitHub's times carry no fraction, but a start may."""
    return {"id": identifier, "workflow_id": 77, "event": event, "created_at": time, "head_branch": branch,
            "run_started_at": time.replace("Z", ".123Z")}


def day_answers_scenarios():
    """[(name, scenario, check)] for the step that finds the answers of Artificial Analysis kept earlier the same day,
    on a day whose current run is the one of id 4, started at ten."""
    out = []
    env = {key: str(value) for key, value in named_step("gate", DAY_ANSWERS_STEP)[1]["env"].items()}
    name = env["DAY_ANSWERS_ARTIFACT"]
    current = workflow_run(4, DAY + "T10:00:00Z", event="workflow_dispatch")

    def scenario(label, runs, artifacts, wanted):
        def check(result):
            if result["failures"] or result["crashed"]:
                return "it failed: %s" % (result["failures"][:1] or result["crashed"])
            if result["outputs"].get("run") != wanted:
                return "it answered the run %r, not %r" % (result["outputs"].get("run"), wanted)
            return None
        out.append((label, {"context": {"eventName": "workflow_dispatch", "runId": 4}, "runs": [current] + list(runs),
                            "artifacts": artifacts, "issues": [], "env": env}, check))

    scenario("no earlier run of the day: the source is asked", [], {}, "")
    scenario("the earlier run that kept the answers is found", [workflow_run(1, DAY + "T03:17:31Z")], {"1": [name]}, "1")
    scenario("of two earlier runs that kept them, the latest is found",
             [workflow_run(1, DAY + "T03:17:31Z"), workflow_run(2, DAY + "T05:17:12Z", event="workflow_dispatch")],
             {"1": [name], "2": [name]}, "2")
    scenario("a later run that kept none is passed over for an earlier one that did",
             [workflow_run(1, DAY + "T03:17:31Z"), workflow_run(2, DAY + "T05:17:12Z")],
             {"1": [name], "2": ["LiteLLM-model-drift-outcome-read"]}, "1")
    scenario("a run of the day before is no answer", [workflow_run(1, "2026-11-24T23:59:59Z")], {"1": [name]}, "")
    scenario("a run listed after the current one is no answer", [workflow_run(5, DAY + "T11:00:00Z")], {"5": [name]}, "")
    scenario("a run of another branch is no answer", [workflow_run(1, DAY + "T03:17:31Z", branch="other")],
             {"1": [name]}, "")
    scenario("an expired artifact is no answer", [workflow_run(1, DAY + "T03:17:31Z")],
             {"1": [{"name": name, "expired": True}]}, "")
    scenario("an artifact of another name is no answer", [workflow_run(1, DAY + "T03:17:31Z")],
             {"1": [name + "-other"]}, "")
    return out


def day_answers_problem(document):
    """Why the answers of Artificial Analysis would not go from one run to the next, or None: the name the gate looks
    for, the one the "read" job downloads and the one it uploads are one name, the gate hands the run it found to the
    download, the script is given the file that is downloaded and uploaded, and the job may read another run's
    artifacts."""
    gate = document["jobs"]["gate"]
    read = document["jobs"]["read"]
    finder = next((step for step in gate["steps"] if step.get("name") == DAY_ANSWERS_STEP), None)
    if finder is None:
        return "the gate has no step %r" % DAY_ANSWERS_STEP
    name = finder.get("env", {}).get("DAY_ANSWERS_ARTIFACT")
    if gate.get("outputs", {}).get("day_answers_run") != "${{ steps.%s.outputs.run }}" % finder.get("id"):
        return "the gate does not hand over the run its step found"
    downloads = [step for step in read["steps"] if "download-artifact" in str(step.get("uses"))
                 and (step.get("with") or {}).get("name") == name]
    uploads = [step for step in read["steps"] if "upload-artifact" in str(step.get("uses"))
               and (step.get("with") or {}).get("name") == name]
    if len(downloads) != 1 or len(uploads) != 1:
        return "the read job does not download and upload the artifact %r the gate looks for, once each" % name
    download, upload = downloads[0]["with"], uploads[0]["with"]
    if download.get("run-id") != "${{ needs.gate.outputs.day_answers_run }}":
        return "the read job does not download the artifact of the run the gate found"
    if (read.get("permissions") or {}).get("actions") != "read":
        return "the read job may not read the artifacts of another run"
    answers = str(download.get("path")) + "/answers.json"
    if upload.get("path") != answers:
        return "the read job uploads %r, not the file it downloads (%r)" % (upload.get("path"), answers)
    drift = next((step for step in read["steps"] if step.get("id") == "drift"), {})
    given = '--artificial-analysis-answers "%s"' % answers.replace("${{ runner.temp }}", "$RUNNER_TEMP")
    if given not in str(drift.get("run")):
        return "the drift script is not given the file the read job downloads and uploads (%s)" % given
    return None


def gate_scenarios():
    """[(name, scenario, check)] for the gate, on a day whose current run is the one of id 4."""
    out = []
    env = named_step("gate", GATE_STEP)[1]["env"]
    # The three crons, at 03:17, 05:17 and 07:17 UTC.
    times = {1: DAY + "T03:17:31Z", 2: DAY + "T05:17:12Z", 3: DAY + "T07:18:02Z"}

    def scenario(name, attempt, artifacts, check, extra_runs=(), event="schedule", schedule=None, jobs=None):
        current = {2: times[2], 3: times[3]}.get(attempt, times[3])
        runs = [workflow_run(number, times[number]) for number in range(1, 3) if times[number] < current]
        runs += [workflow_run(4, current)] + list(extra_runs)
        context = {"eventName": event, "runId": 4,
                   "payload": {"schedule": schedule or SCHEDULES[attempt - 1]} if event == "schedule" else {}}
        out.append((name, {"context": context, "runs": runs, "artifacts": artifacts, "issues": [], "jobs": jobs or {},
                           "env": {key: str(value) for key, value in env.items()}}, check))

    def outputs(run, attempt=None, last="false", earlier=""):
        def check(result):
            got = result["outputs"]
            wanted = {"run": run, "last": last, "earlier": earlier}
            if attempt is not None:
                wanted["attempt"] = attempt
            wrong = {key: got.get(key) for key, value in wanted.items() if got.get(key) != value}
            if result["failures"]:
                return "it failed: %s" % result["failures"][:1]
            return "the outputs are %r, not %r" % (wrong, {key: wanted[key] for key in wrong}) if wrong else None
        return check

    def unread(*numbers):
        return " ".join(times[number] for number in numbers)

    def calls_nothing(check):
        def both(result):
            if result["calls"]:
                return "it asked the API although nothing needs to be read: %r" % result["calls"][:1]
            return check(result)
        return both

    out_of = "LiteLLM-model-drift-outcome-"
    read_job = env["READ_JOB"]

    def read_ended(conclusion, failed_step=None):
        """The job list of a run whose "read" job ended so, with the step that failed in it, if any."""
        steps = [{"name": "Check main out", "conclusion": "success"}]
        if failed_step:
            steps.append({"name": failed_step, "conclusion": "failure"})
        return [{"name": "decide whether this attempt runs", "conclusion": "success", "steps": []},
                {"name": read_job, "conclusion": conclusion, "steps": steps}]
    scenario("a run started by hand reads, once, and is no last attempt", 1, {},
             calls_nothing(outputs("true", "1")), event="workflow_dispatch")
    scenario("the first attempt of the day reads, without asking anything", 1, {}, calls_nothing(outputs("true", "1")))
    scenario("a retry after an attempt that could not read a catalogue reads, and is not the last", 2,
             {"1": [out_of + "unreadable", "LiteLLM-model-drift"]}, outputs("true", "2", earlier=unread(1)))
    scenario("a retry after an attempt that read everything does nothing", 2, {"1": [out_of + "read"]},
             outputs("false", "2"))
    scenario("a retry after a retry that did nothing does nothing", 3, {"1": [out_of + "read"]}, outputs("false", "3"))
    scenario("an attempt that left no outcome is passed over, and the one before decides", 3,
             {"1": [out_of + "unreadable"]}, outputs("true", "3", last="true", earlier=unread(1)))
    scenario("the third attempt after two that could not read is the last, with their times in order", 3,
             {"1": [out_of + "unreadable"], "2": [out_of + "unreadable"]},
             outputs("true", "3", last="true", earlier=unread(1, 2)))
    scenario("the third attempt after a second that read everything does nothing", 3,
             {"1": [out_of + "unreadable"], "2": [out_of + "read"]}, outputs("false", "3"))
    scenario("a retry with no earlier attempt of the day does nothing", 2, {}, outputs("false", "2"))
    scenario("a run started by hand is no attempt of the chain", 2,
             {"1": [out_of + "read"], "9": [out_of + "unreadable"]}, outputs("false", "2"),
             extra_runs=[workflow_run(9, DAY + "T04:00:00Z", event="workflow_dispatch")])
    scenario("an attempt of another day is no attempt of this one", 2, {"8": [out_of + "unreadable"]},
             outputs("false", "2"), extra_runs=[workflow_run(8, "2026-11-24T07:18:00Z")])
    scenario("a run listed after this one is no attempt before it", 2,
             {"1": [out_of + "read"], "5": [out_of + "unreadable"]}, outputs("false", "2"),
             extra_runs=[workflow_run(5, DAY + "T05:50:00Z")])
    scenario("an artifact of another outcome is no outcome", 3,
             {"1": [out_of + "unreadable"], "2": [out_of + "maybe"]},
             outputs("true", "3", last="true", earlier=unread(1)))
    for conclusion in ("cancelled", "timed_out", "failure"):
        scenario("a read job that ended %s with no outcome counts as a catalogue that could not be read" % conclusion, 2,
                 {}, outputs("true", "2", earlier=unread(1)), jobs={"1": read_ended(conclusion)})
    scenario("a read job that timed out at the first attempt and a skipped one at the second: the third reads", 3,
             {}, outputs("true", "3", last="true", earlier=unread(1)),
             jobs={"1": read_ended("cancelled"), "2": read_ended("skipped")})
    scenario("a read job that was skipped leaves no outcome, and nothing is tried again", 2, {},
             outputs("false", "2"), jobs={"1": read_ended("skipped")})
    scenario("a read job that succeeded leaves no outcome of its own, and nothing is tried again", 2, {},
             outputs("false", "2"), jobs={"1": read_ended("success")})
    scenario("a read job that failed on a model list nobody can read is not tried again", 2, {},
             outputs("false", "2"),
             jobs={"1": read_ended("failure", failed_step=env["MODEL_LIST_STEP"])})
    scenario("a run whose jobs are not the read job leaves no outcome", 2, {}, outputs("false", "2"),
             jobs={"1": [{"name": "another job", "conclusion": "cancelled", "steps": []}]})
    scenario("a cancelled read job beside an outcome artifact is judged by the artifact", 2,
             {"1": [out_of + "read"]}, outputs("false", "2"), jobs={"1": read_ended("cancelled")})
    scenario("a run with two outcomes has none", 3,
             {"1": [out_of + "unreadable"], "2": [out_of + "read", out_of + "unreadable"]},
             outputs("true", "3", last="true", earlier=unread(1)))

    def refused(result):
        if not any("none of SCHEDULES" in failure for failure in result["failures"]):
            return "it did not fail"
        return None if result["outputs"].get("run") == "false" else "it runs: %r" % result["outputs"]
    scenario("a cron the gate does not number fails, and runs nothing", 1, {}, refused, schedule="17 5 * * 1")
    return out


def issue_scenarios():
    """[(name, scenario, check)] for the step that keeps the issue."""
    out = []
    earlier = " ".join((DAY + "T03:17:31Z", DAY + "T05:17:12Z"))

    def issue(number, title, state="open", login="github-actions[bot]", body=MARKER + "\nx"):
        return {"number": number, "title": title, "state": state, "body": body, "user": {"login": login}}

    def scenario(name, check, unreadable="", status=None, last="true", issues=(), event="schedule", times=earlier,
                 read="success"):
        status = status if status is not None else ("2" if unreadable else "1")
        env = {"READ_RESULT": read, "DRIFT_STATUS": status, "UNREADABLE": unreadable, "LAST_ATTEMPT": last,
               "EARLIER": times}
        out.append((name, {"context": {"eventName": event}, "runs": [], "artifacts": {}, "issues": list(issues),
                           "env": env}, check))

    def calls(result, name):
        return [call["args"] for call in result["calls"] if call["name"] == name]

    def writes(result):
        return [call for call in result["calls"] if call["name"] != "issues.listForRepo"]

    def first(*checks):
        return next((why for ok, why in checks if not ok), None)

    def nothing_written(result):
        return first((not result["failures"], "it failed: %s" % result["failures"][:1]),
                     (not writes(result), "it wrote: %r" % writes(result)[:1]))

    def refused(result):
        return first((bool(result["failures"]), "it did not fail"),
                     (not writes(result), "it wrote: %r" % writes(result)[:1]))

    def opened(result, title=None):
        made = calls(result, "issues.create")
        body = made[0]["body"] if made else ""
        return first((not result["failures"], "it failed: %s" % result["failures"][:1]),
                     (len(made) == 1 and not calls(result, "issues.update"), "it did not open one issue: %r" % writes(result)),
                     (made and made[0].get("assignees") == ["tigerblue77"], "it is not assigned"),
                     (made and made[0]["title"] != LEGACY_TITLE and "illisible" in made[0]["title"], "the title is wrong"),
                     (body.startswith(MARKER), "the body does not start with the marker"),
                     ("| Groq | HTTP 4xx :" in body and "| Mistral | aucune réponse" in body, "the providers are not named with their class"),
                     (all("`%s`" % time in body for time in earlier.split()), "the earlier attempts' times are missing"),
                     ("/actions/runs/4" in body, "the run is not linked"))

    def taken_over(result):
        updated = calls(result, "issues.update")
        return first((not result["failures"], "it failed: %s" % result["failures"][:1]),
                     (not calls(result, "issues.create"), "a second issue was opened"),
                     (len(updated) == 1 and updated[0]["issue_number"] == 3 and updated[0].get("state") == "open"
                      and updated[0].get("title") != LEGACY_TITLE and MARKER in updated[0].get("body", ""),
                      "the issue was not reopened under its title: %r" % updated),
                     ([args["assignees"] for args in calls(result, "issues.addAssignees")] == [["tigerblue77"]],
                      "it was not assigned"))

    def closed(result):
        updated = calls(result, "issues.update")
        return first((not result["failures"], "it failed: %s" % result["failures"][:1]),
                     ([(args["issue_number"], args.get("state")) for args in updated] == [(3, "closed")],
                      "it was not closed: %r" % updated),
                     (len(calls(result, "issues.createComment")) == 1, "no comment says why"),
                     (not calls(result, "issues.create"), "an issue was opened"))

    def warned(word):
        def check(result):
            return first((not writes(result), "it wrote: %r" % writes(result)[:1]),
                         (any(word in warning for warning in result["warnings"]), "it did not say why: %r" % result["warnings"]))
        return check

    def opened_beside(result):
        return first((len(calls(result, "issues.create")) == 1, "no issue of its own was opened"),
                     (not calls(result, "issues.update") and not calls(result, "issues.addAssignees"),
                      "somebody else's issue was written"))

    legacy_closed = issue(3, LEGACY_TITLE, state="closed")
    legacy_open = issue(3, LEGACY_TITLE)
    scenario("the last attempt that still cannot read opens the issue, naming the providers, their class and the times",
             opened, unreadable="groq:4xx mistral:network")
    scenario("Cloudflare is a provider the issue names, with its class", lambda result: first(
        (not result["failures"], "it failed: %s" % result["failures"][:1]),
        ("| Cloudflare | HTTP 4xx :" in (calls(result, "issues.create") or [{"body": ""}])[0]["body"], "it is not named")),
             unreadable="cloudflare:4xx")
    scenario("the providers read since are named with their class too", lambda result: first(
        (not result["failures"], "it failed: %s" % result["failures"][:1]),
        (all(row in (calls(result, "issues.create") or [{"body": ""}])[0]["body"]
             for row in ("| Cent AI | HTTP 4xx :", "| Z AI | HTTP 5xx :", "| NVIDIA | aucune réponse")), "one is not named")),
             unreadable="centai:4xx zai:5xx nvidia:network")
    scenario("a catalogue of a provider the table does not name is refused", refused, unreadable="cloudflare2:4xx")

    def opened_cut_off(result):
        made = calls(result, "issues.create")
        body = made[0]["body"] if made else ""
        return first((not result["failures"], "it failed: %s" % result["failures"][:1]),
                     (len(made) == 1 and not calls(result, "issues.update"), "it did not open one issue: %r" % writes(result)),
                     (made and made[0].get("assignees") == ["tigerblue77"], "it is not assigned"),
                     (made and made[0]["title"] != LEGACY_TITLE and "illisible" in made[0]["title"], "the title is wrong"),
                     (body.startswith(MARKER), "the body does not start with the marker"),
                     ("n'a lu aucun catalogue" in body and "`cancelled`" in body, "the body does not say the read was cut off"),
                     ("| Fournisseur |" not in body, "the body names providers that were never read"),
                     (all("`%s`" % time in body for time in earlier.split()), "the earlier attempts' times are missing"),
                     ("/actions/runs/4" in body, "the run is not linked"))

    # A "read" job cut off before its script wrote a status (the job's own timeout, a cancellation, a crash) has no
    # status and names no catalogue: the last attempt still reports it, since nothing else would.
    scenario("the last attempt whose read job was cut off opens the issue, with no provider named", opened_cut_off,
             status="", read="cancelled")
    scenario("the last attempt whose read job failed before a status opens the issue too", lambda result: first(
        (not result["failures"], "it failed: %s" % result["failures"][:1]),
        (len(calls(result, "issues.create")) == 1, "no issue was opened")), status="", read="failure")
    scenario("an earlier attempt whose read job was cut off opens nothing, and says the next one reads again",
             warned("two hours"), status="", read="cancelled", last="false")
    scenario("a run started by hand whose read job was cut off opens nothing", warned("started by hand"), status="",
             read="cancelled", last="false", event="workflow_dispatch")
    scenario("a cut-off read job takes over the issue of the day before", taken_over, status="", read="cancelled",
             issues=[issue(3, "Catalogue de fournisseur illisible pour la liste de modèles LiteLLM", state="closed")])
    scenario("a cut-off read job never closes an open issue: it read no catalogue", lambda result: first(
        (not result["failures"], "it failed: %s" % result["failures"][:1]),
        (not writes(result), "it wrote: %r" % writes(result)[:1])),
             status="", read="cancelled", last="false", issues=[legacy_open])
    scenario("a read job that ended with a status is judged as before: a status is not a cut-off", refused, status="1",
             read="cancelled")
    scenario("a read job that ended with a catalogue named is judged as before", refused, unreadable="groq:4xx",
             read="failure")
    scenario("a read result it does not know is refused", refused, status="", read="skipped")
    scenario("an earlier attempt that cannot read opens nothing, and says the next one reads again",
             warned("two hours"), unreadable="groq:4xx", last="false")
    scenario("a run started by hand that cannot read opens nothing, and says so", warned("by hand"),
             unreadable="groq:4xx", last="false", event="workflow_dispatch")
    scenario("the issue of the drift reports, closed, is reopened under the new title rather than doubled", taken_over,
             unreadable="groq:4xx mistral:network", issues=[legacy_closed])
    scenario("a run that reads every catalogue closes the open issue, with a comment", closed, issues=[legacy_open])
    scenario("a run of deletions only opens no issue", nothing_written, status="1")
    scenario("a run of additions only, the issue open: the run reads every catalogue and closes it", closed,
             status="1", issues=[issue(3, "Catalogue de fournisseur illisible pour la liste de modèles LiteLLM")])
    scenario("a run with nothing opens no issue", nothing_written, status="0")
    scenario("a run started by hand that reads everything closes the issue too", closed, last="false",
             event="workflow_dispatch", issues=[legacy_open])
    scenario("somebody else's issue under the title, with the marker, is never written", opened_beside,
             unreadable="groq:4xx mistral:network", issues=[issue(3, LEGACY_TITLE, login="somebody")])
    scenario("an issue of the bot under another title is never taken over", opened_beside,
             unreadable="groq:4xx mistral:network", issues=[issue(3, "Another report")])
    scenario("an issue of the bot under the title, without the marker, is never taken over", opened_beside,
             unreadable="groq:4xx mistral:network", issues=[issue(3, LEGACY_TITLE, body="no marker")])
    for word, why in (("acme:4xx", "a provider it does not know"), ("__proto__:4xx", "a key of every object"),
                      ("groq:401", "a status rather than a class"), ("groq:4xx groq:5xx", "a provider twice"),
                      ("groq:4xx<img>", "a word with more after it"), ("x groq:4xx", "a word of no shape")):
        scenario("what names %s is refused, and nothing is written" % why, refused, unreadable=word)
    scenario("a status 2 without a catalogue named is refused", refused, status="2")
    scenario("a catalogue named under a status other than 2 is refused", refused, unreadable="groq:4xx", status="1")
    scenario("a status it does not know is refused", refused, status="9")
    scenario("a time of an earlier attempt that is no time is refused", refused, unreadable="groq:4xx",
             times="yesterday")
    return out


def play_actions(script, cases):
    payload = {"script": script, "scenarios": [scenario for _, scenario, _ in cases]}
    results = node(ACTIONS_HARNESS, payload)
    if len(results) != len(cases):
        raise SystemExit("node answered %d scenario(s) out of %d." % (len(results), len(cases)))
    return results


def attempts_wrong(gate=None, issue=None, day=None):
    """[(name, why)] of every scenario of the gate, of its step that finds the day's answers and of the issue step
    that went wrong, for the scripts as they are or as given, and the number of scenarios."""
    if gate is None:
        gate = named_step("gate", GATE_STEP)[1]["with"]["script"]
    if issue is None:
        issue = named_step("publish", ISSUE_STEP)[1]["with"]["script"]
    if day is None:
        day = named_step("gate", DAY_ANSWERS_STEP)[1]["with"]["script"]
    gates, issues, days = gate_scenarios(), issue_scenarios(), day_answers_scenarios()
    wrong = (judge_step(gates, play_actions(gate, gates)) + judge_step(issues, play_actions(issue, issues))
             + judge_step(days, play_actions(day, days)))
    problem = day_answers_problem(named_step("gate", DAY_ANSWERS_STEP)[0])
    if problem:
        wrong.append(("the answers of Artificial Analysis go from one run to the next", problem))
    problem = table_problem(issue, "issue", drift_module())
    if problem:
        wrong.append(("the providers of the issue are the ones the script reads", problem))
    problem = schedule_problem(named_step("gate", GATE_STEP)[0])
    if problem:
        wrong.append(("the gate numbers the attempts as on.schedule lists them", problem))
    return wrong, len(gates) + len(issues) + len(days)


# Breaks of the gate and of the issue step, one at a time: (which step, what stops being done, text,
# replacement).
ATTEMPT_MUTATIONS = [
    ("gate", "treat a run started by hand as one attempt", "if (context.eventName !== 'schedule') {", "if (false) {"),
    ("gate", "fail on a cron it does not number", "if (attempt === 0) {", "if (false) {"),
    ("gate", "read on the first attempt without asking", "if (attempt === 1) {", "if (false) {"),
    ("gate", "leave out a run started by hand", "run.event === 'schedule' &&", ""),
    ("gate", "leave out another day", "run.created_at.slice(0, 10) === day &&", ""),
    ("gate", "leave out a run after this one", "&& run.created_at < current.created_at)", ")"),
    ("gate", "take the latest outcome first", "(a.created_at < b.created_at ? 1 : -1)", "(a.created_at < b.created_at ? -1 : 1)"),
    ("gate", "take an artifact of one outcome only", "names.length === 1 ?", "names.length > 0 ?"),
    ("gate", "know the two outcomes only", "['read', 'unreadable'].includes(outcome)", "outcome !== null"),
    ("gate", "ask for the jobs of a run that left no artifact", "if (names.length === 0) {", "if (false) {"),
    ("gate", "count a read job that failed with no outcome", "['cancelled', 'timed_out', 'failure'].includes(read.conclusion)",
     "false"),
    ("gate", "count a read job that timed out with no outcome", "['cancelled', 'timed_out', 'failure']",
     "['cancelled', 'failure']"),
    ("gate", "leave out a failure on a model list nobody can read", "&& !brokenModelList", ""),
    ("gate", "look at the read job only", "job.name === process.env.READ_JOB", "true"),
    ("gate", "do nothing without an earlier outcome", "if (outcomes.length === 0) {", "if (false) {"),
    ("gate", "do nothing after an attempt that read everything", "if (outcomes[0].outcome !== 'unreadable') {",
     "if (false) {"),
    ("gate", "call the third attempt alone the last", "attempt === schedules.length, earlier", "true, earlier"),
    ("gate", "give the earlier times in order", ".replace(/\\.[0-9]+Z$/, 'Z')).reverse();", ".replace(/\\.[0-9]+Z$/, 'Z'));"),
    ("gate", "give the earlier times without a fraction", ".replace(/\\.[0-9]+Z$/, 'Z')", ""),
    ("day", "leave out another day", "run.created_at.slice(0, 10) === day &&", ""),
    ("day", "leave out a run after this one", "&& run.created_at < current.created_at)", ")"),
    ("day", "leave out another branch", "run.head_branch === current.head_branch &&", ""),
    ("day", "take the latest run first", "(a.created_at < b.created_at ? 1 : -1)", "(a.created_at < b.created_at ? -1 : 1)"),
    ("day", "stop at the latest run that kept the answers", "core.setOutput('run', String(run.id));\n    return;",
     "core.setOutput('run', String(run.id));"),
    ("day", "answer the run it found", "core.setOutput('run', String(run.id));", "core.setOutput('run', '');"),
    ("day", "leave out an expired artifact", " && !artifact.expired", ""),
    ("day", "leave out an artifact of another name", "artifact.name === name && ", ""),
    ("issue", "open the issue at the last attempt only", "if (process.env.LAST_ATTEMPT !== 'true') {", "if (false) {"),
    ("issue", "write only the issues of the workflow's own token", "issue.user?.login === 'github-actions[bot]' &&", ""),
    ("issue", "take over an issue under its titles only", "titles.includes(issue.title) &&", ""),
    ("issue", "take over the issue of the drift reports", "const titles = [title, 'Dérive de la liste de modèles LiteLLM'];",
     "const titles = [title];"),
    ("issue", "take over an issue with the marker only", "(issue.body ?? '').includes(marker))", "true)"),
    ("issue", "refuse a provider it does not know", "!Object.hasOwn(PROVIDERS, match[1]) ||", ""),
    ("issue", "name every provider the script reads in the issue's table", "cloudflare: 'Cloudflare', kilo: 'Kilo Gateway',",
     "cloudflare: 'Cloudflare',"),
    ("issue", "refuse a class it does not know", "!Object.hasOwn(CLASSES, match[2]) ||", ""),
    ("issue", "refuse a provider named twice", "unread.some((each) => each.provider === match[1])", "false"),
    ("issue", "read a word whole", "/^([a-z]+):([0-9a-z]+)$/", "/([a-z]+):([0-9a-z]+)/"),
    ("issue", "hold the status to the catalogues named", "|| (status === '2') !== (unread.length > 0)", ""),
    ("issue", "refuse a status it does not know", "!['0', '1', '2'].includes(status) || ", ""),
    ("issue", "refuse a time that is no time", "if (earlier.some((time) =>", "if (false && earlier.some((time) =>"),
    ("issue", "report a read job that was cut off", "const cutOff = readResult !== 'success';", "const cutOff = false;"),
    ("issue", "refuse a read result it does not know", "!['success', 'failure', 'cancelled'].includes(readResult) || ", ""),
    ("issue", "refuse a cut-off read job that has a status", "(cutOff && (status !== '' || (process.env.UNREADABLE ?? '') !== ''))",
     "false"),
    ("issue", "leave an open issue alone when no catalogue was read", "if (unread.length === 0 && !cutOff) {",
     "if (unread.length === 0) {"),
    ("issue", "close the open issue when every catalogue is read", "if (existing && existing.state === 'open') {",
     "if (false) {"),
    ("issue", "reopen the issue it takes over", "title, body, state: 'open',", "title, body,"),
    ("issue", "assign the issue it takes over", "await github.rest.issues.addAssignees({", "await (async () => {})({"),
    ("issue", "assign the issue it opens", "owner, repo, title, body, assignees: [assignee],", "owner, repo, title, body,"),
]


# Breaks of the publish job's conditions, one at a time: (what stops being done, job, step id or None for the job
# itself, key, text, replacement).
CUT_OFF_MUTATIONS = [
    ("run after a failed job", "publish", None, "if", "always() && ", ""),
    ("run when read ended with no status", "publish", None, "if", "(needs.read.result == 'success' || needs.read.outputs.status == '')",
     "needs.read.result == 'success'"),
    ("run when the gate succeeded", "publish", None, "if", "needs.gate.result == 'success' && ", ""),
    ("stay skipped when read was skipped", "publish", None, "if", "needs.read.result != 'skipped' && ", ""),
    ("skip the download after a cut-off read", "publish", "receive", "if", "needs.read.result == 'success'", "true"),
    ("keep the issue step after a cut-off read", "publish", "issue", "if", "always() && ", ""),
    ("keep the issue step on a cut-off read only", "publish", "issue", "if", "needs.read.outputs.status == ''", "false"),
    ("tell the issue step how read ended", "publish", "issue", "env", None, "success"),
]


def _read_step(document, uses):
    return next(step for step in document["jobs"]["read"]["steps"]
                if uses in str(step.get("uses")) and "artificial-analysis" in str((step.get("with") or {}).get("name")))


# Breaks of the wiring that carries the answers of Artificial Analysis from one run to the next: (what stops being
# done, how the workflow document is broken).
DAY_ANSWERS_MUTATIONS = [
    ("upload the artifact under the name the gate looks for",
     lambda document: _read_step(document, "upload-artifact")["with"].update(name="another-name")),
    ("download the artifact of the run the gate found",
     lambda document: _read_step(document, "download-artifact")["with"].update({"run-id": "${{ github.run_id }}"})),
    ("let the read job read another run's artifacts",
     lambda document: document["jobs"]["read"]["permissions"].pop("actions")),
    ("upload the file it downloads",
     lambda document: _read_step(document, "upload-artifact")["with"].update(path="${{ runner.temp }}/other.json")),
    ("give the script the file it downloads",
     lambda document: next(step for step in document["jobs"]["read"]["steps"] if step.get("id") == "drift").update(
         run=next(step for step in document["jobs"]["read"]["steps"] if step.get("id") == "drift")["run"].replace(
             "artificial_analysis/answers.json", "elsewhere.json"))),
    ("hand over the run the gate's step found",
     lambda document: document["jobs"]["gate"]["outputs"].update(day_answers_run="")),
]


def run_attempts_selftest():
    wrong, _ = attempts_wrong()
    if wrong:
        print("the gate and the issue step fail their own scenarios before anything is broken:")
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    scripts = {"gate": named_step("gate", GATE_STEP)[1]["with"]["script"],
               "issue": named_step("publish", ISSUE_STEP)[1]["with"]["script"],
               "day": named_step("gate", DAY_ANSWERS_STEP)[1]["with"]["script"]}
    failures = 0
    for which, label, old, new in ATTEMPT_MUTATIONS:
        if scripts[which].count(old) != 1:
            failures += 1
            print("selftest: the text of the %s step that should %s has moved: %r" % (which, label, old))
            continue
        broken = dict(scripts, **{which: scripts[which].replace(old, new, 1)})
        try:
            noticed = bool(attempts_wrong(broken["gate"], broken["issue"], broken["day"])[0])
        except SystemExit as error:
            failures += 1
            print("selftest: breaking the %s step that should %s left a script that does not run: %s"
                  % (which, label, str(error)[:200]))
            continue
        if noticed:
            print("selftest: ok -- some scenario notices a %s step that stops: %s" % (which, label))
        else:
            failures += 1
            print("selftest: FAILED -- no scenario notices a %s step that stops: %s" % (which, label))
    document = named_step("gate", GATE_STEP)[0]
    moved = yaml.safe_load(yaml.safe_dump(document))
    on = moved.get("on", moved.get(True))
    on["schedule"] = list(reversed(on["schedule"]))
    if schedule_problem(moved) is None:
        failures += 1
        print("selftest: FAILED -- crons reordered without the gate's SCHEDULES go unnoticed")
    else:
        print("selftest: ok -- crons reordered without the gate's SCHEDULES are noticed")
    for label, change in DAY_ANSWERS_MUTATIONS:
        broken = yaml.safe_load(yaml.safe_dump(document))
        change(broken)
        if day_answers_problem(broken) is None:
            failures += 1
            print("selftest: FAILED -- a workflow that does not %s goes unnoticed" % label)
        else:
            print("selftest: ok -- a workflow that does not %s is noticed" % label)
    for label, job, step, key, old, new in CUT_OFF_MUTATIONS:
        broken = yaml.safe_load(yaml.safe_dump(document))
        target = broken["jobs"][job] if step is None else next(
            each for each in broken["jobs"][job]["steps"] if each.get("id") == step)
        if key == "env":
            target["env"]["READ_RESULT"] = new
        elif old not in str(target.get(key)):
            failures += 1
            print("selftest: the text that should %s has moved: %r" % (label, old))
            continue
        else:
            target[key] = str(target[key]).replace(old, new)
        if schedule_problem(broken) is None:
            failures += 1
            print("selftest: FAILED -- a publish job that does not %s goes unnoticed" % label)
        else:
            print("selftest: ok -- a publish job that does not %s is noticed" % label)
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the gate and the issue step as expected, %d broken guard(s) "
          "of theirs noticed, a schedule out of step with the gate and %d broken wirings of the day's answers."
          % (len(ATTEMPT_MUTATIONS), len(DAY_ANSWERS_MUTATIONS)))
    return 0


# ---------------------------------------------------------------------------------------------------
# The gate's additions guard, held to the builder it reads back
# ---------------------------------------------------------------------------------------------------
# The pull request of the ready additions merges itself when the gate's "additions guard" finds that the head is main
# with lines put in, each of a shape the builder writes. The gate cannot load the builder, so it carries its own tables
# (the labels of the providers, the cells of a row, the modes) and its own reading of an entry. Two things keep them
# true: the tables are compared with the builder's here, and the guard is played on what the builder writes, which it
# must accept, and on what the builder writes for a model to verify, whose comment says "not verified", which it must
# refuse. This is the one place the two are ever run against each other.

ADDITIONS_GUARD_BEGIN, ADDITIONS_GUARD_END = "// BEGIN additions guard", "// END additions guard"

ADDITIONS_GUARD_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const guards = require(input.guards);
const builder = new Function(...Object.keys(guards), input.builder + '\nreturn { additionsTemplate, additionCompanions, ADDITION_PROVIDERS, ADDITION_USAGES, ADDITION_NOT_KNOWN, ADDITION_LEVEL, ADDITION_REASON, ADDITION_READY_CELLS, ADDITION_UNMEASURED, ADDITION_UNMEASURED_REASON, ADDITION_VERIFIED_BILLING, ADDITION_SPECIALISED, ADDITION_SPECIALISED_VERIFIED_REASON, ADDITION_NAMED_VERIFIED_REASON, ADDITION_REPLACED_OPENING, ADDITION_REPLACEMENT_CATALOGUES, additionRepointedNote, ADDITION_PAID_BILLING, additionOlderNote, additionReplacingNote };')(...Object.values(guards));
const guard = new Function(...Object.keys(guards), input.guard + '\nreturn { addReplacedNames, ADD_NOTE_PAID_REPLACED, ADD_NOTE_REPLACING, additionsProblem, additionsCompanionProblem, ADD_LABELS, ADD_PROVIDER_CELLS, ADD_ROW_CELLS, ADD_MODES, ADD_SPECIALISED, ADD_SPECIALISED_KEPT_REASON, ADD_NAMED_KEPT_REASON, ADD_NAMED_CELLS, ADD_NAMED_HEADING, ADD_REPLACED_OPENING, ADD_NOTE_REPOINTED, ADD_REPLACEMENT_CATALOGUES };')(...Object.values(guards));
const order = new Function(input.order + '\nreturn { orderProblem };')();
const HEAD = /\{%-?\s*set\s+head\s*=\s*\{([\s\S]*?)\}\s*-?%\}/;
const same = (a, b) => JSON.stringify([...new Set(a)].sort()) === JSON.stringify([...new Set(b)].sort());
const tables = [];
if (!same(Object.values(builder.ADDITION_PROVIDERS).map((each) => each.label), guard.ADD_LABELS)) tables.push('the labels of the providers');
if (!same(Object.values(builder.ADDITION_PROVIDERS).map((each) => each.cell), guard.ADD_PROVIDER_CELLS)) tables.push('the provider cells of a row of the routing document');
const cells = [builder.ADDITION_NOT_KNOWN, builder.ADDITION_LEVEL, builder.ADDITION_REASON, ...Object.values(builder.ADDITION_READY_CELLS),
  builder.ADDITION_UNMEASURED, builder.ADDITION_UNMEASURED_REASON, builder.ADDITION_VERIFIED_BILLING, builder.ADDITION_PAID_BILLING];
const sorted = (object) => JSON.stringify(Object.entries(object).sort());
if (![false, true].every((voted) => guard.ADD_NOTE_PAID_REPLACED.test(builder.additionOlderNote('anthropic', 'a-9-b', '2026-01-02', voted)))) tables.push('the comment written above a paid model that is replaced');
if (!guard.ADD_NOTE_REPLACING.test(`  # ${builder.additionReplacingNote('anthropic', '2026-01-02')}`)) tables.push('the comment written above a paid model that takes a place');
const note = Object.keys(builder.ADDITION_REPLACEMENT_CATALOGUES).map((provider) => builder.additionRepointedNote(provider, 'a-9-b', '2026-01-02'));
if (note.length === 0 || !note.every((line) => guard.ADD_NOTE_REPOINTED.test(line))) tables.push('the comment written when a version is gone');
if (String(builder.ADDITION_REPLACED_OPENING) !== String(guard.ADD_REPLACED_OPENING)) tables.push('how the comment of an older version opens');
if (sorted(Object.fromEntries(Object.entries(builder.ADDITION_REPLACEMENT_CATALOGUES).map(([provider, cited]) => [builder.ADDITION_PROVIDERS[provider].prefix, cited]))) !== sorted(guard.ADD_REPLACEMENT_CATALOGUES)) tables.push('the catalogues that state what two versions are compared on');
if (!same(cells, guard.ADD_ROW_CELLS)) tables.push('the cells of a row of the routing document');
const modes = Object.fromEntries(Object.values(builder.ADDITION_USAGES).map((each) => [each.mode, each.group]));
if (JSON.stringify(Object.entries(modes).sort()) !== JSON.stringify(Object.entries(guard.ADD_MODES).sort())) tables.push('the modes and their groups');
if (sorted(builder.ADDITION_SPECIALISED) !== sorted(guard.ADD_SPECIALISED)) tables.push('the kinds of specialised model');
if (builder.ADDITION_SPECIALISED_VERIFIED_REASON('2026-01-02') !== guard.ADD_SPECIALISED_KEPT_REASON('2026-01-02')
  || builder.ADDITION_NAMED_VERIFIED_REASON('2026-01-02') !== guard.ADD_NAMED_KEPT_REASON('2026-01-02')) tables.push('the reasons of the declarations of a specialised model a person kept');
if (sorted(guard.ADD_NAMED_CELLS) !== sorted({ Facturation: builder.ADDITION_VERIFIED_BILLING, Niveau: builder.ADDITION_READY_CELLS.Niveau, Indice: '—', Délai: '—' })) tables.push('the cells of the row of a specialised model a person kept');
if (guard.ADD_NAMED_HEADING !== '### Entrées appelées par leur nom' || !input.builder.includes(`'${guard.ADD_NAMED_HEADING}'`)) tables.push('the heading of the section of the entries called by name');
const out = input.cases.map((c) => {
  const built = builder.additionsTemplate(c.base, c.date, c.kind, c.items);
  if (built.problem) return { skipped: built.problem };
  const companions = builder.additionCompanions(input.routing, input.compose, built.slotted, c.kind, built.named, built.replaced, built.text);
  if (companions.problem) return { skipped: companions.problem };
  // The gate puts the head table back to the base's before it reads the additions: through its order guard where that reads the
  // builder's text (its cascades written one slot to a condition, as the generator rewrites them), else by the table alone.
  const ordered = order.orderProblem(c.base, built.text, false, true, guard.addReplacedNames(c.base, built.text));
  const text = ordered.problem ? built.text.replace(HEAD, () => HEAD.exec(c.base)[0]) : ordered.rebuilt;
  const found = guard.additionsProblem(c.base, text);
  const result = { template: found.problem ?? null, entries: found.problem ? 0 : found.entries.length, order: ordered.problem ?? null };
  if (!found.problem) {
    if (companions.routing !== input.routing) result.routing = guard.additionsCompanionProblem('docs/ROUTING.md', input.routing, companions.routing, found);
    if (companions.compose !== input.compose) result.compose = guard.additionsCompanionProblem('.github/scripts/check_compose_template.py', input.compose, companions.compose, found);
  }
  return result;
});
process.stdout.write(JSON.stringify({ tables, out, cells: Object.fromEntries(Object.entries(builder.ADDITION_PROVIDERS).map(([name, each]) => [name, each.cell])), catalogues: builder.ADDITION_REPLACEMENT_CATALOGUES }));
"""


def load_additions_guard():
    """The gate's block, after checking that the gate asks it of the template on the merge base and the head and of each
    file beside it, and refuses on a problem."""
    document = step_files.load(GATE_WORKFLOW)
    script = next(step for step in document["jobs"]["merge"]["steps"] if step.get("id") == "merge")["with"]["script"]
    if script.count(ADDITIONS_GUARD_BEGIN) != 1 or script.count(ADDITIONS_GUARD_END) != 1:
        raise SystemExit("the gate's script must hold the markers %r and %r once each" % (ADDITIONS_GUARD_BEGIN, ADDITIONS_GUARD_END))
    for pattern, what in (
            (r"const ordered = orderProblem\(baseTemplate, headTemplate, removals, adds, adds \? addReplacedNames\(baseTemplate, headTemplate\) : new Set\(\)\);",
             "put the head of the additions back in the base's order before it reads it"),
            (r"const found = additionsProblem\(baseTemplate, ordered\.rebuilt\);\s*if \(found\.problem\) \{",
             "ask the additions guard of the template on the merge base and the head put back in its order"),
            (r"const kept = addWithoutReplaced\(each\.filename, baseText, found\);\s*const onlyMoved = headText === kept && \(kept !== baseText \|\| \(reordered\(each\) && headTextRead !== baseText\)\);\s*"
             r"const problem = onlyMoved \? null : additionsCompanionProblem\(each\.filename, baseText, headText, found\);",
             "ask the additions guard of each file beside the template, on the merge base and the head put back in its order")):
        if not re.search(pattern, script):
            raise SystemExit("the gate does not %s" % what)
    return script.split(ADDITIONS_GUARD_BEGIN, 1)[1].split(ADDITIONS_GUARD_END, 1)[0]


def additions_guard_wrong(guard=None, builder=None):
    """([(scenario, what went wrong)], how many were played): the tables of the guard against the builder's, the guard
    on the entries the builder writes for models that are ready (accepted, a template and each file beside it), and
    on those it writes for models to verify (refused)."""
    guard = load_additions_guard() if guard is None else guard
    builder = load_builder() if builder is None else builder
    real, _, cases = additions_cases()
    miniature = drift_selftest_module().ADDITIONS_TEMPLATE
    played = []
    for name, base, date, kind, items, expected in cases:
        # The miniature template has providers in no data group the real table gives them: only the real file, and the
        # files a run wrote entries in, say what the guard must accept.
        # A model written in the place of a head stands first in its cascade until the generator orders the file, which
        # the publish job does before the gate reads it: the builder's own text is nothing the gate is asked.
        if expected is not None or base == miniature or name.startswith("miniature") or name == HEAD_REPLACED:
            continue
        played.append((name, base, date, kind, items))
    routing, compose = companion_bases()
    answer = node(ADDITIONS_GUARD_HARNESS, {
        "guard": guard, "builder": builder, "guards": str(ROOT / SHARED_GUARDS), "order": load_gate_order_guard(), "routing": routing, "compose": compose,
        "cases": [{"base": base, "date": date, "kind": kind, "items": items} for _, base, date, kind, items in played]})
    wrong = [("the tables", "the gate's table of %s is not the builder's" % table) for table in answer["tables"]]
    if answer["cells"] != drift_module().PROVIDER_ROUTING_CELLS:
        wrong.append(("the tables", "the builder's provider cells of a row of the routing document are not the drift script's"))
    if answer["catalogues"] != drift_module().REPLACEMENT_CATALOGUES:
        wrong.append(("the tables", "the builder's catalogues of what two versions are compared on are not the drift script's"))
    ready = refused = 0
    for (name, _base, _date, kind, _items), got in zip(played, answer["out"]):
        if "skipped" in got:
            continue
        if kind == "ready":
            ready += 1
            # The decision models widen the row of their router: the order guard of the gate reads that row as it is, whole.
            if name.startswith("real template: decision models") and got.get("order"):
                wrong.append((name, "the order guard of the gate refuses the head row the builder writes: %s" % got["order"]))
            for where in ("template", "routing", "compose"):
                if got.get(where):
                    wrong.append((name, "the gate refuses what the builder writes for a ready model (%s): %s" % (where, got[where])))
        elif got["template"] is not None:
            refused += 1
    # A model to verify of a provider whose page states its free tier (Cloudflare's) is written under the same
    # comment as a ready one, which no guard can tell apart: the branch does, and the gate takes only the ready one's.
    if refused == 0:
        wrong.append(("the models to verify", "the gate accepts everything the builder writes for models to verify, so it refuses nothing of their shape"))
    if ready == 0:
        wrong.append(("the ready models", "no scenario of ready models was played, so the guard is held to nothing"))
    return wrong, len(played)


# What breaks in the guard, one at a time: (what it stops doing, its text, its replacement).
ADDITIONS_GUARD_BREAKS = (
    ("hold its labels to the builder's", "'OVHcloud', 'Requesty',", "'Requesty',"),
    ("hold its provider cells to the builder's", "'![Groq][badge-Groq]',", "'![Groq][badge-Groq!]',"),
    ("hold its row cells to the builder's", "'non mesuré',", "'non mesuré!',"),
    ("hold its modes to the builder's", "audio_speech: 'TTS',", "audio_speech: 'TTS2',"),
    ("accept the comment of a free model", "const ADD_NOTE_FREE = /^  # Proposed by", "const ADD_NOTE_FREE = /^  # Proposd by"),
    ("hold the comment of a version that is gone to the builder's", "at prices this one undercuts by less than 10 % \\(", "at prices this one undercuts by 10 % \\("),
    ("hold how the comment of an older version opens to the builder's", "an older (?:version|snapshot) of /;\nconst ADD_NOTE_REPOINTED", "an older version of /;\nconst ADD_NOTE_REPOINTED"),
    ("hold the catalogues two versions are compared on to the builder's", "const ADD_REPLACEMENT_CATALOGUES = { 'vercel_ai_gateway/':", "const ADD_REPLACEMENT_CATALOGUES = { 'vercel/':"),
    ("accept a comment pointed at another version", "if (pointed[2] !== ADD_REPLACEMENT_CATALOGUES[prefix]) return", "if (true) return"),
    ("accept an older version written active again", "(old.uncallable || old.replaced !== null) &&", "old.uncallable &&"),
    ("accept a slot at the tail of a cascade", "if (heading < 0 || !ADD_CASCADE.test(before[heading])) return 'a slot is written outside the members of a cascade';",
     "return 'a slot is refused';"),
    ("accept the entry a model of a keyless gateway is", "if (header ? anchor.fields.Authorization !== '' : anchor.fields.Authorization !== undefined) return",
     "if (true) return"),
    ("hold its kinds of specialised model to the builder's", "classifier: { en: 'a classifier', fr: 'un classifieur' },",
     "classifier: { en: 'a classifier', fr: 'un classifieur!' },"),
    ("hold its reason of a specialised model a person kept to the builder's", "confirmed by a person on ${day}: a specialised model",
     "confirmed on ${day}: a specialised model"),
    ("hold its cells of the row of a specialised model a person kept to the builder's", "Niveau: 'non fixé : la veille ne règle aucun niveau',",
     "Niveau: 'non fixé',"),
    ("accept the declaration of a specialised model a person kept in the compose check", "if (!found || !kept.has(found[1])) return null;",
     "return null;"),
    ("accept the row of a specialised model a person kept in the routing document", "if (!named || !kept.has(named[1])) return null;",
     "return null;"),
)


def run_additions_guard_selftest():
    guard = load_additions_guard()
    wrong, played = additions_guard_wrong(guard)
    if wrong:
        print("selftest: the additions guard fails its own scenarios before anything is broken:")
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    failures = 0
    noticed_each = breaks_noticed(guard, ADDITIONS_GUARD_BREAKS, lambda broken: additions_guard_wrong(broken)[0])
    for (label, old, _), broken in zip(ADDITIONS_GUARD_BREAKS, noticed_each):
        if broken is None:
            print("selftest: the text of the additions guard that should %s has moved: %r" % (label, old))
            failures += 1
            continue
        if isinstance(broken, SystemExit):
            raise broken
        if broken:
            print("selftest: ok -- some scenario notices an additions guard that stops to %s: %s" % (label, broken[0][0]))
        else:
            print("selftest: FAILED -- no scenario notices an additions guard that stops to %s" % label)
            failures += 1
    return 1 if failures else 0

# ---------------------------------------------------------------------------------------------------
# The decisions a person takes by reacting to the comment of a model of the pull request to verify
# ---------------------------------------------------------------------------------------------------

DECISIONS_STEP = "Read the decisions a person took by reacting to a comment"
DECISIONS_BEGIN, DECISIONS_END = "// BEGIN decisions", "// END decisions"
COMMENTS_BEGIN, COMMENTS_END = "// BEGIN decision comments", "// END decision comments"
MAIN_TEMPLATE = "model_list:\n  - model_name: old\n"
BOX_PROVIDER, BOX_ID = "gemini", "gemini-9-pro"
OTHER_ID = "gemini-9-flash"

COMMENT_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const make = new Function('DECIDERS', 'github', 'owner', 'repo', 'process', input.block + '\nreturn decisionComment;');
const decisionComment = make(['tigerblue77'], null, 'o', 'r', { env: {} });
process.stdout.write(JSON.stringify(input.cases.map(([provider, id, item]) => decisionComment(provider, id, item))));
"""


# The text the step gives the issue of the doubtful links, from the same block of its code.
VOTES_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const make = new Function('DECIDERS', 'github', 'owner', 'repo', 'process', input.block + '\nreturn VOTES_BODY;');
process.stdout.write(JSON.stringify(make(['tigerblue77'], null, 'o', 'r', { env: input.env })));
"""


def votes_body(env):
    """The body the step gives the issue of the doubtful links, as its own code writes it with "env"."""
    return node(VOTES_HARNESS, {"block": decision_comment_block(), "env": env})


@functools.lru_cache(maxsize=None)
def decision_comment_block():
    script = step_document()[1]["with"]["script"]
    if script.count(COMMENTS_BEGIN) != 1 or script.count(COMMENTS_END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each" % (COMMENTS_BEGIN, COMMENTS_END))
    return script.split(COMMENTS_BEGIN, 1)[1].split(COMMENTS_END, 1)[0]


def decision_comment_functions():
    """A function (provider, id, active) -> the text of the comment the step posts, as the step's own code writes it.

    An inactive one is the text older runs left on a model no longer to verify, under the "decided" marker, which the step
    now deletes and the gate never read."""
    cache = {}

    def comment(provider, identifier, active=True, item=None):
        if not active:
            return "<!-- LiteLLM-model-drift-decided: %s/%s -->\n\n**`%s/%s`** : ce modèle n'est plus à vérifier ici.\n" % (
                provider, identifier, provider, identifier)
        key = (provider, identifier, json.dumps(item, sort_keys=True))
        if key not in cache:
            cache[key] = node(COMMENT_HARNESS, {"block": decision_comment_block(), "cases": [[provider, identifier, item]]})[0]
        return cache[key]
    return comment


# Plays the step of the gate that reads the decisions against a made-up GitHub: the pull request to verify with its comments
# and their reactions, and the branch of the ready one with its commits and its template.
DECISIONS_HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

async function play(scenario) {
  const run = new AsyncFunction('github', 'context', 'core', 'process', 'require', input.script);
  const calls = [];
  const warnings = [];
  const outputs = {};
  const record = (name, args) => calls.push({ name, args });
  const fail = (message, status) => Object.assign(new Error(message), { status });
  const github = { paginate: async (method, args) => (await method(args)).data, rest: {
    pulls: {
      list: async (args) => {
        record('pulls.list', args);
        if (scenario.broken === 'pulls') throw fail('made-up failure', 500);
        const branch = args.head.split(':')[1];
        return { data: (scenario.pulls ?? []).filter((pull) => pull.head === branch) };
      },
    },
    issues: {
      // A comment that names an issue or a pull request is listed on that one alone; one that names none, on every one.
      listComments: async (args) => {
        record('issues.listComments', args);
        return { data: (scenario.comments ?? []).filter((comment) => comment.issue === undefined || comment.issue === args.issue_number)
          .map((comment) => Object.assign({ updated_at: '2026-11-29T03:19:00Z' }, comment)) };
      },
      listForRepo: async (args) => {
        record('issues.listForRepo', args);
        if (scenario.broken === 'issues') throw fail('made-up failure', 500);
        return { data: (scenario.issues ?? []).filter((issue) => args.state === 'all' || issue.state === args.state) };
      },
    },
    reactions: {
      listForIssueComment: async (args) => {
        record('reactions.listForIssueComment', args);
        return { data: (scenario.reactions ?? {})[String(args.comment_id)] ?? [] };
      },
    },
    git: {
      getRef: async (args) => {
        record('git.getRef', args);
        const ref = (scenario.refs ?? {})[args.ref.replace(/^heads\//, '')];
        if (!ref) throw fail('Not Found', 404);
        return { data: { object: { sha: ref.sha } } };
      },
    },
    repos: {
      compareCommitsWithBasehead: async (args) => {
        record('repos.compare', args);
        const ref = Object.values(scenario.refs ?? {}).find((each) => each.sha === args.basehead.split('...')[1]);
        const commits = (ref?.commits ?? []).map((each) => ({ commit: { author: { name: each.author } }, parents: each.parents }));
        return { data: { commits, total_commits: commits.length + (ref?.hidden ?? 0) } };
      },
      getContent: async (args) => {
        record('repos.getContent', args);
        const ref = Object.values(scenario.refs ?? {}).find((each) => each.sha === args.ref);
        const text = args.ref === 'main' ? scenario.main : ref?.text;
        if (text === undefined) throw fail('no file at ' + args.ref, 404);
        return { data: { type: 'file', encoding: 'base64', content: Buffer.from(text).toString('base64') } };
      },
    },
  } };
  const core = {
    notice: () => {},
    warning: (message) => warnings.push(String(message)),
    setFailed: (message) => warnings.push('FAILED ' + String(message)),
    setOutput: (name, value) => { outputs[name] = value; },
  };
  const context = { repo: { owner: 'o', repo: 'r' }, runId: 4 };
  let crashed = null;
  try {
    await run(github, context, core, { env: scenario.env }, require);
  } catch (error) {
    crashed = String(error && error.stack || error);
  }
  return { calls, warnings, outputs, crashed };
}

(async () => {
  const out = [];
  for (const scenario of input.scenarios) out.push(await play(scenario));
  process.stdout.write(JSON.stringify(out));
})();
"""


def decisions_script():
    step = named_step("gate", DECISIONS_STEP)[1]
    script = step["with"]["script"]
    if script.count(DECISIONS_BEGIN) != 1 or script.count(DECISIONS_END) != 1:
        raise SystemExit("the step %r must hold the markers %r and %r once each" % (DECISIONS_STEP, DECISIONS_BEGIN, DECISIONS_END))
    return step, script


def decisions_env():
    step, _ = decisions_script()
    return {key: str(value) for key, value in step["env"].items() if "${{" not in str(value)}


def decisions_scenarios():
    """[(name, scenario, check)] for the decisions step."""
    env = decisions_env()
    verify_branch, ready_branch = env["ADDITIONS_TO_VERIFY_BRANCH"], env["ADDITIONS_BRANCH"]
    comment_text = decision_comment_functions()
    out = []
    bot = "github-actions[bot]"
    edited = "2026-11-29T03:19:00Z"
    later, earlier = "2026-11-30T09:00:00Z", "2026-11-29T01:00:00Z"

    def pull(number=8, branch=verify_branch):
        return {"number": number, "head": branch}

    def comment(identifier, full, login=bot, text=None, active=True, updated=edited):
        provider, model = full.split("/", 1)
        return {"id": identifier, "user": {"login": login}, "updated_at": updated,
                "body": comment_text(provider, model, active) if text is None else text}

    def react(login, content, when=later):
        return {"user": {"login": login}, "content": content, "created_at": when}

    def votes(number=60, login=bot, title=None, body=None, state="open", pull_request=False):
        """The issue of the doubtful links, as the publish job opens it, or spelt otherwise."""
        issue = {"number": number, "user": {"login": login}, "state": state,
                 "title": env["VOTES_ISSUE_TITLE"] if title is None else title,
                 "body": env["VOTES_ISSUE_MARKER"] + "\n\nLa veille quotidienne...\n" if body is None else body}
        if pull_request:
            issue["pull_request"] = {"url": "x"}
        return issue

    def case(name, check, comments=None, reactions=None, refs=None, main=MAIN_TEMPLATE, pulls=None, issues=None, **extra):
        scenario = {"env": dict(env), "refs": refs or {}, "main": main, "pulls": [pull()] if pulls is None else pulls,
                    "issues": issues or [], "comments": comments or [], "reactions": reactions or {}}
        scenario.update(extra)
        out.append((name, scenario, check))

    def decided(result):
        return json.loads(result["outputs"]["decisions"])

    def first(*checks):
        return next((why for ok, why in checks if not ok), None)

    def nothing(result):
        data = decided(result)
        return data["decisions"] == [] and data["notes"] == []

    full = "%s/%s" % (BOX_PROVIDER, BOX_ID)
    mine = comment(10, full)
    wanted = dict(provider=BOX_PROVIDER, id=BOX_ID, by="tigerblue77", on="2026-11-30")
    case("no pull request and no branch: nothing is decided",
         lambda r: first((nothing(r), "something was decided: %s" % r["outputs"]), (not r["crashed"], r["crashed"])), pulls=[])
    case("a comment nobody reacted to decides nothing",
         lambda r: first((nothing(r), "something was decided")), comments=[mine])
    case("a thumbs up of the maintainer on the workflow's comment keeps the model, on the day of the reaction",
         lambda r: first((decided(r)["decisions"] == [dict(action="keep", **wanted)], "decided %s" % r["outputs"]),
                         (decided(r)["notes"] == [], "a note")),
         comments=[mine], reactions={"10": [react("tigerblue77", "+1")]})
    case("a thumbs down sets the model aside",
         lambda r: first((decided(r)["decisions"] == [dict(action="drop", **wanted)], "decided %s" % r["outputs"])),
         comments=[mine], reactions={"10": [react("tigerblue77", "-1")]})
    case("both reactions of the maintainer decide nothing, and say so",
         lambda r: first((decided(r)["decisions"] == [], "decided"),
                         (decided(r)["notes"] == [dict(provider=BOX_PROVIDER, id=BOX_ID, code="both")], "notes %s" % r["outputs"])),
         comments=[mine], reactions={"10": [react("tigerblue77", "+1"), react("tigerblue77", "-1", "2026-11-30T10:00:00Z")]})
    case("the reactions of anybody else decide nothing, and are no reason to say anything",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         comments=[mine], reactions={"10": [react("mallory", "+1"), react("mallory", "-1"), react("tigerblue77-bis", "+1")]})
    case("a reaction of somebody else beside the maintainer's is not counted against it",
         lambda r: first((decided(r)["decisions"] == [dict(action="keep", **wanted)], "decided %s" % r["outputs"]),
                         (decided(r)["notes"] == [], "a note")),
         comments=[mine], reactions={"10": [react("mallory", "-1"), react("tigerblue77", "+1")]})
    case("a reaction posted before the comment was last edited is not counted",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         comments=[mine], reactions={"10": [react("tigerblue77", "+1", earlier)]})
    case("a reaction of another kind decides nothing",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         comments=[mine], reactions={"10": [react("tigerblue77", "heart"), react("tigerblue77", "eyes"), react("tigerblue77", "rocket")]})
    case("a comment somebody else wrote is not read, whatever it says and whoever reacted, and its reactions are not even asked",
         lambda r: first((nothing(r), "decided %s" % r["outputs"]),
                         (not any(call["name"] == "reactions.listForIssueComment" for call in r["calls"]), "the reactions of a stranger's comment were read")),
         comments=[comment(10, full, login="mallory")], reactions={"10": [react("tigerblue77", "+1")]})
    case("the App's bot is the workflow's when its slug is given, and a stranger's bot name is not",
         lambda r: first((decided(r)["decisions"] == [dict(action="keep", **wanted)], "decided %s" % r["outputs"])),
         comments=[comment(10, full, login="drift-app[bot]"), comment(11, "gemini/%s" % OTHER_ID, login="other-app[bot]")],
         reactions={"10": [react("tigerblue77", "+1")], "11": [react("tigerblue77", "+1")]}, env=dict(env, APP_SLUG="drift-app"))
    case("with no App slug, the App's bot is nobody's",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         comments=[comment(10, full, login="drift-app[bot]")], reactions={"10": [react("tigerblue77", "+1")]})
    case("a comment an older run closed, under the marker of a decided model, is not read",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         comments=[comment(10, full, active=False)], reactions={"10": [react("tigerblue77", "+1")]})
    for label, text in (("with the marker after another line", "hello\n" + comment_text(BOX_PROVIDER, BOX_ID, True)),
                        ("with a marker of a model spelt oddly", "<!-- LiteLLM-model-drift-decision: gemini/a//b -->\nx\n"),
                        ("with a marker of a provider in capitals", "<!-- LiteLLM-model-drift-decision: Gemini/x -->\nx\n"),
                        ("with no marker", "👍 keep it\n"), ("with no body", None)):
        case("a comment %s is no comment of the workflow's" % label, lambda r: first((nothing(r), "decided %s" % r["outputs"])),
             comments=[comment(10, full, text=text) if text is not None else {"id": 10, "user": {"login": bot}, "body": None, "updated_at": edited}],
             reactions={"10": [react("tigerblue77", "+1")]})
    case("two models are decided by their own comments",
         lambda r: first((sorted(entry["id"] for entry in decided(r)["decisions"]) == sorted([BOX_ID, OTHER_ID]), "decided %s" % r["outputs"]),
                         ({entry["id"]: entry["action"] for entry in decided(r)["decisions"]} == {BOX_ID: "keep", OTHER_ID: "drop"}, "the wrong choices")),
         comments=[mine, comment(11, "gemini/%s" % OTHER_ID)], reactions={"10": [react("tigerblue77", "+1")], "11": [react("tigerblue77", "-1")]})
    case("the comments are read from the pull request of the branch to verify, and from no other",
         lambda r: first((nothing(r), "decided"), (sorted(call["args"]["head"].split(":", 1)[1] for call in r["calls"] if call["name"] == "pulls.list")
                                                   == [verify_branch], "another branch")),
         pulls=[pull(9, "claude/another")], comments=[mine], reactions={"10": [react("tigerblue77", "+1")]})
    # A doubtful link is decided as a model to verify is: a comment of the workflow's on the issue of the doubtful links, whose marker
    # names "link" where a model's names its provider. An issue, since the pull request of the sheets merges itself before a vote is read.
    link_id = "gemma-4-26b-vercel~lmarena~gemma426ba4b"
    link_full = "link/" + link_id
    link_wanted = dict(provider="link", id=link_id, by="tigerblue77", on="2026-11-30")
    on_issue = dict(comment(20, link_full), issue=60)
    case("a thumbs up on the comment of a doubtful link, on the issue of the votes, decides it",
         lambda r: first((decided(r)["decisions"] == [dict(action="keep", **link_wanted)], "decided %s" % r["outputs"]),
                         (all(call["args"]["state"] == "open" for call in r["calls"] if call["name"] == "issues.listForRepo"),
                          "the issues read are not the open ones")),
         pulls=[], issues=[votes()], comments=[on_issue], reactions={"20": [react("tigerblue77", "+1")]})
    case("a thumbs down on it says it is not that model",
         lambda r: first((decided(r)["decisions"] == [dict(action="drop", **link_wanted)], "decided %s" % r["outputs"])),
         pulls=[], issues=[votes()], comments=[on_issue], reactions={"20": [react("tigerblue77", "-1")]})
    case("the votes of the issue and of the pull request to verify are read together",
         lambda r: first((sorted(entry["provider"] for entry in decided(r)["decisions"]) == sorted(["link", BOX_PROVIDER]), "decided %s" % r["outputs"])),
         issues=[votes()], comments=[on_issue, dict(mine, issue=8)],
         reactions={"20": [react("tigerblue77", "+1")], "10": [react("tigerblue77", "-1")]})
    for label, issue in (("written by somebody else", votes(login="mallory")), ("of another title", votes(title="Autre chose")),
                         ("whose body does not start with the marker", votes(body="hello\n" + env["VOTES_ISSUE_MARKER"])),
                         ("that is a pull request", votes(pull_request=True)), ("that is closed", votes(state="closed"))):
        case("the comments of an issue %s decide nothing" % label,
             lambda r: first((nothing(r), "decided %s" % r["outputs"])),
             pulls=[], issues=[issue], comments=[on_issue], reactions={"20": [react("tigerblue77", "+1")]})
    case("the oldest of two issues of the votes is the one read",
         lambda r: first((decided(r)["decisions"] == [dict(action="keep", **link_wanted)], "decided %s" % r["outputs"])),
         pulls=[], issues=[votes(number=70), votes()], comments=[on_issue, dict(comment(21, link_full), issue=70)],
         reactions={"20": [react("tigerblue77", "+1")], "21": [react("tigerblue77", "-1")]})
    case("the issues that cannot be read decide nothing, and say so",
         lambda r: first((nothing(r), "decided %s" % r["outputs"]), (any("could not be read" in warning for warning in r["warnings"]), "no warning")),
         issues=[votes()], comments=[on_issue, mine], reactions={"20": [react("tigerblue77", "+1")], "10": [react("tigerblue77", "+1")]},
         broken="issues")
    case("the reaction of somebody else, or posted before the last edit, on a doubtful link decides nothing",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         pulls=[], issues=[votes()], comments=[on_issue],
         reactions={"20": [react("mallory", "+1"), react("tigerblue77", "+1", earlier)]})
    case("a comment of a doubtful link that somebody else wrote decides nothing",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         pulls=[], issues=[votes()], comments=[dict(on_issue, user={"login": "mallory"})], reactions={"20": [react("tigerblue77", "+1")]})
    case("the comment of a link an older run closed decides nothing",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         pulls=[], issues=[votes()], comments=[dict(comment(20, link_full, active=False), issue=60)], reactions={"20": [react("tigerblue77", "+1")]})

    # What the branch of the ready pull request already says is carried on, when the Actions bot wrote all of it.
    kept_line = "  # Verified by tigerblue77 on 2026-11-28: gemini/gemini-9-pro."
    set_aside = "  # drift-ignore: groq/vendor/fast-9 -- set aside by tigerblue77 on 2026-11-27"
    branch_text = MAIN_TEMPLATE + "\n" + kept_line + "\n  - model_name: x\n\n" + set_aside + "\n"
    bots = [{"author": bot, "parents": ["p"]}]

    def branch(text=branch_text, commits=bots, hidden=0):
        return {ready_branch: {"sha": "ready-sha", "text": text, "commits": commits, "hidden": hidden}}

    carried = [dict(action="keep", provider="gemini", id="gemini-9-pro", by="tigerblue77", on="2026-11-28"),
               dict(action="drop", provider="groq", id="vendor/fast-9", by="tigerblue77", on="2026-11-27")]
    case("a decision written on the branch of the ready pull request by the bot is carried on",
         lambda r: first((decided(r)["decisions"] == carried, "decided %s" % r["outputs"])), refs=branch(), pulls=[])
    case("a line of a model set aside written before it named the person is carried as the first decider's",
         lambda r: first((decided(r)["decisions"] == carried, "decided %s" % r["outputs"])), pulls=[],
         refs=branch(text=branch_text.replace("set aside by tigerblue77 on", "set aside by a person on")))
    case("a merge commit of the branch is the bot's too",
         lambda r: first((decided(r)["decisions"] == carried, "decided %s" % r["outputs"])),
         refs=branch(commits=bots + [{"author": "somebody", "parents": ["a", "b"]}]), pulls=[])
    case("nothing is carried from a branch with a commit of a person",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])),
         refs=branch(commits=bots + [{"author": "somebody", "parents": ["p"]}]), pulls=[])
    case("nothing is carried from a branch with more commits than the comparison lists",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])), refs=branch(hidden=1), pulls=[])
    case("a line of the branch that main has too is no decision of this branch",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])), refs=branch(), main=branch_text, pulls=[])
    case("a note of somebody who may not decide, or an id that is no id, is not carried",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])), pulls=[],
         refs=branch(text=MAIN_TEMPLATE + "\n  # Verified by mallory on 2026-11-28: gemini/gemini-9-pro.\n"
                     "  # Verified by tigerblue77 on 2026-11-28: gemini/a//b.\n  # Verified by tigerblue77 on yesterday: gemini/x.\n"
                     "  # drift-ignore: groq/a//b -- set aside by tigerblue77 on 2026-11-27\n"
                     "  # drift-ignore: groq/vendor/fast-9 -- set aside by mallory on 2026-11-27\n"
                     "  # drift-ignore: groq/x -- not free\n  # Verified by tigerblue77 on 2026-11-28: gemini/y. \n"))
    case("a reaction overrides what the branch carried for the same model",
         lambda r: first((decided(r)["decisions"][0] == dict(action="drop", provider="gemini", id="gemini-9-pro", by="tigerblue77", on="2026-11-30"),
                          "decided %s" % r["outputs"])),
         refs=branch(), comments=[mine], reactions={"10": [react("tigerblue77", "-1")]})
    case("a failing API decides nothing, and says so, without failing the gate",
         lambda r: first((nothing(r), "decided"), (any("could not be read" in warning for warning in r["warnings"]), "no warning"),
                         (not any(warning.startswith("FAILED") for warning in r["warnings"]), "the step failed")),
         comments=[mine], reactions={"10": [react("tigerblue77", "+1")]}, broken="pulls")
    case("a failing API decides nothing even of what the branch carried",
         lambda r: first((nothing(r), "decided %s" % r["outputs"])), refs=branch(), broken="pulls")
    many = [comment(1000 + number, "gemini/m%d" % number) for number in range(80)]
    case("at most fifty decisions are handed over",
         lambda r: first((len(decided(r)["decisions"]) == 50, "decided %d" % len(decided(r)["decisions"]))),
         comments=many, reactions={str(1000 + number): [react("tigerblue77", "+1")] for number in range(80)})
    return out


def play_decisions(script, cases):
    return node(DECISIONS_HARNESS, {"script": script, "scenarios": [scenario for _, scenario, _ in cases]})


def decisions_wrong(script=None):
    cases = decisions_scenarios()
    script = decisions_script()[1].split(DECISIONS_BEGIN, 1)[1].split(DECISIONS_END, 1)[0] if script is None else script
    wrong = []
    for (name, _, check), result in zip(cases, play_decisions(script, cases)):
        why = check(result)
        if why:
            wrong.append((name, why))
    return wrong, len(cases)


def decisions_wiring_problem():
    """Why the decisions the gate reads would not reach, or not come from, where they should, or None: the step's branches
    and the App's slug are the workflow's own, the gate holds only reads, the job that writes and the script take what the gate
    hands over, and the list of those who may decide is the same on the three sides."""
    document = step_files.load(WORKFLOW)
    step, script = decisions_script()
    env = {key: str(value) for key, value in step["env"].items()}
    publish_env = document["jobs"]["publish"]["env"]
    gate = document["jobs"]["gate"]
    for key in ("ADDITIONS_BRANCH", "ADDITIONS_TO_VERIFY_BRANCH", "VOTES_ISSUE_TITLE", "VOTES_ISSUE_MARKER"):
        if not env.get(key) or env.get(key) != publish_env.get(key):
            return "the decisions step's %s (%r) is not the publish job's (%r)" % (key, env.get(key), publish_env.get(key))
    if env.get("APP_SLUG") != "${{ vars.MODEL_DRIFT_APP_SLUG }}":
        return "the decisions step does not read the App's slug, so it would not know the App's bot for the workflow's"
    publish = named_step("publish", STEP)[1]
    if publish["env"].get("APP_SLUG") != "${{ vars.MODEL_DRIFT_APP_SLUG }}":
        return "the step that posts the comments does not know the App's slug, so it would not find the App's own"
    if publish["env"].get("VOTES_TOKEN") != "${{ github.token }}":
        return ("the step that keeps the issue of the doubtful links does not write it with GITHUB_TOKEN, so its comments would not be "
                "the Actions bot's, the one author the gate reads them from")
    if (ROOT / ".github" / "workflows" / "LiteLLM_model_drift_body_edits.yml").exists():
        return "a workflow that records who edits a body is left, which nothing reads any more"
    for permission in ("actions", "contents", "issues", "pull-requests"):
        if gate["permissions"].get(permission) != "read":
            return "the gate holds no read of %s, which the decisions step needs" % permission
    if any(str(value) != "read" for value in gate["permissions"].values()):
        return "the gate holds more than a read"
    if gate["outputs"].get("decisions") != "${{ steps.decisions.outputs.decisions }}":
        return "the gate does not hand over what the decisions step wrote"
    if "${{ needs.gate.outputs.decisions }}" not in json.dumps(publish["env"]):
        return "the step that writes the pull requests does not read the decisions the gate attested"
    read_env = next(each for each in document["jobs"]["read"]["steps"] if each.get("id") == "drift")["env"]
    if read_env.get("DRIFT_DECISIONS") != "${{ needs.gate.outputs.decisions }}":
        return "the script is not handed what the gate attested"
    drift = drift_module()
    builder = load_builder()
    if list(drift.DECIDERS) != ["tigerblue77"] or "const DECIDERS = ['tigerblue77'];" not in script or \
            "const DECIDERS = ['tigerblue77'];" not in builder:
        return "the list of those who may decide is not the same in the script, the gate and the job that writes"
    if script.count("DECIDERS = ['tigerblue77']") != 1:
        return "the gate holds the list of those who may decide more than once"
    return None


DECISION_MUTATIONS = [
    ("read the comments of the workflow's own bots only", "bots.includes(comment.user?.login) ? MARKER", "true ? MARKER"),
    ("know the App's bot", "[`${process.env.APP_SLUG}[bot]`] : []", "[] : []"),
    ("read the marker at the start of a comment", "const MARKER = /^<!--", "const MARKER = /<!--"),
    ("read a comment whose marker names a model spelt as one", "|| !ID.test(marker[2])) continue;", ") continue;"),
    ("read only the comment that still asks", "LiteLLM-model-drift-decision: ([a-z]", "LiteLLM-model-drift-(?:decision|decided): ([a-z]"),
    ("count only the reactions of those who may decide", "DECIDERS.includes(reaction.user?.login) &&", ""),
    ("count only the reactions posted after the comment's last edit", "reaction.created_at >= comment.updated_at", "true"),
    ("count nothing when both reactions are there", "if (up && down) notes.push", "if (false) notes.push"),
    ("keep on a thumbs up and drop on a thumbs down", "action: up ? 'keep' : 'drop'", "action: 'keep'"),
    ("take the author and the day of the reaction", "by: reaction.user.login, on: reaction.created_at.slice(0, 10)", "by: DECIDERS[0], on: '2026-01-01'"),
    ("read a pull request of the branch to verify", "head: `${owner}:${process.env.ADDITIONS_TO_VERIFY_BRANCH}`",
     "head: `${owner}:${process.env.ADDITIONS_BRANCH}`"),
    ("read the issue of the doubtful links", "for (const thread of [pulls[0], votes]) {", "for (const thread of [pulls[0]]) {"),
    ("read the open issues alone", "const issues = await github.paginate(github.rest.issues.listForRepo, { owner, repo, state: 'open', per_page: 100 });",
     "const issues = await github.paginate(github.rest.issues.listForRepo, { owner, repo, state: 'all', per_page: 100 });"),
    ("read an issue, not a pull request", "const votes = issues.filter((issue) => !issue.pull_request && ", "const votes = issues.filter((issue) => "),
    ("read the issue the Actions bot opened", "issue.user?.login === 'github-actions[bot]' &&\n    issue.title", "true &&\n    issue.title"),
    ("read the issue of its title", "issue.title === process.env.VOTES_ISSUE_TITLE && (issue.body", "true && (issue.body"),
    ("read the issue whose body starts with the marker", "(issue.body ?? '').startsWith(process.env.VOTES_ISSUE_MARKER))\n    .sort((a, b) => a.number - b.number)[0];\n  for",
     "(issue.body ?? '').includes(process.env.VOTES_ISSUE_MARKER))\n    .sort((a, b) => a.number - b.number)[0];\n  for"),
    ("read the oldest issue of the votes", ".sort((a, b) => a.number - b.number)[0];\n  for (const thread", ".sort((a, b) => b.number - a.number)[0];\n  for (const thread"),
    ("not ask the reactions of a comment it does not read", "const marker = bots.includes(comment.user?.login) ? MARKER.exec(comment.body ?? '') : null;",
     "const marker = MARKER.exec(comment.body ?? ''); if (marker && !bots.includes(comment.user?.login)) { await github.paginate(github.rest.reactions.listForIssueComment, { owner, repo, comment_id: comment.id }); continue; }"),
    ("carry on only what the bot wrote", "comparison.commits.every((commit) => commit.commit.author?.name === 'github-actions[bot]' || commit.parents.length > 1)",
     "true"),
    ("carry on only a branch whose commits were all read", "comparison.total_commits === comparison.commits.length &&", ""),
    ("carry on only a line the branch adds", "if (old.has(line)) continue;", ""),
    ("carry on only a note of those who may decide", "if (found && DECIDERS.includes(found[1]) && ID.test(found[4])) {", "if (found && ID.test(found[4])) {"),
    ("carry on only a line of a model set aside that names nobody or a person who may decide",
     "(found[3] === undefined || DECIDERS.includes(found[3])) && ", ""),
    ("carry on only an id that is spelt like one", "DECIDERS.includes(found[3])) && ID.test(found[2])) {", "DECIDERS.includes(found[3]))) {"),
    ("hand over at most fifty decisions", "decisions.values()].slice(0, LIMIT)", "decisions.values()]"),
    ("decide nothing when the reading fails", "decisions.clear();", ""),
]


def run_decisions_selftest():
    wrong, count = decisions_wrong()
    if wrong:
        print("the decisions step fails its own scenarios before anything is broken:")
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    problem = decisions_wiring_problem()
    if problem:
        print("selftest: the wiring of the decisions is wrong before anything is broken: %s" % problem)
        return 1
    script = decisions_script()[1].split(DECISIONS_BEGIN, 1)[1].split(DECISIONS_END, 1)[0]
    failures = 0
    noticed_each = breaks_noticed(script, DECISION_MUTATIONS, lambda broken: decisions_wrong(broken)[0])
    for (label, old, _), noticed in zip(DECISION_MUTATIONS, noticed_each):
        if noticed is None:
            failures += 1
            print("selftest: the text of the decisions step that should %s has moved: %r" % (label, old[:80]))
            continue
        if isinstance(noticed, SystemExit):
            failures += 1
            print("selftest: breaking the decisions step that should %s left a script that does not run: %s" % (label, str(noticed)[:200]))
            continue
        if noticed:
            print("selftest: ok -- some scenario notices a decisions step that stops: %s" % label)
        else:
            failures += 1
            print("selftest: FAILED -- no scenario notices a decisions step that stops: %s" % label)
    if failures:
        return 1
    print("check_drift_publish_guard selftest: the decisions step as expected on %d scenario(s), %d broken guard(s) of it noticed."
          % (count, len(DECISION_MUTATIONS)))
    return 0


def main(argv):
    global WORKERS
    if argv[1:2] == ["--selftest"] and len(argv) == 4 and argv[2] == "--workers" and argv[3].isdigit() and int(argv[3]) > 0:
        WORKERS = int(argv[3])
        argv = argv[:2]
    if argv[1:] == ["--selftest"]:
        return (run_selftest() or run_sheet_guard_selftest() or run_companion_guard_selftest() or run_order_guard_selftest()
                or run_links_guard_selftest() or run_history_guard_selftest() or run_additions_guard_selftest() or run_additions_selftest() or run_attempts_selftest() or run_decisions_selftest())
    if argv[1:]:
        print("usage: check_drift_publish_guard.py [--selftest [--workers N]]", file=sys.stderr)
        return 2
    cases = scenarios()
    wrong = judge(cases, play(load_guard(), cases))
    if wrong:
        print("%d of %d scenario(s) of the drift pull request guard went the wrong way:\n" % (len(wrong), len(cases)))
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    print("Drift pull request guard: %d scenario(s) judged as expected." % len(cases))
    for where, guard in sheet_guards():
        wrong, played = sheet_guard_wrong(guard)
        if wrong:
            print("%d of %d scenario(s) of the sheet guard of %s went the wrong way:\n" % (len(wrong), played, where))
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
        print("Sheet guard of %s: %d scenario(s) judged as expected." % (where, played))
    for where, guard in companion_guards():
        wrong, played = companion_guard_wrong(guard)
        if wrong:
            print("%d of %d scenario(s) of the companion guard of %s went the wrong way:\n" % (len(wrong), played, where))
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
        print("Companion guard of %s: %d scenario(s) judged as expected." % (where, played))
    for where, guard in order_guards():
        wrong, played = order_guard_wrong(guard)
        if wrong:
            print("%d of %d scenario(s) of the order guard of %s went the wrong way:\n" % (len(wrong), played, where))
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
        print("Order guard of %s: %d scenario(s) judged as expected." % (where, played))
    for where, guard in links_guards():
        wrong, played = links_guard_wrong(guard)
        if wrong:
            print("%d of %d scenario(s) of the links guard of %s went the wrong way:\n" % (len(wrong), played, where))
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
        print("Links guard of %s: %d scenario(s) judged as expected." % (where, played))
    for where, guard in history_guards():
        wrong, played = history_guard_wrong(guard)
        if wrong:
            print("%d of %d scenario(s) of the history guard of %s went the wrong way:\n" % (len(wrong), played, where))
            for name, why in wrong:
                print("  %s: %s" % (name, why))
            return 1
        print("History guard of %s: %d scenario(s) judged as expected." % (where, played))
    wrong, played = additions_guard_wrong()
    if wrong:
        print("%d scenario(s) of the additions guard of %s went the wrong way:\n" % (len(wrong), GATE_WORKFLOW.name))
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    print("Additions guard of %s: %d scenario(s) of what the builder writes judged as expected, its tables the builder's." % (
        GATE_WORKFLOW.name, played))
    wrong, built = additions_wrong()
    if wrong:
        print("%d scenario(s) of the additions went the wrong way:\n" % len(wrong))
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    print("Additions: %d template(s) built alike by the step and the script, or refused by both, and the "
          "step's handling of the four pull requests as expected." % built)
    wrong, played = attempts_wrong()
    if wrong:
        print("%d scenario(s) of the gate and the issue went the wrong way:\n" % len(wrong))
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        return 1
    print("Attempts: %d scenario(s) of the gate, of its step that finds the day's answers and of the issue step as "
          "expected, and the gate numbers the attempts as on.schedule lists them." % played)
    wrong, played = decisions_wrong()
    problem = decisions_wiring_problem()
    if wrong or problem:
        print("%d scenario(s) of the decisions went the wrong way:\n" % len(wrong))
        for name, why in wrong:
            print("  %s: %s" % (name, why))
        if problem:
            print("  wiring: %s" % problem)
        return 1
    print("Decisions: %d scenario(s) of the step that reads a person's reactions as expected, and its wiring to the gate, "
          "the script and the job that writes." % played)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
