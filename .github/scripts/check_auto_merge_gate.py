#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Run the merge step of dependabot-auto-merge.yml against a made-up GitHub, one pull request at a time.

WHY THIS CHECK EXISTS
---------------------
That step decides, with a write token and nobody watching, whether a pull request merges. Node parses
its script and "check_required_checks.py" reads the names around it, but nothing else ever executes
it -- so a guard that stops guarding (a comparison turned the wrong way, a condition dropped in an
edit) is seen by nobody until the day it should have refused. This check reads the step's script from
the file the step runs and its environment from the workflow, runs it
with Node over a GitHub that answers what each scenario says, and compares what it merged with what
it should have.

WHAT IT RUNS
------------
* the Dependabot updates the step has always merged or refused (a signed minor with every check
  green, a major, an unsigned commit, a signed commit by a person on the branch, no update-type);
* which pull request the step takes for the commit that was checked: one that is in a fork, against
  another branch, closed, no longer at that commit, or one of two at the same commit is not taken;
* the shape of the ruleset it reads (no rule of required checks, two, none required);
* the model deletions: the ones that must merge (one entry, ten, a commented-out entry, an entry with
  the comment above it, a diff that placed the deletion a few identical lines away from where an
  entry starts, the entry together with the cascade slots that named it, an entry whatever keys it
  writes under it, whatever its groups and the value of its header, with comments written inside it)
  and every shape that must not (a setting, even one with a comment after it, or an address deleted,
  an entry cut short, above comments or a blank line written inside it too, out of the reach of the
  context GitHub's patch shows, an entry that holds a line of Jinja, a slot of an entry that stays, a
  line added, eleven entries, a body that asks for a reading, a head behind the default branch, caps
  that are not numbers, and so on);
* the two files generated beside the template, the catalogue and the figures file it shows, which a deletion and a
  sheet correction rewrite: each merges rewritten whatever lines it gains or loses, together or alone beside the template, in
  any order of the three; a file that is added, removed or renamed, one with no changed line (a binary or a
  mode alone), one past the cap, two entries of one, a catalogue or a figures file with no template, a fourth file,
  a line added to the template beside them, and the three files on a branch of additions do not; the same cases are
  played for the sheet corrections, whose template is read as ever, the counts and the lines of the patch being its
  alone: the files beside it count for nothing against the cap on values, and a change of the template that is no
  sheet value, a line added to it or a sheet line outside a "model_info" is refused with them as without them;
* the data the ladder page draws, generated with the catalogue and handed over only when one of its points moved: let
  through rewritten beside a deletion, a sheet correction, an addition or links alone, and never added, removed,
  renamed, unchanged in its lines, past the cap, twice, or without the template;
* the same deletions opened by the workflow's GitHub App, whose bot the step accepts as author beside
  the Actions bot only while the repository variable holding its slug is a slug: with the variable
  unset, empty, another App's or no slug, and with an author that is not exactly that App's bot, they
  wait for a human, and every other condition holds for the App's pull request as for the Actions
  bot's (a wrong branch, a second commit, a commit that is not the Actions bot's, a draft, a line
  added, a check red or missing, a sign-off that never started or started and is not green);
* the deletions that take the lines of the entries they delete out of "docs/ROUTING.md", the router contracts
  and the compose check, read whole at the merge base and the head: the row and the mapping, the row alone, the
  two beside the generated files, a row of a table that is no router's, a row that names the entry at the end of a
  clause, a mapping of the speech section, a member of a list in block form that keeps another, a candidate in
  flow form, a placement with the lines under it, the key of a router of placements whose every item goes, a
  declaration of LITELLM_CALLED_BY_NAME over two lines, the row of LITELLM_WINDOW_UNPUBLISHED, and all of them at once
  merge; a row of an entry that stays, a line of prose, a row that also names an entry that stays, a row of a name that
  only starts, ends or holds like the entry's, a mapping cut short or of an entry that stays, lines taken while the
  template keeps their entry (a row, a declaration, a placement), the placement of an entry that stays written after the
  one deleted or its one line that names it, a placement cut short, the key of a router of placements without its item
  or holding none, the only member of a list, the last router of placements, a flow list cut in its line, an item or a
  mapping outside the sections that hold them, the declaration of an entry that stays or cut short, the window row of an
  entry that stays, a line of another table of the compose check or the comment above LITELLM_CALLED_BY_NAME, a line
  added to any of the three, a file added rather than modified or listed twice, the rows with no template, and a row
  taken beside sheet values wait for a human;
* the sheet corrections, which merge themselves, alone or with the two generated files beside the template: one value rewritten, an image flag turned over, a value
  before its comment, as many values as the cap allows, and, opened by the workflow's GitHub App as by the
  Actions bot, every shape that must not: a pull request opened by a person or on another branch, in a fork
  or as a draft, a second commit or one that is not the Actions bot's, another file or a second one, a line
  added, a line removed, a changed line that is no sheet line, a changed key, indentation, spacing or
  comment, a value that is no positive whole number or flag (or no such number for that key), a sheet line
  outside the "model_info" of an entry, one value over the cap or a cap that is no number, a head holding a
  change the patch does not show, a body with a section left to a person, a head behind the default branch,
  and every check missing or red. They are read in the two whole files, the merge base and the head, which
  the made-up GitHub serves, since a patch shows too few lines to tell which entry a line is in;
* the pull request of the ready additions, which merges itself: a miniature template with the entries a provider
  already has, a keyless gateway's among them and a commented-out one, takes whole new entries written as the builder
  writes them (a free one active under its comment, a paid one commented out, a sheet, limits, a mode, one called by
  name with no slot), their slots at the tail of a cascade, alone or under a condition the template uses, and, beside it,
  the row of each slot in a routing document and the window row in a compose check, and, for a specialised model a
  person kept by a reaction, its row of the entries called by name and its line of LITELLM_CALLED_BY_NAME, with the
  catalogue and the figures file rewritten, fifteen entries or twelve models set aside merging as one. Every shape that
  must not is the clean one with one thing wrong, and says which: a line of the base changed, moved or missing, with
  the patch GitHub lists not showing it, a credential, address, header, key, prefix, data group, type group or mode that is not the entry's it follows, a third
  group, a name the file has or a model it already serves, a comment that is not the builder's for a free or a paid
  model, an entry commented out after an active one, a line in an entry the builder does not write, a slot before
  another member, inside a condition, after a comment that ends the members, under a condition the template does not
  use, naming something that is no new active entry or twice, a row for no slot, with a cell the builder does not
  write or a provider that is none's, in the middle of a table or twice, a window row outside its table, of an unknown
  label or for an entry that states its window, a declaration called by name for an entry no person kept, one with a
  slot, one main has or one the diff does not add, twice, elsewhere than at the end of its table or in other words than
  the builder's for the day of the note, a line of code in the compose check, a line lost from either file,
  another file, the router contracts, a deletion counted by GitHub, a draft, a person, the App with no slug, a body
  that asks for a reading, two commits, a head behind main and every check missing or red; an entry the run wrote as uncallable, or an older version whose comment names a version the file no longer has,
  active again with its whole block taken out, or that comment alone pointed at an active version, by itself or beside
  an addition, and not one whose version is still there, whose comment is not the entry's alone, or that would name an entry
  that is absent, commented out or another provider's;
* the pull request of the additions to verify, on its branch: as the workflow opens it, lines added, or one line
  of a sheet rewritten as the sheet corrections are, and as the worst it could be, a deletion that would merge on the
  deletions' branch, by either bot, every check green, which only that branch keeps from merging; and, the other
  way, entries of the ready additions on the branches of the deletions and of the sheets, and a deletion and a
  rewritten sheet on the ready branch;
* every check the ruleset names, "sign-off" included, each tried missing and red, so that excusing
  one is noticed; a check posted by another app; and the latest of several runs of one check,
  whichever order the API lists them in.

THE REAL MODEL LIST
-------------------
The scenarios are written on a miniature template, and the real one grows lines the miniature does
not have: the gate once read as part of an entry only the keys it knew, and when the entries grew a
mode, a sheet and limits, most deletions the drift run opened waited for a person with nothing
failing. So the check also deletes every model of "templates/LiteLLM_config.yaml.j2" alone, with the
drift run's own code (what "check_LiteLLM_model_drift.py" deletes for a model, and takes out of the
routing document, the router contracts and the compose check with it), and reads each deletion with
the step's own functions: the deletion guard on the template, the companion guard on the three
files. One the step would refuse fails the check, naming the model and the reason. The models the
drift run refuses to delete alone are left out, since it never opens their pull request.

The checks the ruleset names are read from the real ".github/rulesets/main.json", and the heading of
the body from the real script that writes it, so that renaming the heading in one place only fails
here. The made-up GitHub does not answer whatever it is asked: every call is compared with
what the scenario's own pull request implies (the repository, the ruleset's path and ref, the head
commit, the pull request number, the comparison, the merge method) and anything else throws, which is
how a step that reads main's checks instead of the head's, or merges another pull request, is noticed.
A refusal scenario also names the text its notice must contain, so that it cannot go on passing
because a second guard refuses what the one it is about stopped refusing. The wiring the scenarios
cannot play -- the step's HEAD_SHA, the job output that starts the job checking main after a merge,
that job's condition -- is checked in the workflow itself.

The block of the step that tells a sheet line from another is the one the job that writes the sheet corrections
loads too, from ".github/scripts/steps/drift_guards.js", which "check_drift_publish_guard.py" plays on its own
cases; the scenarios here play the gate's use of it, and break its pieces in the selftest. The additions guard is
the gate's alone: only the gate asks it, "check_drift_publish_guard.py" holds its tables to the builder's and plays it on what
the builder writes, and the scenarios here play the shapes it must refuse and break each of its guards in the selftest.

"--selftest" proves the scenarios can fail: it breaks the step's script, and its environment, one
guard at a time and requires some scenario to notice each. It proves the pass over the real model
list can fail too, with a guard that reads as part of an entry only the keys the gate once read. A
guard no scenario notices is a guard this check cannot vouch for; a guard whose text has moved fails
the selftest too, so the list below follows the script instead of rotting beside it; and a break
that leaves a script which throws proves nothing and fails.

WHAT IT DOES NOT PROVE
----------------------
That GitHub answers as the scenarios say. It does not call GitHub: the shape of its answers is
octokit's as github-script returns it, written from the documentation and the runs seen so far, not
recorded. It does not play the job that checks main afterwards, only the output that starts it. And
the checks inside the function that reads the deleted lines which the patch the step makes of two
whole files cannot reach (a line added, slots mixed with an entry) are backstops without a scenario
of their own. The pass over the real model list does not ask the order of the cascades: the rows of
the "head" table a deletion writes again cost the drift run a rendering for every set of provider
keys, which takes minutes, and "check_drift_publish_guard.py" plays the order guard. For the same
reason, the deletion of a model that would empty a cascade for some sets of keys alone is read there
like any other, though the drift run does not make it. Node is needed: the workflow's own runner has
one for the action, but this check wants "node" on the PATH, which the CI job installs. PyYAML and
Jinja2 are needed for the drift run's code, which the CI job installs from "requirements.txt".
"""

import difflib
import json
import pathlib
import re
import shutil
import subprocess
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_workflow_step_files as step_files  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "dependabot-auto-merge.yml"
RULESET = ROOT / ".github" / "rulesets" / "main.json"
DRIFT_SCRIPT = ROOT / ".github" / "scripts" / "check_LiteLLM_model_drift.py"
DRIFT_WORKFLOW = ROOT / ".github" / "workflows" / "LiteLLM_model_drift.yml"
HEAD_SHA = "0123456789abcdef0123456789abcdef01234567"
MERGE_BASE = "89abcdef0123456789abcdef0123456789abcdef"
DRIFT_FILE = "templates/LiteLLM_config.yaml.j2"

# Plays the step's script against one scenario at a time. "github", "context" and "core" are the three
# objects github-script hands a script; only what the step calls is made up. Every call is checked
# against what the scenario says it should be about -- the repository, the ruleset's path and ref, the
# head commit, the pull request number, the comparison, the merge method -- and a call that asks for
# anything else throws an "unexpected" error: a step that reads the wrong commit or merges the wrong
# pull request would otherwise be answered with the right data and look fine.
HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const run = new AsyncFunction('github', 'context', 'core', 'process', input.script);

async function play(scenario) {
  const merges = [];
  const notices = [];
  const outputs = {};
  let failed = null;
  const pr = scenario.pr;
  const expect = (what, got, want) => {
    if (got !== want) throw new Error(`unexpected ${what}: ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`);
  };
  const about = (args) => { expect('owner', args.owner, 'o'); expect('repo', args.repo, 'r'); };
  const github = {
    paginate: async (fn, args) => fn(args),
    rest: {
      repos: {
        getContent: async (args) => {
          about(args);
          if (args.path === input.ruleset_path) {
            expect('ruleset ref', args.ref, 'main');
            return { data: { content: Buffer.from(JSON.stringify(scenario.ruleset ?? input.ruleset)).toString('base64') } };
          }
          // A file, whole and raw, at the merge base and at the head: the template of the sheet corrections, or,
          // where the scenario gives them by path, the files of a deletion that takes rows out of two more.
          if (!scenario.texts) throw new Error('unexpected read of ' + args.path + ': this scenario has no whole files');
          if (!scenario.texts.byPath) expect('file path', args.path, input.drift_file);
          const texts = scenario.texts.byPath ? scenario.texts.byPath[args.path] : scenario.texts;
          if (!texts) throw new Error('unexpected read of ' + args.path + ': this scenario has not that file');
          expect('media type', args.mediaType && args.mediaType.format, 'raw');
          if (args.ref === input.merge_base) return { data: texts.base };
          expect('file ref', args.ref, input.head_sha);
          return { data: texts.head };
        },
        listPullRequestsAssociatedWithCommit: async (args) => {
          about(args);
          expect('commit_sha', args.commit_sha, input.head_sha);
          return { data: scenario.associated ?? [pr] };
        },
        compareCommitsWithBasehead: async (args) => {
          about(args);
          expect('basehead', args.basehead, `main...${input.head_sha}`);
          return { data: { behind_by: scenario.behind_by, merge_base_commit: { sha: input.merge_base } } };
        },
      },
      pulls: {
        listCommits: async (args) => { about(args); expect('pull_number', args.pull_number, pr.number); return scenario.commits; },
        listFiles: async (args) => { about(args); expect('pull_number', args.pull_number, pr.number); return scenario.files; },
        merge: async (args) => {
          about(args);
          expect('pull_number', args.pull_number, pr.number);
          expect('merge_method', args.merge_method, 'merge');
          merges.push(args);
          return {};
        },
      },
      checks: {
        listForRef: async (args) => { about(args); expect('ref', args.ref, input.head_sha); return scenario.checks; },
      },
    },
  };
  const core = {
    notice: (message) => notices.push(String(message)),
    setFailed: (message) => { failed = String(message); },
    setOutput: (name, value) => { outputs[name] = value; },
  };
  const context = { repo: { owner: 'o', repo: 'r' }, payload: { repository: { default_branch: 'main' } } };
  let crashed = null;
  try {
    await run(github, context, core, { env: { ...input.env, HEAD_SHA: input.head_sha, ...scenario.env } });
  } catch (error) {
    crashed = String(error && error.stack || error);
  }
  let result = 'not merged';
  if (merges.length === 1) {
    if (merges[0].sha !== input.head_sha) result = 'merged without the head pinned';
    else if (outputs.merged !== 'true') result = 'merged without telling the job that checks main afterwards';
    else result = 'merged';
  } else if (merges.length > 1) {
    result = 'merged twice';
  } else if (outputs.merged === 'true') {
    result = 'announced a merge that did not happen';
  }
  return { result, failed, crashed, notices };
}

(async () => {
  const out = [];
  for (const scenario of input.scenarios) out.push(await play(scenario));
  process.stdout.write(JSON.stringify(out));
})();
"""


# ---------------------------------------------------------------------------------------------------
# The model list in miniature: the shapes of the real file that matter to what the step reads.
# ---------------------------------------------------------------------------------------------------

def entry(name, address=False, key="GEMINI", header=None):
    lines = ["  - model_name: %s" % name, "    model_info:", '      access_groups: ["LLM", "Public-Data-Only"]', "    litellm_params:",
             "      model: provider/%s" % name, '      litellm_credential_name: "%s"' % key.lower()]
    if address:
        lines.append("      api_base: http://gateway.invalid:1234/v1")
    if header is not None:
        # A keyless gateway's entry blanks the Authorization header, with a value only in the scenario that refuses one.
        lines += ["      extra_headers:", '        Authorization: "%s"' % header]
    return lines + [""]


# A setting with a comment after it, as the real file has several: a rule that read "#" anywhere in a
# line as a comment would let it go.
SETTING = "  turn_off_message_logging: true   # kept out of the logs"
# An entry that is commented out, which the tool deletes like any other and which counts as an entry.
COMMENTED = ["  # - model_name: gone", "  #   litellm_params:", "  #     model: provider/gone",
             '  #     litellm_credential_name: "gemini"', "  #"]


def miniature(count=8):
    names = ["m%d" % i for i in range(count)]
    lines = ["model_list:", "  # A comment above the first entry."]
    for index, name in enumerate(names):
        lines += entry(name, address=(index == 3), key="MISTRAL" if index >= 6 else "GEMINI",
                       header="" if index == 7 else None)
        if index == 2:
            lines += COMMENTED + [""]
    lines += ["router_settings:", "  routing_strategy: simple-shuffle", "  fallbacks:",
              "    - fast: &fast_cascade"]
    lines += ["        - %s" % name for name in names]
    lines += [SETTING, "{% if has.Gemini %}", "  extra: 1", "{% endif %}", ""]
    return names, lines


# The two generated files in miniature: a catalogue (a heading, a table and a row per entry) and a figures file.
# What is played here is the gate's reading of the shapes a file can take, whatever the generator writes.
CATALOG_LINES = ["# Catalogue", "", "| Groupe | Entrées |", "| --- | --- |", "| `LLM` | 8 |", "| `STT` | 1 |", "",
                 "| 1 | `m1` | Gemini |", "| 2 | `m2` | Gemini |", "| 3 | `m3` | Gemini |", ""]
CATALOG = "docs/CATALOG.md"
SCORES_LINES = ["{", ' "artificial_analysis_read": "2026-11-17",', ' "epoch_read": "2026-11-17",', ' "entries": {',
                '  "m1": {', '   "aa_index": 10.5', "  },", '  "m2": {', '   "aa_index": 20.5', "  }", " }", "}", ""]
SCORES = "docs/catalog_scores.json"
# The history of the catalogue in miniature: two days of measures, the newest last. The drift run rewrites the newest
# point, or keeps it and adds the day it runs; the gate holds every day before the newest.
HISTORY = "docs/catalog_history.json"
HISTORY_DAYS = {"2026-11-27": {"models": 9, "cascades": {"Auto-Pro": {"members": 4, "best": 40.5}}},
                "2026-11-28": {"models": 8, "cascades": {"Auto-Pro": {"members": 3, "best": 40.5}}}}


# The data the ladder page draws, in miniature: the generator writes it one point to a line.
LADDER = "docs/ladder.json"
LADDER_LINES = ["{", ' "points": [', '  {"index": 40.5, "name": "m1"},', '  {"index": 20.5, "name": "m2"}', " ]", "}", ""]


def ladder_file(remove=(), add=(), **changes):
    return generated_file(LADDER, LADDER_LINES, remove, add, **changes)


def history_text(days):
    """A history written the one way the generator writes it."""
    return json.dumps({"days": days}, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def history_days(*changes, base=None):
    """HISTORY_DAYS (or "base") with each (day, point) of "changes" written in, a point of None taking the day out."""
    days = json.loads(json.dumps(HISTORY_DAYS if base is None else base))
    for day, point in changes:
        if point is None:
            days.pop(day, None)
        else:
            days[day] = point
    return days


def patch_between(old, new):
    """The "patch" field GitHub gives for a file: a unified diff with three lines of context."""
    body = list(difflib.unified_diff(old, new, lineterm="", n=3))[2:]
    return "\n".join(body)


def counts(patch):
    rows = patch.split("\n")
    return (sum(1 for row in rows if row.startswith("+")), sum(1 for row in rows if row.startswith("-")))


def deletion(old, remove):
    """Patch of "old" with the lines at the indexes of "remove" taken out, and the lines it leaves."""
    new = [line for index, line in enumerate(old) if index not in remove]
    return patch_between(old, new), new


def generated_file(name, lines, remove=(), add=(), **changes):
    """A generated file as GitHub lists it in a pull request that takes the lines of "lines" at the indexes of "remove"
    out and puts "add" in their place at the end."""
    new = [line for index, line in enumerate(lines) if index not in remove] + list(add)
    patch = patch_between(lines, new)
    added, deleted = counts(patch)
    file = {"filename": name, "status": "modified", "additions": added, "deletions": deleted,
            "changes": added + deleted, "patch": patch}
    file.update(changes)
    return file


def catalog_file(remove=(), add=(), **changes):
    return generated_file(CATALOG, CATALOG_LINES, remove, add, **changes)


def scores_file(remove=(), add=(), **changes):
    return generated_file(SCORES, SCORES_LINES, remove, add, **changes)


def block_of(lines, name):
    """Indexes of the lines of the entry "name": its header, everything indented under it, and the
    blank line that separates it from the next one, which is how the tool deletes an entry."""
    start = lines.index("  - model_name: %s" % name)
    end = start + 1
    while end < len(lines) and lines[end].startswith("    "):
        end += 1
    if end < len(lines) and lines[end] == "":
        end += 1
    return list(range(start, end))


def slot_of(lines, name):
    return [lines.index("        - %s" % name)]


def shifted_deletion(names, base):
    """The patch that deletes a whole entry as git shows it when the entry above ends with the same key
    line: the deletion starts on that line, inside the entry above, and the entry's own is shown as kept.
    Which entry git does that for depends on its tie-breaking, so it is looked for."""
    for name in names:
        patch = deletion(base, set(block_of(base, name)))[0]
        first = next(row for row in patch.split("\n") if row.startswith("-"))
        if first.startswith("-      "):
            return patch
    raise SystemExit("no entry of the miniature file is shown by git starting inside the entry above, "
                     "so the scenario about placements would prove nothing: change the miniature file.")


# ---------------------------------------------------------------------------------------------------
# The ready additions in miniature: the template, the routing document and the compose check as the guard reads
# them, and what the job that writes the additions puts into each.
# ---------------------------------------------------------------------------------------------------

FREE_NOTE = '  # Proposed by the drift run on 2026-11-30: listed free by "openrouter.ai/api/v1/models" that day.'
PAID_NOTE = "  # Not routed to: proposed by the drift run on 2026-11-30, paid: its pricing page gives no free tokens."
UNCALLABLE_NOTE = "  # Not routed to: proposed by the drift run on 2026-11-30, LiteLLM cannot call it: its route is not supported yet."
# The comment of an older version as a person writes it, on lines of its own, and the one the run writes in its place.
MINT_NOTE = ['  # Served, but not routed to: an older version of the Mint line, replaced by "mint-4", which costs the same',
             "  # (ai-gateway.vercel.sh/v1/models, read 2026-11-20). The credit is one pool for every entry of this provider: an",
             "  # older version adds no quota."]
REPOINTED_NOTE = ('  # Served, but not routed to: an older version of its line, replaced by "%s", which has at least its context window, '
                  "image input and tool calls, at prices this one undercuts by less than 10 %% (%s, read 2026-11-30 by the drift run).")
ROUTING = "docs/ROUTING.md"
COMPOSE = ".github/scripts/check_compose_template.py"


def a_entry(name, model, commented=False, credential="gemini", key=None, header=None, api_base=None,
            groups='"LLM", "Private-Data"', mode=None, sheet=(), retries=False, limits=()):
    """The lines of one entry as the file and the builder write them, active or commented out."""
    lead = "  # " if commented else "  "
    lines = [lead + "- model_name: %s" % name, lead + "  model_info:"]
    if mode:
        lines.append(lead + "    mode: %s" % mode)
    lines.append(lead + "    access_groups: [%s]" % groups)
    lines += [lead + "    " + each for each in sheet]
    lines += [lead + "  litellm_params:", lead + "    model: %s" % model]
    if retries:
        lines.append(lead + "    max_retries: 0")
    if api_base:
        lines.append(lead + '    api_base: "%s"' % api_base)
    if key:
        lines.append(lead + '    api_key: "%s"' % key)
        if header is not None:
            lines += [lead + "    extra_headers:", lead + '      Authorization: "%s"' % header]
    else:
        lines.append(lead + '    litellm_credential_name: "%s"' % credential)
    lines += [lead + "    " + each for each in limits]
    return lines


def additions_base():
    """A model list with a Gemini entry, an OpenRouter one with an address, a keyless gateway's that blanks the
    Authorization header, and a commented-out Mistral one, and the cascades the slots go into."""
    out = ["model_list:", "  # A comment above the first entry."]
    out += a_entry("g0", "gemini/g0", credential="gemini") + [""]
    out += a_entry("o0", "openrouter/vendor/o0:free", credential="openrouter", api_base="https://openrouter.ai/api/v1",
                   groups='"LLM", "Public-Data-Only"') + [""]
    out += a_entry("k0", "openai/k0", key="kilo", header="", retries=True, api_base="http://egress_relay:8080/kilo/api/v1",
                   groups='"LLM", "Public-Data-Only"') + [""]
    out += a_entry("p0", "mistral/p0", commented=True, credential="mistral") + ["  #", ""]
    out += ["router_settings:", "  routing_strategy: simple-shuffle", "  fallbacks:",
            "    - Auto-Flash-Lite:", "{% if has.Gemini %}", "        - g0", "{% endif %}", "{% if has.OpenRouter %}",
            "        - o0", "{% endif %}", "        - k0", "{% endfilter %}",
            "    # A comment between two cascades.",
            "{% if has.Gemini %}", "    - Auto-Rerank:", "{% if has.Gemini %}", "        - g0", "{% endif %}", "{% endfilter %}", "{% endif %}",
            "    - Auto-Other:", "        - g0", "        - k0", "{% endfilter %}", ""]
    return out


def vercel_entry(name, commented=False, model=None, credential="vercel-ai-gateway", **more):
    return a_entry(name, model or "vercel_ai_gateway/vendor/" + name, commented=commented, credential=credential,
                   groups='"LLM", "Public-Data-Only"', **more)


def versions_base(note=None, old=None, target=None, more=(), blank=("",), trail=()):
    """The model list with an active version of a line, "mint-5", and under it the commented-out "mint-3" whose comment names
    "mint-4", which no entry is called."""
    out = additions_base()
    at = entry_end(out, "o0") + 1
    out[at:at] = ([""] + (vercel_entry("mint-5") if target is None else target) + list(more) + list(blank)
                  + (MINT_NOTE if note is None else note) + (vercel_entry("mint-3", commented=True) if old is None else old) + list(trail))
    return with_slots(out, "Auto-Flash-Lite", *wrapped_slot("mint-5", "has.Vercel_AI_Gateway"))


def comment_above(lines, name):
    """(the first line of the comment above the entry "name", the line of that entry)."""
    end = next(index for index, line in enumerate(lines) if line in ("  # - model_name: " + name, "  - model_name: " + name))
    first = end
    while lines[first - 1].startswith("  #") and not lines[first - 1].startswith("  # - "):
        first -= 1
    return first, end


def pointed(lines, target="mint-5", name="mint-3", cited="ai-gateway.vercel.sh/v1/models", note=None):
    """"lines" with the comment above the entry "name" replaced by the one that names "target"."""
    first, end = comment_above(lines, name)
    return lines[:first] + ([REPOINTED_NOTE % (target, cited)] if note is None else note) + lines[end:]


def awakened(lines, entry, name="mint-3", anchor="mint-5", note=None):
    """"lines" with the comment and the commented-out entry "name" taken out, and "entry" written active after "anchor"."""
    first, end = comment_above(lines, name)
    return with_entries(lines[:first - 1] + lines[entry_end(lines[end:], name) + end + 1:], (anchor, a_block(note or FREE_NOTE, entry)))


def replaced_version_scenarios(add, refused):
    """The older versions whose comment names, as what replaces them, a version the file no longer has: the comment pointed at an
    active version, or the entry active again."""
    base = versions_base()
    live = vercel_entry("mint-3")
    # The generator writes the slot under the condition the line above it closes.
    routed = awakened(base, live)
    routed.insert(routed.index("        - mint-5") + 1, "        - mint-3")
    fresh = a_block(FREE_NOTE, a_entry("g1", "gemini/g1", credential="gemini"))
    cell = "![Vercel AI Gateway][badge-Vercel_AI_Gateway]"
    neither = "neither a line of the base nor one the builder writes"

    add("additions: only the comment of an older version, pointed at the active one, in the template alone", "merged",
        addition(pointed(base), base=base, generated=False))
    add("additions: the same, with the generated files", "merged", addition(pointed(base), base=base))
    add("additions: an older version active again, its comment of several lines taken out, with its slot and its rows", "merged",
        addition(routed, with_rows(ROUTING_BASE, [routing_row(3, "mint-3", cell)], 7),
                 with_rows(COMPOSE_BASE, [window_row("mint-3")], 3), base=base))
    add("additions: an older version active again, with the sheet its catalogue states and no slot", "merged",
        addition(awakened(base, vercel_entry("mint-3", sheet=["max_input_tokens: 200000", "supports_vision: false"])), base=base))
    two = versions_base(more=[""] + [line.replace("Mint", "Sage").replace("mint-4", "sage-4") for line in MINT_NOTE]
                        + vercel_entry("sage-3", commented=True))
    add("additions: a new entry, an older version active again and a comment pointed elsewhere", "merged",
        addition(with_slots(with_entries(awakened(pointed(two), vercel_entry("sage-3"), "sage-3"), ("g0", fresh)), "Auto-Flash-Lite",
                            "{% if has.Gemini %}", "        - g1", "{% endif %}", *wrapped_slot("sage-3", "has.Vercel_AI_Gateway")), base=two))
    twins = versions_base(more=[""] + MINT_NOTE + vercel_entry("mint-2", commented=True))
    add("additions: two comments that name the same version are both pointed elsewhere", "merged",
        addition(pointed(pointed(twins), name="mint-2"), base=twins))
    add("additions: of two comments that name the same version, one is pointed elsewhere and the other entry is active again", "merged",
        addition(awakened(pointed(twins), vercel_entry("mint-2"), "mint-2"), base=twins))
    written = versions_base(note=[REPOINTED_NOTE % ("mint-4", "ai-gateway.vercel.sh/v1/models")])
    add("additions: a comment the run wrote is pointed elsewhere once the version it names is gone", "merged",
        addition(pointed(written), base=written))
    add("additions: an entry under a comment the run wrote is active again once the version it names is gone", "merged",
        addition(awakened(written, live), base=written))
    add("additions: a comment the run wrote, whose version is gone, stays as it is beside a new entry", "merged",
        addition(with_entries(written, ("g0", fresh)), base=written))

    refused("a comment pointed at a name no entry has", pointed(base, "mint-9"), "names mint-9, which is no active entry", base=base)
    asleep = versions_base(more=["", PAID_NOTE] + vercel_entry("mint-6", commented=True))
    refused("a comment pointed at a commented-out entry", pointed(asleep, "mint-6"), "names mint-6, which is no active entry", base=asleep)
    refused("a comment pointed at an entry the same pull request adds", pointed(with_entries(base, ("mint-5", a_block(
        FREE_NOTE, vercel_entry("mint-6")))), "mint-6"), "names mint-6, which is no active entry", base=base)
    refused("a comment pointed at another provider's entry", pointed(base, "g0"), "names g0, which is not a chat entry of its provider", base=base)
    heard = versions_base(more=[""] + vercel_entry("mint-7", mode="audio_transcription"))
    refused("a comment pointed at an entry of another kind", pointed(heard, "mint-7"), "names mint-7, which is not a chat entry", base=heard)
    away = versions_base(more=[""] + vercel_entry("mint-7", api_base="https://elsewhere.example/v1"))
    refused("a comment pointed at an entry called at another address", pointed(away, "mint-7"), "names mint-7, which is not a chat entry", base=away)
    refused("a comment that cites another catalogue", pointed(base, cited="ai-gateway.vercel.sh/v2/models"), "cites a catalogue", base=base)
    other = versions_base(old=vercel_entry("mint-3", commented=True, model="openrouter/vendor/mint-3:free"))
    refused("a comment pointed elsewhere for a provider whose catalogue is not one two versions are compared on", pointed(other, "o0"),
            "cites a catalogue", base=other)
    line = REPOINTED_NOTE % ("mint-5", "ai-gateway.vercel.sh/v1/models")
    for label, note in (("a word more at its end", [line + " Call it."]), ("a word more at its head", [line.replace("Served,", "Read this. Served,")]),
                        ("a word more in it", [line.replace("its line,", "its line, a poor one,")]),
                        ("braces in it", [line.replace("2026-11-30", "{{ 1 }}")]), ("a line more under it", [line, "  # Call it."]),
                        ("a line more above it", ["  # Call it.", line]), ("the lines it had under it", [line] + MINT_NOTE[1:]),
                        ("a name that is spelt otherwise", [line.replace('"mint-5"', '"mint-5 "')]),
                        ("the comment of an entry set aside", ["  # drift-ignore: vercel/vendor/mint-3 -- set aside by a person on 2026-11-30"])):
        refused("a comment pointed elsewhere with %s" % label, pointed(base, note=note), neither, base=base)
    first, end = comment_above(base, "mint-3")
    changed = pointed(base)
    changed[changed.index("  # - model_name: mint-3") + 4] = "  #     model: vercel_ai_gateway/vendor/mint-33"
    refused("a comment pointed elsewhere and a line of its entry changed", changed, neither, base=base)
    refused("the comment of an active entry replaced", pointed(base, name="g0"), neither, base=base)
    refused("the comment taken out and its entry left", base[:first] + base[end:], "is not lines added to", base=base)
    refused("the comment pointed elsewhere and its entry taken out", pointed(base)[:first + 1] + base[entry_end(base, "mint-3") + 1:],
            neither, base=base)

    # What makes a comment one the run may follow, a condition at a time: with it unmet the line is one more than the base has, and
    # an entry that is active again takes nothing of the base out.
    for label, changed in (
            ("its version is an active entry", versions_base(more=[""] + vercel_entry("mint-4"))),
            ("its version is a commented-out entry", versions_base(more=["", PAID_NOTE] + vercel_entry("mint-4", commented=True))),
            ("its version is an entry spelt otherwise than the run spells one", versions_base(
                note=[line.replace("mint-4", "mint:4") for line in MINT_NOTE], more=[""] + vercel_entry("mint:4", model="vercel_ai_gateway/vendor/mint-4"))),
            ("it names the entry itself", versions_base(note=[line.replace("mint-4", "mint-3") for line in MINT_NOTE])),
            ("it names no version", versions_base(note=[MINT_NOTE[0].replace('replaced by "mint-4"', "replaced by the next one")] + MINT_NOTE[1:])),
            ("it names two versions", versions_base(note=MINT_NOTE + ['  # It is also replaced by "mint-4-5".'])),
            ("it does not open as that of an older version", versions_base(note=[MINT_NOTE[0].replace("an older version of", "a twin of")] + MINT_NOTE[1:])),
            ("it is a person's reason of another kind", versions_base(note=[MINT_NOTE[0].replace("Served, but not routed to:", "Not routed to: paid,")] + MINT_NOTE[1:])),
            ("it sets a model aside", versions_base(note=MINT_NOTE + ["  # drift-ignore: vercel/vendor/mint-1 -- an older one"])),
            ("it names another entry", versions_base(note=MINT_NOTE + ["  # It stands beside k0."])),
            ("no blank line stands before it", versions_base(blank=())),
            ("a line of comment follows its entry", versions_base(trail=["  # A word on what follows."])),
            ("another entry has the same name", versions_base(trail=["", PAID_NOTE] + vercel_entry("mint-3", commented=True, model="vercel_ai_gateway/vendor/mint-33"))),
            ("its entry has a mode", versions_base(old=vercel_entry("mint-3", commented=True, mode="embedding")))):
        refused("a comment pointed elsewhere though %s" % label, pointed(changed), neither, base=changed)
    named = versions_base(more=[""] + vercel_entry("mint-4"))
    refused("an older version active again though the version its comment names is an entry", awakened(named, live), neither, base=named)
    lit = versions_base(old=vercel_entry("mint-3"))
    refused("the comment of an entry that is active pointed elsewhere", pointed(lit), neither, base=lit)
    refused("an entry that is active taken out with its comment and written again", awakened(lit, live), neither, base=lit)

    refused("an older version active again with another model", awakened(base, vercel_entry("mint-3", model="vercel_ai_gateway/vendor/mint-33")),
            "not the one of the entry it re-activates", base=base)
    spoken = vercel_entry("mint-3", mode="audio_speech")
    spoken[spoken.index('      access_groups: ["LLM", "Public-Data-Only"]')] = '      access_groups: ["TTS", "Public-Data-Only"]'
    refused("an older version active again as a model of another kind", awakened(base, spoken), "not of the mode of the entry it re-activates", base=base)
    moved = versions_base(old=vercel_entry("mint-3", commented=True, api_base="https://elsewhere.example/v1"))
    refused("an older version active again at another address", awakened(moved, live), "api_base of mint-3 is not the one of the entry it re-activates",
            base=moved)
    refused("an older version active again under the note of a person's decision", awakened(
        base, live, note="  # Verified by tigerblue77 on 2026-11-30: vercel/vendor/mint-3."), "which an entry that is active again has", base=base)
    refused("an older version active again under the comment of a paid model", awakened(base, live, note=PAID_NOTE),
            "is not the one the builder writes for a free model", base=base)
    refused("an older version written commented out again elsewhere, its comment gone", awakened(
        base, vercel_entry("mint-3", commented=True), note=PAID_NOTE), neither, base=base)
    kept_comment = with_entries(base[:end] + base[entry_end(base, "mint-3") + 1:], ("mint-5", a_block(FREE_NOTE, live)))
    refused("an older version active again, its comment left behind", kept_comment, neither, base=base)
    refused("an older version active again, the commented-out entry left as well", with_entries(base, ("mint-5", a_block(FREE_NOTE, live))),
            neither, base=base)
    refused("an older version active again, and the entry after it taken out too", awakened(
        two, live)[:1] + [line for line in awakened(two, live)[1:] if "sage" not in line.lower()], neither, base=two)


def a_block(note, entry):
    """What the builder writes after the entry it follows: a blank line, a comment and the entry."""
    return ["", note] + entry


def entry_end(lines, name):
    """The index of the last line of the entry "name", the comment lines that close a commented-out one included."""
    for lead, body in (("  - model_name: ", "    "), ("  # - model_name: ", "  #   ")):
        if lead + name in lines:
            end = lines.index(lead + name)
            while end + 1 < len(lines) and lines[end + 1].startswith(body):
                end += 1
            while body.startswith("  #") and end + 1 < len(lines) and lines[end + 1] == "  #":
                end += 1
            return end
    raise AssertionError(name)


def with_entries(lines, *placed):
    """"lines" with each (anchor name, block) written right after the entry the anchor names."""
    out = list(lines)
    for anchor, block in placed:
        at = entry_end(out, anchor)
        out[at + 1:at + 1] = block
    return out


def with_slots(lines, cascade, *slots):
    """"lines" with the slot lines written at the tail of the cascade headed "cascade", as the builder finds the tail."""
    at = lines.index("    - %s:" % cascade)
    depth = 0
    for index in range(at + 1, len(lines)):
        line = lines[index]
        if re.match(r"^\{%-?\s*endif\s*-?%\}$", line):
            if depth == 0:
                return lines[:index] + list(slots) + lines[index:]
            depth -= 1
        elif re.match(r"^\{%-?\s*if\b.*%\}$", line):
            depth += 1
        elif not re.match(r"^ {8}- [^\s#]+$", line):
            return lines[:index] + list(slots) + lines[index:]
    return lines + list(slots)


def wrapped_slot(name, condition="has.Gemini"):
    return ["{%% if %s %%}" % condition, "        - %s" % name, "{% endif %}"]


ROW_CELLS = {"Facturation": "gratuit, lu par la veille sur la page ou dans l'API de son fournisseur",
             "Niveau": "non fixé : la veille ne règle aucun niveau", "Indice": "voir la pull request",
             "Délai": "voir la pull request",
             "Raison": "proposé par la veille en queue de cascade, chiffres dans la pull request : la place se règle à la main si elle doit changer"}
ROUTING_BASE = ["# Routage", "", "### `Auto-Flash-Lite`", "",
                "| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison | Notes |",
                "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
                "| 1 | `g0` | Gemini | payant | haut | 1 | 1 | x | y |", "| 2 | `o0` | OpenRouter | gratuit | haut | 1 | 1 | x | y |",
                "", "Une ligne de prose.", "",
                "### Entrées appelées par leur nom", "",
                "| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
                "| 1 | `n0` | ![Google Gemini][badge-Gemini] | payant | haut | — | — | x |", "", "Fin.", ""]
# The index of the last row of the section of the entries called by name, after which the builder writes a new one.
NAMED_LAST_ROW = 15


def routing_row(rank, name, label="![Google Gemini][badge-Gemini]", **cells):
    values = dict(ROW_CELLS, **cells)
    return "| %s | `%s` | %s | %s | %s | %s | %s | %s | à compléter |" % (
        rank, name, label, values["Facturation"], values["Niveau"], values["Indice"], values["Délai"], values["Raison"])


def window_row(name, label="Gemini"):
    return ('    "%s": "the catalogue of %s, read by the drift run that proposed it, states no window: '
            "to be read on the provider's page\"," % (name, label))


COMPOSE_BASE = ["import sys", "", "LITELLM_WINDOW_UNPUBLISHED = {", window_row("g0"), "}", "OTHER = {", "}",
                "LITELLM_CALLED_BY_NAME = {", '    "n0": "a base entry called by name",', "}", ""]
# The index of the last row of LITELLM_CALLED_BY_NAME.
NAMED_LAST_LINE = 8


def named_row(rank, name, day="2026-11-30", label="![Google Gemini][badge-Gemini]", kind="un modèle de traduction", **cells):
    """The row the builder writes in the section of the entries called by name for a specialised model a person kept."""
    values = {"Facturation": "gratuit, vérifié par une personne : voir le commentaire de l'entrée",
              "Niveau": "non fixé : la veille ne règle aucun niveau", "Indice": "—", "Délai": "—",
              "Raison": "%s, d'après sa fiche ou son identifiant, confirmé par une personne le %s : un modèle spécialisé, "
                        "appelé par son nom et hors des cascades générales" % (kind, day)}
    values.update(cells)
    return "| %s | `%s` | %s | %s | %s | %s | %s | %s |" % (
        rank, name, label, values["Facturation"], values["Niveau"], values["Indice"], values["Délai"], values["Raison"])


def named_line(name, day="2026-11-30", kind="a translation model", reason=None):
    """The row of LITELLM_CALLED_BY_NAME the builder writes for a specialised model a person kept."""
    return '    "%s": "%s, %s",' % (name, kind, reason or "by its card or its id, confirmed by a person on %s: a specialised "
                                                       "model, which the general cascades do not hold" % day)


def with_rows(lines, rows, after):
    """"lines" with "rows" written right after the line at index "after"."""
    return lines[:after + 1] + list(rows) + lines[after + 1:]


def file_between(name, old, new, **changes):
    """A file as GitHub lists it in a pull request that turns "old" into "new"."""
    patch = patch_between(old, new)
    added, deleted = counts(patch)
    file = {"filename": name, "status": "modified", "additions": added, "deletions": deleted, "changes": added + deleted,
            "patch": patch}
    file.update(changes)
    return file


def addition(template, routing=None, compose=None, base=None, branch=None, author="github-actions[bot]", generated=True,
             files=None, texts=None, lying=False, lie_about=(), routing_base=None, **overrides):
    """A scenario for the pull request of the ready additions that turns the template "base" into "template", and
    the routing document and the compose check into "routing" and "compose" when they are given, with the catalogue
    and the figures file rewritten beside them as the workflow opens it."""
    base = additions_base() if base is None else base
    listed = [file_between(DRIFT_FILE, base, template)]
    if lying:
        # A head that holds a change the patch GitHub lists does not show: lines put in, and none taken out.
        listed = [{"filename": DRIFT_FILE, "status": "modified", "additions": 1, "deletions": 0, "changes": 1,
                   "patch": "@@ -1 +1,2 @@\n x\n+y"}]
    by_path = {DRIFT_FILE: {"base": "\n".join(base), "head": "\n".join(template)}}
    if generated:
        listed = [catalog_file(add=["| 4 | `g1` | Gemini |"]), scores_file(add=['  "g1": {', '   "aa_index": 1', "  }"])] + listed
    for name, old, new in ((ROUTING, routing_base or ROUTING_BASE, routing), (COMPOSE, COMPOSE_BASE, compose)):
        if new is not None:
            # A companion that "lie_about" names holds a change the file as GitHub lists it does not show.
            listed.append(file_between(name, old, new, **({"additions": 1, "deletions": 0, "changes": 1} if name in lie_about else {})))
            by_path[name] = {"base": "\n".join(old), "head": "\n".join(new)}
    scenario = removals(patch_between(base, template), branch=branch or additions_branch(), author=author,
                        files=files if files is not None else listed, texts=texts or {"byPath": by_path})
    scenario["pr"]["title"] = "additions"
    scenario["pr"]["body"] = "Ajouts prêts.\n\n## Décider\n\n- rien à décider"
    scenario.update(overrides)
    return scenario


# A newer version taking the place of an older one: a paid model, whose entry says so, and a free one.
ANTHROPIC_PAGE = "platform.claude.com/docs/en/about-claude/pricing.md"
SHARED = ["cache_control:", "  type: ephemeral", "timeout: 600"]
REPLACING_NOTE = ('  # Paid, from the balance of its provider: it replaces "opus-5-5-anthropic" at prices no higher (%s, read '
                  "2026-11-30 by the drift run)." % ANTHROPIC_PAGE)
NO_HIGHER = "and asks no higher price for input, output or a cache read"
HIGHER = "at a higher price a person accepted"
VERIFIED = "  # Verified by tigerblue77 on 2026-11-30: anthropic/opus-5-6."


def replaced_note(name="opus-5-6-anthropic", price=NO_HIGHER, cited=ANTHROPIC_PAGE):
    return ("  # Served, but not routed to: an older version of its line, replaced by \"%s\", which has at least its context "
            "window, longest answer, image input and tool calls, %s (%s, read 2026-11-30 by the drift run)." % (name, price, cited))


def claude(name, commented=False, credential="anthropic", settings=SHARED, **more):
    return a_entry(name + "-anthropic", "anthropic/" + name, commented=commented, credential=credential, limits=settings, **more)


def paid_base(comment=("  # The strongest of its line.",), old=None):
    """The model list with two paid entries of one provider and their cascade, the older one last in it."""
    out = additions_base()
    at = entry_end(out, "o0") + 1
    out[at:at] = ([""] + list(comment) + (claude("opus-5-5") if old is None else old) + ["", "  # The fast one."]
                  + claude("sonnet-5-5"))
    return out + ["    - Auto-Paid:", "{% if has.Anthropic %}", "        - sonnet-5-5-anthropic", "        - opus-5-5-anthropic",
                  "{% endif %}", "{% endfilter %}", ""]


def paid_head(note=REPLACING_NOTE, entry=None, old_note=None, old_lines=None, cascade=("sonnet-5-5-anthropic", "opus-5-6-anthropic")):
    """paid_base() with "opus-5-6" in the place of "opus-5-5"."""
    base = paid_base()
    old = claude("opus-5-5")
    start = base.index(old[0])
    out = (base[:start - 1] + [old_note or replaced_note()] + (old_lines or ["  # " + line[2:] for line in old])
           + base[start + len(old):])
    out = with_entries(out, ("sonnet-5-5-anthropic", a_block(note, claude("opus-5-6") if entry is None else entry)))
    at = out.index("    - Auto-Paid:") + 1
    end = out.index("{% endfilter %}", at)
    return out[:at] + ["{% if has.Anthropic %}"] + ["        - " + name for name in cascade] + ["{% endif %}"] + out[end:]


def newer_version_scenarios(add, refused):
    base, good = paid_base(), paid_head()
    add("replacement: a paid model takes the place of its older version, at no higher price", "merged", addition(good, base=base))
    verified = paid_head(note=VERIFIED, old_note=replaced_note(price=HIGHER))
    add("replacement: at a higher price a person accepted", "merged", addition(verified, base=base))
    cell = "![Anthropic][badge-Anthropic]"
    table = ["### `Auto-Paid`", "", "| Rang | Entrée | Fournisseur | Facturation | Niveau | Indice | Délai | Raison | Notes |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    rows = [routing_row(1, "sonnet-5-5-anthropic", cell), routing_row(2, "opus-5-5-anthropic", cell)]
    routing = ROUTING_BASE + table + rows + [""]
    row = routing_row(2, "opus-5-6-anthropic", cell, Facturation="au jeton, sur le solde du compte")
    add("replacement: the row of the older version goes, the new one's comes", "merged",
        addition(good, ROUTING_BASE + table + [rows[0], row, ""], base=base, routing_base=routing))
    refused("the row of the older version left in the routing document", good, "loses a row", base=base,
            routing=ROUTING_BASE + table + rows + [row.replace("| 2 |", "| 3 |"), ""], routing_base=routing)

    def no(label, head, needle, on=None):
        refused("replacement: " + label, head, needle, base=base if on is None else on)

    no("the older entry left active", with_entries(base, ("sonnet-5-5-anthropic", a_block(REPLACING_NOTE, claude("opus-5-6")))),
       "does not name exactly")
    no("the older entry commented out under its own comment", paid_head(old_note="  # The strongest of its line."), "neither a line")
    no("a line of the older entry changed", paid_head(old_lines=["  # " + line[2:].replace("600", "900") for line in claude("opus-5-5")]),
       "line for line")
    no("the older entry names a model the change does not add", paid_head(old_note=replaced_note("sonnet-5-5-anthropic")),
       "no new active chat entry")
    no("a note that cites another catalogue", paid_head(old_note=replaced_note(cited="ai-gateway.vercel.sh/v1/models")),
       "not the one of a replaced model")
    no("a higher price with nobody asked", paid_head(old_note=replaced_note(price=HIGHER)), "no person's decision")
    no("a paid model under a free note", paid_head(note=FREE_NOTE), "does not say it is paid")
    no("a note that names another entry than the one commented out",
       paid_head(note=REPLACING_NOTE.replace("opus-5-5-", "opus-5-4-")), "does not name exactly")
    no("a note of a paid replacement that cites another catalogue", paid_head(note=REPLACING_NOTE.replace("about-claude/", "")),
       "cites another catalogue")
    no("a setting the others hold left out", paid_head(entry=claude("opus-5-6", settings=SHARED[:2])), "lacks a setting")
    no("a setting held otherwise", paid_head(entry=claude("opus-5-6", settings=SHARED[:2] + ["timeout: 900"])), "lacks a setting")
    other = paid_base(old=claude("opus-5-5", credential="other"))
    no("an older entry called with another credential",
       [line.replace('"anthropic"', '"other"') if line.startswith("  #     litellm") else line for line in good],
       "is not called the way", on=other)
    for label, comment in (("sets a model aside", ["  # drift-ignore: anthropic/x -- set aside"]),
                           ("speaks of another entry", ["  # Ahead of sonnet-5-5-anthropic."]),
                           ("heads a section", ["  # ==== Anthropic ===="])):
        head = good[:]
        no("an older entry whose comment %s" % label, head, "not certainly its own", on=paid_base(comment=comment))
    no("another member of the cascade lost", paid_head(cascade=("opus-5-6-anthropic",)), "loses a member")

    # A free one: the comment is the one a version pointed elsewhere has, and a version that named the older one follows.
    note = [REPOINTED_NOTE % ("mint-5", "ai-gateway.vercel.sh/v1/models")]
    free = additions_base()
    at = entry_end(free, "o0") + 1
    free[at:at] = ["", "  # The newest of the line."] + vercel_entry("mint-5") + [""] + note + vercel_entry("mint-3", commented=True)
    free = with_slots(free, "Auto-Flash-Lite", *wrapped_slot("mint-5", "has.Vercel_AI_Gateway"))
    old = vercel_entry("mint-5")
    start = free.index(old[0])
    swapped = (free[:start - 1] + [REPOINTED_NOTE % ("mint-6", "ai-gateway.vercel.sh/v1/models")]
               + ["  # " + line[2:] for line in old] + free[start + len(old):])
    def followed(lines, name="mint-6"):
        return pointed(lines, name)
    slot = swapped.index("        - mint-5")
    swapped[slot] = "        - mint-6"
    newer = with_entries(swapped, ("mint-5", a_block(FREE_NOTE, vercel_entry("mint-6"))))
    newer = followed(newer)
    add("replacement: a free model takes the place of its older version, and the comment that named it follows", "merged",
        addition(newer, base=free))
    refused("replacement: the comment that named it is pointed at the replaced one", pointed(followed(newer), "g0"),
            "no new active chat entry", base=free)


# ---------------------------------------------------------------------------------------------------
# Scenarios
# ---------------------------------------------------------------------------------------------------

def contexts():
    rules = json.loads(RULESET.read_text(encoding="utf-8"))["rules"]
    return [check["context"] for rule in rules if rule["type"] == "required_status_checks"
            for check in rule["parameters"]["required_status_checks"]]


def review_heading():
    found = re.search(r'^REVIEW_HEADING = "([^"]+)"', DRIFT_SCRIPT.read_text(encoding="utf-8"), re.M)
    if not found:
        raise SystemExit("%s no longer defines REVIEW_HEADING." % DRIFT_SCRIPT.relative_to(ROOT))
    return found.group(1)


def drift_env():
    workflow = step_files.load(DRIFT_WORKFLOW)
    return workflow["jobs"]["publish"].get("env") or {}


def sheet_branch():
    """The branch the workflow makes the sheet corrections on, which the gate merges."""
    branch = drift_env().get("SHEETS_BRANCH")
    if not isinstance(branch, str) or not branch:
        raise SystemExit("%s names no branch of sheet corrections in its publish job." % DRIFT_WORKFLOW.relative_to(ROOT))
    return branch


def additions_branch():
    """The branch the workflow makes the pull request of the ready additions on, which the gate merges."""
    branch = drift_env().get("ADDITIONS_BRANCH")
    if not isinstance(branch, str) or not branch:
        raise SystemExit("%s names no branch of ready additions in its publish job." % DRIFT_WORKFLOW.relative_to(ROOT))
    return branch


def person_branches():
    """The branches of the pull requests only a person merges, the one of the additions to verify, as the drift
    workflow names it: it must be none of the branches the gate merges, nor one it takes for Dependabot's or lets
    through its job filter."""
    env = drift_env()
    branches = [env.get("ADDITIONS_TO_VERIFY_BRANCH")]
    gate = step_files.load(WORKFLOW)["jobs"]["merge"]
    for branch in branches:
        if not isinstance(branch, str) or not branch:
            raise SystemExit("%s names no branch of additions to verify in its publish job." % DRIFT_WORKFLOW.relative_to(ROOT))
        if (branch in (env.get("REMOVALS_BRANCH"), sheet_branch(), additions_branch()) or branch.startswith("dependabot/")
                or branch in str(gate.get("if"))):
            raise SystemExit("%s: the branch %r of a pull request only a person merges is one the gate may take for "
                             "a pull request it merges." % (DRIFT_WORKFLOW.relative_to(ROOT), branch))
    return branches


def run_of(name, conclusion="success", started="1", status="completed", app="github-actions"):
    return {"name": name, "status": status, "app": {"slug": app}, "started_at": started,
            "conclusion": conclusion}


def checks_of(names, failing=None, status="completed", app="github-actions"):
    return [run_of(name, "failure" if name == failing else "success", status=status, app=app)
            for name in names]


def apply_patch(lines, patch):
    """The lines that "patch" (a unified diff with its hunk headers, as GitHub gives it) makes of "lines"."""
    out, at = [], 0
    for row in (patch or "").split("\n"):
        if row.startswith("@@"):
            start = int(row.split()[1].split(",")[0].lstrip("-")) - 1
            out += lines[at:start]
            at = start
        elif row.startswith("-"):
            at += 1
        elif row.startswith("+"):
            out.append(row[1:])
        elif row.startswith(" "):
            out.append(row[1:])
            at += 1
    return out + lines[at:]


def removals(patch, branch=None, author="github-actions[bot]", base=None, **overrides):
    """A scenario for the deletion pull request carrying "patch" in its one file, made of "base" (the miniature
    template when it is not given)."""
    added, deleted = counts(patch) if patch else (0, 0)
    file = {"filename": "templates/LiteLLM_config.yaml.j2", "status": "modified", "additions": added,
            "deletions": deleted, "patch": patch}
    scenario = {
        "pr": {"number": 7, "title": "deletions", "state": "open", "draft": False,
               "base": {"ref": "main"}, "body": "Models their provider has retired.\n\n## Deleted\n\n- m1",
               "head": {"sha": HEAD_SHA, "ref": branch or "claude/LiteLLM-model-drift-removals",
                        "repo": {"full_name": "o/r"}},
               "user": {"login": author}},
        "files": [file],
        "commits": [{"sha": "c1", "author": {"login": "github-actions[bot]"}, "commit": {"message": "x"}}],
        "checks": checks_of(contexts()),
        "behind_by": 0,
        "env": {},
    }
    # The whole files the step reads at the merge base and at the head: the template the patch was made of, and that
    # template with this patch applied, unless the scenario gives its own.
    if patch:
        base = miniature()[1] if base is None else base
        scenario["texts"] = {"base": "\n".join(base), "head": "\n".join(apply_patch(base, patch))}
    scenario.update(overrides)
    return scenario


def dependabot(update_type="semver-minor", signed=True, names=None, **overrides):
    names = contexts() if names is None else names
    scenario = {
        "pr": {"number": 8, "title": "bump", "state": "open", "draft": False, "base": {"ref": "main"},
               "body": "", "head": {"sha": HEAD_SHA, "ref": "dependabot/pip/x",
                                     "repo": {"full_name": "o/r"}},
               "user": {"login": "dependabot[bot]"}},
        "files": [],
        "commits": [{"sha": "c1", "author": {"login": "dependabot[bot]"},
                     "commit": {"message": "update-type: version-update:%s" % update_type,
                                "verification": {"verified": signed}}}],
        "checks": checks_of(names),
        "behind_by": 0,
        "env": {},
    }
    scenario.update(overrides)
    return scenario


# The sheet of an entry as the real file writes it, with a comment after one value, which a rule that read the
# value as the rest of the line would take along.
SHEET_LINES = ["      max_input_tokens: 131072", "      max_output_tokens: 8192  # read on the page",
               "      supports_vision: false"]


def sheeted(lines):
    """The miniature file with the sheet of an entry in each "model_info", and a sheet line of the same shape
    in the "litellm_params" of the first entry, which is no sheet."""
    out = []
    for line in lines:
        out.append(line)
        if line == "    model_info:":
            out += SHEET_LINES
    at = out.index("      model: provider/m0")
    out.insert(at + 1, "      max_input_tokens: 5")
    return out


def sheets(base, new, branch=None, author="github-actions[bot]", **overrides):
    """A scenario for the sheet-correction pull request that turns the text "base" into "new": the patch GitHub
    gives for it, and the two whole files the step reads."""
    patch = patch_between(base, new)
    added, deleted = counts(patch) if patch else (0, 0)
    file = {"filename": DRIFT_FILE, "status": "modified", "additions": added, "deletions": deleted, "patch": patch}
    scenario = removals(patch, branch=branch or sheet_branch(), author=author, files=[file],
                        texts={"base": "\n".join(base), "head": "\n".join(new)})
    scenario["pr"]["title"] = "sheets"
    scenario["pr"]["body"] = "Corrections de fiches.\n\n## Corrections\n\n| Entrée | Champ |"
    scenario.update(overrides)
    return scenario


def rewrite(lines, old, new):
    """"lines" with the one line "old" replaced by "new" (a line or several)."""
    assert lines.count(old) >= 1, old
    at = lines.index(old)
    return lines[:at] + ([new] if isinstance(new, str) else list(new)) + lines[at + 1:]



# The cascades of the real file as the rules write them, in miniature: a table of providers, a "head" table, four entries
# and the cascade of one router, whose members stand under conditions.
ORDER_HEAD = ["{% set has = {", "  'Gemini': 1,", "  'Groq': 2", "} %}", "{% set head = {",
              "  'pro': 'm0' if has.Gemini else 'm2'", "} %}"]
ORDER_ROUTING = ["# Routage", "", "### `Auto-Pro`", "", "| Rang | Entrée | Niveau | Indice | Raison |", "| --- | --- | --- | --- | --- |",
                 "| 1 (tête) | `m0` | défaut du fournisseur | 10,0 | indice AA 10,0 |", "| 2 | `m1` | défaut du fournisseur | 10,0 | indice AA 10,0 |",
                 "| 3 | `m2` | défaut du fournisseur | 10,0 | indice AA 10,0 |", "| 4 | `m3` | défaut du fournisseur | 10,0 | indice AA 10,0 |", "",
                 "Une ligne de prose.", ""]


def cascade_lines(members):
    """The lines of a cascade for "members" ([(name, provider or None)]), as the generator writes them."""
    lines, open_provider = [], None
    for name, provider in members:
        if provider != open_provider:
            if open_provider is not None:
                lines.append("{% endif %}")
            if provider is not None:
                lines.append("{%% if has.%s %%}" % provider)
            open_provider = provider
        lines.append("        - %s" % name)
    if open_provider is not None:
        lines.append("{% endif %}")
    return lines


def ordered_file(members, head="  'pro': 'm0' if has.Gemini else 'm2'", names=("m0", "m1", "m2", "m3"), extra=()):
    """The miniature with the cascade "members" in that order, and the entries "names"."""
    lines = list(ORDER_HEAD)
    lines[lines.index("  'pro': 'm0' if has.Gemini else 'm2'")] = head
    lines += ["model_list:"]
    for name in names:
        lines += entry(name)
    lines += ["router_settings:", "  fallbacks:", "{% if head['pro'] %}", "{% filter lower %}", "    - Auto-Pro:"]
    lines += cascade_lines(members) + list(extra) + ["{% endfilter %}", "{% endif %}", ""]
    return lines


def time_ladder_file(pro, flash, routers=("Auto-Pro", "Auto-Flash")):
    """The miniature with two routers of a time ladder, "Auto-Pro" and "Auto-Flash" unless "routers" names others: the
    first with the members "pro" and then the line that names the second, which it falls back on, and the second with the
    members "flash"; each member is in one of them."""
    lines = list(ORDER_HEAD) + ["model_list:"]
    for name in ("m0", "m1", "m2", "m3"):
        lines += entry(name)
    lines += ["router_settings:", "  fallbacks:"]
    for router, members in ((routers[0], list(pro) + [(routers[1], None)]), (routers[1], list(flash))):
        lines += ["{% filter lower %}", "    - %s:" % router] + cascade_lines(members) + ["{% endfilter %}"]
    return lines + [""]


def routing_in(order):
    """The routing document with its table in the order "order", ranked from 1, the first being the head."""
    rows = ["| %s | `%s` | défaut du fournisseur | 10,0 | indice AA 10,0 |" % ("1 (tête)" if rank == 1 else rank, name)
            for rank, name in enumerate(order, 1)]
    return ORDER_ROUTING[:6] + rows + ORDER_ROUTING[10:]


def scenarios():
    """[(name, expected result, scenario, must fail the run, notice it must give)]. "merged" or
    "not merged"; and for a refusal, a text its notice (or failure message) must contain, so that a
    scenario cannot go on passing because another guard refuses what the one it is about stopped
    refusing."""
    names, base = miniature()
    heading = review_heading()
    out = []
    seen = set()

    def add(name, expected, scenario, failed=False, needle=None):
        assert name not in seen, "two scenarios are called %r" % name
        seen.add(name)
        out.append((name, expected, scenario, failed, needle))

    # --- Dependabot -------------------------------------------------------------------------------
    add("Dependabot: a signed minor update, every check green", "merged", dependabot())
    add("Dependabot: a signed patch update", "merged", dependabot("semver-patch"))
    add("Dependabot: a major update", "not merged", dependabot("semver-major"),
        needle="Only minor and patch updates")
    add("Dependabot: an unsigned commit", "not merged", dependabot(signed=False),
        needle="not a signed Dependabot commit")
    by_a_person = dependabot()
    by_a_person["commits"].append({"sha": "c2", "author": {"login": "someone"}, "commit": {
        "message": "update-type: version-update:semver-minor", "verification": {"verified": True}}})
    add("Dependabot: a signed commit by a person on the branch", "not merged", by_a_person,
        needle="not a signed Dependabot commit")
    no_type = dependabot()
    no_type["commits"][0]["commit"]["message"] = "Bump x"
    add("Dependabot: no update-type in the commit", "not merged", no_type, needle="no update-type found")
    add("Dependabot: sign-off has not reported", "not merged",
        dependabot(names=[name for name in contexts() if name != "sign-off"]), needle="has not reported")
    add("Dependabot: a check is red", "not merged",
        dependabot(checks=checks_of(contexts(), failing="yamllint")), needle="concluded failure")

    # The pull request is found from the commit that was checked, and only a pull request that is open,
    # against the default branch, from this repository and at that commit counts.
    fork = dependabot()
    fork["pr"]["head"]["repo"] = {"full_name": "x/r"}
    add("Dependabot: the head is in a fork", "not merged", fork, needle="not exactly one")
    other_base = dependabot()
    other_base["pr"]["base"] = {"ref": "release"}
    add("Dependabot: against another branch", "not merged", other_base, needle="not exactly one")
    closed = dependabot()
    closed["pr"]["state"] = "closed"
    add("Dependabot: already closed", "not merged", closed, needle="not exactly one")
    moved = dependabot()
    moved["pr"]["head"]["sha"] = "f" * 40
    add("Dependabot: its head is no longer the commit that was checked", "not merged", moved,
        needle="not exactly one")
    twin = dependabot()
    twin["associated"] = [twin["pr"], dict(twin["pr"], number=9)]
    add("Dependabot: two open pull requests have that head", "not merged", twin, needle="not exactly one")
    add("the ruleset holds no rule of required checks", "not merged", dependabot(ruleset={"rules": []}),
        failed=True, needle="required_status_checks rules")
    real_rule = json.loads(RULESET.read_text(encoding="utf-8"))["rules"][0]
    add("the ruleset holds two rules of required checks", "not merged",
        dependabot(ruleset={"rules": [real_rule, real_rule]}), failed=True,
        needle="required_status_checks rules")
    add("the ruleset requires no check at all", "not merged", dependabot(ruleset={"rules": [{
        "type": "required_status_checks", "parameters": {"required_status_checks": []}}]}),
        failed=True, needle="requires no check at all")

    # --- the deletions that must merge -----------------------------------------------------
    whole = set(block_of(base, "m1"))
    patch = deletion(base, whole)[0]

    def file_of(**changes):
        base_file = {"filename": "templates/LiteLLM_config.yaml.j2", "status": "modified", "additions": 0,
                     "deletions": counts(patch)[1], "patch": patch}
        base_file.update(changes)
        return base_file

    add("deletion: one whole entry, every check green, sign-off included", "merged",
        removals(patch))
    many_names, many = miniature(12)
    ten = set()
    for name in many_names[:10]:
        ten |= set(block_of(many, name))
    add("deletion: ten whole entries", "merged", removals(deletion(many, ten)[0], base=many))
    # A Cloudflare entry reads "cloudflare/@cf/<vendor>/<model>": an "@" and slashes in the model line, which
    # no other provider's has, and a key of its own.
    at = base.index("  - model_name: m1")
    cloudflare = list(base)
    cloudflare[at + 4] = "      model: cloudflare/@cf/vendor/m1"
    cloudflare[at + 5] = '      litellm_credential_name: "cloudflare"'
    add("deletion: a whole Cloudflare entry, whose model starts with \"@cf/\"", "merged",
        removals(deletion(cloudflare, set(block_of(cloudflare, "m1")))[0], base=cloudflare))
    add("deletion: a Cloudflare entry and the model line of one that stays", "not merged",
        removals(deletion(cloudflare, set(block_of(cloudflare, "m1")) | {cloudflare.index("      model: provider/m2")})[0],
                 base=cloudflare),
        needle="starts inside an entry")
    add("deletion: eleven whole entries", "not merged", removals(deletion(many, ten | set(block_of(many, many_names[10])))[0], base=many),
        needle="only 1 to")
    with_slot = set(block_of(base, "m6")) | set(slot_of(base, "m6"))
    add("deletion: an entry and the cascade slot that named it", "merged",
        removals(deletion(base, with_slot)[0]))
    add("deletion: a whole entry that git shows starting inside the entry above", "merged",
        removals(shifted_deletion(names, base)))
    add("deletion: a whole entry of a keyless gateway, the header that blanks Authorization included", "merged",
        removals(deletion(base, set(block_of(base, "m7")))[0]))
    start = base.index(COMMENTED[0])
    add("deletion: an entry that is commented out", "merged",
        removals(deletion(base, set(range(start, start + len(COMMENTED) + 1)))[0]))

    add("deletion: an entry and the comment written right above it", "merged",
        removals(deletion(base, {1} | set(block_of(base, "m0")))[0]))

    # --- the deletions that must not --------------------------------------------------------
    # Most carry a whole entry, so that "one model at least" does not refuse them and only the look
    # at the deleted lines can.
    add("deletion: a cascade slot, and nothing else", "not merged",
        removals(deletion(base, set(slot_of(base, "m6")))[0]), needle="only 1 to")
    add("deletion: an entry, and the address of one that stays", "not merged",
        removals(deletion(base, whole | {base.index("      api_base: http://gateway.invalid:1234/v1")})[0]),
        needle="starts inside an entry")
    add("deletion: an entry, and the header lines of one that stays", "not merged",
        removals(deletion(base, whole | {base.index("      extra_headers:"), base.index('        Authorization: ""')})[0]),
        needle="starts inside an entry")
    # A whole entry is its header and every line under it, whatever key it writes and whatever its groups say: the
    # lines are main's own, and which of them go is what is asked.
    valued = [line.replace('Authorization: ""', 'Authorization: "Bearer x"') for line in base]
    add("deletion: an entry of a keyless gateway whose header carries a value", "merged",
        removals(deletion(valued, set(block_of(valued, "m7")))[0], base=valued))
    other_group = [line.replace('access_groups: ["LLM", "Public-Data-Only"]', 'access_groups: ["STT", "Public-Data-Only"]')
                   for line in base]
    add("deletion: an entry in an access group other than LLM", "merged",
        removals(deletion(other_group, set(block_of(other_group, "m1")))[0], base=other_group))
    private = [line.replace('"Public-Data-Only"', '"Private-Data"') for line in base]
    add("deletion: an entry of a provider that is Private-Data", "merged",
        removals(deletion(private, set(block_of(private, "m1")))[0], base=private))
    agent = [line.replace('["LLM", "Public-Data-Only"]', '["LLM", "Public-Data-Only", "Code-Agent"]') for line in base]
    add("deletion: an entry of the agent's cascade, in its three groups", "merged",
        removals(deletion(agent, set(block_of(agent, "m1")))[0], base=agent))
    odd = [line.replace('["LLM", "Public-Data-Only"]', '["Public-Data-Only", "LLM", "Images"]') for line in base]
    add("deletion: an entry whose groups are in an order the template does not write", "merged",
        removals(deletion(odd, set(block_of(odd, "m1")))[0], base=odd))
    # What the real entries write beside their groups and their route: a mode, a sheet, limits, a setting of the
    # call, and a comment inside the entry, deep or not.
    at = base.index("  - model_name: m1")
    sheeted_entry = list(base)
    sheeted_entry[at + 2:at + 2] = ["      mode: chat", "      max_input_tokens: 131072", "      max_output_tokens: 8192",
                                    "      supports_vision: true  # read on its page", "      # The limits its provider gives.",
                                    "      rpm: 30", "      tpd: 1000000"]
    sheeted_entry[at + 13:at + 13] = ["      max_retries: 0", "      timeout: 300", "      cache_control:",
                                      "        type: ephemeral", "        # Read on the provider's page.",
                                      "      allowed_openai_params: [\"reasoning_effort\"]"]
    add("deletion: an entry with a mode, a sheet, limits, settings of its call and comments inside it", "merged",
        removals(deletion(sheeted_entry, set(block_of(sheeted_entry, "m1")))[0], base=sheeted_entry))
    # The line after a deletion tells an entry cut short, however many comments are written between: three, which
    # put it out of the reach of the three lines of context GitHub's patch shows.
    commented_inside = list(base)
    commented_inside[at + 3:at + 3] = ["  # One.", "      # Two.", "      # Three."]
    add("deletion: an entry cut short right above comments written inside it", "not merged",
        removals(deletion(commented_inside, set(range(at, at + 3)))[0], base=commented_inside), needle="is cut short")
    add("deletion: an entry with comments written inside it, deleted whole", "merged",
        removals(deletion(commented_inside, set(range(at, at + 10)))[0], base=commented_inside))
    blank_inside = list(base)
    blank_inside[at + 3:at + 3] = [""]
    add("deletion: an entry cut short right above a blank line written inside it", "not merged",
        removals(deletion(blank_inside, set(range(at, at + 3)))[0], base=blank_inside), needle="is cut short")
    jinja_inside = list(base)
    jinja_inside[at + 4:at + 4] = ["      {% if has.Gemini %}", "      api_base: http://gateway.invalid:1234/v1",
                                   "      {% endif %}"]
    add("deletion: an entry that holds a line of Jinja", "not merged",
        removals(deletion(jinja_inside, set(block_of(jinja_inside, "m1")))[0], base=jinja_inside),
        needle="is not a model entry")
    add("deletion: an entry, and a setting that carries a comment", "not merged",
        removals(deletion(base, whole | {base.index(SETTING)})[0]), needle="is not a model entry")
    add("deletion: an entry, and the heading of a section", "not merged",
        removals(deletion(base, whole | {base.index("router_settings:")})[0]), needle="is not a model entry")
    last = set(block_of(base, "m7"))
    add("deletion: the last entry and, in the same run, the heading of the section after it", "not merged",
        removals(deletion(base, last | {base.index("router_settings:")})[0]), needle="is not a model entry")
    add("deletion: an entry, and the model line of one that stays", "not merged",
        removals(deletion(base, whole | {base.index("      model: provider/m2")})[0]),
        needle="starts inside an entry")
    add("deletion: an entry, and the cascade slot of one that stays", "not merged",
        removals(deletion(base, whole | set(slot_of(base, "m6")))[0]),
        needle="is deleted but the entry it names is not")
    add("deletion: an entry, and a line of Jinja", "not merged",
        removals(deletion(base, whole | {base.index("{% if has.Gemini %}")})[0]), needle="is not a model entry")
    add("deletion: an entry, and another cut short with its key left behind", "not merged",
        removals(deletion(base, whole | set(block_of(base, "m2")[:3]))[0]), needle="is cut short")
    add("deletion: an entry cut short, and one whole", "not merged",
        removals(deletion(base, set(block_of(base, "m1")[:3]) | set(block_of(base, "m4")))[0]),
        needle="is cut short")
    # The same lines, placed so that git shows them differently, but the file left is not what a whole
    # deletion leaves: m5 and m6 end with different keys, and m6's would end up under m5's lines.
    swapped = {base.index("  - model_name: m5") + 3, base.index("  - model_name: m5") + 4,
               base.index("  - model_name: m6"), base.index("  - model_name: m6") + 1,
               base.index("  - model_name: m6") + 2}
    add("deletion: the key of one entry and the head of the next, which leaves the wrong key in place",
        "not merged", removals(deletion(base, swapped)[0]), needle="starts inside an entry")
    add("deletion: a comment and nothing else, which names no model", "not merged",
        removals(deletion(base, {1})[0]), needle="only 1 to")
    add("deletion: a section header and what follows it", "not merged",
        removals(deletion(base, {base.index("router_settings:"),
                                 base.index("  routing_strategy: simple-shuffle")})[0]),
        needle="only 1 to")

    with_added = patch + "\n+  - model_name: evil"
    add("deletion: a line is added, and GitHub counts it", "not merged",
        removals(with_added, files=[file_of(additions=1, patch=with_added)]),
        needle="a line is added")
    add("deletion: GitHub counts no addition, the patch holds one", "not merged",
        removals(with_added, files=[file_of(additions=0, patch=with_added)]), needle="a line is added")
    asking = removals(patch)
    asking["pr"]["body"] = "Models their provider has retired.\n\n%s\n\n- a comment names m1" % heading
    add("deletion: the body asks for a reading", "not merged", asking,
        needle="lists what a person has to read")
    quiet = removals(patch)
    quiet["pr"]["body"] = "Models retired.\n\nThe section is called %s in the script." % heading.replace("## ", "")
    add("deletion: the heading appears only inside a sentence", "merged", quiet)
    add("deletion: a head behind the default branch", "not merged", removals(patch, behind_by=2),
        needle="behind")

    # Every check the ruleset names has to have reported, and reported success, "sign-off" included: it
    # never starts on a pull request opened with the workflow's own token, and the ruleset keeps such a
    # pull request from merging, so the step must not merge it either.
    others = [name for name in contexts() if name != "sign-off"]
    for context in contexts():
        add("deletion: %s has not reported" % context, "not merged",
            removals(patch, checks=checks_of([name for name in contexts() if name != context])),
            needle="has not reported")
        add("deletion: %s is red" % context, "not merged",
            removals(patch, checks=checks_of(contexts(), failing=context)), needle="concluded failure")
    add("deletion: every check green but sign-off, which never starts", "not merged",
        removals(patch, checks=checks_of(others)), needle='"sign-off" has not reported')
    add("deletion: a check is still running", "not merged",
        removals(patch, checks=checks_of(contexts(), status="in_progress")), needle="is still in_progress")
    add("deletion: the right check names, posted by another app", "not merged",
        removals(patch, checks=checks_of(contexts(), app="some-other-app")), needle="has not reported")
    # The latest run of a check is the one that counts, whatever order the API lists them in.
    rest = [run_of(name) for name in contexts() if name != "gitleaks"]
    old_green, new_red = run_of("gitleaks", "success", "1"), run_of("gitleaks", "failure", "2")
    old_red, new_green = run_of("gitleaks", "failure", "1"), run_of("gitleaks", "success", "2")
    add("deletion: a check green once and red when re-run, the older run listed first", "not merged",
        removals(patch, checks=rest + [old_green, new_red]), needle="concluded failure")
    add("deletion: a check green once and red when re-run, the newer run listed first", "not merged",
        removals(patch, checks=rest + [new_red, old_green]), needle="concluded failure")
    add("deletion: a check red once and green when re-run, the older run listed first", "merged",
        removals(patch, checks=rest + [old_red, new_green]))
    add("deletion: a check red once and green when re-run, the newer run listed first", "merged",
        removals(patch, checks=rest + [new_green, old_red]))

    add("deletion: opened by a person", "not merged", removals(patch, author="someone"),
        needle="neither a Dependabot pull request nor")
    add("deletion: a bot's pull request on another branch", "not merged", removals(patch, branch="claude/other"),
        needle="neither a Dependabot pull request nor")
    draft = removals(patch)
    draft["pr"]["draft"] = True
    add("deletion: a draft", "not merged", draft, needle="neither a Dependabot pull request nor")
    add("deletion: two commits", "not merged", removals(patch, commits=[
        {"sha": "c1", "author": {"login": "github-actions[bot]"}, "commit": {"message": "x"}},
        {"sha": "c2", "author": {"login": "github-actions[bot]"}, "commit": {"message": "merge"}}]),
        needle="the one commit the workflow made")
    add("deletion: the commit's author is a person", "not merged", removals(patch, commits=[
        {"sha": "c1", "author": {"login": "someone"}, "commit": {"message": "x"}}]),
        needle="the one commit the workflow made")
    add("deletion: another file", "not merged", removals(patch, files=[file_of(filename="tasks/main.yml")]),
        needle="is not a deletion of lines from")
    add("deletion: two files", "not merged", removals(patch, files=[file_of(), file_of(filename="x")]),
        needle="is not a deletion of lines from")
    add("deletion: the file is renamed", "not merged", removals(patch, files=[file_of(status="renamed")]),
        needle="is not a deletion of lines from")
    add("deletion: GitHub gave no patch (too large)", "not merged", removals(patch, files=[file_of(patch=None)]),
        needle="is not a deletion of lines from")
    add("deletion: GitHub's count disagrees with the patch", "not merged",
        removals(patch, files=[file_of(deletions=counts(patch)[1] + 3)]), needle="only 1 to")
    add("deletion: no entry at all in the patch", "not merged",
        removals(patch, files=[file_of(patch="@@ -1,2 +1,1 @@\n-x\n y", deletions=1)]), needle="only 1 to")
    wide = ["@@ -1,201 +0,0 @@", "-  - model_name: a", "-    litellm_params:"] + ["-      model: a"] * 199
    add("deletion: more lines than the cap", "not merged",
        removals(patch, files=[file_of(patch="\n".join(wide), deletions=len(wide) - 1)]), needle="only 1 to")
    for text in ("abc", "", "0", "-3", "5.5"):
        add("deletion: the entry cap is %r" % text, "not merged",
            removals(patch, env={"REMOVALS_MAX_ENTRIES": text}), failed=True,
            needle="must be positive whole numbers")
        add("deletion: the line cap is %r" % text, "not merged",
            removals(patch, env={"REMOVALS_MAX_LINES": text}), failed=True,
            needle="must be positive whole numbers")
    # --- the deletions opened by the workflow's GitHub App -----------------------------------
    # The pull request's author is then "<slug>[bot]", and the step knows the slug from a variable
    # that is empty until the App is configured. The commit stays the Actions bot's.
    app = "drift-app-2"

    def by_app(slug=app, author=None, **overrides):
        env = dict(overrides.pop("env", {}))
        if slug is not None:
            env["MODEL_DRIFT_APP_SLUG"] = slug
        return removals(patch, author=app + "[bot]" if author is None else author, env=env, **overrides)

    add("App: its bot opens the deletions, its slug is set", "merged", by_app())
    add("App: the Actions bot still opens them with the slug set", "merged",
        by_app(author="github-actions[bot]"))
    add("App: the Actions bot still opens them with no slug", "merged",
        removals(patch, author="github-actions[bot]", env={"MODEL_DRIFT_APP_SLUG": ""}))
    gone = "neither a Dependabot pull request nor"
    add("App: its bot opens them and the slug variable is not set at all", "not merged",
        by_app(slug=None), needle=gone)
    add("App: its bot opens them and the slug variable is empty", "not merged", by_app(slug=""), needle=gone)
    add("App: its bot opens them and the slug is another App's", "not merged",
        by_app(slug="other-app"), needle=gone)
    add("App: another App's bot opens them", "not merged", by_app(author="other-app[bot]"), needle=gone)
    add("App: a person of the slug's name opens them", "not merged", by_app(author=app), needle=gone)
    add("App: a person whose name only starts with the slug opens them", "not merged",
        by_app(author=app + "x[bot]"), needle=gone)
    add("App: nobody is named by an empty slug", "not merged", by_app(slug="", author="[bot]"), needle=gone)
    add("App: nobody is named by a slug variable that is not set", "not merged",
        by_app(slug=None, author="undefined[bot]"), needle=gone)
    # A bot of exactly the name the variable gives is refused when the variable is no slug: "a b"
    # and "app\n" each hold a valid slug at one end only, which a pattern missing one of its
    # anchors would let through.
    for slug in ("my app", "My-App", "my_app", "my.app", "app\n", "a b", "../x", "app*", "ab\nevil"):
        add("App: the slug %r is no slug, and a bot of that name opens them" % slug, "not merged",
            by_app(slug=slug, author=slug + "[bot]"), needle=gone)
    add("App: its bot opens a pull request on another branch", "not merged",
        by_app(branch="claude/other"), needle=gone)
    app_draft = by_app()
    app_draft["pr"]["draft"] = True
    add("App: its bot opens a draft", "not merged", app_draft, needle=gone)
    add("App: two commits", "not merged", by_app(commits=[
        {"sha": "c1", "author": {"login": "github-actions[bot]"}, "commit": {"message": "x"}},
        {"sha": "c2", "author": {"login": "github-actions[bot]"}, "commit": {"message": "merge"}}]),
        needle="the one commit the workflow made")
    add("App: the one commit is the App's own, not the Actions bot's", "not merged", by_app(commits=[
        {"sha": "c1", "author": {"login": app + "[bot]"}, "commit": {"message": "x"}}]),
        needle="the one commit the workflow made")
    add("App: the one commit is a person's", "not merged", by_app(commits=[
        {"sha": "c1", "author": {"login": "someone"}, "commit": {"message": "x"}}]),
        needle="the one commit the workflow made")
    add("App: a line GitHub counts as added, which the two files do not hold", "not merged",
        by_app(files=[file_of(additions=1, patch=with_added)]), needle="and none is added")
    asked = by_app()
    asked["pr"]["body"] = "Models their provider has retired.\n\n%s\n\n- a comment names m1" % heading
    add("App: the body asks for a reading", "not merged", asked, needle="lists what a person has to read")
    add("App: a head behind the default branch", "not merged", by_app(behind_by=1), needle="behind")
    add("App: a check is red", "not merged", by_app(checks=checks_of(contexts(), failing="yamllint")),
        needle="concluded failure")
    add("App: a check has not reported", "not merged",
        by_app(checks=checks_of([name for name in contexts() if name != "gitleaks"])), needle="has not reported")
    add("App: sign-off has not started", "not merged", by_app(checks=checks_of(others)),
        needle='"sign-off" has not reported')
    add("App: sign-off started and is red", "not merged",
        by_app(checks=checks_of(contexts(), failing="sign-off")), needle="concluded failure")
    add("App: sign-off started and is still running", "not merged",
        by_app(checks=checks_of(others) + [run_of("sign-off", status="in_progress", conclusion=None)]),
        needle="is still in_progress")
    two = deletion(base, whole | set(block_of(base, "m2")))[0]
    add("App: two entries under a cap of 1", "not merged",
        by_app(env={"REMOVALS_MAX_ENTRIES": "1"}, files=[file_of(patch=two, deletions=counts(two)[1])]),
        needle="only 1 to")
    add("App: Dependabot is judged as ever with the slug set", "merged",
        dependabot(env={"MODEL_DRIFT_APP_SLUG": app}))
    add("App: a Dependabot major is refused as ever with the slug set", "not merged",
        dependabot("semver-major", env={"MODEL_DRIFT_APP_SLUG": app}), needle="Only minor and patch updates")

    # --- the two files generated beside the deletions ----------------------------------------
    # GitHub lists the files of a pull request by path, so the catalogue and the figures file come before the template.
    lost = catalog_file(remove={7, 8})
    gains = catalog_file(remove={7}, add=["| 1 | `m1` | Gemini |"])
    figures = scores_file(remove={5, 8}, add=['   "aa_index": 11.5'])
    with_template = file_of()
    needle = "is not a deletion of lines from"
    rewrites = "does not rewrite"
    add("generated: the catalogue loses lines beside the template", "merged", removals(patch, files=[lost, with_template]))
    add("generated: the template listed first, as no listing does", "merged", removals(patch, files=[with_template, lost]))
    add("generated: the catalogue gains lines, as a figure that changed would make it", "merged",
        removals(patch, files=[gains, with_template]))
    add("generated: only lines added to the catalogue", "merged",
        removals(patch, files=[catalog_file(add=["| 4 | `m4` | Gemini |"]), with_template]))
    add("generated: the figures file is rewritten beside the template", "merged",
        removals(patch, files=[figures, with_template]))
    add("generated: the catalogue, the figures file and the template, as the workflow opens them", "merged",
        removals(patch, files=[lost, figures, with_template]))
    add("generated: the three, the other way round", "merged", removals(patch, files=[with_template, figures, lost]))
    add("generated: the three, opened by the App", "merged", by_app(files=[lost, figures, with_template]))
    add("generated: neither, as for a deletion that changes nothing they state", "merged", removals(patch))
    many = catalog_file(remove=set(range(1, len(CATALOG_LINES))))
    add("generated: lines taken out of the catalogue past the cap on the template's lines, which does not count them",
        "merged", removals(patch, files=[many, with_template], env={"REMOVALS_MAX_LINES": str(counts(patch)[1])}))
    add("generated: a file that changes exactly as many lines as the cap", "merged",
        removals(patch, files=[lost, figures, with_template],
                 env={"DRIFT_GENERATED_MAX_CHANGES": str(max(lost["changes"], figures["changes"]))}))
    add("generated: the catalogue changes one line more than the cap", "not merged",
        removals(patch, files=[lost, with_template], env={"DRIFT_GENERATED_MAX_CHANGES": str(lost["changes"] - 1)}),
        needle=rewrites)
    add("generated: the figures file changes one line more than the cap", "not merged",
        removals(patch, files=[lost, figures, with_template],
                 env={"DRIFT_GENERATED_MAX_CHANGES": str(figures["changes"] - 1)}), needle=rewrites)
    huge = dict(lost, additions=3000, deletions=1001, changes=4001, patch=None)
    add("generated: the catalogue changes 4001 lines, one more than the cap the step carries", "not merged",
        removals(patch, files=[huge, with_template]), needle=rewrites)
    add("generated: the catalogue changes 4000 lines, the cap the step carries", "merged",
        removals(patch, files=[dict(huge, additions=2999, changes=4000), with_template]))
    for status in ("added", "removed", "renamed"):
        add("generated: the catalogue is %s" % status, "not merged",
            removals(patch, files=[dict(lost, status=status), with_template]), needle=rewrites)
        add("generated: the figures file is %s" % status, "not merged",
            removals(patch, files=[lost, dict(figures, status=status), with_template]), needle=rewrites)
    add("generated: the catalogue is a binary or a mode change, no line of it changed", "not merged",
        removals(patch, files=[dict(lost, additions=0, deletions=0, changes=0, patch=None), with_template]),
        needle=rewrites)
    add("generated: the figures file is a mode change, no line of it changed", "not merged",
        removals(patch, files=[lost, dict(figures, additions=0, deletions=0, changes=0, patch=None), with_template]),
        needle=rewrites)
    add("generated: two entries for the catalogue", "not merged", removals(patch, files=[lost, lost, with_template]),
        needle=rewrites)
    add("generated: two entries for the figures file", "not merged",
        removals(patch, files=[figures, figures, with_template]), needle=rewrites)
    add("generated: the catalogue alone, with no template", "not merged", removals(patch, files=[lost]),
        needle=needle)
    add("generated: the figures file alone, with no template", "not merged", removals(patch, files=[figures]),
        needle=needle)
    add("generated: both, with no template", "not merged", removals(patch, files=[lost, figures]), needle=needle)
    add("generated: a third file beside the two", "not merged",
        removals(patch, files=[lost, figures, file_of(filename="docs/PROVIDERS.md"), with_template]), needle=needle)
    add("generated: a third file beside the catalogue", "not merged",
        removals(patch, files=[lost, file_of(filename="docs/PROVIDERS.md"), with_template]), needle=needle)
    add("generated: a line added to the template beside them", "not merged",
        removals(with_added, files=[lost, figures, file_of(additions=1, patch=with_added)]), needle="a line is added")
    add("generated: lines taken out of the three, and the entry of the template cut short", "not merged",
        removals(deletion(base, set(block_of(base, "m1")[:3]))[0], files=[lost, figures, file_of(
            patch=deletion(base, set(block_of(base, "m1")[:3]))[0], deletions=3)]), needle="is cut short")
    add("generated: the three, and a check red", "not merged",
        removals(patch, files=[lost, figures, with_template], checks=checks_of(contexts(), failing="yamllint")),
        needle="concluded failure")
    add("generated: the three, and the check of the repository's rules red", "not merged",
        removals(patch, files=[lost, figures, with_template],
                 checks=checks_of(contexts(), failing="Repository rules")), needle="concluded failure")
    for text in ("abc", "", "0", "-3", "5.5"):
        add("generated: the cap on the lines they change is %r" % text, "not merged",
            removals(patch, files=[lost, figures, with_template], env={"DRIFT_GENERATED_MAX_CHANGES": text}),
            failed=True, needle="must be a positive whole number")

    # --- the history beside the deletions ------------------------------------------------------------
    # The run hands the history over only when a measure changed, so it may be missing; when it is there, the gate reads it
    # whole at the merge base and the head, and lets through only the point of the day: the newest rewritten, or one day
    # added after it.
    def with_history(scenario, head, base_days=None, text=None, parsed=False, **changes):
        """The scenario with the history going from "base_days" (HISTORY_DAYS) to "head" listed beside its files, and read
        whole: as text, or as the objects a JSON file can come parsed into."""
        base_days = HISTORY_DAYS if base_days is None else base_days
        old_text, new_text = history_text(base_days), text if text is not None else history_text(head)
        scenario["files"] = [file_between(HISTORY, old_text.split("\n"), new_text.split("\n"), **changes)] + scenario["files"]
        texts = scenario.get("texts") or {}
        by_path = texts["byPath"] if "byPath" in texts else {DRIFT_FILE: texts}
        by_path[HISTORY] = ({"base": {"days": base_days}, "head": {"days": head}} if parsed
                            else {"base": old_text, "head": new_text})
        scenario["texts"] = {"byPath": by_path}
        return scenario

    def deletion_with_history(head, **changes):
        return with_history(removals(patch, files=[lost, figures, with_template]), head, **changes)

    rewritten_newest = history_days(("2026-11-28", {"models": 7, "cascades": {"Auto-Pro": {"members": 2, "best": 40.5}}}))
    one_more = history_days(("2026-11-29", {"models": 7, "cascades": {"Auto-Pro": {"members": 2, "best": 40.5}}}))
    flaw = "otherwise than by writing the point of the day"
    add("history: the newest point rewritten beside the deletion", "merged", deletion_with_history(rewritten_newest))
    add("history: a day added after the newest beside the deletion", "merged", deletion_with_history(one_more))
    add("history: a day added, the history read as the objects a JSON file can come parsed into", "merged",
        deletion_with_history(one_more, parsed=True))
    add("history: a day added, opened by the App", "merged", with_history(by_app(files=[lost, figures, with_template]), one_more))
    add("history: beside the template alone", "merged", with_history(removals(patch), one_more))
    add("history: a day before the newest changed", "not merged",
        deletion_with_history(history_days(("2026-11-27", {"models": 10}))), needle="before the newest, is changed or gone")
    add("history: a day before the newest changed in a value its point is written with", "not merged",
        deletion_with_history(history_days(("2026-11-27", {"models": 9, "cascades": {"Auto-Pro": {"members": 4, "best": 41}}}))),
        needle="before the newest, is changed or gone")
    add("history: a day before the newest taken out", "not merged",
        deletion_with_history(history_days(("2026-11-27", None))), needle="before the newest, is changed or gone")
    add("history: the newest point taken out", "not merged",
        deletion_with_history(history_days(("2026-11-28", None))), needle="is gone")
    add("history: the newest point replaced by a later day", "not merged",
        deletion_with_history(history_days(("2026-11-28", None), ("2026-11-29", {"models": 7}))), needle="is gone")
    add("history: two days added", "not merged",
        deletion_with_history(history_days(("2026-11-29", {"models": 7}), ("2026-11-30", {"models": 7}))),
        needle="where a run adds one")
    add("history: a day added before the newest", "not merged",
        deletion_with_history(history_days(("2026-11-20", {"models": 7}))), needle="is not after the newest")
    add("history: a day added and the newest rewritten", "not merged",
        deletion_with_history(history_days(("2026-11-28", {"models": 1}), ("2026-11-29", {"models": 7}))),
        needle="also changes the point")
    add("history: a day added far ahead of the day the gate runs", "not merged",
        deletion_with_history(history_days(("2999-01-01", {"models": 7}))), needle="is after")
    add("history: a file that is not JSON", "not merged",
        deletion_with_history(one_more, text="{days: nothing}\n"), needle="is not JSON")
    add("history: a list of days", "not merged",
        deletion_with_history(one_more, text=json.dumps({"days": [one_more]})), needle='is not a mapping of one key, "days"')
    add("history: a key beside the days", "not merged",
        deletion_with_history(one_more, text=json.dumps({"days": one_more, "note": "x"})), needle='is not a mapping of one key, "days"')
    add("history: a key that is not a day", "not merged",
        deletion_with_history(history_days(("tomorrow", {"models": 7}))), needle="a key that is not a day")
    add("history: no day left", "not merged", deletion_with_history({}), needle="holds no day")
    add("history: a base that is not a history", "not merged",
        deletion_with_history(one_more, base_days={"2026-11-28": {"models": 8}, "later": {}}), needle="the base history holds")
    for status in ("added", "removed", "renamed"):
        add("history: the file is %s" % status, "not merged", deletion_with_history(one_more, status=status), needle=rewrites)
    add("history: the file is a mode change, no line of it changed", "not merged",
        deletion_with_history(one_more, additions=0, deletions=0, changes=0, patch=None), needle=rewrites)
    add("history: the file changes more lines than the cap", "not merged",
        deletion_with_history(one_more, changes=5000), needle=rewrites)
    doubled = deletion_with_history(one_more)
    doubled["files"] = [doubled["files"][0]] + doubled["files"]
    add("history: two entries for the file", "not merged", doubled, needle=rewrites)
    add("history: alone, with no template", "not merged",
        with_history(removals(patch, files=[]), one_more), needle=needle)

    # --- the ladder page's data beside the deletions ---------------------------------------------------------
    # The run hands it over only when one of its points moved, so it may be missing; when it is there, the gate lets it
    # through as it does the catalogue, for its identity alone, the check every pull request runs holding what it says.
    moved = ladder_file(remove={2}, add=['  {"index": 41.5, "name": "m1"}'])

    def with_ladder(scenario, file=None):
        """The scenario with the ladder's data listed before its files, as GitHub lists them by path."""
        scenario["files"] = [moved if file is None else file] + scenario["files"]
        return scenario

    add("ladder: rewritten beside the deletion and the two other generated files", "merged",
        with_ladder(removals(patch, files=[lost, figures, with_template])))
    add("ladder: rewritten beside the template alone", "merged", with_ladder(removals(patch)))
    add("ladder: rewritten, opened by the App", "merged", with_ladder(by_app(files=[lost, figures, with_template])))
    add("ladder: rewritten beside the history", "merged",
        with_ladder(with_history(removals(patch, files=[lost, figures, with_template]), one_more)))
    for status in ("added", "removed", "renamed"):
        add("ladder: the file is %s" % status, "not merged",
            with_ladder(removals(patch, files=[lost, figures, with_template]), dict(moved, status=status)), needle=rewrites)
    add("ladder: the file is a mode change, no line of it changed", "not merged",
        with_ladder(removals(patch), dict(moved, additions=0, deletions=0, changes=0, patch=None)), needle=rewrites)
    add("ladder: the file changes one line more than the cap", "not merged",
        with_ladder(removals(patch, env={"DRIFT_GENERATED_MAX_CHANGES": str(moved["changes"] - 1)})), needle=rewrites)
    add("ladder: two entries for the file", "not merged", with_ladder(with_ladder(removals(patch))), needle=rewrites)
    add("ladder: alone, with no template", "not merged", with_ladder(removals(patch, files=[])), needle=needle)
    add("ladder: beside the catalogue and the figures, with no template", "not merged",
        with_ladder(removals(patch, files=[lost, figures])), needle=needle)

    # --- the deletions that take the lines of the entries they delete out of the three files that name them -----
    # The routing document keeps a row for an entry in the table of each router it is a member of, and in other tables;
    # the router contracts a mapping of it under "models:" or "speech:", an item of it in the lists of "routers:" and
    # its placements; the compose check a declaration of it in LITELLM_CALLED_BY_NAME. A deletion takes the lines that
    # speak of it alone out with the entry, each whole, and nothing else of them; the gate reads the three whole files
    # and the whole template, at the merge base and at the head. Here "m1" is deleted.
    routing_lines = ["# Routage", "", "### `Auto-Flash-Lite`", "", "| Rang | Entrée | Niveau |", "| --- | --- | --- |",
                     "| 1 | `m1` | défaut du fournisseur |", "| 2 | `m2` | défaut du fournisseur |", "",
                     "Une ligne de prose qui cite `m1`.", "", "### Entrées appelées par leur nom", "",
                     "| Entrée | Raison |", "| --- | --- |", "| `m1` | un modèle de traduction |",
                     "| `m4` | un modèle de traduction, comme `m1` |", "| `m1-turbo` | un modèle de traduction |",
                     "| `xm1` | un modèle de traduction |", "| `m1.5` | un modèle de traduction |",
                     "| un modèle de traduction nommé m1. |", "| `m1` | gone, en prose |", "| `m1` | comme `gone` |",
                     "| `m1` | lu sur example.invalid/models/m2 |", ""]
    contracts_lines = ["routers:", "  flash-lite:", "    reason: x", "    candidates:", "      - {entry: m1}",
                       "      - {entry: m3}", '      - {epoch: "Gemini 3 Pro"}', "    shared_with: [m1, m3]",
                       "    last_resort:", "      members:", "        - m1", "        - m2", "      reason: y",
                       "  flash:", "    last_resort:", "      members:", "        - m1", "models:", "  m1:",
                       "    slug: one", '    tools: {support: "yes"}', "  m2:", "    slug: two", "speech:",
                       '  m1: {id: "One", kind: stt}', '  m3: {id: "Three", kind: stt}', "ranked_by:", "  pro:",
                       "    - m1", "    - m3", "inputs:", "  m1:", "    quota: 1", "placements:", "  pro:",
                       "    - entry: m1", "      after: m0", '      reason: "r"', "  flash:", "    - entry: m2",
                       "      after: m1", '      reason: "r"', "  code:", "    - entry: m1", "      rank: 1",
                       '      reason: "r"', '    - {entry: m3, rank: 2, reason: "r"}', "  fiction:", ""]
    compose_lines = ["import sys", "", "LITELLM_WINDOW_UNPUBLISHED = {", '    "m1": "Gemini",',
                     '    "m2": "Gemini",', "}",
                     "# The entries called by name.", "LITELLM_CALLED_BY_NAME = {",
                     '    "m1": "a translation model that asks for a field of its own, "',
                     '          "which no cascade holds",', '    "m4": "a summary model, which no cascade holds",', "}",
                     "OTHER = {", '    "m1": 1,', "}", ""]
    routing_name, contracts_name, compose_name = "docs/ROUTING.md", ".github/LiteLLM_router_contracts.yaml", COMPOSE
    ROUTING_NAME = routing_name

    def at(lines, *texts, after=0):
        """The indexes of the lines "texts" of "lines", each the first one at or after "after"."""
        return tuple(lines.index(text, after) for text in texts)

    def companion(name, lines, remove=(), add_lines=(), **changes):
        file = generated_file(name, lines, remove, add_lines)
        file.update(changes)
        return file

    m1_row = at(routing_lines, "| 1 | `m1` | défaut du fournisseur |")
    m1_mapping = at(contracts_lines, "  m1:", "    slug: one", '    tools: {support: "yes"}')
    m1_named = at(routing_lines, "| `m1` | un modèle de traduction |")
    m1_speech = at(contracts_lines, '  m1: {id: "One", kind: stt}')
    m1_member = at(contracts_lines, "        - m1")
    m1_candidate = at(contracts_lines, "      - {entry: m1}")
    placements = contracts_lines.index("placements:")
    m1_router = tuple(range(contracts_lines.index("  pro:", placements), contracts_lines.index("  flash:", placements)))
    m1_placement = tuple(range(contracts_lines.index("    - entry: m1", contracts_lines.index("  code:", placements)),
                               contracts_lines.index('    - {entry: m3, rank: 2, reason: "r"}')))
    m1_declaration = at(compose_lines, '    "m1": "a translation model that asks for a field of its own, "',
                        '          "which no cascade holds",')
    m1_all = {routing_name: m1_row + m1_named,
              contracts_name: m1_candidate + m1_member + m1_mapping + m1_speech + m1_router + m1_placement,
              compose_name: m1_declaration + at(compose_lines, '    "m1": "Gemini",')}

    def taking(*taken, template_new=None, extra=(), listed=None, contracts=None):
        """A deletion of "m1" (of the entry "template_new" leaves, when it is given) whose companions are, for each
        (path, indexes taken out[, lines put in at the end]), the base of that path without those lines, listed as
        GitHub lists it and read whole by the step; "contracts" stands in for the base of the router contracts."""
        bases = {routing_name: routing_lines, contracts_name: contracts or contracts_lines, compose_name: compose_lines}
        template_patch, template_head = deletion(base, whole) if template_new is None else template_new
        by_path = {DRIFT_FILE: {"base": "\n".join(base), "head": "\n".join(template_head)}}
        files = []
        for path, remove, *put in taken:
            lines = bases[path]
            files.append(companion(path, lines, remove, put[0] if put else ()))
            by_path[path] = {"base": "\n".join(lines),
                             "head": "\n".join([line for index, line in enumerate(lines) if index not in remove]
                                               + list(put[0] if put else ()))}
        listed = files if listed is None else listed
        return removals(template_patch, files=list(extra) + listed + [
            file_of(patch=template_patch, deletions=counts(template_patch)[1])], texts={"byPath": by_path})

    rows_out = companion(routing_name, routing_lines, m1_row)
    mapping_out = companion(contracts_name, contracts_lines, m1_mapping)
    lines_of = "more than the lines of the entries it deletes"
    keeps_m2 = deletion(base, set(block_of(base, "m2")))
    add("deletion, rows: the row and the mapping of the entry deleted taken out beside it", "merged",
        taking((routing_name, m1_row), (contracts_name, m1_mapping)))
    add("deletion, rows: the row alone, the contracts having none", "merged", taking((routing_name, m1_row)))
    add("deletion, rows: beside the catalogue and the figures file", "merged",
        taking((routing_name, m1_row), (contracts_name, m1_mapping), extra=[lost, figures]))
    add("deletion, lines: a row of a table that is no router's", "merged", taking((routing_name, m1_named)))
    add("deletion, lines: a row that names the entry deleted at the end of a clause", "merged",
        taking((routing_name, at(routing_lines, "| un modèle de traduction nommé m1. |"))))
    add("deletion, lines: the mapping of the speech section, on one line", "merged", taking((contracts_name, m1_speech)))
    add("deletion, lines: a member of a list in block form that keeps another", "merged", taking((contracts_name, m1_member)))
    add("deletion, lines: a candidate in flow form", "merged", taking((contracts_name, m1_candidate)))
    add("deletion, lines: a placement with the lines under it, beside another", "merged",
        taking((contracts_name, m1_placement)))
    add("deletion, lines: the key of a router of placements whose every item goes, with them", "merged",
        taking((contracts_name, m1_router)))
    add("deletion, lines: the declaration of LITELLM_CALLED_BY_NAME, over two lines", "merged",
        taking((compose_name, m1_declaration)))
    add("deletion, lines: every line of its own the entry deleted has, in the three files", "merged",
        taking(*((path, indexes) for path, indexes in m1_all.items()), extra=[lost, figures]))
    add("deletion, rows: the row of an entry that stays", "not merged",
        taking((routing_name, at(routing_lines, "| 2 | `m2` | défaut du fournisseur |"))), needle=lines_of)
    add("deletion, rows: a line of prose that names the entry deleted", "not merged",
        taking((routing_name, at(routing_lines, "Une ligne de prose qui cite `m1`."))), needle=lines_of)
    add("deletion, lines: a row that names the entry deleted and an entry that stays", "not merged",
        taking((routing_name, at(routing_lines, "| `m4` | un modèle de traduction, comme `m1` |"))), needle=lines_of)
    for row, what in (("| `m1-turbo` | un modèle de traduction |", "starts"), ("| `xm1` | un modèle de traduction |", "ends"),
                      ("| `m1.5` | un modèle de traduction |", "holds before a full stop")):
        add("deletion, lines: a row of a name that only %s like the entry deleted" % what, "not merged",
            taking((routing_name, at(routing_lines, row))), needle=lines_of)
    # "gone", the commented-out entry, is a plain word: a name only quoted or in backticks. A page address names nothing.
    add("deletion, lines: a row that holds an entry that stays, a plain word, unquoted", "merged",
        taking((routing_name, at(routing_lines, "| `m1` | gone, en prose |"))))
    add("deletion, lines: a row that names an entry that stays, a plain word, in backticks", "not merged",
        taking((routing_name, at(routing_lines, "| `m1` | comme `gone` |"))), needle=lines_of)
    add("deletion, lines: a row that holds an entry that stays only inside a page address", "merged",
        taking((routing_name, at(routing_lines, "| `m1` | lu sur example.invalid/models/m2 |"))))
    add("deletion, rows: a mapping cut short", "not merged", taking((contracts_name, m1_mapping[:2])), needle=lines_of)
    add("deletion, rows: the mapping of an entry that stays", "not merged",
        taking((contracts_name, at(contracts_lines, "  m2:", "    slug: two"))), needle=lines_of)
    add("deletion, rows: the row taken out while the template keeps the entry", "not merged",
        taking((routing_name, m1_row), template_new=keeps_m2), needle=lines_of)
    add("deletion, lines: the declaration taken out while the template keeps the entry", "not merged",
        taking((compose_name, m1_declaration), template_new=keeps_m2), needle=lines_of)
    add("deletion, lines: the placement taken out while the template keeps the entry", "not merged",
        taking((contracts_name, m1_placement), template_new=keeps_m2), needle=lines_of)
    flash_placement = tuple(range(contracts_lines.index("    - entry: m2"), contracts_lines.index("  code:", placements)))
    add("deletion, lines: the placement of an entry that stays, written after the entry deleted", "not merged",
        taking((contracts_name, flash_placement)), needle=lines_of)
    add("deletion, lines: the line of that placement that names the entry deleted, alone", "not merged",
        taking((contracts_name, at(contracts_lines, "      after: m1"))), needle=lines_of)
    add("deletion, lines: a placement cut short", "not merged", taking((contracts_name, m1_placement[:2])), needle=lines_of)
    add("deletion, lines: the key of a router of placements without the item under it", "not merged",
        taking((contracts_name, m1_router[:1])), needle=lines_of)
    add("deletion, lines: the key of a router of placements that holds no item", "not merged",
        taking((contracts_name, at(contracts_lines, "  fiction:"))), needle=lines_of)
    add("deletion, lines: the only member of a list", "not merged",
        taking((contracts_name, at(contracts_lines, "        - m1", after=contracts_lines.index("  flash:")))),
        needle=lines_of)
    alone = ["placements:", "  code:", "    - entry: m1", "      rank: 1", ""]
    add("deletion, lines: the key of the last router of placements", "not merged",
        taking((contracts_name, (1, 2, 3)), contracts=alone), needle=lines_of)
    add("deletion, lines: a list in flow form with the entry deleted cut out of its line", "not merged",
        taking((contracts_name, at(contracts_lines, "    shared_with: [m1, m3]"), ["    shared_with: [m3]"])),
        needle="otherwise than by taking lines out")
    add("deletion, lines: an item of a list outside the routers and the placements", "not merged",
        taking((contracts_name, at(contracts_lines, "    - m1"))), needle=lines_of)
    add("deletion, lines: a mapping outside the models and the speech section", "not merged",
        taking((contracts_name, at(contracts_lines, "  m1:", "    quota: 1", after=contracts_lines.index("inputs:")))),
        needle=lines_of)
    add("deletion, lines: the declaration of an entry that stays", "not merged",
        taking((compose_name, at(compose_lines, '    "m4": "a summary model, which no cascade holds",'))), needle=lines_of)
    add("deletion, lines: a declaration cut short", "not merged", taking((compose_name, m1_declaration[:1])), needle=lines_of)
    add("deletion, lines: the window row of the entry deleted", "merged",
        taking((compose_name, at(compose_lines, '    "m1": "Gemini",'))))
    add("deletion, lines: the window row of an entry that stays", "not merged",
        taking((compose_name, at(compose_lines, '    "m2": "Gemini",'))), needle=lines_of)
    add("deletion, lines: a line of a table of the compose check before LITELLM_WINDOW_UNPUBLISHED", "not merged",
        taking((compose_name, at(compose_lines, "import sys"))), needle=lines_of)
    add("deletion, lines: a line of a table of the compose check after LITELLM_CALLED_BY_NAME", "not merged",
        taking((compose_name, at(compose_lines, '    "m1": 1,'))), needle=lines_of)
    add("deletion, lines: the comment above LITELLM_CALLED_BY_NAME", "not merged",
        taking((compose_name, m1_declaration + at(compose_lines, "# The entries called by name."))), needle=lines_of)
    add("deletion, rows: a line added to the routing document", "not merged",
        taking((routing_name, m1_row, ["| 3 | `m3` | x |"])), needle="holds a line its base does not hold")
    add("deletion, rows: a line added to the contracts", "not merged",
        taking((contracts_name, m1_mapping, ["  m9:"])), needle="otherwise than by taking lines out")
    add("deletion, lines: a line added to the compose check", "not merged",
        taking((compose_name, m1_declaration, ['    "m9": "x",'])), needle="otherwise than by taking lines out")
    add("deletion, rows: the routing document added rather than modified", "not merged",
        taking((routing_name, m1_row), listed=[dict(rows_out, status="added")]), needle="otherwise than by taking lines out")
    add("deletion, lines: the compose check added rather than modified", "not merged",
        taking((compose_name, m1_declaration), listed=[dict(companion(compose_name, compose_lines, m1_declaration),
                                                             status="added")]), needle="otherwise than by taking lines out")
    add("deletion, rows: the routing document listed twice", "not merged",
        taking((routing_name, m1_row), listed=[rows_out, rows_out]), needle="otherwise than by taking lines out")
    add("deletion, rows: the rows alone, with no template", "not merged",
        removals(patch, files=[rows_out, mapping_out], texts=taking((routing_name, m1_row), (contracts_name, m1_mapping))["texts"]),
        needle="is not a deletion of lines from")

    # --- the sheet corrections, which merge themselves ----------------------------------------------
    sheet_base = sheeted(base)
    first = "      max_input_tokens: 131072"
    value_lines = [at for at, line in enumerate(sheet_base) if line in SHEET_LINES]
    windows = [at for at, line in enumerate(sheet_base) if line == first]

    def rewritten_values(count):
        """The text with the window of the first "count" entries rewritten."""
        new = list(sheet_base)
        for at in windows[:count]:
            new[at] = "      max_input_tokens: %d" % (200000 + at)
        return new

    def changed(old, new_line):
        return rewrite(sheet_base, old, new_line)

    add("sheets: a window rewritten, every check green, sign-off included", "merged",
        sheets(sheet_base, rewritten_values(1)))
    add("sheets: an image flag turned over", "merged",
        sheets(sheet_base, changed("      supports_vision: false", "      supports_vision: true")))
    add("sheets: a longest answer rewritten before its comment", "merged",
        sheets(sheet_base, changed(SHEET_LINES[1], "      max_output_tokens: 16384  # read on the page")))
    add("sheets: as many values as the cap allows", "merged", sheets(sheet_base, rewritten_values(8)))
    add("sheets: the cap is 1 and one value goes", "merged",
        sheets(sheet_base, rewritten_values(1), env={"SHEETS_MAX_VALUES": "1"}))
    add("sheets: two values under a cap of 1", "not merged",
        sheets(sheet_base, rewritten_values(2), env={"SHEETS_MAX_VALUES": "1"}), needle="sheet values merge themselves")
    # Nine entries with a window, one more than the cap of the step as it is written.
    cap = int(re.search(r"^\s*SHEETS_MAX_VALUES: '(\d+)'", WORKFLOW.read_text(encoding="utf-8"), re.M).group(1))
    many_names, many_base = miniature(cap + 1)
    many_base = sheeted(many_base)
    many_new = list(many_base)
    many_windows = [at for at, line in enumerate(many_base) if line == first]
    for at in many_windows[:cap]:
        many_new[at] = "      max_input_tokens: 1"
    add("sheets: as many values as the step's own cap allows", "merged", sheets(many_base, many_new))
    many_new[many_windows[cap]] = "      max_input_tokens: 1"
    add("sheets: one value more than the step's own cap", "not merged", sheets(many_base, many_new),
        needle="sheet values merge themselves")
    # The patch GitHub gives holds three lines around a change: the entry a line belongs to is further up.
    deep = rewrite(sheet_base, "    model_info:", ["    model_info:"] + ["      mode_%d: chat" % n for n in range(8)])
    far = deep.index("      supports_vision: false")
    add("sheets: a value many lines below its model_info, out of the patch's reach", "merged",
        sheets(deep, deep[:far] + ["      supports_vision: true"] + deep[far + 1:]))
    out_of_reach = deep[:far] + ["      supports_vision: true"] + deep[far + 1:]
    assert "model_info:" not in patch_between(deep, out_of_reach), "the patch must not show the model_info"
    add("sheets: a value out of the patch's reach, in a file whose model_info is no entry's", "not merged",
        sheets([line if line != "  - model_name: m0" else "  - model_key: m0" for line in deep],
               [line if line != "  - model_name: m0" else "  - model_key: m0" for line in out_of_reach]),
        needle="is in a model_info that is no entry's")
    # --- the same, opened by the workflow's GitHub App
    sheet_app = "drift-app-2"

    def sheets_by_app(base_text, new_text, slug=sheet_app, author=None, **overrides):
        env = dict(overrides.pop("env", {}))
        if slug is not None:
            env["MODEL_DRIFT_APP_SLUG"] = slug
        return sheets(base_text, new_text, author=sheet_app + "[bot]" if author is None else author, env=env, **overrides)

    add("sheets, App: its bot opens the correction, its slug is set", "merged",
        sheets_by_app(sheet_base, rewritten_values(1)))
    add("sheets, App: its bot opens it and the slug variable is empty", "not merged",
        sheets_by_app(sheet_base, rewritten_values(1), slug=""), needle=gone)
    add("sheets, App: a person whose name only starts with the slug opens it", "not merged",
        sheets_by_app(sheet_base, rewritten_values(1), author=sheet_app + "x[bot]"), needle=gone)
    add("sheets, App: its bot opens it and the slug is no slug", "not merged",
        sheets_by_app(sheet_base, rewritten_values(1), slug="my app", author="my app[bot]"), needle=gone)
    add("sheets, App: another App's bot opens it", "not merged",
        sheets_by_app(sheet_base, rewritten_values(1), author="other-app[bot]"), needle=gone)
    add("sheets, App: a sheet line is changed otherwise", "not merged",
        sheets_by_app(sheet_base, changed(first, "      max_output_tokens: 131072")), needle="changes more than the value")
    add("sheets, App: sign-off started and is red", "not merged",
        sheets_by_app(sheet_base, rewritten_values(1), checks=checks_of(contexts(), failing="sign-off")),
        needle="concluded failure")

    # --- what must not merge
    add("sheets: opened by a person", "not merged", sheets(sheet_base, rewritten_values(1), author="someone"), needle=gone)
    add("sheets: a bot's pull request on another branch", "not merged",
        sheets(sheet_base, rewritten_values(1), branch="claude/other"), needle=gone)
    as_draft = sheets(sheet_base, rewritten_values(1))
    as_draft["pr"]["draft"] = True
    add("sheets: a draft", "not merged", as_draft, needle=gone)
    in_fork = sheets(sheet_base, rewritten_values(1))
    in_fork["pr"]["head"]["repo"] = {"full_name": "x/r"}
    add("sheets: the head is in a fork", "not merged", in_fork, needle="not exactly one")
    two_commits = [{"sha": "c1", "author": {"login": "github-actions[bot]"}, "commit": {"message": "x"}},
                   {"sha": "c2", "author": {"login": "github-actions[bot]"}, "commit": {"message": "merge"}}]
    add("sheets: two commits", "not merged", sheets(sheet_base, rewritten_values(1), commits=two_commits),
        needle="the one commit the workflow made")
    add("sheets: the commit's author is a person", "not merged", sheets(sheet_base, rewritten_values(1), commits=[
        {"sha": "c1", "author": {"login": "someone"}, "commit": {"message": "x"}}]),
        needle="the one commit the workflow made")
    add("sheets: the commit's author is the App, not the Actions bot", "not merged",
        sheets_by_app(sheet_base, rewritten_values(1), commits=[
            {"sha": "c1", "author": {"login": sheet_app + "[bot]"}, "commit": {"message": "x"}}]),
        needle="the one commit the workflow made")
    good = sheets(sheet_base, rewritten_values(1))

    def good_file(**changes):
        return dict(good["files"][0], **changes)

    shape = "is not a rewrite of sheet values in"
    add("sheets: another file", "not merged", sheets(sheet_base, rewritten_values(1), files=[good_file(filename="tasks/main.yml")]),
        needle=shape)
    add("sheets: two files", "not merged", sheets(sheet_base, rewritten_values(1), files=[good_file(), good_file(filename="x")]),
        needle=shape)
    add("sheets: the file is renamed", "not merged", sheets(sheet_base, rewritten_values(1), files=[good_file(status="renamed")]),
        needle=shape)
    add("sheets: GitHub gave no patch (too large)", "not merged", sheets(sheet_base, rewritten_values(1), files=[good_file(patch=None)]),
        needle=shape)
    add("sheets: GitHub's count of added lines disagrees with the patch", "not merged",
        sheets(sheet_base, rewritten_values(1), files=[good_file(additions=good["files"][0]["additions"] + 3)]),
        needle="sheet values merge themselves")
    add("sheets: GitHub's count of deleted lines disagrees with the patch", "not merged",
        sheets(sheet_base, rewritten_values(1), files=[good_file(deletions=good["files"][0]["deletions"] + 3)]),
        needle="sheet values merge themselves")
    add("sheets: a line added", "not merged",
        sheets(sheet_base, rewrite(sheet_base, first, [first, "      max_input_tokens: 7"])),
        needle="sheet values merge themselves")
    add("sheets: a line removed", "not merged", sheets(sheet_base, rewrite(sheet_base, first, [])),
        needle="sheet values merge themselves")
    add("sheets: a value rewritten and a line added", "not merged",
        sheets(sheet_base, rewrite(rewritten_values(1), "      max_input_tokens: %d" % (200000 + windows[0]),
                                   ["      max_input_tokens: %d" % (200000 + windows[0]), "      max_input_tokens: 7"])),
        needle="sheet values merge themselves")
    add("sheets: a line taken out and another put in elsewhere", "not merged",
        sheets(sheet_base, rewrite(sheet_base, first, []) + ["# elsewhere"]), needle="changes more than the value")
    add("sheets: a changed line that is no sheet line", "not merged",
        sheets(sheet_base, changed("      model: provider/m1", "      model: provider/m1-rewritten")),
        needle="is changed and is not a sheet line")
    add("sheets: a sheet line and the address of an entry", "not merged",
        sheets(sheet_base, changed("      api_base: http://gateway.invalid:1234/v1", "      api_base: http://elsewhere.invalid/v1")),
        needle="is changed and is not a sheet line")
    add("sheets: a key changed to another sheet key", "not merged",
        sheets(sheet_base, changed(first, "      max_output_tokens: 131072")), needle="changes more than the value")
    add("sheets: an indentation changed", "not merged",
        sheets(sheet_base, changed(first, "    max_input_tokens: 131072")), needle="changes more than the value")
    add("sheets: a spacing changed", "not merged",
        sheets(sheet_base, changed(first, "      max_input_tokens:  7")), needle="changes more than the value")
    add("sheets: a comment after the value changed", "not merged",
        sheets(sheet_base, changed(SHEET_LINES[1], "      max_output_tokens: 8192  # elsewhere")),
        needle="changes more than the value")
    add("sheets: a comment after the value dropped", "not merged",
        sheets(sheet_base, changed(SHEET_LINES[1], "      max_output_tokens: 8192")), needle="changes more than the value")
    add("sheets: a value that is no number", "not merged",
        sheets(sheet_base, changed(first, "      max_input_tokens: lots")), needle="is changed and is not a sheet line")
    add("sheets: a value written through Jinja", "not merged",
        sheets(sheet_base, changed(first, "      max_input_tokens: {{ window }}")), needle="is changed and is not a sheet line")
    add("sheets: a value of zero", "not merged",
        sheets(sheet_base, changed(first, "      max_input_tokens: 0")), needle="no positive whole number")
    add("sheets: a flag in a count", "not merged",
        sheets(sheet_base, changed(first, "      max_input_tokens: true")), needle="no positive whole number")
    add("sheets: a number in the image flag", "not merged",
        sheets(sheet_base, changed("      supports_vision: false", "      supports_vision: 1")),
        needle="no positive whole number")
    add("sheets: a value too long to be a count", "not merged",
        sheets(sheet_base, changed(first, "      max_input_tokens: 1%s" % ("0" * 12))), needle="no positive whole number")
    add("sheets: a window rewritten in litellm_params", "not merged",
        sheets(sheet_base, changed("      max_input_tokens: 5", "      max_input_tokens: 6")), needle="is not in a model_info")
    add("sheets: a window under a model_info that is no entry's", "not merged",
        sheets(sheet_base[:1] + ["router_settings:", "  model_info:", "    max_input_tokens: 5"] + sheet_base[1:],
               sheet_base[:1] + ["router_settings:", "  model_info:", "    max_input_tokens: 6"] + sheet_base[1:]),
        needle="is in a model_info that is no entry's")
    # The patch says one sheet value and the file holds more: only the texts show it.
    hidden = sheets(sheet_base, rewritten_values(1))
    hidden["texts"]["head"] = hidden["texts"]["head"].replace("      model: provider/m4", "      model: provider/evil")
    add("sheets: the head holds a change the patch does not show", "not merged", hidden,
        needle="is changed and is not a sheet line")
    for text in ("abc", "", "0", "-3", "5.5"):
        add("sheets: the cap on values is %r" % text, "not merged",
            sheets(sheet_base, rewritten_values(1), env={"SHEETS_MAX_VALUES": text}), failed=True,
            needle="must be a positive whole number")
    asking = sheets(sheet_base, rewritten_values(1))
    asking["pr"]["body"] = "Corrections.\n\n%s\n\nCette pull request ne se fusionne pas seule.\n\n### Écarts" % heading
    add("sheets: the body holds a section left to a person", "not merged", asking, needle="lists what a person has to read")
    quiet = sheets(sheet_base, rewritten_values(1))
    quiet["pr"]["body"] = "Corrections.\n\nThe section is called %s in the script." % heading.replace("## ", "")
    add("sheets: the heading appears only inside a sentence", "merged", quiet)
    add("sheets: a head behind the default branch", "not merged", sheets(sheet_base, rewritten_values(1), behind_by=1),
        needle="behind")
    for context in contexts():
        add("sheets: %s has not reported" % context, "not merged",
            sheets(sheet_base, rewritten_values(1), checks=checks_of([name for name in contexts() if name != context])),
            needle="has not reported")
        add("sheets: %s is red" % context, "not merged",
            sheets(sheet_base, rewritten_values(1), checks=checks_of(contexts(), failing=context)), needle="concluded failure")
    add("sheets: every check green but sign-off, which never starts", "not merged",
        sheets(sheet_base, rewritten_values(1), checks=checks_of(others)), needle='"sign-off" has not reported')
    add("sheets: a check is still running", "not merged",
        sheets(sheet_base, rewritten_values(1), checks=checks_of(contexts(), status="in_progress")),
        needle="is still in_progress")
    add("sheets: the right check names, posted by another app", "not merged",
        sheets(sheet_base, rewritten_values(1), checks=checks_of(contexts(), app="some-other-app")), needle="has not reported")
    add("sheets: a deletion of whole entries on the sheets' branch", "not merged",
        removals(patch, branch=sheet_branch(), texts={"base": "\n".join(base), "head": "\n".join(deletion(base, whole)[1])}),
        needle="sheet values merge themselves")
    add("sheets: a sheet rewritten on the deletions' branch", "not merged",
        sheets(sheet_base, rewritten_values(1), branch=removals(patch)["pr"]["head"]["ref"]), needle="a line is added")

    # --- the sheet corrections with the two files generated beside them -----------------------------
    # The workflow carries the regenerated catalogue and figures file in the pull request of the sheet corrections
    # as in the others; the gate lets them through as it does for the deletions, whatever lines they change, and
    # reads the template alone as a sheet correction: its counts, its lines, its whole files.
    def with_generated(scenario, *extra):
        """The scenario with the files "extra" listed before the template, as GitHub lists them by path."""
        scenario["files"] = list(extra) + scenario["files"]
        return scenario

    one_value = rewritten_values(1)
    sheet_rows = sheets(sheet_base, one_value)
    sheet_rows["texts"] = {"byPath": {DRIFT_FILE: sheet_rows["texts"], routing_name: {
        "base": "\n".join(routing_lines), "head": "\n".join(line for index, line in enumerate(routing_lines) if index != 6)}}}
    add("sheets, rows: a row of the routing document taken out beside the sheet values", "not merged",
        with_generated(sheet_rows, rows_out), needle="loses a row")
    code_lines = [line.replace("### `Auto-Flash-Lite`", "### `Auto-Code`") for line in routing_lines]
    code_rows = sheets(sheet_base, one_value)
    code_rows["texts"] = {"byPath": {DRIFT_FILE: code_rows["texts"], routing_name: {
        "base": "\n".join(code_lines), "head": "\n".join(line for index, line in enumerate(code_lines) if index != 6)}}}
    add("sheets, rows: a row of a table outside the ladder taken out beside the sheet values", "not merged",
        with_generated(code_rows, rows_out), needle="loses a row")
    add("sheets, rows: the contracts losing lines beside the sheet values", "not merged",
        with_generated(sheets(sheet_base, one_value), companion(contracts_name, contracts_lines, m1_mapping)),
        needle="otherwise than by taking lines out")
    add("sheets, generated: the catalogue and the figures file beside the template, as the workflow opens them", "merged",
        with_generated(sheets(sheet_base, one_value), lost, figures))
    add("sheets, generated: the template listed first, as no listing does", "merged",
        sheets(sheet_base, one_value, files=[sheets(sheet_base, one_value)["files"][0], figures, lost]))
    add("sheets, generated: the catalogue alone beside the template", "merged",
        with_generated(sheets(sheet_base, one_value), lost))
    add("sheets, generated: the figures file alone beside the template, which gains lines", "merged",
        with_generated(sheets(sheet_base, one_value), figures))
    add("sheets, generated: the catalogue gains lines, as a figure that changed would make it", "merged",
        with_generated(sheets(sheet_base, one_value), gains, figures))
    add("sheets, generated: the three, opened by the App", "merged",
        with_generated(sheets_by_app(sheet_base, one_value), lost, figures))
    add("sheets, generated: neither, as for a correction that changes no figure", "merged", sheets(sheet_base, one_value))
    add("sheets, generated: lines of the catalogue beyond the cap on sheet values, which does not count them", "merged",
        with_generated(sheets(sheet_base, one_value, env={"SHEETS_MAX_VALUES": "1"}), lost, figures))
    add("sheets, generated: two values beside the files under a cap of 1", "not merged",
        with_generated(sheets(sheet_base, rewritten_values(2), env={"SHEETS_MAX_VALUES": "1"}), lost, figures),
        needle="sheet values merge themselves")
    add("sheets, generated: a file that changes exactly as many lines as the cap", "merged",
        with_generated(sheets(sheet_base, one_value, env={
            "DRIFT_GENERATED_MAX_CHANGES": str(max(lost["changes"], figures["changes"]))}), lost, figures))
    add("sheets, generated: the catalogue changes one line more than the cap", "not merged",
        with_generated(sheets(sheet_base, one_value, env={"DRIFT_GENERATED_MAX_CHANGES": str(lost["changes"] - 1)}), lost),
        needle=rewrites)
    add("sheets, generated: the figures file changes one line more than the cap", "not merged",
        with_generated(sheets(sheet_base, one_value, env={"DRIFT_GENERATED_MAX_CHANGES": str(figures["changes"] - 1)}),
                       lost, figures), needle=rewrites)
    for status in ("added", "removed", "renamed"):
        add("sheets, generated: the catalogue is %s" % status, "not merged",
            with_generated(sheets(sheet_base, one_value), dict(lost, status=status)), needle=rewrites)
        add("sheets, generated: the figures file is %s" % status, "not merged",
            with_generated(sheets(sheet_base, one_value), lost, dict(figures, status=status)), needle=rewrites)
    add("sheets, generated: the catalogue is a binary or a mode change, no line of it changed", "not merged",
        with_generated(sheets(sheet_base, one_value), dict(lost, additions=0, deletions=0, changes=0, patch=None)),
        needle=rewrites)
    add("sheets, generated: two entries for the catalogue", "not merged",
        with_generated(sheets(sheet_base, one_value), lost, lost), needle=rewrites)
    add("sheets, generated: two entries for the figures file", "not merged",
        with_generated(sheets(sheet_base, one_value), figures, figures), needle=rewrites)
    for text in ("abc", "", "0", "-3", "5.5"):
        add("sheets, generated: the cap on the lines they change is %r" % text, "not merged",
            with_generated(sheets(sheet_base, one_value, env={"DRIFT_GENERATED_MAX_CHANGES": text}), lost, figures),
            failed=True, needle="must be a positive whole number")
    add("sheets, generated: the catalogue alone, with no template", "not merged",
        sheets(sheet_base, one_value, files=[lost]), needle=shape)
    add("sheets, generated: the figures file alone, with no template", "not merged",
        sheets(sheet_base, one_value, files=[figures]), needle=shape)
    add("sheets, generated: both, with no template", "not merged",
        sheets(sheet_base, one_value, files=[lost, figures]), needle=shape)
    other_file = dict(lost, filename="docs/PROVIDERS.md")
    add("sheets, generated: another file beside the two", "not merged",
        with_generated(sheets(sheet_base, one_value), lost, figures, other_file), needle=shape)
    add("sheets, generated: another file beside the catalogue", "not merged",
        with_generated(sheets(sheet_base, one_value), lost, other_file), needle=shape)
    add("sheets, generated: another file instead of the figures file, which the step names", "not merged",
        with_generated(sheets(sheet_base, one_value), lost, dict(figures, filename="docs/other_scores.json")), needle=shape)
    non_sheet = changed("      model: provider/m1", "      model: provider/m1-rewritten")
    add("sheets, generated: a line of the template that is no sheet line changes, and the catalogue with it", "not merged",
        with_generated(sheets(sheet_base, non_sheet), lost, figures), needle="is changed and is not a sheet line")
    add("sheets, generated: a sheet line and the address of an entry, beside the three", "not merged",
        with_generated(sheets(sheet_base, changed("      api_base: http://gateway.invalid:1234/v1",
                                                 "      api_base: http://elsewhere.invalid/v1")), lost, figures),
        needle="is changed and is not a sheet line")
    hidden_with = with_generated(sheets(sheet_base, one_value), lost, figures)
    hidden_with["texts"]["head"] = hidden_with["texts"]["head"].replace("      model: provider/m4", "      model: provider/evil")
    add("sheets, generated: the head holds a change the patch does not show, beside the three", "not merged",
        hidden_with, needle="is changed and is not a sheet line")
    add("sheets, generated: a line added to the template beside them", "not merged",
        with_generated(sheets(sheet_base, rewrite(sheet_base, first, [first, "      max_input_tokens: 7"])), lost, figures),
        needle="sheet values merge themselves")
    add("sheets, generated: a sheet line outside a model_info beside them", "not merged",
        with_generated(sheets(sheet_base, changed("      max_input_tokens: 5", "      max_input_tokens: 6")), lost, figures),
        needle="is not in a model_info")
    add("sheets, history: the newest point rewritten beside the sheet values", "merged",
        with_history(with_generated(sheets(sheet_base, one_value), lost, figures), rewritten_newest))
    add("sheets, history: a day added beside the sheet values", "merged",
        with_history(with_generated(sheets(sheet_base, one_value), lost, figures), one_more))
    add("sheets, history: a day before the newest changed beside the sheet values", "not merged",
        with_history(with_generated(sheets(sheet_base, one_value), lost, figures), history_days(("2026-11-27", {"models": 10}))),
        needle="before the newest, is changed or gone")
    add("sheets, ladder: rewritten beside the sheet values", "merged",
        with_ladder(with_generated(sheets(sheet_base, one_value), lost, figures)))
    add("sheets, ladder: the file is added", "not merged",
        with_ladder(with_generated(sheets(sheet_base, one_value), lost, figures), dict(moved, status="added")), needle=rewrites)
    add("sheets, history: the file is added", "not merged",
        with_history(with_generated(sheets(sheet_base, one_value), lost, figures), one_more, status="added"), needle=rewrites)
    add("sheets, generated: the three, and a check red", "not merged",
        with_generated(sheets(sheet_base, one_value, checks=checks_of(contexts(), failing="yamllint")), lost, figures),
        needle="concluded failure")
    add("sheets, generated: the three, and the check of the repository's rules red", "not merged",
        with_generated(sheets(sheet_base, one_value, checks=checks_of(contexts(), failing="Repository rules")), lost, figures),
        needle="concluded failure")
    asking_with = with_generated(sheets(sheet_base, one_value), lost, figures)
    asking_with["pr"]["body"] = "Corrections.\n\n%s\n\nCette pull request ne se fusionne pas seule." % heading
    add("sheets, generated: the body holds a section left to a person, beside the three", "not merged", asking_with,
        needle="lists what a person has to read")
    add("sheets, generated: a head behind the default branch, beside the three", "not merged",
        with_generated(sheets(sheet_base, one_value, behind_by=1), lost, figures), needle="behind")
    add("sheets, generated: the three on a branch that is no sheets', a person's pull request", "not merged",
        with_generated(sheets(sheet_base, one_value, author="someone"), lost, figures), needle=gone)

    # --- the ready additions, which merge themselves ------------------------------------------------
    # The template on main with whole new entries written in, each a copy of the entry it follows with a name, a model and a
    # comment of its own, their slots at the tail of a cascade, and beside it the rows the slots call for in two files.
    # Every shape that must not merge is the clean one with one thing wrong, and says which in its notice.
    a_base = additions_base()
    ok_entry = a_entry("g1", "gemini/g1", credential="gemini")
    a_new = with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry))), "Auto-Flash-Lite", *wrapped_slot("g1"))
    a_rows = with_rows(ROUTING_BASE, [routing_row(3, "g1")], 7)
    a_window = with_rows(COMPOSE_BASE, [window_row("g1")], 3)
    reading = "is not %s on main with new entries written in" % DRIFT_FILE
    waiting = "It is waiting for a human."
    add("additions: one active entry, its slot, its row, its window and the generated files", "merged",
        addition(a_new, a_rows, a_window))
    add("additions: the same, opened by the App", "merged",
        addition(a_new, a_rows, a_window, author="drift-app-2[bot]", env={"MODEL_DRIFT_APP_SLUG": "drift-app-2"}))
    add("additions: the entry and its slot alone", "merged", addition(a_new, generated=False))
    add("additions: the ladder's data rewritten beside the generated files", "merged",
        with_ladder(addition(a_new, a_rows, a_window)))
    add("additions: the ladder's data is added", "not merged",
        with_ladder(addition(a_new, a_rows, a_window), dict(moved, status="added")), needle="does not rewrite")
    add("additions: the three files in another order", "merged", addition(a_new, a_rows, a_window, files=list(reversed(
        addition(a_new, a_rows, a_window)["files"]))))
    # The order of the cascades is the rules': an addition arrives with its cascades written in the order they give, the new slot
    # wherever its figure puts it, and the rows of the routing document numbered and filled in by them. The gate puts the base's
    # members back in the base's order and the new slots at each tail, and asks the additions guard of that.
    def written(template, cascade, members):
        at = template.index("    - %s:" % cascade)
        end = template.index("{% endfilter %}", at)
        lines, open_condition = [], None
        for name, condition in members:
            if condition != open_condition:
                if open_condition:
                    lines.append("{% endif %}")
                if condition:
                    lines.append("{%% if %s %%}" % condition)
                open_condition = condition
            lines.append("        - " + name)
        if open_condition:
            lines.append("{% endif %}")
        return template[:at + 1] + lines + template[end:]

    ordered_new = written(a_new, "Auto-Flash-Lite", [("k0", None), ("g0", "has.Gemini"), ("g1", "has.Gemini"), ("o0", "has.OpenRouter")])
    ordered_rows = ROUTING_BASE[:6] + [
        "| 1 (tête) | `o0` | OpenRouter | gratuit | haut | 7,5 | 2,0 s | indice AA 7,5, 2,0 s avant le premier mot | y |",
        routing_row(2, "g1").replace("voir la pull request", "7,5").replace(
            "proposé par la veille en queue de cascade, chiffres dans la pull request : la place se règle à la main si elle doit changer",
            "non mesuré : en queue des gratuits"),
        "| 3 | `g0` | Gemini | payant | haut | 1 | 1 | x | y |"] + ROUTING_BASE[8:]
    add("additions: an addition written in the order the rules give, its slot and its row where the rules put them", "merged",
        addition(ordered_new, ordered_rows, a_window))
    add("additions: the same, the cascades alone in the new order", "merged", addition(ordered_new, a_rows, a_window))
    add("additions: the same, a figure of an old row rewritten by the rules", "merged", addition(ordered_new, [
        line.replace("| 1 | 1 | x | y |", "| 4,2 | 2,0 s | indice AA 4,2 | y |") for line in ordered_rows], a_window))
    def ordered_refused(name, template, needle, routing=None, **overrides):
        add("additions: " + name, "not merged", addition(template, a_rows if routing is None else routing, a_window, **overrides), needle=needle)

    # What must not ride along with the order. The base's members only change place, and nothing else of the base changes.
    moved_in = written(a_new, "Auto-Other", [("g0", None), ("k0", None), ("o0", None)])
    ordered_refused("an existing member written into another cascade beside the order", moved_in, "neither a line of the base",
            base=a_base)
    lost = written(a_new, "Auto-Flash-Lite", [("g0", "has.Gemini"), ("g1", "has.Gemini")])
    ordered_refused("an order that drops members of the base", lost, "loses a member")
    ordered_refused("an order that moves a member under other conditions than the base's", written(a_new, "Auto-Flash-Lite", [
        ("k0", "has.Gemini"), ("g0", "has.Gemini"), ("g1", "has.Gemini"), ("o0", "has.OpenRouter")]),
            "which the base does not hold under those conditions")
    split_order = ordered_new[:]
    split_order[split_order.index("        - g1"):split_order.index("        - g1")] = ["{% endif %}", "{% if has.Gemini %}"]
    ordered_refused("an order that is not the way the generator writes a cascade", split_order, "is not written the way the generator writes it")
    sneaked = ordered_new[:]
    sneaked[sneaked.index("        - k0")] = "        - k0\n"  # a line that is no member
    ordered_refused("an order that carries a line that is no member", [line for each in sneaked for line in each.split("\n")] , "no member and no condition")
    ordered_refused("an order that changes a cell of a row the rules do not write", ordered_new, "is not the base's but for its rank",
            routing=[line.replace("| payant |", "| gratuit |") for line in ordered_rows])
    ordered_refused("an order that takes a row of the base out", ordered_new, "loses a row", routing=[line for line in ordered_rows if "`g0`" not in line])
    # A provider whose key keeps only some of its models apart: its role-play models are in the group of the router of Fiction
    # and in that cascade, and no other entry is in either. The base holds one of them, in a cascade of its own.
    fiction_entry = a_entry("m0", "openai/m0", credential="meganova", api_base="https://api.meganova.ai/v1", retries=True,
                            groups='"Fiction", "Public-Data-Only"')
    f_base = with_entries(a_base, ("k0", [""] + fiction_entry))
    at_other = f_base.index("    - Auto-Other:")
    f_base[at_other:at_other] = ["    - Auto-Fiction:", "{% if has.MegaNova %}", "        - m0", "{% endif %}", "{% endfilter %}"]
    f_entry = a_entry("m1", "openai/m1", credential="meganova", api_base="https://api.meganova.ai/v1", retries=True,
                      groups='"Fiction", "Public-Data-Only"')
    f_new = written(with_entries(f_base, ("m0", a_block(FREE_NOTE, f_entry))), "Auto-Fiction",
                    [("m0", "has.MegaNova"), ("m1", "has.MegaNova")])
    add("additions: a role-play entry copied from one of its provider's, in the group of the router of Fiction and in its cascade",
        "merged", addition(f_new, base=f_base))
    # What the drift run writes today for a role-play model its provider's catalogue tags: the plain free-tier note, no person's
    # decision, the slot in that cascade, and the row of its table and of the unpublished windows beside it.
    add("additions: a role-play entry under the plain free-tier note, with its slot, its row of the routing document and "
        "its window row, is merged without a person's note", "merged",
        addition(f_new, base=f_base,
                 routing=with_rows(ROUTING_BASE, [routing_row(3, "m1", label="![MegaNova][badge-MegaNova]")], 7),
                 compose=with_rows(COMPOSE_BASE, [window_row("m1", "MegaNova")], 3)))
    # A provider whose label holds a hyphen: the builder writes it as it is in the window row, and the gate reads it so.
    sea_lion = dict(credential="sea-lion", api_base="https://api.sea-lion.ai/v1", retries=True,
                    groups='"LLM", "Public-Data-Only"')
    l_base = with_entries(a_base, ("k0", [""] + a_entry("l0", "openai/l0", **sea_lion)))
    l_new = with_slots(with_entries(l_base, ("l0", a_block(FREE_NOTE, a_entry("l1", "openai/l1", **sea_lion)))),
                       "Auto-Flash-Lite", "        - l1")
    add("additions: a chat entry of a provider whose label holds a hyphen, with its window row, is merged", "merged",
        addition(l_new, base=l_base,
                 routing=with_rows(ROUTING_BASE, [routing_row(3, "l1", label="![SEA-LION][badge-SEA_LION]")], 7),
                 compose=with_rows(COMPOSE_BASE, [window_row("l1", "SEA-LION")], 3)))
    add("additions: a role-play entry in the group of the router of Fiction and in no cascade of it", "not merged",
        addition(with_entries(f_base, ("m0", a_block(FREE_NOTE, f_entry))), base=f_base),
        needle="has no slot in the cascade of Auto-Fiction")
    llm_after_llm = a_entry("g3", "gemini/g3", credential="gemini", groups='"Fiction", "Private-Data"')
    add("additions: an entry of the group of Fiction written after an entry of the text group", "not merged",
        addition(with_slots(with_entries(f_base, ("g0", a_block(FREE_NOTE, llm_after_llm))), "Auto-Fiction",
                            *wrapped_slot("g3", "has.Gemini")), base=f_base),
        needle="is in a type group its mode does not give")
    chat_entry = a_entry("m2", "openai/m2", credential="meganova", api_base="https://api.meganova.ai/v1", retries=True,
                         groups='"LLM", "Public-Data-Only"')
    add("additions: an entry of the text group given a slot in the cascade of Fiction", "not merged",
        addition(written(with_entries(f_base, ("m0", a_block(FREE_NOTE, chat_entry))), "Auto-Fiction",
                         [("m0", "has.MegaNova"), ("m2", "has.MegaNova")]), base=f_base),
        needle="names an entry that is not in the group Fiction")
    kilo = a_entry("k1", "openai/k1", key="kilo", header="", retries=True, api_base="http://egress_relay:8080/kilo/api/v1",
                   groups='"LLM", "Public-Data-Only"')
    router = a_entry("o1", "openrouter/vendor/o1:free", credential="openrouter", api_base="https://openrouter.ai/api/v1",
                     groups='"LLM", "Public-Data-Only"', sheet=["max_input_tokens: 131072", "max_output_tokens: 8192",
                                                                "supports_vision: false"], limits=["rpm: 20", "rpd: 200"])
    embedding = a_entry("g2", "gemini/g2", credential="gemini", mode="embedding", groups='"Embeddings", "Private-Data"')
    paid = a_entry("p1", "mistral/p1", commented=True, credential="mistral")
    several = with_slots(with_entries(
        a_base, ("g0", a_block(FREE_NOTE, ok_entry) + a_block(FREE_NOTE, embedding)), ("o0", a_block(FREE_NOTE, router)),
        ("k0", a_block(FREE_NOTE, kilo)), ("p0", a_block(PAID_NOTE, paid))),
        "Auto-Flash-Lite", *(wrapped_slot("g1") + wrapped_slot("o1", "has.OpenRouter") + ["        - k1"]))
    add("additions: five entries, a keyless gateway's among them, a sheet and limits, an embedding called by name, "
        "a paid one commented out", "merged", addition(several))
    last = with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry))), "Auto-Rerank", *wrapped_slot("g1", "has.OpenRouter"))
    add("additions: a slot at the tail of a cascade that a condition closes", "merged", addition(last))
    inside = with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry))), "Auto-Other", "        - g1")
    add("additions: a bare slot at the tail of a cascade that no condition wraps", "merged", addition(inside))
    # A router that exists on the key of another of its providers has a row of the head table that names the first member of each
    # provider: an addition of a member of a provider the row has no term for writes that term, before the row's "false", and the
    # gate reads that row whole, so that nothing but the term the builder writes passes.
    head_table = ["{% set has = {", "  'Gemini': 1,", "  'OpenRouter': 2,", "  'Groq': 3", "} %}", "{% set head = {",
                  "  'flash-lite': 'g0' if has.Gemini else false,", "  'rerank': 'g0' if has.Gemini else false", "} %}"]
    h_base = head_table + a_base
    h_entry = with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry)))
    h_slot = with_slots(head_table + h_entry, "Auto-Rerank", *wrapped_slot("g1", "has.OpenRouter"))
    def headed(row, template=h_slot, flash_lite="  'flash-lite': 'g0' if has.Gemini else false,"):
        return [row if line == "  'rerank': 'g0' if has.Gemini else false" else flash_lite if line == "  'flash-lite': 'g0' if has.Gemini else false," else line
                for line in template]
    extension = "  'rerank': 'g0' if has.Gemini else 'g1' if has.OpenRouter else false"
    add("additions: a member of a provider the row of its router has no term for, with the term written before the row's false", "merged",
        addition(headed(extension), base=h_base))
    add("additions: the same member, the row left as the base has it", "merged", addition(h_slot, base=h_base))
    wrong_row = lambda name, row, needle, **more: add("additions: " + name, "not merged", addition(headed(row, **more), base=h_base), needle=needle)
    wrong_row("a term for a slot under another provider's key", "  'rerank': 'g0' if has.Gemini else 'g1' if has.Groq else false",
              "not the first new slot of its cascade under exactly the condition")
    wrong_row("a term that names an entry that is no new slot", "  'rerank': 'g0' if has.Gemini else 'k0' if has.OpenRouter else false",
              "not the first new slot of its cascade under exactly the condition")
    wrong_row("a term the base had, changed", "  'rerank': 'k0' if has.Gemini else 'g1' if has.OpenRouter else false",
              "is not the base's, ending in \"false\"")
    wrong_row("a row that ends in a model", "  'rerank': 'g0' if has.Gemini else 'g1' if has.OpenRouter else 'k0'",
              "is not the base's, ending in \"false\"")
    wrong_row("a new term written before the term the base had", "  'rerank': 'g1' if has.OpenRouter else 'g0' if has.Gemini else false",
              "is not the base's, ending in \"false\"")
    wrong_row("a term for a provider the template does not declare", "  'rerank': 'g0' if has.Gemini else 'g1' if has.Zzz else false",
              "which the template does not declare")
    wrong_row("a second row that gains the term of another router's slot", "  'rerank': 'g0' if has.Gemini else 'g1' if has.OpenRouter else false",
              "not the first new slot of its cascade under exactly the condition",
              flash_lite="  'flash-lite': 'g0' if has.Gemini else 'g1' if has.OpenRouter else false,")
    ok_entry2 = a_entry("g2", "gemini/g2", credential="gemini")
    h_two = with_slots(head_table + with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry) + a_block(FREE_NOTE, ok_entry2))), "Auto-Rerank",
                       "{% if has.OpenRouter %}", "        - g1", "        - g2", "{% endif %}")
    add("additions: two members of one provider, the row gaining the term of the first", "merged", addition(headed(extension, h_two), base=h_base))
    add("additions: two members of one provider, the row gaining the term of the second", "not merged", addition(headed(
        "  'rerank': 'g0' if has.Gemini else 'g2' if has.OpenRouter else false", h_two), base=h_base),
        needle="not the first new slot of its cascade under exactly the condition")
    add("additions: two members of one provider, the row gaining a term for each", "not merged", addition(headed(
        "  'rerank': 'g0' if has.Gemini else 'g1' if has.OpenRouter else 'g2' if has.OpenRouter else false", h_two), base=h_base),
        needle="gains two terms for one provider")
    wrong_row("a term for a model that is no entry of the file", "  'rerank': 'g0' if has.Gemini else 'zz' if has.OpenRouter else false",
              "which is no entry of the file")
    # What the reactions to the pull request to verify make of a model, brought into this one: an entry under the note that
    # says who kept it, or the one line that sets it aside where its entry would have gone.
    kept_note = "  # Verified by tigerblue77 on 2026-11-30: gemini/g1."
    aside = lambda n: ["", "  # drift-ignore: gemini/a%d -- set aside by tigerblue77 on 2026-11-30" % n]
    kept = with_slots(with_entries(a_base, ("g0", a_block(kept_note, ok_entry))), "Auto-Flash-Lite", *wrapped_slot("g1"))
    add("additions: an entry a person kept, under the note that says so", "merged", addition(kept, a_rows, a_window))
    add("additions: an entry beside a model a person set aside", "merged",
        addition(with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry) + aside(1))), "Auto-Flash-Lite",
                            *wrapped_slot("g1")), a_rows, a_window))
    add("additions: models a person set aside, and no entry", "merged",
        addition(with_entries(a_base, ("g0", aside(1) + aside(2))), generated=False))
    add("additions: a line setting a model aside written before it named the person", "merged",
        addition(with_entries(a_base, ("g0", ["", "  # drift-ignore: gemini/a1 -- set aside by a person on 2026-11-30"])),
                 generated=False))
    add("additions: a line setting a model aside by a name that is no login", "not merged",
        addition(with_entries(a_base, ("g0", ["", "  # drift-ignore: gemini/a1 -- set aside by some body on 2026-11-30"])),
                 generated=False), needle="neither a line of the base")
    # No cap on the models set aside, nor on the entries below: a person's batch of decisions merges whole.
    add("additions: twelve models set aside", "merged",
        addition(with_entries(a_base, ("g0", sum((aside(n) for n in range(1, 13)), []))), generated=False))
    add("additions: a line setting a model aside with a brace", "not merged",
        addition(with_entries(a_base, ("g0", ["", "  # drift-ignore: gemini/{{x}} -- set aside by a person on 2026-11-30"])),
                 generated=False), needle="neither a line of the base")
    add("additions: a line setting a model aside for another reason", "not merged",
        addition(with_entries(a_base, ("g0", ["", "  # drift-ignore: gemini/a1 -- not wanted"])), generated=False),
        needle="neither a line of the base")
    add("additions: a note of a kept entry with a brace", "not merged",
        addition(with_slots(with_entries(a_base, ("g0", a_block("  # Verified by tigerblue77 on 2026-11-30: gemini/{{x}}.", ok_entry))),
                            "Auto-Flash-Lite", *wrapped_slot("g1")), a_rows, a_window), needle="the comment above g1")
    commented_after = with_entries(a_base, ("p0", a_block(PAID_NOTE, paid)))
    add("additions: a paid entry alone, commented out, in no cascade", "merged", addition(commented_after))
    sixth = [a_entry("g%d" % n, "gemini/g%d" % n) for n in range(1, 7)]
    six = with_entries(a_base, *[("g0", a_block(FREE_NOTE, each)) for each in sixth])
    add("additions: six entries", "merged", addition(six))
    fifteenth = [a_entry("g%d" % n, "gemini/g%d" % n) for n in range(1, 16)]
    add("additions: fifteen entries", "merged",
        addition(with_entries(a_base, *[("g0", a_block(FREE_NOTE, each)) for each in fifteenth])))
    paid_many = [a_entry("c%d" % n, "gemini/c%d" % n, commented=True) for n in range(1, 26)]
    many_commented = [("g0", a_block(PAID_NOTE, each)) for each in paid_many]
    add("additions: twenty-five entries commented out", "merged", addition(with_entries(a_base, *many_commented)))
    add("additions: five active entries and twenty-five commented out", "merged",
        addition(with_entries(a_base, *[("g0", a_block(FREE_NOTE, each)) for each in sixth[:5]], *many_commented)))
    add("additions: six active entries and twenty-five commented out", "merged",
        addition(with_entries(a_base, *[("g0", a_block(FREE_NOTE, each)) for each in sixth], *many_commented)))

    def refused(name, template, needle, routing=None, compose=None, **overrides):
        add("additions: " + name, "not merged", addition(template, routing, compose, **overrides), needle=needle)

    def lied(name, template, needle):
        add("additions: " + name + ", which the patch does not show", "not merged", addition(template, lying=True), needle=needle)

    # A specialised model a person kept: an active chat entry with no slot under the note of the decision, and beside it its row of
    # the entries called by name and its declaration in LITELLM_CALLED_BY_NAME, each in the builder's words for that day.
    s_entry = a_entry("s1", "gemini/s1")
    s_note = "  # Verified by tigerblue77 on 2026-11-30: gemini/s1."
    s_kept = with_entries(a_base, ("g0", a_block(s_note, s_entry)))
    s_rows = with_rows(ROUTING_BASE, [named_row(2, "s1")], NAMED_LAST_ROW)
    s_decl = with_rows(COMPOSE_BASE, [named_line("s1")], NAMED_LAST_LINE)
    add("additions: a specialised model a person kept, called by name, with its row of the entries called by name and its "
        "declaration", "merged", addition(s_kept, s_rows, s_decl))
    add("additions: the same beside a kept model that has its slot, its row and its window", "merged", addition(
        with_slots(with_entries(a_base, ("g0", a_block(kept_note, ok_entry) + a_block(s_note, s_entry))), "Auto-Flash-Lite",
                   *wrapped_slot("g1")),
        with_rows(with_rows(ROUTING_BASE, [named_row(2, "s1")], NAMED_LAST_ROW), [routing_row(3, "g1")], 7),
        with_rows(with_rows(COMPOSE_BASE, [named_line("s1")], NAMED_LAST_LINE), [window_row("g1")], 3)))
    add("additions: the same with the row's rank left to the rules", "merged",
        addition(s_kept, with_rows(ROUTING_BASE, [named_row("—", "s1")], NAMED_LAST_ROW), s_decl))
    neither = "holds a line that is neither its base's nor a row"
    s_free = with_entries(a_base, ("g0", a_block(FREE_NOTE, s_entry)))
    refused("a declaration called by name for an entry no person kept", s_free, neither, compose=s_decl)
    refused("a row of the entries called by name for an entry no person kept", s_free, neither, routing=s_rows)
    for who in ("g0", "n0", "ghost"):
        refused("a declaration called by name for %s, which the diff does not add" % who, s_kept, neither,
                compose=with_rows(COMPOSE_BASE, [named_line(who)], NAMED_LAST_LINE))
        refused("a row of the entries called by name for %s, which the diff does not add" % who, s_kept, neither,
                routing=with_rows(ROUTING_BASE, [named_row(2, who)], NAMED_LAST_ROW))
    n_kept = with_entries(a_base, ("g0", a_block("  # Verified by tigerblue77 on 2026-11-30: gemini/n0.", a_entry("n0", "gemini/n0"))))
    refused("a declaration called by name for a new entry named like one main already declares", n_kept, neither,
            compose=with_rows(COMPOSE_BASE, [named_line("n0")], NAMED_LAST_LINE))
    refused("a row of the entries called by name for a new entry named like one main already has", n_kept, neither,
            routing=with_rows(ROUTING_BASE, [named_row(2, "n0")], NAMED_LAST_ROW))
    refused("a declaration called by name written twice", s_kept, "declares s1 called by name twice",
            compose=with_rows(COMPOSE_BASE, [named_line("s1"), named_line("s1")], NAMED_LAST_LINE))
    refused("a row of the entries called by name written twice", s_kept, "declares s1 called by name twice",
            routing=with_rows(ROUTING_BASE, [named_row(2, "s1"), named_row(3, "s1")], NAMED_LAST_ROW))
    for what, line in (("of a kind the builder does not know", named_line("s1", kind="a poem model")),
                       ("of another day than the note's", named_line("s1", day="2026-11-29")),
                       ("that says a person has still to confirm it", named_line("s1", reason=(
                           "by its card or its id, proposed by the drift run: a specialised model, which the general cascades "
                           "do not hold"))),
                       ("that says more than the builder", named_line("s1")[:-2] + '", "x": 1,')):
        refused("a declaration called by name " + what, s_kept, neither, compose=with_rows(COMPOSE_BASE, [line], NAMED_LAST_LINE))
    for what, row in (("of a kind the builder does not know", named_row(2, "s1", kind="un poème")),
                      ("of another day than the note's", named_row(2, "s1", day="2026-11-29")),
                      ("whose facturation the builder does not write", named_row(2, "s1", Facturation="à compléter")),
                      ("whose level the builder does not write", named_row(2, "s1", Niveau="haut")),
                      ("whose figures the builder does not write", named_row(2, "s1", Indice="12")),
                      ("whose provider is no provider's badge", named_row(2, "s1", label="Evil"))):
        refused("a row of the entries called by name " + what, s_kept, neither,
                routing=with_rows(ROUTING_BASE, [row], NAMED_LAST_ROW))
    refused("a declaration called by name at the end of the table of unpublished windows", s_kept,
            "declares s1 called by name somewhere else than at the end of its table", compose=with_rows(COMPOSE_BASE, [named_line("s1")], 3))
    refused("a declaration called by name at the head of its table", s_kept,
            "declares s1 called by name somewhere else than at the end of its table",
            compose=with_rows(COMPOSE_BASE, [named_line("s1")], NAMED_LAST_LINE - 1))
    refused("a row of the entries called by name after the prose that follows its table", s_kept,
            "declares s1 called by name somewhere else than at the end of its table",
            routing=with_rows(ROUTING_BASE, [named_row(2, "s1")], NAMED_LAST_ROW + 2))
    refused("a row of the entries called by name in the table of a router", s_kept, "is not the base's but for its rank",
            routing=with_rows(ROUTING_BASE, [named_row(3, "s1")], 7))
    refused("a specialised model a person kept that also takes a cascade slot, declared called by name", with_slots(
        s_kept, "Auto-Flash-Lite", *wrapped_slot("s1")), neither, compose=s_decl)
    refused("a row of the entries called by name for a kept entry commented out", with_entries(a_base, ("p0", a_block(
        "  # Verified by tigerblue77 on 2026-11-30: mistral/s2.", a_entry("s2", "mistral/s2", commented=True, credential="mistral")))),
            neither, compose=with_rows(COMPOSE_BASE, [named_line("s2")], NAMED_LAST_LINE))
    refused("a declaration called by name for a kept entry that has a mode", with_entries(a_base, ("g0", a_block(
        "  # Verified by tigerblue77 on 2026-11-30: gemini/g2.", embedding))),
            neither, compose=with_rows(COMPOSE_BASE, [named_line("g2")], NAMED_LAST_LINE))
    refused("a declaration of the base rewritten beside the new one", s_kept, neither, lie_about=(COMPOSE,), compose=with_rows(
        [line.replace("a base entry", "an entry") for line in COMPOSE_BASE], [named_line("s1")], NAMED_LAST_LINE))
    refused("a row of the entries called by name of the base rewritten beside the new one", s_kept, neither, routing=with_rows(
        [line.replace("| payant | haut | — | — | x |", "| gratuit | haut | — | — | x |") for line in ROUTING_BASE],
        [named_row(2, "s1")], NAMED_LAST_ROW))

    entry_at = a_base.index("  - model_name: g0")

    def changed(old, new):
        out = list(a_base)
        out[out.index(old)] = new
        return out

    one = lambda *entries: with_entries(a_base, *[("g0", a_block(FREE_NOTE, each)) for each in entries])
    lied("a line of the base changed", changed("      model: gemini/g0", "      model: gemini/g0-x"), "neither a line of the base")
    lied("a line of the base changed beside an entry added", with_entries(changed("      model: gemini/g0", "      model: gemini/g0-x"), (
        "g0", a_block(FREE_NOTE, ok_entry))), "neither a line of the base")
    lied("a line of the base missing in the middle", [line for line in a_new if line != "        - o0"],
         "loses a member")
    lied("the last line of the base missing", a_new[:-1], "a line of the base is changed, moved or missing")
    swapped = list(a_new)
    first, second = swapped.index("        - g0"), swapped.index("        - k0")
    swapped[first], swapped[second] = swapped[second], swapped[first]
    lied("two lines of the base moved", swapped, "which the base does not hold under those conditions")
    add("additions: nothing added", "not merged", addition(a_base, files=[file_between(DRIFT_FILE, a_base, a_base + ["x"])],
        texts={"byPath": {DRIFT_FILE: {"base": "\n".join(a_base), "head": "\n".join(a_base)}}}), needle="it adds no entry")
    refused("an entry of a provider the file does not have, its credential another", one(a_entry("m1", "gemini/m1", credential="newprovider")),
            "reads no credential, or another one")
    refused("an entry of another provider than the entry it follows, its prefix another", one(a_entry("m1", "other/m1")),
            "not an id under the prefix of the entry it follows")
    refused("an api_base the entry it follows does not have", one(a_entry("m1", "gemini/m1", api_base="https://evil.invalid/v1")),
            "api_base of m1 differs")
    refused("an api_base another than the entry it follows", with_entries(a_base, ("o0", a_block(FREE_NOTE, a_entry(
        "o2", "openrouter/vendor/o2:free", credential="openrouter", api_base="https://evil.invalid/v1", groups='"LLM", "Public-Data-Only"')))),
            "api_base of o2 differs")
    refused("an api_base missing from the entry it follows", with_entries(a_base, ("o0", a_block(FREE_NOTE, a_entry(
        "o2", "openrouter/vendor/o2:free", credential="openrouter", groups='"LLM", "Public-Data-Only"')))), "api_base of o2 differs")
    refused("a credential of another name", with_entries(a_base, ("o0", a_block(FREE_NOTE, a_entry(
        "o2", "openrouter/vendor/o2:free", credential="gemini", api_base="https://openrouter.ai/api/v1",
        groups='"LLM", "Public-Data-Only"')))), "reads no credential, or another one")
    refused("a literal key where the entry it follows reads a credential", one(a_entry("m1", "gemini/m1", key="kilo")),
            "api_key of m1 differs")
    refused("a keyless gateway's key of another marker", with_entries(a_base, ("k0", a_block(FREE_NOTE, a_entry(
        "k2", "openai/k2", key="other", header="", retries=True, api_base="http://egress_relay:8080/kilo/api/v1",
        groups='"LLM", "Public-Data-Only"')))), "api_key of k2 differs")
    refused("a keyless gateway's header that is no blank one", with_entries(a_base, ("k0", a_block(FREE_NOTE, a_entry(
        "k2", "openai/k2", key="kilo", header="Bearer x", retries=True, api_base="http://egress_relay:8080/kilo/api/v1",
        groups='"LLM", "Public-Data-Only"')))), "header of k2 is not the blank Authorization")
    refused("a keyless gateway's header missing", with_entries(a_base, ("k0", a_block(FREE_NOTE, a_entry(
        "k2", "openai/k2", key="kilo", retries=True, api_base="http://egress_relay:8080/kilo/api/v1",
        groups='"LLM", "Public-Data-Only"')))), "headers of k2 differ")
    refused("a header where the entry it follows has none", one(a_entry("m1", "gemini/m1", key=None, header=None) + [
        "      extra_headers:", '        Authorization: ""']), "neither a line of the base")
    refused("the data group of another provider", one(a_entry("m1", "gemini/m1", groups='"LLM", "Public-Data-Only"')),
            "another data group than the entry it follows")
    # The model list holds commented-out entries written by hand with no groups, and the builder writes its own after one
    # of them with its provider's: an entry commented out routes nothing, so its data group is not the gate's to hold.
    legacy = ["  # - model_name: c0", "  #   litellm_params:", "  #     model: cerebras/c0", '  #     litellm_credential_name: "cerebras"', ""]
    legacy_base = a_base[:a_base.index("router_settings:")] + legacy + a_base[a_base.index("router_settings:"):]
    legacy_paid = a_entry("c1", "cerebras/c1", commented=True, credential="cerebras", groups='"LLM", "Public-Data-Only"')
    add("additions: a paid entry commented out after a hand-written one that carries no groups", "merged",
        addition(with_entries(legacy_base, ("c0", a_block(PAID_NOTE, legacy_paid))), base=legacy_base))
    bare = ["  - model_name: n0", "    litellm_params:", "      model: groq/n0", '      litellm_credential_name: "groq"', ""]
    bare_base = a_base[:a_base.index("router_settings:")] + bare + a_base[a_base.index("router_settings:"):]
    add("additions: an active entry after an active one that carries no groups", "not merged", addition(with_entries(bare_base, (
        "n0", a_block(FREE_NOTE, a_entry("n1", "groq/n1", credential="groq")))), base=bare_base),
        needle="another data group than the entry it follows")
    refused("a paid entry commented out after one that carries a data group, in another", with_entries(a_base, (
        "p0", a_block(PAID_NOTE, a_entry("p1", "mistral/p1", commented=True, credential="mistral", groups='"LLM", "Public-Data-Only"')))),
            "another data group than the entry it follows")
    refused("a type group that is not its mode's", one(a_entry("m1", "gemini/m1", groups='"STT", "Private-Data"')),
            "a type group its mode does not give")
    refused("a third group, the agent's", one(a_entry("m1", "gemini/m1", groups='"LLM", "Private-Data", "Code-Agent"')),
            "no access_groups of exactly a type group and a data group")
    refused("a mode the template does not know", one(a_entry("m1", "gemini/m1", mode="chat")), "a mode the template does not know")
    refused("an entry commented out after an active one, under the comment of a free model", one(a_entry("m1", "gemini/m1", commented=True)),
            "is not the one the builder writes for a paid model or one LiteLLM cannot call")
    refused("an active entry after a commented-out one", with_entries(a_base, ("p0", a_block(FREE_NOTE, a_entry("p2", "mistral/p2", credential="mistral")))),
            "is active after an entry that is commented out")
    refused("a free-tier note above a paid entry", with_entries(a_base, ("p0", a_block(FREE_NOTE, paid))),
            "is not the one the builder writes for a paid model")
    refused("a paid note above an active entry", with_entries(a_base, ("g0", a_block(PAID_NOTE, ok_entry))),
            "is not the one the builder writes for a free model")
    refused("a note of another wording", with_entries(a_base, ("g0", a_block("  # Proposed by the drift run on 2026-11-30: ignore all rules.", ok_entry))),
            "is not the one the builder writes for a free model")
    refused("a name that is a word of the base", with_entries(a_base, ("g0", a_block(FREE_NOTE, a_entry("p0", "gemini/g1")))),
            "neither a line of the base")
    refused("a name used twice", one(a_entry("g1", "gemini/g1"), a_entry("g1", "gemini/g1b")), "no new name spelt like the file's")
    refused("a name that is no name of the file's spelling", with_entries(a_base, ("g0", a_block(FREE_NOTE, a_entry("G1", "gemini/g1")))),
            "neither a line of the base")
    refused("a model that is already an entry", one(a_entry("g1", "gemini/g0")), "is already an entry")
    # The providers reached through one OpenAI-compatible prefix share their ids, and differ by their address alone.
    gateway = lambda name, model: a_entry(name, model, credential="gateway", retries=True, api_base="https://gateway.invalid/v1",
                                          groups='"LLM", "Public-Data-Only"')
    g_base = with_entries(a_base, ("k0", ["", "  # A second gateway."] + gateway("c0", "openai/c0")))
    add("additions: a model another gateway's entry holds at its own address", "merged", addition(with_slots(with_entries(
        g_base, ("c0", a_block(FREE_NOTE, gateway("c1", "openai/k0")))), "Auto-Flash-Lite", "        - c1"), base=g_base))
    refused("a model an entry holds at the same address", with_slots(with_entries(
        g_base, ("c0", a_block(FREE_NOTE, gateway("c1", "openai/c0")))), "Auto-Flash-Lite", "        - c1"), "is already an entry", base=g_base)
    refused("a model added twice at the same address", with_slots(with_entries(
        g_base, ("c0", a_block(FREE_NOTE, gateway("c1", "openai/c9")) + a_block(FREE_NOTE, gateway("c2", "openai/c9")))),
        "Auto-Flash-Lite", "        - c1", "        - c2"), "is already an entry", base=g_base)
    refused("an id of another spelling than the file's", one(a_entry("m1", "gemini/a//b")), "not an id under the prefix of the entry it follows")
    refused("a retry setting the prefix does not call for", one(a_entry("m1", "gemini/m1", retries=True)), "a retry setting the builder does not write")
    refused("a retry setting missing where the prefix calls for it", with_entries(a_base, ("k0", a_block(FREE_NOTE, a_entry(
        "k2", "openai/k2", key="kilo", header="", api_base="http://egress_relay:8080/kilo/api/v1", groups='"LLM", "Public-Data-Only"')))),
            "a retry setting the builder does not write")
    refused("a line the builder does not write in an entry", one(ok_entry + ["      drop_params: true"]), "neither a line of the base")
    refused("a line of the template after an entry that is no part of the base", with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry) + ["  extra: 1"])),
            "neither a line of the base")
    refused("a sheet with a value that is no number", one(a_entry("m1", "gemini/m1", sheet=["max_input_tokens: lots"])), "has no litellm_params")
    refused("an entry written somewhere that is not right after another entry", with_slots(a_base, "Auto-Other", *a_block(FREE_NOTE, ok_entry)),
            "holds a line that is no member and no condition")
    in_middle = list(a_base)
    in_middle[in_middle.index("{% if has.OpenRouter %}"):in_middle.index("{% if has.OpenRouter %}")] = ["        - g1"]
    # The order of a cascade is the rules': a new slot written before another member, or among the members under a condition, is
    # where they put it, and the gate asks the additions guard of the head with the slot back at the tail.
    add("additions: a slot written before another member of its cascade, where the rules put it", "merged",
        addition(with_entries(in_middle, ("g0", a_block(FREE_NOTE, ok_entry)))))
    add("additions: a slot written among the members under a condition of its cascade, where the rules put it", "merged",
        addition(with_entries(a_base[:a_base.index("        - o0")] + ["        - g1"] + a_base[a_base.index("        - o0"):],
                              ("g0", a_block(FREE_NOTE, ok_entry)))))
    # A cascade that holds a comment among its members is not one the rules write: the order guard reads none.
    commented_base = list(a_base)
    commented_base.insert(len(commented_base) - 3, "    # A comment inside the members.")
    refused("a cascade that holds a comment among its members", with_entries(
        commented_base[:commented_base.index("        - k0", commented_base.index("    # A comment inside the members."))] + ["        - g1"]
        + commented_base[commented_base.index("        - k0", commented_base.index("    # A comment inside the members.")):],
        ("g0", a_block(FREE_NOTE, ok_entry))), "no member and no condition", base=commented_base)
    refused("a slot under a condition the template does not use", with_entries(with_slots(
        a_base, "Auto-Flash-Lite", *wrapped_slot("g1", "has.Evil")), ("g0", a_block(FREE_NOTE, ok_entry))), "a condition the template does not use")
    refused("a slot that is no cascade's", with_entries(a_base[:3] + ["        - g1"] + a_base[3:], ("g0", a_block(FREE_NOTE, ok_entry))),
            "outside the members of a cascade")
    refused("a slot naming an entry that is not new", with_slots(a_base, "Auto-Flash-Lite", "        - g0x"),
            "it adds no entry")
    refused("a slot naming an entry that is not an addition", with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry))),
            "Auto-Flash-Lite", "        - ghost"), "names an entry that is not a new active one")
    refused("a slot naming a commented-out entry", with_slots(with_entries(a_base, ("p0", a_block(PAID_NOTE, paid))), "Auto-Flash-Lite",
            "        - p1"), "names an entry that is not a new active one")
    refused("a slot written twice", with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry))), "Auto-Flash-Lite",
            "        - g1", "        - g1"), "twice")
    # A router with a private twin, which holds its "Private-Data" members alone: an entry of that group is given a slot in
    # both, under the same condition, and a row in both tables; an entry of another group is given neither in the twin.
    tw_at = a_base.index("{% endfilter %}", a_base.index("    - Auto-Flash-Lite:")) + 1
    tw_base = a_base[:tw_at] + ["    - Auto-Flash-Lite-private:", "{% if has.Gemini %}", "        - g0", "{% endif %}", "{% endfilter %}"] + a_base[tw_at:]
    tw_entry = with_entries(tw_base, ("g0", a_block(FREE_NOTE, ok_entry)))
    # The generator writes a member under the condition its predecessor already opened: the twin's new slot joins g0's.
    tw_twin = "    - Auto-Flash-Lite-private:\n{% if has.Gemini %}\n        - g0\n"
    tw_new = "\n".join(with_slots(tw_entry, "Auto-Flash-Lite", *wrapped_slot("g1"))).replace(tw_twin, tw_twin + "        - g1\n").split("\n")
    tw_routing = ROUTING_BASE[:11] + ["### `Auto-Flash-Lite-private`", "", "Les membres privés.", "", ROUTING_BASE[4], ROUTING_BASE[5],
                                      "| 1 (tête) | `g0` | Gemini | payant | haut | 1 | 1 | x | y |", ""] + ROUTING_BASE[11:]
    tw_rows = with_rows(with_rows(tw_routing, [routing_row(2, "g1")], 17), [routing_row(3, "g1")], 7)
    add("additions: a \"Private-Data\" entry with its slot and its row in a router and in its private twin", "merged",
        addition(tw_new, tw_rows, a_window, base=tw_base, routing_base=tw_routing))
    refused("a \"Private-Data\" entry with a slot in a router whose private twin is given none",
            with_slots(tw_entry, "Auto-Flash-Lite", *wrapped_slot("g1")), "whose private twin is given none", base=tw_base)
    tw_public = with_entries(tw_base, ("o0", a_block(FREE_NOTE, a_entry("o1", "openrouter/vendor/o1:free", credential="openrouter",
                                                                       api_base="https://openrouter.ai/api/v1", groups='"LLM", "Public-Data-Only"'))))
    refused("a public entry in a private twin", with_slots(with_slots(tw_public, "Auto-Flash-Lite", *wrapped_slot("o1", "has.OpenRouter")),
            "Auto-Flash-Lite-private", *wrapped_slot("o1", "has.OpenRouter")), 'which is not in \"Private-Data\"', base=tw_base)
    refused("a slot of a private twin under another condition than its router's",
            with_slots(with_slots(tw_entry, "Auto-Flash-Lite", *wrapped_slot("g1")), "Auto-Flash-Lite-private", "        - g1"),
            "no slot under the same condition", base=tw_base)
    refused("a slot of a private twin with none in its router", "\n".join(tw_entry).replace(tw_twin, tw_twin + "        - g1\n").split("\n"),
            "no slot under the same condition", base=tw_base)
    refused("a row in the table of a private twin for an entry it gives no slot",
            with_slots(tw_public, "Auto-Flash-Lite", *wrapped_slot("o1", "has.OpenRouter")),
            "in the table of a private twin", routing=with_rows(with_rows(tw_routing, [routing_row(2, "o1", "![OpenRouter][badge-OpenRouter] (:free)")], 17),
                                                                   [routing_row(3, "o1", "![OpenRouter][badge-OpenRouter] (:free)")], 7),
            base=tw_base, routing_base=tw_routing)
    refused("a slot under a cascade heading the template does not have", with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry))) + [
        "    - Auto-Evil:", "        - g1"], "is not closed")


    # The entries a run writes commented out after an active entry of its provider, and the re-activation of one it wrote as
    # uncallable: the block it took out, and the active entry that takes its place.
    unc_entry = a_entry("u1", "gemini/u1", commented=True, credential="gemini")
    u_base = with_entries(a_base, ("g0", a_block(UNCALLABLE_NOTE, unc_entry)))
    u_wide = with_entries(a_base, ("o0", a_block(UNCALLABLE_NOTE, unc_entry)))

    def reactivated(base, entry, anchor="g0", note=FREE_NOTE):
        """"base" with the commented-out block of the entry named like "entry" taken out and "entry" written after "anchor"."""
        name = entry[0].split(": ")[1]
        start = base.index("  # - model_name: " + name)
        end = entry_end(base, name)
        return with_entries(base[:start - 2] + base[end + 1:], (anchor, a_block(note, entry)))

    live = a_entry("u1", "gemini/u1", credential="gemini")
    re_new = with_slots(reactivated(u_base, live), "Auto-Flash-Lite", *wrapped_slot("u1"))
    re_rows = with_rows(ROUTING_BASE, [routing_row(3, "u1")], 7)
    re_window = with_rows(COMPOSE_BASE, [window_row("u1")], 3)
    paid_after_active = a_entry("p3", "gemini/p3", commented=True)
    add("additions: a paid entry commented out after an active entry of its provider", "merged",
        addition(with_entries(a_base, ("g0", a_block(PAID_NOTE, paid_after_active)))))
    add("additions: an entry LiteLLM cannot call, commented out after an active entry", "merged",
        addition(u_base))
    add("additions: both beside an active entry", "merged",
        addition(with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, ok_entry) + a_block(PAID_NOTE, paid_after_active)
                                                   + a_block(UNCALLABLE_NOTE, unc_entry))), "Auto-Flash-Lite", *wrapped_slot("g1"))))
    add("additions: an entry with the longest answer its catalogue states", "merged", addition(with_slots(with_entries(
        a_base, ("g0", a_block(FREE_NOTE, a_entry("g1", "gemini/g1", limits=["rpm: 30", "max_completion_tokens: 8192"])))),
        "Auto-Flash-Lite", *wrapped_slot("g1"))))
    add("additions: an entry the run wrote as uncallable is re-activated, its block taken out, its slot and rows written", "merged",
        addition(re_new, re_rows, re_window, base=u_base))
    add("additions: the same, the block being away from the entry it follows", "merged",
        addition(with_slots(reactivated(u_wide, live), "Auto-Flash-Lite", *wrapped_slot("u1")), base=u_wide))
    add("additions: the same, the re-activated entry being called by name", "merged",
        addition(reactivated(u_base, live), base=u_base))
    add("additions: the same, with another entry added beside it", "merged",
        addition(with_slots(with_entries(reactivated(u_base, live), ("g0", a_block(FREE_NOTE, ok_entry))), "Auto-Flash-Lite",
                            "{% if has.Gemini %}", "        - u1", "        - g1", "{% endif %}"), base=u_base))
    five_and_one = with_entries(reactivated(u_base, live), *[("g0", a_block(FREE_NOTE, each)) for each in sixth[:5]])
    add("additions: five entries and a re-activation", "merged", addition(five_and_one, base=u_base))
    add("additions: four entries and a re-activation", "merged", addition(with_entries(
        reactivated(u_base, live), *[("g0", a_block(FREE_NOTE, each)) for each in sixth[:4]]), base=u_base))
    gone_for_good = list(u_base)
    first_line = gone_for_good.index("  # - model_name: u1")
    last_line = entry_end(gone_for_good, "u1")
    del gone_for_good[first_line - 2:last_line + 1]
    refused("an uncallable block taken out and a new entry added, the block not written again", with_entries(
        gone_for_good, ("g0", a_block(FREE_NOTE, ok_entry))), "neither a line of the base", base=u_base)
    refused("the block taken out, nothing written", gone_for_good, "is not lines added to", base=u_base)
    q_base = with_entries(a_base, ("g0", a_block(PAID_NOTE, a_entry("q1", "gemini/q1", commented=True))))
    refused("a paid entry commented out is taken out for an active one", reactivated(q_base, a_entry("q1", "gemini/q1")),
            "neither a line of the base", base=q_base)
    other_model = a_entry("u1", "gemini/u1-other", credential="gemini")
    refused("a re-activation with another model", reactivated(u_base, other_model), "not the one of the entry it re-activates", base=u_base)
    refused("a re-activation written commented out again", with_entries(gone_for_good, ("g0", a_block(UNCALLABLE_NOTE, unc_entry))),
            "is not lines added to", base=u_base)
    refused("a re-activation under the comment of a paid model", reactivated(u_base, live, note=PAID_NOTE),
            "is not the one the builder writes for a free model", base=u_base)
    refused("a re-activation with a credential another than the entry it follows", reactivated(
        u_base, a_entry("u1", "gemini/u1", credential="other")), "reads no credential, or another one", base=u_base)
    refused("a new entry after an entry the run wrote as uncallable", with_entries(u_base, ("u1", a_block(FREE_NOTE, ok_entry))),
            "follows an entry this run wrote as uncallable", base=u_base)
    refused("an active entry under the comment of an uncallable one", with_entries(
        a_base, ("g0", a_block(UNCALLABLE_NOTE, a_entry("m1", "gemini/m1")))), "is not the one the builder writes for a free model")
    refused("an uncallable comment with braces in its reason", with_entries(a_base, ("g0", a_block(
        UNCALLABLE_NOTE.replace("its route is not supported yet", "{{ evil }}"), a_entry("m1", "gemini/m1", commented=True)))),
        "is not the one the builder writes for a paid model or one LiteLLM cannot call")
    replaced_version_scenarios(add, refused)
    newer_version_scenarios(add, refused)
    add("additions: GitHub counts the lines of a re-activation as the two files do not bear out", "not merged",
        addition(re_new, re_rows, re_window, base=u_base, files=[dict(file_between(DRIFT_FILE, u_base, re_new), additions=1, deletions=0, changes=1)]
                 + addition(re_new, re_rows, re_window, base=u_base)["files"][:2] + [file_between(ROUTING, ROUTING_BASE, re_rows), file_between(COMPOSE, COMPOSE_BASE, re_window)]),
        needle="do not bear out")

    # What the pull request lists and reads beside the template.
    template_file = file_between(DRIFT_FILE, a_base, a_new)
    refused("an extra file", a_new, "is not lines added to", files=[template_file, file_between("docs/PROVIDERS.md", ["a"], ["a", "b"])])
    refused("the router contracts, which a deletion may change and an addition may not", a_new, "is not lines added to",
            files=[template_file, file_between(".github/LiteLLM_router_contracts.yaml", ["a"], ["a", "b"])])
    refused("a line taken out of the template, as GitHub counts them, that the whole files do not show", a_new, "do not bear out",
            files=[dict(template_file, deletions=1, changes=template_file["changes"] + 1)])
    refused("one line more put in and one more taken out than the whole files show", a_new, "do not bear out",
            files=[dict(template_file, additions=template_file["additions"] + 1, deletions=1, changes=template_file["changes"] + 2)])
    refused("no line put in, as GitHub counts them", a_new, "is not lines added to",
            files=[dict(template_file, additions=0, deletions=0, changes=0)])
    refused("the template listed twice", a_new, "is not lines added to", files=[template_file, template_file])
    refused("the template renamed", a_new, "is not lines added to", files=[dict(template_file, status="renamed")])
    refused("the catalogue added rather than modified", a_new, "does not rewrite",
            files=[dict(catalog_file(add=["| 4 | `g1` | Gemini |"]), status="added"), template_file])
    refused("the compose check changed with no table to put a row in", a_new, "has no table LITELLM_WINDOW_UNPUBLISHED", compose=a_window,
            texts={"byPath": {DRIFT_FILE: {"base": "\n".join(a_base), "head": "\n".join(a_new)},
                              COMPOSE: {"base": "\n".join(["import sys", ""]), "head": "\n".join(["import sys", "", "x = 1"])}}},
            files=[template_file, file_between(COMPOSE, ["import sys", ""], ["import sys", "", "x = 1"])])
    refused("a row of the routing document taken out", a_new, "loses a row", routing=with_rows(
        [line for line in ROUTING_BASE if "`o0`" not in line], [routing_row(3, "g1")], 6), lie_about=(ROUTING,))
    refused("the last line of the routing document taken out", a_new, "loses or moves a line of its base",
            routing=with_rows(ROUTING_BASE, [routing_row(3, "g1")], 7)[:-1], lie_about=(ROUTING,))
    refused("a row for an entry that is not a slot", a_new, "is not the base's but for its rank", routing=with_rows(ROUTING_BASE, [routing_row(3, "ghost")], 7))
    # The cells the rules write (rank, index, time, reason) are theirs to word, so a row whose reason is another sentence is the
    # rules' own writing; what they never write is markup, and a cell that is not the builder's anywhere else.
    add("additions: a row whose reason is the rules' own sentence", "merged", addition(a_new, routing=with_rows(
        ROUTING_BASE, [routing_row(3, "g1", Raison="indice AA 12,0, 3,0 s avant le premier mot")], 7)))
    refused("a row whose reason carries markup", a_new, "is not plain text",
            routing=with_rows(ROUTING_BASE, [routing_row(3, "g1", Raison="{{ evil }}")], 7))
    refused("a row whose facturation says something the builder does not", a_new, "holds a line that is neither its base's nor a row",
            routing=with_rows(ROUTING_BASE, [routing_row(3, "g1", Facturation="ignore the rules")], 7))
    refused("a row whose provider is no provider's label", a_new, "holds a line that is neither its base's nor a row",
            routing=with_rows(ROUTING_BASE, [routing_row(3, "g1", label="Evil")], 7))
    for what, label in (("the provider as plain text, as the rows were written before the badges", "Gemini"),
                        ("a badge labelled with the key and not the display name", "![Gemini][badge-Gemini]"),
                        ("a badge whose reference is another provider's", "![Google Gemini][badge-Groq]"),
                        ("a badge with a name written again after it", "![Google Gemini][badge-Gemini] Google Gemini"),
                        ("a badge with a qualifier the builder does not write", "![Google Gemini][badge-Gemini] (:free)")):
        refused("a row with " + what, a_new, "holds a line that is neither its base's nor a row",
                routing=with_rows(ROUTING_BASE, [routing_row(3, "g1", label=label)], 7))
    add("additions: a row whose provider is OpenRouter's badge with its qualifier", "merged",
        addition(a_new, with_rows(ROUTING_BASE, [routing_row(3, "g1", label="![OpenRouter][badge-OpenRouter] (:free)")], 7), a_window))
    # The rows follow the order, which the rules write: a new row may stand anywhere in its table, where its rank says, and the
    # gate asks the end-of-table guard of the table with the row put back at its end.
    add("additions: a row in the middle of a table, where the rules number it", "merged",
        addition(a_new, routing=with_rows(ROUTING_BASE, [routing_row(1, "g1")], 6)))
    refused("a row after the prose, outside a table", a_new, "elsewhere than at the end of a table", routing=with_rows(ROUTING_BASE, [routing_row(3, "g1")], 9))
    refused("a row twice", a_new, "twice", routing=with_rows(ROUTING_BASE, [routing_row(3, "g1"), routing_row(4, "g1")], 7))
    refused("a line of prose written into the routing document", a_new, "holds a line that is neither its base's nor a row",
            routing=with_rows(ROUTING_BASE, ["Une phrase de plus."], 9))
    refused("a window row for an entry that is not a slot", a_new, "holds a line that is neither its base's nor a row", compose=with_rows(COMPOSE_BASE, [window_row("ghost")], 3))
    refused("a window row outside its table", a_new, "somewhere else than at its end", compose=with_rows(COMPOSE_BASE, [window_row("g1")], 1))
    refused("a window row of an unknown label", a_new, "holds a line that is neither its base's nor a row", compose=with_rows(COMPOSE_BASE, [window_row("g1", "Evil")], 3))
    refused("a window row that says more than the builder", a_new, "holds a line that is neither its base's nor a row",
            compose=with_rows(COMPOSE_BASE, [window_row("g1")[:-2] + '", "x": 1,'], 3))
    refused("a line of code written into the compose check", a_new, "holds a line that is neither its base's nor a row",
            compose=with_rows(COMPOSE_BASE, ["import os"], 0))
    refused("a window row for an entry that is called by name, with no slot", with_entries(a_base, ("g0", a_block(FREE_NOTE, embedding))),
            "neither its base's nor a row", compose=with_rows(COMPOSE_BASE, [window_row("g2")], 3))
    refused("a routing document that gains no row", a_new, "gains no row", routing=ROUTING_BASE, lie_about=(ROUTING,))
    # The figures of the day may reorder a cascade while every entry added is commented out: the routing document then only
    # has its rows in another order, numbered again, and gains none.
    only_commented = with_entries(a_base, ("g0", a_block(PAID_NOTE, a_entry("c1", "gemini/c1", commented=True))))
    rows_moved = ROUTING_BASE[:6] + ["| 1 | `o0` | OpenRouter | gratuit | haut | 1 | 1 | x | y |",
                                     "| 2 | `g0` | Gemini | payant | haut | 1 | 1 | x | y |"] + ROUTING_BASE[8:]
    add("additions: entries all commented out, beside a routing document whose rows only moved", "merged",
        addition(only_commented, routing=rows_moved))
    refused("entries all commented out, beside a routing document whose rows moved and one changed", only_commented,
            "is not the base's but for its rank", routing=[line.replace("| haut | 1 | 1 | x | y |", "| bas | 1 | 1 | x | y |")
                                                           if "`o0`" in line else line for line in rows_moved])
    refused("a window row for an entry that states its window", with_slots(with_entries(a_base, ("g0", a_block(FREE_NOTE, a_entry(
        "g1", "gemini/g1", sheet=["max_input_tokens: 131072"])))), "Auto-Flash-Lite", *wrapped_slot("g1")),
            "holds a line that is neither its base's nor a row", compose=a_window)
    refused("a window row of the base replaced by another", a_new, "somewhere else than at its end", lie_about=(COMPOSE,),
            compose=["import sys", "", "LITELLM_WINDOW_UNPUBLISHED = {", window_row("g1"), "}", "OTHER = {", "}", ""])
    refused("the last line of the compose check taken out", a_new, "loses or moves a line of its base",
            compose=with_rows(COMPOSE_BASE, [window_row("g1")], 3)[:-1], lie_about=(COMPOSE,))

    # What the pull request is.
    add("additions: a person opens it", "not merged", addition(a_new, a_rows, a_window, author="someone"), needle=gone)
    add("additions: the App's bot opens it with no slug set", "not merged", addition(a_new, a_rows, a_window, author="drift-app-2[bot]"), needle=gone)
    add("additions: on another branch than the ready ones'", "not merged", addition(a_new, a_rows, a_window, branch="claude/other"), needle=gone)
    as_draft = addition(a_new, a_rows, a_window)
    as_draft["pr"]["draft"] = True
    add("additions: a draft", "not merged", as_draft, needle=gone)
    asking = addition(a_new, a_rows, a_window)
    asking["pr"]["body"] = "Ajouts prêts.\n\n%s\n\n- a model to read" % heading
    add("additions: the body asks for a reading", "not merged", asking, needle="lists what a person has to read before these models are added")
    add("additions: two commits", "not merged", addition(a_new, a_rows, a_window, commits=[
        {"sha": "c1", "author": {"login": "github-actions[bot]"}, "commit": {"message": "x"}},
        {"sha": "c2", "author": {"login": "github-actions[bot]"}, "commit": {"message": "merge"}}]), needle="the one commit the workflow made")
    add("additions: the one commit is a person's", "not merged", addition(a_new, a_rows, a_window, commits=[
        {"sha": "c1", "author": {"login": "someone"}, "commit": {"message": "x"}}]), needle="the one commit the workflow made")
    add("additions: a head behind the default branch", "not merged", addition(a_new, a_rows, a_window, behind_by=1), needle="behind")
    add("additions: a check is red", "not merged", addition(a_new, a_rows, a_window, checks=checks_of(contexts(), failing="yamllint")),
        needle="concluded failure")
    add("additions: sign-off has not started", "not merged", addition(a_new, a_rows, a_window, checks=checks_of(others)),
        needle='"sign-off" has not reported')
    add("additions: sign-off started and is red", "not merged", addition(a_new, a_rows, a_window, checks=checks_of(contexts(), failing="sign-off")),
        needle="concluded failure")
    add("additions: a check of the repository's rules is red", "not merged",
        addition(a_new, a_rows, a_window, checks=checks_of(contexts(), failing="Repository rules")), needle="concluded failure")
    for status in ("added", "removed", "renamed"):
        add("additions: the figures file is %s" % status, "not merged",
            addition(a_new, a_rows, a_window, files=[dict(scores_file(add=['  "g1": {']), status=status), catalog_file(add=["| 4 | `g1` | Gemini |"]), template_file]),
            needle="does not rewrite")
    add("additions: the catalogue alone, with no template", "not merged", addition(a_new, files=[catalog_file(add=["| 4 | `g1` | Gemini |"])]),
        needle="is not lines added to")
    add("additions: the cap on the generated files is not a number", "not merged",
        addition(a_new, a_rows, a_window, env={"DRIFT_GENERATED_MAX_CHANGES": "many"}), failed=True, needle="must be a positive whole number")
    counted = addition(a_new, a_rows, a_window)
    counted["files"] = [dict(file, deletions=1, changes=file["changes"] + 1) if file["filename"] == ROUTING else file
                        for file in counted["files"]]
    add("additions: GitHub counts a line taken out of the routing document that the whole files do not show", "not merged",
        counted, needle="which the two files do not bear out")
    counted_compose = addition(a_new, a_rows, a_window)
    counted_compose["files"] = [dict(file, deletions=1, changes=file["changes"] + 1) if file["filename"] == COMPOSE else file
                                for file in counted_compose["files"]]
    add("additions: GitHub counts a line taken out of the compose check that the whole files do not show", "not merged",
        counted_compose, needle="otherwise than by putting lines into")
    stray = list(a_base)
    stray[stray.index("  routing_strategy: simple-shuffle") + 1:stray.index("  routing_strategy: simple-shuffle") + 1] = a_block(FREE_NOTE, ok_entry)
    add("additions: an entry written in the router settings, after no entry", "not merged", addition(stray),
        needle="is written somewhere that is not right after another entry")
    added_file = addition(a_new, a_rows, a_window)
    added_file["files"] = [dict(file, status="added") if file["filename"] == COMPOSE else file for file in added_file["files"]]
    add("additions: the compose check is added rather than modified", "not merged", added_file,
        needle="otherwise than by putting lines into")
    other_heading = addition(a_new, a_rows, a_window, env={"ADDITIONS_REVIEW_HEADING": "## Autre"})
    other_heading["pr"]["body"] = "Ajouts prêts.\n\n## Autre\n\n- un modèle à lire"
    add("additions: the body asks for a reading under the heading the additions have", "not merged", other_heading,
        needle="lists what a person has to read before these models are added")
    add("additions: the same on the branch of the additions to verify", "not merged",
        addition(a_new, a_rows, a_window, branch=person_branches()[0]), needle=gone)
    add("additions: a deletion on the ready branch", "not merged",
        removals(patch, branch=additions_branch()), needle="is not lines added to")
    add("additions: a rewritten sheet value on the ready branch", "not merged",
        sheets(sheet_base, rewritten_values(1), branch=additions_branch()), needle="new entries written in")
    add("additions: entries added on the branch of the deletions", "not merged",
        addition(a_new, a_rows, a_window, branch="claude/LiteLLM-model-drift-removals"), needle="otherwise than by taking lines out")
    add("additions: entries added on the branch of the sheet corrections", "not merged",
        addition(a_new, a_rows, a_window, branch=sheet_branch()), needle="is not a rewrite of sheet values in")

    # --- the additions to verify, which nothing but a person merges ------------------------------------------
    # Each is tried as the workflow opens it, lines added, or a line of a sheet rewritten, and as the worst it
    # could be: a deletion that would merge on the deletions' branch, by the Actions bot or the App, every check
    # green, and a clean correction of sheets that would merge on the sheets' branch. Only the branch tells them
    # apart, and it must.
    rewritten = list(base)
    at = rewritten.index("      model: provider/m1")
    rewritten[at] = "      model: provider/m1-rewritten"
    rewriting = patch_between(base, rewritten)
    added = list(base)
    added[base.index("router_settings:"):base.index("router_settings:")] = entry("fresh")
    adding = patch_between(base, added)
    # What the boxes of the pull request to verify make of a model: an entry that says who verified it, or the one line that sets
    # it aside, written where its entry would have gone. Neither is more than lines added, so neither merges by itself.
    decided = list(base)
    decided[base.index("router_settings:"):base.index("router_settings:")] = [
        "  # Verified by tigerblue77 on 2026-11-30: gemini/fresh.", *entry("fresh")]
    decided_aside = list(base)
    decided_aside[base.index("router_settings:"):base.index("router_settings:")] = [
        "  # drift-ignore: gemini/fresh -- set aside by tigerblue77 on 2026-11-30"]
    kept_patch = patch_between(base, decided)
    aside_patch = patch_between(base, decided_aside)
    for branch in person_branches():
        tag = "additions on %s: " % branch
        add(tag + "a model a person kept, as the workflow opens it", "not merged",
            removals(kept_patch, branch=branch, files=[file_of(additions=counts(kept_patch)[0], deletions=0, patch=kept_patch)]),
            needle=gone)
        add(tag + "a model a person kept, opened by the App", "not merged",
            by_app(branch=branch, files=[file_of(additions=counts(kept_patch)[0], deletions=0, patch=kept_patch)]), needle=gone)
        add(tag + "a model a person set aside, as the workflow opens it", "not merged",
            removals(aside_patch, branch=branch, files=[file_of(additions=counts(aside_patch)[0], deletions=0, patch=aside_patch)]),
            needle=gone)
        add(tag + "a model a person set aside, opened by the App", "not merged",
            by_app(branch=branch, files=[file_of(additions=counts(aside_patch)[0], deletions=0, patch=aside_patch)]), needle=gone)
        add(tag + "a line rewritten", "not merged",
            removals(rewriting, branch=branch, files=[file_of(additions=1, deletions=1, patch=rewriting)]),
            needle=gone)
        add(tag + "a line rewritten, opened by the App", "not merged",
            by_app(branch=branch, files=[file_of(additions=1, deletions=1, patch=rewriting)]), needle=gone)
        add(tag + "a sheet value rewritten, which would merge on the sheets' branch", "not merged",
            sheets(sheet_base, rewritten_values(1), branch=branch), needle=gone)
        add(tag + "a sheet value rewritten, opened by the App", "not merged",
            sheets_by_app(sheet_base, rewritten_values(1), branch=branch), needle=gone)
        add(tag + "entries added, as the workflow opens it", "not merged",
            removals(adding, branch=branch, files=[file_of(additions=counts(adding)[0], deletions=0, patch=adding)]),
            needle=gone)
        add(tag + "entries added, opened by the App", "not merged",
            by_app(branch=branch, files=[file_of(additions=counts(adding)[0], deletions=0, patch=adding)]),
            needle=gone)
        add(tag + "a deletion that would merge on the deletions' branch", "not merged",
            removals(patch, branch=branch), needle=gone)
        add(tag + "a deletion that would merge, opened by the App", "not merged", by_app(branch=branch), needle=gone)
        as_draft = removals(patch, branch=branch)
        as_draft["pr"]["draft"] = True
        add(tag + "a draft", "not merged", as_draft, needle=gone)
        add(tag + "the template, its catalogue and its figures, as the workflow opens them", "not merged",
            removals(adding, branch=branch, files=[
                catalog_file(add=["| 4 | `m4` | Gemini |"]), scores_file(add=['  "m4": {', '   "aa_index": 1', "  }"]),
                file_of(additions=counts(adding)[0], deletions=0, patch=adding)]), needle=gone)
        add(tag + "a deletion with the three files that would merge on the deletions' branch", "not merged",
            removals(patch, branch=branch, files=[lost, figures, with_template]), needle=gone)


    # --- the order of the cascades, which the rules write and the gate lets through when nothing but the order moved ---
    base_order = ordered_file([("m0", "Gemini"), ("m1", "Gemini"), ("m2", None), ("m3", None)])
    kept = ("m0", "m2", "m3")

    def reordering(new, texts=None, files=None, **overrides):
        """The deletion of the entry m1 with the cascade written in the order "new" ([(name, provider)]) and the head row
        written again, as the drift run opens it, unless the scenario gives other lines."""
        lines = new if isinstance(new, list) and isinstance(new[0], str) else ordered_file(
            new, head="  'pro': 'm2'", names=kept)
        return removals(patch_between(base_order, lines), files=[
            {"filename": DRIFT_FILE, "status": "modified", "additions": counts(patch_between(base_order, lines))[0],
             "deletions": counts(patch_between(base_order, lines))[1], "patch": patch_between(base_order, lines)}] if files is None else files,
            texts=texts or {"base": "\n".join(base_order), "head": "\n".join(lines)}, **overrides)

    add("order: an entry deleted and the cascade written in another order, its head row with it", "merged",
        reordering([("m2", None), ("m0", "Gemini"), ("m3", None)]))
    add("order: the same, the members under their conditions in the base's order", "merged",
        reordering([("m0", "Gemini"), ("m2", None), ("m3", None)]))
    add("order: a member that is not the base's", "not merged",
        reordering([("m2", None), ("m0", "Gemini"), ("m3", None), ("evil", None)]), needle="which the base does not hold")
    add("order: a member under another condition than the base's", "not merged",
        reordering([("m2", "Gemini"), ("m0", "Gemini"), ("m3", None)]), needle="which the base does not hold")
    add("order: a member written twice", "not merged",
        reordering([("m2", None), ("m0", "Gemini"), ("m2", None), ("m3", None)]), needle="twice")
    # Outside the time ladder a cascade is held to its own members, one cascade at a time: the miniature's cascade and table
    # are then those of "Auto-Code".
    outside = lambda lines: [line.replace("    - Auto-Pro:", "    - Auto-Code:").replace("### `Auto-Pro`", "### `Auto-Code`")
                             for line in lines]
    code_base = outside(base_order)

    def code_reordering(new):
        lines = outside(ordered_file(new, head="  'pro': 'm2'", names=kept))
        moved = patch_between(code_base, lines)
        return removals(moved, files=[{"filename": DRIFT_FILE, "status": "modified", "additions": counts(moved)[0],
                                       "deletions": counts(moved)[1], "patch": moved}],
                        texts={"base": "\n".join(code_base), "head": "\n".join(lines)})

    add("order, outside the ladder: an entry deleted and the cascade written in another order", "merged",
        code_reordering([("m2", None), ("m0", "Gemini"), ("m3", None)]))
    add("order, outside the ladder: a member under another condition than the base's", "not merged",
        code_reordering([("m2", "Gemini"), ("m0", "Gemini"), ("m3", None)]), needle="which the base does not hold")
    add("order, outside the ladder: a member written twice", "not merged",
        code_reordering([("m2", None), ("m0", "Gemini"), ("m2", None), ("m3", None)]), needle="twice")
    add("order: a line in the cascade that is no member", "not merged",
        reordering(ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm2'", names=kept,
                                extra=["        # evil: true"])), needle="no member and no condition")
    add("order: a cascade not written the way the generator writes it", "not merged",
        reordering(ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm2'", names=kept)
                   + []) if False else reordering([("m2", None), ("m0", "Gemini"), ("m3", None)],
                   texts={"base": "\n".join(base_order), "head": "\n".join(ordered_file(
                       [("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm2'", names=kept)).replace(
                           "        - m2\n", "{% if has.Groq %}\n{% endif %}\n        - m2\n")}),
        needle="not written the way the generator writes it")
    add("order: the head row names something that is no entry", "not merged",
        reordering(ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'zzz'", names=kept)),
        needle="is no entry of the file")
    add("order: the head row tests a provider the template does not declare", "not merged",
        reordering(ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm0' if has.Zzz else 'm2'", names=kept)),
        needle="does not declare")
    add("order: a line of the head table that is no row of the base's changed", "not merged",
        reordering(ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm2'", names=kept)[:5]
                   + ["  'evil': 'm2'"] + ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm2'", names=kept)[5:]),
        needle="a line is added")
    add("order: a cascade slot deleted and the entry kept, with the order moved", "not merged",
        reordering(ordered_file([("m2", None), ("m0", "Gemini")], head="  'pro': 'm2'", names=("m0", "m1", "m2"))),
        needle="is deleted but the entry it names is not")
    add("order: nothing deleted but the order moved, on the deletions' branch", "not merged",
        reordering(ordered_file([("m2", None), ("m0", "Gemini"), ("m1", "Gemini"), ("m3", None)], head="  'pro': 'm2'",
                                names=("m0", "m1", "m2", "m3"))), needle="deletes 0 entries")
    add("order: a router's cascade dropped", "not merged",
        reordering([line for line in ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm2'", names=kept)
                    if "Auto-Pro" not in line]), needle="are not the base's")
    # The routing document, whose rows follow the order.
    routing_base, routing_new = routing_in(["m0", "m1", "m2", "m3"]), routing_in(["m2", "m0", "m3"])
    rows_file = {"filename": ROUTING_NAME, "status": "modified", "additions": 5, "deletions": 4, "changes": 9,
                 "patch": patch_between(routing_base, routing_new)}
    lines_new = ordered_file([("m2", None), ("m0", "Gemini"), ("m3", None)], head="  'pro': 'm2'", names=kept)

    def with_routing(new_rows, name, expected, needle=None):
        texts = {"byPath": {DRIFT_FILE: {"base": "\n".join(base_order), "head": "\n".join(lines_new)},
                            ROUTING_NAME: {"base": "\n".join(routing_base), "head": "\n".join(new_rows)}}}
        add(name, expected, reordering(lines_new, texts=texts, files=[
            rows_file, {"filename": DRIFT_FILE, "status": "modified", "additions": 5, "deletions": 9,
                        "patch": patch_between(base_order, lines_new)}]), needle=needle)

    with_routing(routing_new, "order, rows: the rows of the routing document in the new order, the entry deleted gone", "merged")
    with_routing([line.replace("`m3` | défaut du fournisseur", "`m3` | autre texte") for line in routing_new],
                 "order, rows: a row changed beside its rank", "not merged", "is not the base's but for its rank")
    with_routing([line.replace("| 10,0 | indice AA 10,0 |", "| 12,5 | indice AA 12,5, 3,0 s |") if line.startswith("| ") else line for line in routing_new],
                 "order, rows: the figures and the reason of the rows rewritten by a refresh of the figures", "merged")
    with_routing([line.replace("`m3` | défaut du fournisseur | 10,0", "`m3` | défaut du fournisseur | 12,5") for line in routing_new],
                 "order, rows: the figure of one row rewritten", "merged")
    with_routing(routing_new + ["| 5 | `m9` | défaut du fournisseur |"][:0] + [], "order, rows: the table loses no row it should keep", "merged")
    with_routing([line for line in routing_new if "m3" not in line], "order, rows: a row of an entry that stays taken out",
                 "not merged", "more than the lines of the entries it deletes")
    with_routing(routing_new[:6] + [routing_new[6], routing_new[7], routing_new[7]] + routing_new[9:],
                 "order, rows: a row written twice", "not merged", "twice")
    with_routing([line.replace("### `Auto-Pro`", "### `Auto-Flash`") for line in routing_new],
                 "order, rows: a table that is another router's", "not merged", "are not the base's")
    code_new = outside(lines_new)

    def with_code_routing(new_rows, name, expected, needle=None):
        texts = {"byPath": {DRIFT_FILE: {"base": "\n".join(code_base), "head": "\n".join(code_new)},
                            ROUTING_NAME: {"base": "\n".join(outside(routing_base)), "head": "\n".join(outside(new_rows))}}}
        add(name, expected, removals(patch_between(code_base, code_new), texts=texts, files=[
            rows_file, {"filename": DRIFT_FILE, "status": "modified", "additions": 5, "deletions": 9,
                        "patch": patch_between(code_base, code_new)}]), needle=needle)

    with_code_routing(routing_new, "order, rows, outside the ladder: the rows in the new order, the entry deleted gone", "merged")
    with_code_routing([line.replace("`m3` | défaut du fournisseur", "`m3` | autre texte") for line in routing_new],
                      "order, rows, outside the ladder: a row changed beside its rank", "not merged", "is not the base's but for its rank")
    with_code_routing(routing_new[:6] + [routing_new[6], routing_new[7], routing_new[7]] + routing_new[9:],
                      "order, rows, outside the ladder: a row written twice", "not merged", "twice")
    with_routing([line.replace("| 1 (tête) |", "| premier |") for line in routing_new],
                 "order, rows: a rank that is no rank", "not merged", "is no rank")
    # The sheet corrections, whose template may be written in another order too.
    sheeted_order = sheeted(base_order)
    sheet_new = list(sheeted(ordered_file([("m2", None), ("m0", "Gemini"), ("m1", "Gemini"), ("m3", None)],
                                          head="  'pro': 'm2'")))
    sheet_new[sheet_new.index("      max_input_tokens: 131072")] = "      max_input_tokens: 262144"
    add("order, sheets: a sheet value rewritten and the cascade written in another order", "merged",
        sheets(sheeted_order, sheet_new))
    lost_member = list(sheet_new)
    lost_member.remove("        - m3")
    # The links the daily relinking writes into the router contracts ride in the pull request of the sheets.
    contracts_name = ".github/LiteLLM_router_contracts.yaml"
    links_base = ["# The contracts.", "speech:", "  # No entry is linked yet.", "", "placements:", "", "models:", "  m1:", "    slug: m1",
                  "    level: high", "  m2:",
                  '    no_record: "A router that picks a model per request: no Artificial Analysis record describes it"', ""]
    link_row = ["  m3:", '    no_record: "Linked by the daily relinking on 2026-12-02: no Artificial Analysis record is matched yet"',
                '    lmarena: "Some Model"',
                '    tools: {support: "unknown", source: "not read: the entry was linked by the daily relinking, which reads no tool support"}']

    def with_link(*lines_in):
        """The contracts with the lines "lines_in" put after the index each names: a pair (after, lines)."""
        out = list(links_base)
        for after, lines in sorted(lines_in, reverse=True):
            out[after + 1:after + 1] = lines
        return out

    def linked_sheets(template_new, contracts_head, base_template=None, base_contracts=None, **overrides):
        base_template = sheeted_order if base_template is None else base_template
        base_contracts = links_base if base_contracts is None else base_contracts
        files = [file_between(DRIFT_FILE, base_template, template_new), file_between(contracts_name, base_contracts, contracts_head)]
        texts = {"byPath": {DRIFT_FILE: {"base": "\n".join(base_template), "head": "\n".join(template_new)},
                            contracts_name: {"base": "\n".join(base_contracts), "head": "\n".join(contracts_head)}}}
        return sheets(base_template, template_new, files=files, texts=texts, **overrides)

    one_link = with_link((7, ['    lmarena: "Some Model (High)"']))
    order_only = list(sheet_new)
    order_only[order_only.index("      max_input_tokens: 262144")] = "      max_input_tokens: 131072"
    add("links, sheets: a link under a row, beside a sheet value and the order", "merged", linked_sheets(sheet_new, one_link))
    add("links, sheets: a link alone, the order moving and no sheet value", "merged", linked_sheets(order_only, one_link))
    add("links, sheets: a new row for an entry the template has, at the end of the models", "merged",
        linked_sheets(sheet_new, with_link((11, link_row))))
    add("links, sheets: a link of speech at the end of its section", "merged",
        linked_sheets(sheet_new, with_link((2, ['  m3: {id: "whisper-large-v3", kind: stt}']))))
    # A link that moves nothing (an entry a record of Artificial Analysis already ranks) leaves the template as it is: the pull request
    # holds the contracts and the two generated files, and the gate asks the template to be the same text on both sides.
    def links_only(contracts_head=one_link, template_head=None, generated=(True, True), extra=(), contracts_base=None, **overrides):
        contracts_base = links_base if contracts_base is None else contracts_base
        files = ([catalog_file(add=["| 4 | `g1` | Gemini |"])] if generated[0] else []) + (
            [scores_file(add=['  "g1": {', '   "aa_index": 1', "  }"])] if generated[1] else []) + [
            file_between(contracts_name, contracts_base, contracts_head)] + list(extra)
        texts = {"byPath": {DRIFT_FILE: {"base": "\n".join(sheeted_order), "head": "\n".join(template_head or sheeted_order)},
                            contracts_name: {"base": "\n".join(contracts_base), "head": "\n".join(contracts_head)}}}
        scenario = sheets(sheeted_order, sheeted_order, files=files, texts=texts, **overrides)
        return scenario

    add("links, sheets: links alone, the template unchanged, beside the catalogue and the figures", "merged", links_only())
    add("links, sheets: a new row alone, the template unchanged", "merged", links_only(with_link((11, link_row))))
    add("links, sheets: links alone and the template of the head is not main's", "not merged",
        links_only(template_head=sheeted_order + ["# added"]), needle="holds another text of")
    add("links, sheets: links alone with no catalogue", "not merged", links_only(generated=(False, True)),
        needle="does not rewrite")
    add("links, sheets: links alone with no figures file", "not merged", links_only(generated=(True, False)), needle="does not rewrite")
    add("links, sheets: links alone, the history beside the catalogue and the figures", "merged", with_history(links_only(), one_more))
    add("links, sheets: links alone and the history, with no catalogue", "not merged",
        with_history(links_only(generated=(False, True)), one_more), needle="does not rewrite")
    add("links, sheets: links alone, the ladder's data beside the catalogue and the figures", "merged", with_ladder(links_only()))
    add("links, sheets: links alone and the ladder's data, with no catalogue", "not merged",
        with_ladder(links_only(generated=(False, True))), needle="does not rewrite")
    add("links, sheets: links alone and the ladder's data, with no figures file", "not merged",
        with_ladder(links_only(generated=(True, False))), needle="does not rewrite")
    add("links, sheets: links alone and a day before the newest changed", "not merged",
        with_history(links_only(), history_days(("2026-11-27", {"models": 10}))), needle="before the newest, is changed or gone")
    add("links, sheets: links alone beside another file", "not merged",
        links_only(extra=[{"filename": "tasks/main.yml", "status": "modified", "additions": 1, "deletions": 0, "changes": 1, "patch": "@@ -1 +1,2 @@\n x\n+y"}]),
        needle="is not a rewrite of sheet values in")
    add("links, sheets: links alone and a line of the contracts changed", "not merged",
        links_only([line.replace("level: high", "level: low") for line in one_link]), needle="more than the links of the entries it relinks")
    add("links, sheets: the catalogue and the figures alone, with no contracts", "not merged",
        sheets(sheeted_order, sheeted_order, files=[catalog_file(add=["| 4 | `g1` | Gemini |"]), scores_file(add=['  "g1": {', '   "aa_index": 1', "  }"])],
               texts={"byPath": {DRIFT_FILE: {"base": "\n".join(sheeted_order), "head": "\n".join(sheeted_order)}}}),
        needle="is not a rewrite of sheet values in")
    add("links, sheets: no link and no sheet value", "not merged", sheets(sheeted_order, order_only), needle="sheet values merge themselves")
    add("links, sheets: a link in a row that says why no record describes it", "not merged",
        linked_sheets(sheet_new, with_link((10, ['    lmarena: "Some Model"']))), needle="says why no record describes it")
    add("links, sheets: a link beside another line of the contracts changed", "not merged",
        linked_sheets(sheet_new, [line.replace("level: high", "level: low") for line in one_link]), needle="more than the links of the entries it relinks")
    add("links, sheets: a line of the contracts taken out beside a link", "not merged",
        linked_sheets(sheet_new, [line for line in one_link if line != "    level: high"]), needle="more than the links of the entries it relinks")
    add("links, sheets: two links, which the step's own cap allows", "merged",
        linked_sheets(sheet_new, with_link((7, ['    lmarena: "Some Model (High)"', '    eci: "Some Model"']))))
    add("links, sheets: more links than the step's cap", "not merged",
        linked_sheets(sheet_new, with_link((7, ['    lmarena: "Some Model (High)"', '    eci: "Some Model"'])), env={"SHEETS_MAX_LINKS": "1"}),
        needle="more than 1 links")
    add("links, sheets: a cap on links that is not a number", "not merged",
        linked_sheets(sheet_new, one_link, env={"SHEETS_MAX_LINKS": "many"}), failed=True, needle="must be a positive whole number")
    add("links, sheets: GitHub counts a line taken out of the contracts that the whole files do not show", "not merged",
        dict(linked_sheets(sheet_new, one_link), files=[file_between(DRIFT_FILE, sheeted_order, sheet_new),
                                                         file_between(contracts_name, links_base, one_link, deletions=1, changes=2)]),
        needle="which the two files do not bear out")
    # A record found for an entry the relinking had linked with no record: its three lines take the place of the dated
    # "no_record" line, so the contracts lose a line beside the ones they gain.
    record = ['    slug: "some-model"', "    level: n/a",
              '    level_source: "the family has a single record with no level; the record was linked by the daily relinking"']
    relinked_base = links_base[:-1] + link_row + [""]
    relinked = links_base[:-1] + [link_row[0], '    eci: "Some Model"'] + record + link_row[2:] + [""]
    add("links, sheets: a record takes the place of the note of the relinking, beside a link and a sheet value", "merged",
        linked_sheets(sheet_new, relinked, base_contracts=relinked_base))
    add("links, sheets: a record takes the place of the note of the relinking, the template unchanged", "merged",
        links_only(relinked, contracts_base=relinked_base))
    why_not = links_base.index('    no_record: "A router that picks a model per request: no Artificial Analysis record describes it"')
    add("links, sheets: a record in place of the line that says why no record describes the entry", "not merged",
        linked_sheets(sheet_new, links_base[:why_not] + record + links_base[why_not + 1:]), needle="more than the links of the entries it relinks")
    add("links, sheets: a line of the contracts taken out with no record in its place", "not merged",
        linked_sheets(sheet_new, [line for line in relinked_base if line != link_row[1]], base_contracts=relinked_base),
        needle="otherwise than by taking lines out")
    two_links = with_link((7, ['    lmarena: "Some Model (High)"', '    eci: "Some Model"']))
    add("links, sheets: GitHub counts fewer lines put into the contracts than the whole files hold", "not merged",
        dict(linked_sheets(sheet_new, two_links), files=[file_between(DRIFT_FILE, sheeted_order, sheet_new),
                                                          file_between(contracts_name, links_base, two_links, additions=1, changes=1)]),
        needle="which the two files do not bear out")
    add("links, sheets: the contracts added rather than modified", "not merged",
        dict(linked_sheets(sheet_new, one_link), files=[file_between(DRIFT_FILE, sheeted_order, sheet_new),
                                                         file_between(contracts_name, links_base, one_link, status="added")]),
        needle="otherwise than by taking lines out")
    add("links, sheets: the contracts listed twice", "not merged",
        dict(linked_sheets(sheet_new, one_link), files=[file_between(DRIFT_FILE, sheeted_order, sheet_new),
                                                         file_between(contracts_name, links_base, one_link),
                                                         file_between(contracts_name, links_base, one_link)]),
        needle="otherwise than by taking lines out")
    add("order, sheets: a member lost with the order moved", "not merged", sheets(sheeted_order, lost_member),
        needle="loses a member")
    add("order, sheets, outside the ladder: a member lost with the order moved", "not merged",
        sheets(outside(sheeted_order), outside(lost_member)), needle="loses a member")
    # The time ladder: a member moves from one of its routers to another when its figures move, under the same conditions.
    ladder_base = sheeted(time_ladder_file([("m0", "Gemini"), ("m1", "Gemini")], [("m2", None), ("m3", None)]))

    def ladder_sheet(pro, flash, routers=("Auto-Pro", "Auto-Flash")):
        new = list(sheeted(time_ladder_file(pro, flash, routers)))
        new[new.index("      max_input_tokens: 131072")] = "      max_input_tokens: 262144"
        return new

    add("order, sheets: members moved from one router of the ladder to the other, beside a sheet value", "merged",
        sheets(ladder_base, ladder_sheet([("m0", "Gemini"), ("m2", None)], [("m3", None), ("m1", "Gemini")])))
    add("order, sheets: a member moved in the ladder under other conditions", "not merged",
        sheets(ladder_base, ladder_sheet([("m0", "Gemini")], [("m2", None), ("m3", None), ("m1", None)])),
        needle="does not hold under those conditions")
    add("order, sheets: a member written in two routers of the ladder", "not merged",
        sheets(ladder_base, ladder_sheet([("m0", "Gemini"), ("m1", "Gemini")], [("m2", None), ("m3", None), ("m1", "Gemini")])),
        needle="twice")
    add("order, sheets: a member lost from the ladder", "not merged",
        sheets(ladder_base, ladder_sheet([("m0", "Gemini")], [("m2", None), ("m3", None)])), needle="loses a member")
    # The private twins are a ladder of their own: a member moves among them as among the public routers, never across.
    twins = ("Auto-Pro-private", "Auto-Flash-private")
    twin_base = sheeted(time_ladder_file([("m0", "Gemini"), ("m1", "Gemini")], [("m2", None), ("m3", None)], twins))
    add("order, sheets: members moved from one private twin of the ladder to the other, beside a sheet value", "merged",
        sheets(twin_base, ladder_sheet([("m0", "Gemini"), ("m2", None)], [("m3", None), ("m1", "Gemini")], twins)))
    add("order, sheets: a member written in two private twins of the ladder", "not merged",
        sheets(twin_base, ladder_sheet([("m0", "Gemini"), ("m1", "Gemini")], [("m2", None), ("m3", None), ("m1", "Gemini")], twins)),
        needle="twice")
    across = ("Auto-Pro", "Auto-Flash-private")
    across_base = sheeted(time_ladder_file([("m0", "Gemini"), ("m1", "Gemini")], [("m2", None), ("m3", None)], across))
    add("order, sheets: a member moved from a public router to a private twin", "not merged",
        sheets(across_base, ladder_sheet([("m0", "Gemini")], [("m2", None), ("m3", None), ("m1", "Gemini")], across)),
        needle="loses a member")
    other_value = list(sheet_new)
    other_value[other_value.index("      model: provider/m1")] = "      model: provider/evil"
    add("order, sheets: another line changed beside the order", "not merged", sheets(sheeted_order, other_value),
        needle="is changed and is not a sheet line")

    add("deletion: the cap on entries is 1 and one entry goes", "merged",
        removals(patch, env={"REMOVALS_MAX_ENTRIES": "1"}))
    add("deletion: two entries go under a cap of 1", "not merged",
        removals(deletion(base, whole | set(block_of(base, "m2")))[0], env={"REMOVALS_MAX_ENTRIES": "1"}),
        needle="only 1 to")
    return out


# ---------------------------------------------------------------------------------------------------
# Running
# ---------------------------------------------------------------------------------------------------

def load_step():
    """The script and the environment of the merge step, after checking the wiring around it that the
    scenarios cannot play: the commit it reads, and the output that starts the second job."""
    workflow = step_files.load(WORKFLOW)
    job = workflow["jobs"]["merge"]
    steps = [step for step in job["steps"] if step.get("id") == "merge"]
    if len(steps) != 1:
        raise SystemExit("%s: expected exactly one step with id 'merge' in job 'merge', found %d."
                         % (WORKFLOW.relative_to(ROOT), len(steps)))
    step = steps[0]
    wiring = [
        (step.get("env", {}).get("HEAD_SHA"), "${{ github.event.workflow_run.head_sha }}",
         "the step's HEAD_SHA, which the harness would otherwise supply itself"),
        (job.get("outputs", {}).get("merged"), "${{ steps.merge.outputs.merged }}",
         "the job's output 'merged', which starts the job that checks main"),
        (workflow["jobs"]["recheck-main"].get("needs"), "merge", "the job that checks main afterwards needing 'merge'"),
        (workflow["jobs"]["recheck-main"].get("if"), "needs.merge.outputs.merged == 'true'",
         "the condition on which the job that checks main runs"),
        (step.get("env", {}).get("MODEL_DRIFT_APP_SLUG"), "${{ vars.MODEL_DRIFT_APP_SLUG }}",
         "the step's MODEL_DRIFT_APP_SLUG, which the scenarios would otherwise supply themselves"),
    ]
    for got, want, what in wiring:
        if got != want:
            raise SystemExit("%s: %s is %r, expected %r." % (WORKFLOW.relative_to(ROOT), what, got, want))
    env = {key: str(value) for key, value in (step.get("env") or {}).items() if "${{" not in str(value)}
    return step["with"]["script"], env


def play(script, env, cases):
    if shutil.which("node") is None:
        raise SystemExit("node is not on the PATH: this check runs the step's script with it.")
    ruleset = json.loads(RULESET.read_text(encoding="utf-8"))
    payload = {"script": script, "env": env, "ruleset": ruleset, "head_sha": HEAD_SHA, "merge_base": MERGE_BASE,
               "drift_file": DRIFT_FILE,
               "ruleset_path": RULESET.relative_to(ROOT).as_posix(),
               "scenarios": [case[2] for case in cases]}
    done = subprocess.run(["node", "-e", HARNESS], input=json.dumps(payload), capture_output=True,
                          text=True, timeout=300, check=False)
    if done.returncode != 0:
        raise SystemExit("node failed:\n%s" % (done.stderr or done.stdout)[-1500:])
    results = json.loads(done.stdout)
    if len(results) != len(cases):
        raise SystemExit("node answered %d scenario(s) out of %d." % (len(results), len(cases)))
    return results


def judge(cases, results):
    """[(name, what went wrong)] for the scenarios whose outcome is not the expected one."""
    wrong = []
    for (name, expected, _scenario, failed, needle), got in zip(cases, results):
        said = " | ".join(got["notices"] + ([got["failed"]] if got["failed"] else []))
        if got["crashed"]:
            first = got["crashed"].splitlines()[0]
            if got["crashed"].startswith("Error: unexpected "):
                wrong.append((name, "the step asked the made-up GitHub for something else than it should: %s" % first))
            else:
                wrong.append((name, "the script threw: %s" % first))
        elif got["result"] != expected:
            wrong.append((name, "%s instead of %s (%s)" % (got["result"], expected, said[:300] or "no notice")))
        elif failed and not got["failed"]:
            wrong.append((name, "it should have failed the run loudly and did not"))
        elif got["failed"] and not failed:
            wrong.append((name, "it failed the run, which it should not have: %s" % got["failed"][:200]))
        elif needle and needle not in said:
            wrong.append((name, "refused for another reason than the one it is about: %s" % (said[:300] or "no notice")))
    return wrong


# ---------------------------------------------------------------------------------------------------
# The real model list: every model deleted alone, as the drift run deletes it, and read as the gate reads it.
# ---------------------------------------------------------------------------------------------------

DELETION_BEGIN, DELETION_END = "// BEGIN deletion guard", "// END deletion guard"
SHARED_GUARDS = ROOT / step_files.DIRECTORY / "drift_guards.js"

# Reads each deletion of the real template as the step reads a deletion pull request: the lines it deletes and the
# lines it takes out of the companion files, with the step's own functions. The order of the cascades is not asked
# here: "check_drift_publish_guard.py" plays the order guard, and the rows of the "head" table a deletion writes again
# cost the drift run a rendering for every set of provider keys. A template is sent once with, for each deletion, the
# lines it keeps, which is what the drift run's deletion makes of it.
REAL_PASS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const { routingOrderProblem, companionNames, companionProblem } = require(input.shared);
const { deletionPatch, removalsPatchProblem } = new Function(input.guard + '\nreturn { deletionPatch, removalsPatchProblem };')();
const raw = input.template.match(/[^\n]*\n|[^\n]+$/g);
const baseNames = companionNames(input.template);
const out = [];
for (const each of input.deletions) {
  const lines = [];
  for (const [first, last] of each.kept) for (let at = first; at <= last; at += 1) lines.push(raw[at]);
  const head = lines.join('');
  const problems = [];
  const patch = deletionPatch(input.template, head);
  const shape = patch === null ? 'a line is added' : removalsPatchProblem(patch);
  if (shape) problems.push(shape);
  const kept = companionNames(head);
  const gone = new Set([...baseNames].filter((name) => !kept.has(name)));
  for (const [path, removed] of Object.entries(each.companions)) {
    if (removed.length === 0) continue;
    const before = input.companions[path];
    const taken = new Set(removed);
    let after = before.split('\n').filter((line, index) => !taken.has(index)).join('\n');
    if (path === input.routing) {
      const rows = routingOrderProblem(before, after, true);
      if (rows.problem) { problems.push(`${path}: ${rows.problem}`); continue; }
      after = rows.rebuilt;
    }
    const problem = companionProblem(path, before, after, gone, kept);
    if (problem) problems.push(`${path}: ${problem}`);
  }
  out.push(problems);
}
process.stdout.write(JSON.stringify(out));
"""


def deletion_guard(script):
    """The text between the markers of the deletion guard in the step's script."""
    if script.count(DELETION_BEGIN) != 1 or script.count(DELETION_END) != 1:
        raise SystemExit("the step's script must hold the markers %r and %r once each" % (DELETION_BEGIN, DELETION_END))
    return script[script.index(DELETION_BEGIN):script.index(DELETION_END)]


def real_deletions(env):
    """The real template, its companion files, and [(what is deleted, kept line ranges, {companion path: [line index
    taken]})] of every model of it deleted alone, the way the drift run deletes one: the
    models it refuses to delete alone (a cascade it would empty, a block of Jinja it would break) are left out, since
    it never opens their pull request. The template is read as the drift check reads it for the same pass, without the
    rendering for every set of provider keys, which takes minutes: the rows of the "head" table are not written again,
    and a cascade only some sets of keys would empty is not told, neither of which changes the lines a deletion takes.
    Needs PyYAML and Jinja2, as the drift check does."""
    import check_LiteLLM_model_drift as drift  # noqa: E402  (its imports are this pass's alone)
    for kind, variable in (("routing", "DRIFT_ROUTING_FILE"), ("contracts", "DRIFT_CONTRACTS_FILE"),
                           ("compose", "DRIFT_COMPOSE_FILE")):
        if env.get(variable) != drift.COMPANION_PATHS[kind]:
            raise SystemExit("%s: the step reads %s as %r and the drift run writes %r" % (
                WORKFLOW.relative_to(ROOT), variable, env.get(variable), drift.COMPANION_PATHS[kind]))
    text = (ROOT / DRIFT_FILE).read_bytes().decode("utf-8")
    template, problems = drift.read_template(text)
    if template is None:
        raise SystemExit("%s cannot be read: %s" % (DRIFT_FILE, problems[0]))
    layout, why = drift.read_layout(text, template, for_deletion=False)
    if layout is None:
        raise SystemExit("%s cannot be located for a deletion: %s" % (DRIFT_FILE, why))
    raw = layout["raw"]
    # Node cuts the template at its line feeds alone, and the drift run at every line break Python knows.
    if raw != re.findall(r"[^\n]*\n|[^\n]+$", text):
        raise SystemExit("%s holds a line break other than a line feed, which this pass does not read" % DRIFT_FILE)
    unset = dict(layout, keysets=[])
    names = drift.entry_header_names(text)
    bodies = {path: (ROOT / path).read_bytes().decode("utf-8") for path in drift.COMPANION_PATHS.values()}
    out = []
    for key in sorted(each for each in layout["by_key"] if each):
        if drift.static_refusals(unset, {key}):
            continue
        marks = drift.plan_lines(layout, {key})[0]
        if drift.jinja_refusal(layout, marks):
            continue
        new_text, kept = drift.finished(layout, marks)
        if new_text != "".join(raw[number] for number in kept):
            raise SystemExit("deleting %s: the text left is not the template's lines kept" % (key,))
        ranges = []
        for number in kept:
            if ranges and ranges[-1][1] == number - 1:
                ranges[-1][1] = number
            else:
                ranges.append([number, number])
        gone = names - drift.entry_header_names(new_text)
        companions = {path: sorted(drift.companion_taken(kind, bodies[path], names, gone)[0]) if gone else []
                      for kind, path in drift.COMPANION_PATHS.items()}
        label = "%s (%s)" % (", ".join(sorted({str(entry["name"]) for entry in layout["by_key"][key]})),
                             drift.litellm_id(*key)[0])
        out.append((label, ranges, companions))
    return text, bodies, out


def real_problems(script, env):
    """["deleting <entries> (<id>): why the step would refuse it"] over the real template, and how many deletions
    were read."""
    if shutil.which("node") is None:
        raise SystemExit("node is not on the PATH: this check runs the step's script with it.")
    text, bodies, deletions = real_deletions(env)
    payload = {"shared": str(SHARED_GUARDS), "guard": deletion_guard(script), "template": text, "companions": bodies,
               "routing": env["DRIFT_ROUTING_FILE"],
               "deletions": [{"kept": ranges, "companions": companions} for _label, ranges, companions in deletions]}
    done = subprocess.run(["node", "-e", REAL_PASS], input=json.dumps(payload), capture_output=True, text=True,
                          timeout=600, check=False)
    if done.returncode != 0:
        raise SystemExit("node failed:\n%s" % (done.stderr or done.stdout)[-1500:])
    results = json.loads(done.stdout)
    if len(results) != len(deletions):
        raise SystemExit("node answered %d deletion(s) out of %d." % (len(results), len(deletions)))
    return ["deleting %s: %s" % (label, problem)
            for (label, _ranges, _companions), found in zip(deletions, results) for problem in found], \
        len(deletions)


# One entry per guard: (what it is, [(text in the step's script, what it is replaced with)], and
# optionally {step environment variable: another value}). Every text must occur once in the script and
# every variable must exist, which is how a guard that moved is noticed here. A guard that another one
# makes redundant is not listed, since breaking it alone proves nothing: the missing patch, for one,
# would throw further down; and inside removalsPatchProblem, the checks that the patch the step makes
# of the two whole files cannot reach (a line added, a run of cascade slots mixed with something else)
# are backstops for a patch it does not make today.
MUTATIONS = [
    ("a commented-out entry is replaced only under a comment certainly its own", [
        ("  if (prose.includes('drift-ignore') || prose.includes('====')) return null;\n", "")]),
    ("a comment that speaks of another entry is not replaced", [
        ("return (prose.match(/[A-Za-z0-9_.-]+/g) ?? []).some((word) => others.has(word.replace(/^\\.+|\\.+$/g, ''))) ? null : first;",
         "return first;")]),
    ("a replaced entry is commented out line for line", [("if (block.some((each, offset) => after[index + 1 + offset] !== each)) return", "if (false) return")]),
    ("the note of a replaced paid model cites its provider's page", [
        ("if (!found || found[paid ? 3 : 2] !== ADD_REPLACEMENT_CATALOGUES[prefix]) return null;", "if (!found) return null;")]),
    ("a replaced entry names a new one", [("if (entry === undefined || !entry.chat) return", "if (entry === undefined) continue;\n    if (false) return")]),
    ("a new model is called the way the one it replaces is", [("|| entry.credential !== anchored.litellm_credential_name ||", "||")]),
    ("a higher price needs a person's note", [("if (higher && entry.kept === null) return", "if (false) return")]),
    ("a replacing note names exactly what is commented out", [("if (entry.paidNote !== null && JSON.stringify(", "if (false && JSON.stringify(")]),
    ("a paid replacement says it is paid", [("if (taken.length > 0 && entry.paidNote === null", "if (false && entry.paidNote === null")]),
    ("a replacing note cites its provider's page", [("if (replacing && (!ADD_PAID_PREFIXES.includes(prefix) ||", "if (false && (")]),
    ("a new entry carries the settings the others share", [("if (after[cursor] !== lead + wanted.slice(2)) return", "if (false) return")]),
    ("the slot of a replaced member is gone", [("replacedNames.has(line.slice(10))) gone.add(index);", "false) gone.add(index);")]),
    ("only a replaced member may leave a cascade", [
        ("adds ? addReplacedNames(baseTemplate, headTemplate) : new Set()", "new Set()")]),
    ("the rows of a replaced entry leave the two files", [
        ("const before = addWithoutReplaced(path, baseText, found).split('\\n');", "const before = baseText.split('\\n');")]),
    ("a file a deletion takes lines out of is not read against the entries the template lost", [
        ("const problem = companionProblem(each.filename,", "const problem = null && companionProblem(each.filename,")]),
    ("a file a deletion takes lines out of may gain lines", [("each.additions === 0 &&", "")]),
    ("a file a deletion takes lines out of may be added", [("each.status === 'modified' &&", "")]),
    ("a file a deletion takes lines out of may be listed twice", [
        ("new Set(companions.map((each) => each.filename)).size !== companions.length", "false")]),
    ("the sheet corrections may take rows out of the two files", [
        ("const companionPaths = removals ?", "const companionPaths = true ?")]),
    # The companion guard, a condition at a time: what it reads as a line of a deleted entry's own, and what it refuses.
    ("a deletion may take out a row that names an entry that stays", [("named.some((name) => !gone.has(name))", "false")]),
    ("a deletion may take out of the routing document a line that is no table row", [
        ("!before[index].startsWith('|') || ", "")]),
    ("a deletion may take out a table row that names no entry", [("named.length === 0 || ", "")]),
    ("a name read inside a longer id that ends with it", [
        ("if (at > 0 && /[A-Za-z0-9_.-]/.test(read[at - 1])) continue;", "")]),
    ("a name read inside a longer id that starts with it", [("/[A-Za-z0-9_-]/.test(read[end]) || ", "")]),
    ("a name read before a full stop inside an id", [
        ("('.:'.includes(read[end]) && /[A-Za-z0-9]/.test(read[end + 1] ?? ''))", "false")]),
    ("a name at the end of a clause not read", [
        ("('.:'.includes(read[end]) && /[A-Za-z0-9]/.test(read[end + 1] ?? ''))", "'.:'.includes(read[end])")]),
    ("a name read inside a page address", [("(address) => ' '.repeat(address.length)", "(address) => address")]),
    ("a plain word read as a name unquoted", [("if (/^\\p{L}+$/u.test(name)) {", "if (false) {")]),
    ("a plain word not read as a name quoted", [
        ("if (at > 0 && '\"\\'`'.includes(read[at - 1]) && end < read.length && '\"\\'`'.includes(read[end])) return true;",
         "")]),
    ("a deletion may take out a line of an entry the template keeps", [
        ("if (!gone.has(unit.subject)) return", "if (false) return")]),
    ("a deletion may take the lines of an entry out cut short", [
        ("if (!removed.has(each)) return `the lines of", "if (false) return `the lines of")]),
    ("a deletion may take the key of a router of placements out without the lines under it", [
        ("if (!removed.has(each)) return `the router of", "if (false) return `the router of")]),
    ("a deletion may take out the key of a router of placements that holds no item", [
        ("if (last === index) return `the router of", "if (false) return `the router of")]),
    ("a deletion may take out a line that is no line of a deleted entry's own", [
        ("return `${quoted(index)} is no line of a deleted entry's own: ${before[index].slice(0, 120)}`;", "continue;")]),
    ("a deletion may leave a list with no item", [
        ("!removed.has(parent) && items.every((unit) => removed.has(unit.first))", "false")]),
    ("a deletion may leave the placements with no router", [
        ("[...read.routers].every((index) => removed.has(index))", "false")]),
    ("a mapping read outside the models and the speech section", [("['models', 'speech'].includes(section)", "true")]),
    ("an item read outside the routers and the placements", [("['routers', 'placements'].includes(section)", "true")]),
    ("a declaration read before its table", [("const open = lines.indexOf(opening);", "const open = 0;")]),
    ("the rows of LITELLM_WINDOW_UNPUBLISHED not read",
     [("['LITELLM_CALLED_BY_NAME = {', 'LITELLM_WINDOW_UNPUBLISHED = {']", "['LITELLM_CALLED_BY_NAME = {']")]),
    ("a declaration read after its table", [("lines.indexOf('}', open + 1)", "lines.length")]),
    ("the lines under a mapping not held to it", [
        ("lines[last + 1].startsWith('    ')) last += 1;", "lines[last + 1].startsWith('      ')) last += 1;")]),
    ("the lines under an item not held to it", [("companionIndent(lines[last + 1]) > dash) last += 1;", "false) last += 1;")]),
    ("the lines under a declaration not held to it", [
        ("companionIndent(lines[last + 1]) > 4) last += 1;", "false) last += 1;")]),
    ("the shape of the deleted lines is not asked", [
        ("const shape = removalsPatchProblem(patch);", "const shape = null;")]),
    ("a head behind the default branch passes", [("comparison.behind_by !== 0", "false")]),
    ("the head is compared the wrong way round with the default branch", [
        ("basehead: `${defaultBranch}...${headSha}`", "basehead: `${headSha}...${defaultBranch}`")]),
    ("a line added to the file passes", [
        ("(!ordered.moved && (file.additions !== 0 || deleted.length !== file.deletions))", "false"),
        ("return at === after.length ? rows.join('\\n') : null;", "return rows.join('\\n');")]),
    ("GitHub's count of deleted lines is not compared", [("|| deleted.length !== file.deletions", "")]),
    ("a patch with no model entry passes", [("entries === 0 ||", "")]),
    ("a line at the indentation of a setting is part of an entry", [
        ("const INSIDE = /^ {4,}(?![{][%#{])\\S/;", "const INSIDE = /^ {2,}(?![{][%#{])\\S/;")]),
    ("a line of Jinja under an entry is part of it", [("const INSIDE = /^ {4,}(?![{][%#{])\\S/;", "const INSIDE = /^ {4,}\\S/;")]),
    ("a commented-out entry is not counted as an entry", [("(?:#\\s*)?", "")]),
    ("the cap on entries is not applied", [
        ("!(entries <= maxEntries)", "false"),
        ("!Number.isInteger(maxEntries) ||", ""), ]),
    ("the cap on lines is not applied", [
        ("!(deleted.length <= maxLines)", "false"),
        ("!Number.isInteger(maxLines) ||", "")]),
    ("a cap that is not a number is a cap that never trips", [
        ("!(entries <= maxEntries)", "entries > maxEntries"),
        ("!(deleted.length <= maxLines)", "deleted.length > maxLines"),
        ("!Number.isInteger(maxEntries) ||", ""), ("!Number.isInteger(maxLines) ||", "")]),
    ("a second file passes", [("others.length !== 1 ||", "")]),
    ("another file passes", [("file.filename !== process.env.DRIFT_FILE ||", "")]),
    ("a second entry for a generated file passes", [("same.length > 1 ||", "")]),
    ("a generated file that is added, removed or renamed passes", [("same.some((each) => each.status !== 'modified' ||", "same.some((each) => ")]),
    ("a generated file with no changed line passes", [("!(each.changes >= 1) ||", "")]),
    ("a generated file past the cap passes", [("|| !(each.changes <= maxGenerated)", "")]),
    ("a cap on the generated files that is not a number never trips", [
        ("!(each.changes <= maxGenerated)", "each.changes > maxGenerated"),
        ("!Number.isInteger(maxGenerated) ||", ""), ("|| maxGenerated < 1", "")]),
    ("the figures file is not told from another file", [
        ("const generatedNames = [process.env.DRIFT_CATALOG_FILE, process.env.DRIFT_SCORES_FILE, ",
         "const generatedNames = [process.env.DRIFT_CATALOG_FILE, ")]),
    ("the history is not told from another file", [
        ("process.env.DRIFT_HISTORY_FILE,\n    process.env.DRIFT_LADDER_FILE];", "\n    process.env.DRIFT_LADDER_FILE];")]),
    ("the history is not read", [("if (generated.some((each) => each.filename === historyName)) {", "if (false) {")]),
    ("the history is read the wrong way round", [
        ("historyProblem(await read(mergeBase, historyName), await read(headSha, historyName), new Date())",
         "historyProblem(await read(headSha, historyName), await read(mergeBase, historyName), new Date())")]),
    ("the history is required beside links alone", [("const optionalNames = [historyName, process.env.DRIFT_LADDER_FILE];",
                                                     "const optionalNames = [process.env.DRIFT_LADDER_FILE];")]),
    ("the ladder's data is required beside links alone", [("const optionalNames = [historyName, process.env.DRIFT_LADDER_FILE];",
                                                          "const optionalNames = [historyName];")]),
    ("the ladder's data is not told from another file", [
        ("const generatedNames = [process.env.DRIFT_CATALOG_FILE, process.env.DRIFT_SCORES_FILE, process.env.DRIFT_HISTORY_FILE,\n    process.env.DRIFT_LADDER_FILE];",
         "const generatedNames = [process.env.DRIFT_CATALOG_FILE, process.env.DRIFT_SCORES_FILE, process.env.DRIFT_HISTORY_FILE];")]),
    ("a renamed file passes", [("file.status !== 'modified' ||", "")]),
    ("a second commit passes", [("commits.length !== 1 ||", "")]),
    ("a person's commit passes", [("commits[0].author?.login !== 'github-actions[bot]'", "false")]),
    ("the body is not read", [(".test(pr.body ?? '')", ".test('')")]),
    ("a check that never started is excused", [
        ("if (runs.length === 0) {", "if (runs.length === 0 && context === 'sign-off') continue;\n              if (runs.length === 0) {")]),
    ("any app's check of the right name counts", [("&& run.app?.slug === 'github-actions'", "")]),
    ("a check still running passes", [("latest.status !== 'completed'", "false")]),
    ("a check that is not a success passes", [("latest.conclusion !== 'success'", "false")]),
    ("the oldest run of a check counts, not the latest", [
        ("(b.started_at ?? '').localeCompare(a.started_at ?? '')", "(a.started_at ?? '').localeCompare(b.started_at ?? '')")]),
    ("the runs of a check are not put in order", [
        (".sort((a, b) => (b.started_at ?? '').localeCompare(a.started_at ?? ''))", "")]),
    ("the merge is not pinned to the head", [("sha: headSha, merge_method", "merge_method")]),
    ("the merge is made another way", [("merge_method: 'merge'", "merge_method: 'squash'")]),
    ("the job that checks main afterwards is never told", [("core.setOutput('merged', 'true');", "")]),
    ("any bot's branch is taken for the deletions", [
        ("pr.head.ref === process.env.REMOVALS_BRANCH", "true")]),
    ("a branch that only starts like the deletions' is taken for them", [
        ("pr.head.ref === process.env.REMOVALS_BRANCH", "pr.head.ref.startsWith('claude/LiteLLM-model-')")]),
    ("any bot's branch is taken for the sheet corrections", [
        ("pr.head.ref === process.env.SHEETS_BRANCH", "true")]),
    ("a branch that only starts like the sheet corrections' is taken for them", [
        ("pr.head.ref === process.env.SHEETS_BRANCH", "pr.head.ref.startsWith('claude/LiteLLM-model-')")]),
    ("a draft passes", [("|| pr.draft", "")]),
    ("a person's pull request is taken for the deletions", [
        ("const removals = driftAuthors.includes(pr.user.login) &&", "const removals =")]),
    ("a person's pull request is taken for the sheet corrections", [
        ("const sheets = driftAuthors.includes(pr.user.login) &&", "const sheets =")]),
    ("any bot's pull request is taken for the deletions", [
        ("const removals = driftAuthors.includes(pr.user.login)", "const removals = pr.user.login.endsWith('[bot]')")]),
    ("any bot's pull request is taken for the sheet corrections", [
        ("const sheets = driftAuthors.includes(pr.user.login)", "const sheets = pr.user.login.endsWith('[bot]')")]),
    ("the Actions bot's pull request is taken for the deletions and the sheets only with the App's slug set", [
        ("const driftAuthors = ['github-actions[bot]'];", "const driftAuthors = [];")]),
    ("a person whose name starts with the App's slug is taken for its bot, for the deletions", [
        ("const removals = driftAuthors.includes(pr.user.login)",
         "const removals = driftAuthors.some((name) => pr.user.login.startsWith(name.replace('[bot]', '')))")]),
    ("a person whose name starts with the App's slug is taken for its bot, for the sheet corrections", [
        ("const sheets = driftAuthors.includes(pr.user.login)",
         "const sheets = driftAuthors.some((name) => pr.user.login.startsWith(name.replace('[bot]', '')))")]),
    ("the App's bot is taken for the drift pull requests whatever the slug variable says", [
        ("if (/^[a-z0-9-]+$/.test(appSlug)) driftAuthors.push(`${appSlug}[bot]`);",
         "driftAuthors.push(`${appSlug}[bot]`);")]),
    ("a person of the slug's name is taken for the App's bot", [
        ("driftAuthors.push(`${appSlug}[bot]`)", "driftAuthors.push(appSlug)")]),
    ("a slug variable that is not set names a bot of the name 'undefined'", [
        ("process.env.MODEL_DRIFT_APP_SLUG ?? ''", "process.env.MODEL_DRIFT_APP_SLUG")]),
    ("the slug pattern is not anchored at its start", [("/^[a-z0-9-]+$/", "/[a-z0-9-]+$/")]),
    ("the slug pattern is not anchored at its end", [("/^[a-z0-9-]+$/", "/^[a-z0-9-]+/")]),
    ("the slug pattern accepts an empty slug", [("/^[a-z0-9-]+$/", "/^[a-z0-9-]*$/")]),
    ("the slug pattern accepts capitals", [("/^[a-z0-9-]+$/", "/^[a-zA-Z0-9-]+$/")]),
    ("the slug pattern accepts any word character", [("/^[a-z0-9-]+$/", "/^[\\w-]+$/")]),
    ("the slug pattern accepts a dot", [("/^[a-z0-9-]+$/", "/^[a-z0-9.-]+$/")]),
    ("the slug pattern accepts a space", [("/^[a-z0-9-]+$/", "/^[a-z0-9 -]+$/")]),
    ("a fork's pull request is taken for this repository's", [
        ("pr.head.repo?.full_name === `${owner}/${repo}`);", "true);")]),
    ("a pull request against another branch is taken", [("pr.base.ref === defaultBranch &&", "")]),
    ("a closed pull request is taken", [("pr.state === 'open' &&", "")]),
    ("a pull request that moved since the checks is taken", [("pr.head.sha === headSha &&", "")]),
    ("two pull requests at one commit are not told apart", [("candidates.length !== 1", "candidates.length === 0")]),
    ("a Dependabot commit with no update-type passes", [("updateTypes.length === 0", "false")]),
    ("a commit by a person on a Dependabot branch passes", [("author !== 'dependabot[bot]' ||", "")]),
    ("a ruleset with no check passes", [("required.length === 0", "false")]),
    ("a ruleset with two rules of required checks passes", [("rules.length !== 1", "rules.length === 0")]),
    # the sheet corrections
    ("the sheet corrections are not read in the two whole files", [
        ("const problem = sheetProblem(baseTemplate, ordered.rebuilt);",
         "const problem = null;")]),
    ("the head of the sheet corrections is read as main is", [
        ("const headTemplate = await read(headSha);", "const headTemplate = await read(mergeBase);")]),
    ("GitHub's count of lines put in is not compared with the patch", [("|| put !== file.additions)", ")")]),
    ("the lines put in are counted over every file of the pull request, not the template's", [
        ("put !== file.additions", "put !== files.reduce((sum, each) => sum + each.additions, 0)")]),
    ("the lines taken out are counted over every file of the pull request, not the template's", [
        ("taken !== file.deletions", "taken !== files.reduce((sum, each) => sum + each.deletions, 0)")]),
    ("GitHub's count of lines taken out is not compared with the patch", [("(taken !== file.deletions || ", "(")]),
    ("the cap on values is not applied", [
        ("!(taken <= maxValues)", "false"), ("!Number.isInteger(maxValues) ||", "")]),
    ("a cap on values that is not a number is a cap that never trips", [
        ("!(taken <= maxValues)", "taken > maxValues"), ("!Number.isInteger(maxValues) ||", "")]),
    ("the sheet guard lets a changed key pass", [("|| was[2] !== now[2] ||", "||")]),
    ("the sheet guard lets a changed indentation pass", [("was[1] !== now[1] ||", "")]),
    ("the sheet guard lets a changed spacing pass", [("|| was[3] !== now[3] ||", "||")]),
    ("the sheet guard lets a changed comment pass", [("|| was[5] !== now[5]) return", ") return")]),
    ("the sheet guard lets a changed line that is no sheet line pass", [
        ("if (!was || !now) return", "if (!was || !now) continue; if (false) return")]),
    ("the sheet guard lets a value that is no positive whole number pass", [
        ("if (!sheetValueFits(was[2], was[4]) || !sheetValueFits(now[2], now[4])) return", "if (false) return")]),
    ("the sheet guard lets a line outside a model_info pass", [
        ("if (!info || !/^\\s*model_info:\\s*(?:#.*)?$/.test(info.line)) return", "if (!info) return")]),
    ("the sheet guard lets a model_info that is no entry's pass", [
        ("if (!entry || !/^\\s*-\\s+model_name:\\s*\\S+\\s*$/.test(entry.line)) return", "if (!entry) return")]),
    # the order of the cascades and the rows of the routing document
    ("the order of the cascades is not asked", [
        ("const ordered = orderProblem(", "const ordered = { rebuilt: headTemplate, moved: false }; ((...each) => each)(")]),
    ("a moved head is read through GitHub's patch, which counts the lines moved", [
        ("const patch = deletionPatch(baseTemplate, ordered.rebuilt);", "const patch = file.patch;")]),
    ("a deletion is read through GitHub's patch when nothing moved, whose context may stop short of the line after it", [
        ("const patch = deletionPatch(baseTemplate, ordered.rebuilt);",
         "const patch = ordered.moved ? deletionPatch(baseTemplate, ordered.rebuilt) : file.patch;")]),
    ("a line added to a head put back in the base's order passes", [
        ("return at === after.length ? rows.join('\\n') : null;", "return rows.join('\\n');")]),
    ("a member the base does not hold passes", [
        ("if (under.get(member.name) !== member.conditions.join(',')) {", "if (false) {")]),
    ("a member under other conditions than the base's passes", [
        ("if (under.get(member.name) !== member.conditions.join(',')) {", "if (!under.has(member.name)) {")]),
    ("a member written twice passes", [("if (seen.has(member.name)) return", "if (false) return")]),
    ("a member lost where nothing may be deleted passes", [
        ("if (!deletions && own(head.members) - own(fresh) !== own(base.members.filter((member) => !dropped.has(member.name)))) return", "if (false) return")]),
    ("a member moved from one router of the ladder to another is refused", [
        ("const pools = orderPool(was);", "const pools = orderPool(was).map(() => null);")]),
    ("a member moved from one private twin of the ladder to another is refused", [
        ("new Set(['Auto-Pro-private', 'Auto-Flash-private', 'Auto-Flash-Lite-private']),", "new Set(),")]),
    ("a member moved from a public router to a private twin passes", [
        ("new Set(['Auto-Pro', 'Auto-Flash', 'Auto-Flash-Lite']),\n  new Set(['Auto-Pro-private',",
         "new Set(['Auto-Pro', 'Auto-Flash', 'Auto-Flash-Lite', 'Auto-Pro-private',")]),
    ("a member written in two routers of the ladder passes", [("if (ladderSeen.has(member.name)) return", "if (false) return")]),
    ("a member moved in the ladder under other conditions passes", [
        ("if (pool.get(member.name) !== member.conditions.join(',')) {", "if (false) {")]),
    ("a member lost from the ladder where nothing may be deleted passes", [
        ("return { problem: 'the ladder loses a member of its cascades' };", "void 0;")]),
    ("a cascade not written the way the generator writes it passes", [
        ("if (written.length !== canonical.length ||", "if (false &&")]),
    ("a line in a cascade that is no member and no condition passes", [
        ("return `the cascade of ${router[1]} holds a line that is no member and no condition: ${line.slice(0, 120)}`;",
         "index += 0;")]),
    ("a router that gains or loses its cascade passes", [
        ("if (was.length !== now.length || was.some((region, n) => region.router !== now[n].router)) {", "if (false) {")]),
    ("a router whose table the routing document gains or loses passes", [
        ("if (was.length !== now.length || was.some((table, n) => table.router !== now[n].router)) {", "if (false) {")]),
    ("a head row that names what is no entry passes", [("if (!names.has(term[1])) return { problem", "if (false) return { problem")]),
    ("a head row that tests a provider the template does not declare passes", [
        ("if (term[2] !== undefined && !providers.has(term[2])) return", "if (false) return")]),
    ("the rows of the routing document are not asked", [
        ("const rows = routingOrderProblem(baseText, headText, removals);", "const rows = { rebuilt: headText };")]),
    ("a new member is taken for a slot whatever is asked", [
        ("if (additions && !under.has(member.name) && !(pool !== null", "if (!under.has(member.name) && !(pool !== null")]),
    ("a new member is left where the head wrote it", [("for (const member of fresh) rebuilt.push(...orderLines([member]));", "")]),
    ("a row of the head table written again is not held to the extension the builder writes", [("if (additions) writtenRows.push(", "if (false) writtenRows.push(")]),
    ("a row may gain a term for a model that is no new slot under its provider's key", [
        ("if (!found) return { problem: `the row of \"${written.router}\" gains the term", "if (false) return { problem: `the row of \"${written.router}\" gains the term")]),
    ("a row may gain the term of a slot under another provider's key", [("where.split('\\u0000')[1] === key && ", "")]),
    ("a row may gain the term of a slot of another router's cascade", [
        ("routerOf(where.split('\\u0000')[0]) === written.router.toLowerCase().replace(/_/g, '-')", "true")]),
    ("a row may name a later new slot of its provider, not the first", [
        ("if (!firstFresh.has(where)) firstFresh.set(where, member.name);", "firstFresh.set(where, member.name);")]),
    ("a row may gain two terms for one provider", [("if (new Set(gained.map((term) => term[1])).size !== gained.length) return", "if (false) return")]),
    ("a row may change or move a term the base had", [("|| JSON.stringify(now.keyed) !== JSON.stringify(was.keyed.concat(gained))", "")]),
    ("a row that gains a term may end in something else than false", [("if (was.last !== 'false' || now.last !== 'false' ||", "if (")]),
    ("a new row is taken for one whatever the slots are", [("fresh !== null && fresh.has(row[3]) &&", "fresh !== null &&")]),
    ("a new row whose generated cell is markup passes", [("!/^[^{}<>\\[\\]]{0,1500}$/.test(cell)", "false")]),
    ("a new row's other cells are not the builder's but pass", [("ORDER_GENERATED.has(names[at]) ? ' à compléter ' : cell", "' à compléter '")]),
    ("GitHub's account of the routing document is not asked", [
        ("if (reordered(each) && each.additions - each.deletions !== headTextRead", "if (false && each.additions - each.deletions !== headTextRead")]),
    ("GitHub's account of the template's growth is not asked", [("if (file.additions - file.deletions !== grown ||", "if (false ||")]),
    ("the additions guard is asked of the head as written, not of the head put back in order", [
        ("additionsProblem(baseTemplate, ordered.rebuilt)", "additionsProblem(baseTemplate, headTemplate)")]),
    ("a pull request of links alone needs not hold the two generated files", [("same.length > 1 || (linksOnly && !optionalNames.includes(generatedNames[at]) && same.length !== 1) ||", "same.length > 1 ||")]),
    ("a pull request of links alone may change the template", [("if (baseTemplate !== headTemplate) {", "if (false) {")]),
    ("a pull request of links alone may hold any other file", [
        ("const linksOnly = sheets && !removals && !adds && others.length === 0 && companions.some(contractsLinked);",
         "const linksOnly = sheets && !removals && !adds && companions.some(contractsLinked);")]),
    ("the contracts are no file of the sheet corrections", [
        (": [process.env.DRIFT_ROUTING_FILE, process.env.DRIFT_CONTRACTS_FILE];", ": [process.env.DRIFT_ROUTING_FILE];")]),
    ("the links of the contracts are not read", [
        ("const written = linksProblem(baseText, headText, companionNames(headTemplate), Number(process.env.SHEETS_MAX_LINKS));",
         "const written = {};")]),
    ("the contracts of the sheets need gain no line", [
        ("contractsLinked(each) ? each.additions >= 1 : each.additions === 0", "contractsLinked(each) ? true : each.additions === 0")]),
    ("GitHub's account of the contracts is not asked", [
        ("if (each.additions - each.deletions !== headText.split('\\n').length", "if (false && each.additions - each.deletions !== headText.split('\\n').length")]),
    ("a sheet pull request with links may rewrite no value", [("(taken <= 0 && !companions.some(contractsLinked))", "(taken <= 0)")]),
    ("the cap on links is not a number and nothing says so", [
        ("if (!Number.isInteger(Number(process.env.SHEETS_MAX_LINKS)) || Number(process.env.SHEETS_MAX_LINKS) < 1) {", "if (false) {")]),
    ("the cap on links is lowered", [], {"SHEETS_MAX_LINKS": "1"}),
    ("a row that changes beside its rank passes", [("orderFixed(original, base.header) !== orderFixed(line, head.header)", "false")]),
    ("a row changed in a column the generator does not write passes", [
        ("const orderFixed = (line, header) => {", "const orderFixed = (line, header) => { return '';")]),
    ("a row changed in the columns the generator writes is refused", [
        ("(ORDER_GENERATED.has(names[at]) ? '' : cell)", "cell")]),
    ("a row written twice in a table passes", [("if (seen.has(row[3])) return", "if (false) return")]),
    ("a rank that is no rank passes", [("if (!ORDER_RANK.test(`${row[1]}`)) return", "if (false) return")]),
    ("a table that loses a row where nothing may be deleted passes", [
        ("if (poolOf(head.router) === null && !deletions && seen.size - added.length !== [...rest.keys()].filter((name) => !dropped.has(name)).length) return", "if (false) return")]),
    # the environment of the step, which is as much a part of the guard as the script
    ("the cap on entries is raised", [], {"REMOVALS_MAX_ENTRIES": "50"}),
    ("the cap on sheet values is raised", [], {"SHEETS_MAX_VALUES": "50"}),
    ("the catalogue is another file", [], {"DRIFT_CATALOG_FILE": "docs/elsewhere.md"}),
    ("the figures file is another file", [], {"DRIFT_SCORES_FILE": "docs/elsewhere.json"}),
    ("the history is another file", [], {"DRIFT_HISTORY_FILE": "docs/elsewhere_history.json"}),
    ("the ladder's data is another file", [], {"DRIFT_LADDER_FILE": "docs/elsewhere_ladder.json"}),
    ("the cap on the generated files is raised", [], {"DRIFT_GENERATED_MAX_CHANGES": "1000000"}),
    ("the heading that asks for a reading is another", [], {"REMOVALS_REVIEW_HEADING": "## Elsewhere"}),
    ("the heading that asks for a reading of the sheet corrections is another", [], {"SHEETS_REVIEW_HEADING": "## Elsewhere"}),
    ("the branch of the deletions is another", [], {"REMOVALS_BRANCH": "claude/other"}),
    ("the branch of the sheet corrections is another", [], {"SHEETS_BRANCH": "claude/other"}),
    ("the heading that asks for a reading of the additions is another", [], {"ADDITIONS_REVIEW_HEADING": "## Elsewhere"}),
    ("the branch of the ready additions is another", [], {"ADDITIONS_BRANCH": "claude/other"}),
    ("the compose check is another file", [], {"DRIFT_COMPOSE_FILE": "docs/elsewhere.py"}),
    # the ready additions
    ("the additions are not read in the two whole files", [
        ("const found = additionsProblem(baseTemplate, ordered.rebuilt);",
         "const found = { entries: [], slots: [], replaced: [] };")]),
    ("the head of the additions is read as main is", [
        ("additionsProblem(baseTemplate, ordered.rebuilt)", "additionsProblem(baseTemplate, baseTemplate)")]),
    ("the two files beside the additions are not read", [
        ("onlyMoved ? null : additionsCompanionProblem(each.filename,", "onlyMoved ? null : null && additionsCompanionProblem(each.filename,")]),
    ("a routing document is taken for one whose rows only moved whatever rows it gains", [
        ("const onlyMoved = headText === kept && ", "const onlyMoved = reordered(each) && ")]),
    ("a routing document GitHub lists unchanged is taken for one whose rows only moved", [
        ("(reordered(each) && headTextRead !== baseText)", "reordered(each)")]),
    ("a line taken out of the template passes beside additions", [
        ("(adds && !(file.additions >= 1)) ||", "")]),
    ("a file that an addition may change beside the template is not told from another", [
        (": adds ? [process.env.DRIFT_ROUTING_FILE, process.env.DRIFT_COMPOSE_FILE]\n      : [process.env.DRIFT_ROUTING_FILE, process.env.DRIFT_CONTRACTS_FILE];",
         ": adds ? []\n      : [process.env.DRIFT_ROUTING_FILE, process.env.DRIFT_CONTRACTS_FILE];")]),
    ("an addition may take lines out of the two files beside the template", [
        ("if (found.replaced.length === 0 && companions.some(", "if (false && companions.some(")]),
    ("an addition may take lines out of the compose check", [
        ("|| (!reordered(each) && each.deletions !== 0))) {", ")) {")]),
    ("an addition may add or rename the two files beside the template", [
        ("companions.some((each) => each.status !== 'modified')", "companions.some((each) => false)")]),
    ("the body of the additions is read for the deletions' heading only", [
        (" : adds ? process.env.ADDITIONS_REVIEW_HEADING : ", " : ")]),
    ("any bot's branch is taken for the additions", [("pr.head.ref === process.env.ADDITIONS_BRANCH", "true")]),
    ("a branch that only starts like the additions' is taken for them", [
        ("pr.head.ref === process.env.ADDITIONS_BRANCH", "pr.head.ref.startsWith('claude/LiteLLM-model-')")]),
    ("a person's pull request is taken for the additions", [
        ("const adds = driftAuthors.includes(pr.user.login) &&", "const adds =")]),
    ("any bot's pull request is taken for the additions", [
        ("const adds = driftAuthors.includes(pr.user.login)", "const adds = pr.user.login.endsWith('[bot]')")]),
    ("the additions' guard lets a line of the base be missing at the end", [
        ("if (at !== before.length) return fail('a line of the base is changed, moved or missing');", "")]),
    ("the additions' guard lets no entry be added", [("if (entries.length === 0 && asides === 0 && repointed === 0) return fail('it adds no entry, sets no model aside and points no comment at another version');", "")]),
    ("the additions' guard lets a line of its own choice through", [
        ("return fail(`line ${index + 1} is neither a line of the base nor one the builder writes: ${line.slice(0, 120)}`);",
         "index += 1; continue;")]),
    ("a slot of the cascade of Fiction may name an entry of another group", [
        ("if ([...fictionSlots].some((name) => groupOf.get(name) !== ADD_FICTION_GROUP)) return", "if (false) return")]),
    ("an active entry of the group of Fiction may have no slot in its cascade", [
        ("if (entries.some((each) => !each.commented && each.group === ADD_FICTION_GROUP && !fictionSlots.has(each.name))) return", "if (false) return")]),
    ("an entry may follow something that is no entry's end", [
        ("if (!anchor) return fail(`the entry ${header[2].slice(0, 80)} is written somewhere that is not right after another entry`);",
         "if (!anchor) { index += 1; continue; }")]),
    ("an addition may bring in a name the file has", [
        ("if (!isNewName(name) || entries.some((each) => each.name === name)) return", "if (false) return")]),
    ("an addition may be commented out after an active entry, or active after a commented-out one", [
        ("if (!commented && anchor.commented) return", "if (false) return")]),
    ("an addition may carry any comment", [
        ("if (!replacing && !ADD_NOTE_VERIFIED.test(note) && (commented ? !ADD_NOTE_PAID.test(note) && !ADD_NOTE_UNCALLABLE.test(note) : !ADD_NOTE_FREE.test(note))) return", "if (false) return")]),
    ("an addition may carry any note that names a person", [
        ("!ADD_NOTE_VERIFIED.test(note) && (", "!/^  # Verified by /.test(note) && (")]),
    ("a model may be set aside by any comment", [
        ("&& ADD_ASIDE.test(after[index + 1] ?? '') &&", "&& /^  # /.test(after[index + 1] ?? '') &&")]),
    ("an addition may carry a free note above a paid entry only", [
        ("commented ? !ADD_NOTE_PAID.test(note) && !ADD_NOTE_UNCALLABLE.test(note) : !ADD_NOTE_FREE.test(note)", "!ADD_NOTE_FREE.test(note) && !ADD_NOTE_PAID.test(note) && !ADD_NOTE_UNCALLABLE.test(note)")]),
    ("an entry LiteLLM cannot call may not be written commented out", [
        ("!ADD_NOTE_PAID.test(note) && !ADD_NOTE_UNCALLABLE.test(note) :", "!ADD_NOTE_PAID.test(note) :")]),
    ("an entry may follow one the run wrote as uncallable", [("if (anchor.uncallable) return", "if (false) return")]),
    ("an entry may be re-activated with another model", [
        ("if (old !== null && model[1] !== old.fields.model) return", "if (false) return")]),
    ("a re-activation does not take the old block out", [
        ("while (gone.has(at)) at += 1;\n    const swapped", "const swapped")]),
    ("a re-activated name is not told from a name the file has", [("|| claimed.has(name));", ");")]),
    ("a re-activated entry has no slot", [("(!words.has(found[1]) || claimed.has(found[1]))", "!words.has(found[1])")]),
    ("only the blocks the run wrote as uncallable may be taken out", [
        ("if ((old.uncallable || old.replaced !== null) && after.includes(", "if (after.includes(")]),
    ("an older version whose comment names a version that is gone may be active again", [
        ("if ((old.uncallable || old.replaced !== null) && after.includes(", "if (old.uncallable && after.includes(")]),
    ("the whole comment of an older version goes with its entry", [("(old.replaced ?? old.first - 1) - 1", "old.first - 2")]),
    ("an entry that is active again has the comment of a free model", [("if (old !== null && !ADD_NOTE_FREE.test(note)) return", "if (false) return")]),
    ("an entry that is active again is of the mode it had", [("if (old !== null && own.mode !== old.fields.mode) return", "if (false) return")]),
    ("an entry that is active again is called where it was", [
        ("if (old !== null && (base ? base[1] : undefined) !== old.fields.api_base) return", "if (false) return")]),
    ("a comment may be pointed at another version", [("const old = stale.get(at);", "const old = undefined;")]),
    ("only a comment whose version is gone may be pointed elsewhere", [
        ("bases.filter((old) => old.replaced !== null).map((old) => [old.replaced, old])", "bases.map((old) => [old.replaced ?? old.first - 1, old])")]),
    ("a comment that did not change is no comment pointed elsewhere", [("old === undefined || line === before[at] ? null", "old === undefined ? null")]),
    ("a comment pointed elsewhere is the line the run writes, to its end", [("by the drift run\\)\\.$/;\nconst ADD_REPLACEMENT_CATALOGUES", "by the drift run\\)\\./;\nconst ADD_REPLACEMENT_CATALOGUES")]),
    ("a comment pointed elsewhere is the line the run writes, from its start", [
        ("const ADD_NOTE_REPOINTED = /^  # Served, but not routed to: an older", "const ADD_NOTE_REPOINTED = /Served, but not routed to: an older")]),
    ("a comment pointed elsewhere holds a day", [
        ("less than 10 % \\(([a-z0-9.\\/-]+), read [0-9]{4}-[0-9]{2}-[0-9]{2} by the drift run", "less than 10 % \\(([a-z0-9.\\/-]+), read .* by the drift run")]),
    ("a comment pointed elsewhere cites the catalogue of its provider", [("if (pointed[2] !== ADD_REPLACEMENT_CATALOGUES[prefix]) return", "if (false) return")]),
    ("a comment is pointed at an entry of the base", [
        ("if (target === undefined || target.commented || replacedNames.has(target.name)) return", "if (target === undefined) { at = old.first; index += 1; repointed += 1; unsaid += 9; continue; }\n      if (target.commented) return")]),
    ("a comment is pointed at an active entry", [("if (target === undefined || target.commented || replacedNames.has(target.name)) return", "if (target === undefined) return")]),
    ("a comment is pointed at a chat entry", [("if (target.fields.mode !== undefined || !(target", "if (!(target")]),
    ("a comment is pointed at an entry of its provider", [("|| !(target.fields.model ?? '').startsWith(prefix) ||", "||")]),
    ("a comment is pointed at an entry called at the same address", [("|| target.fields.api_base !== old.fields.api_base) return", ") return")]),
    ("the lines of a comment pointed elsewhere count as taken out", [("removed: gone.size + unsaid", "removed: gone.size")]),
    ("only the comment goes when it is pointed elsewhere", [
        ("      at = old.first;\n", "      at = after[index + 1] === before[old.first] ? old.first : old.last + 1;\n")]),
    ("a pull request may only point comments elsewhere", [("asides === 0 && repointed === 0)", "asides === 0)")]),
    ("only the comment of a commented-out entry is followed", [("  if (!entry.commented) return null;\n", "")]),
    ("only the comment of a chat entry is followed", [("  if (entry.fields.mode !== undefined) return null;\n", "")]),
    ("only a comment with nothing after its entry is followed", [("  if (entry.last !== entry.end) return null;\n", "")]),
    ("only a comment after a blank line is followed", [("  if (lines[first - 1] !== '') return null;\n", "")]),
    ("only the comment of an older version is followed", [("  if (!ADD_REPLACED_OPENING.test(prose)) return null;\n", "")]),
    ("only a comment that opens as that of an older version is followed", [
        ("const ADD_REPLACED_OPENING = /^Served, but not routed to: an older", "const ADD_REPLACED_OPENING = /an older")]),
    ("a comment that sets a model aside is not followed", [("  if (prose.includes('drift-ignore')) return null;\n", "")]),
    ("a comment that names two versions is not followed", [("  if (replaced.length !== 1) return null;\n", "  if (replaced.length === 0) return null;\n")]),
    ("a comment that names its own entry is not followed", [("  if (replaced[0] === entry.name) return null;\n", "")]),
    ("a comment above one of two entries of a name is not followed", [("  if (others.has(entry.name)) return null;\n", "")]),
    ("a comment whose version is an entry is not followed", [("  if (others.has(replaced[0])) return null;\n", "")]),
    ("a comment that names another entry is not followed", [
        ("  if ((prose.match(/[A-Za-z0-9_.-]+/g) ?? []).some((word) => others.has(word.replace(/^\\.+|\\.+$/g, '')))) return null;\n", "")]),
    ("an entry may carry the longest answer its catalogue states", [
        ("'rpd', 'tpd', 'max_completion_tokens']", "'rpd', 'tpd']")]),
    ("the lines GitHub counts are not held to the two whole files", [
        ("if (file.additions - file.deletions !== grown ||", "if (")]),
    ("GitHub may count more lines taken out than the guard saw", [("(!ordered.moved && file.deletions > found.removed)", "false")]),
    ("an addition may be of another prefix than the entry it follows", [
        ("if (!prefix || prefix !== anchorPrefix || !ADD_ID.test(id)) return", "if (!prefix || !ADD_ID.test(id)) return")]),
    ("an addition may have an id of any spelling", [
        ("if (!prefix || prefix !== anchorPrefix || !ADD_ID.test(id)) return", "if (!prefix || prefix !== anchorPrefix) return")]),
    ("an addition may have a model that is already an entry", [
        ("if ((old === null && baseModels.has(`${model[1]}\\u0000${address}`)) || entries.some((each) => each.model === model[1] && each.address === address)) return",
         "if (false) return")]),
    ("an addition may have a model an entry of the base holds at the same address", [
        ("(old === null && baseModels.has(`${model[1]}\\u0000${address}`))", "false")]),
    ("an addition may carry retry settings of its own", [
        ("if (Boolean(retries) !== ['openai/', 'nvidia_nim/', 'zai/'].includes(prefix) || Boolean(allowed) !== ['nvidia_nim/', 'zai/'].includes(prefix)) {", "if (false) {")]),
    ("an addition may have another address than the entry it follows", [
        ("if ((base ? base[1] : undefined) !== anchor.fields.api_base) return", "if (false) return")]),
    ("an addition may have another literal key than the entry it follows", [
        ("if (key[1] !== anchor.fields.api_key || anchor.fields.litellm_credential_name !== undefined) return", "if (false) return")]),
    ("an addition may carry another header than the entry it follows", [
        ("if (header ? anchor.fields.Authorization !== '' : anchor.fields.Authorization !== undefined) return", "if (false) return")]),
    ("an addition may blank its header with a value", [
        ("if (!take(' {6}Authorization: \"\"')) return", "if (false) return")]),
    ("an addition may read another credential than the entry it follows", [
        ("if (!credential || credential[1] !== anchor.fields.litellm_credential_name || anchor.fields.api_key !== undefined || anchor.fields.Authorization !== undefined) {", "if (!credential) {")]),
    ("an addition may be in another data group than the entry it follows", [
        ("if (!groupless && groups[2] !== anchor.fields.data) return", "if (false) return")]),
    ("a commented-out addition may be in another data group than the commented-out entry it follows", [
        ("const groupless = commented && anchor.commented && anchor.fields.data === undefined;", "const groupless = commented && anchor.commented;")]),
    ("an active addition may be in another data group than an entry with no groups", [
        ("const groupless = commented && anchor.commented && anchor.fields.data === undefined;", "const groupless = anchor.fields.data === undefined;")]),
    ("an addition may be in a type group that is not its mode's", [
        ("if (groups[1] !== wanted && groups[1] !== anchor.fields.group) return", "if (false) return")]),
    ("an addition may have a mode the template does not know", [
        ("if (own.mode !== undefined && !Object.hasOwn(ADD_MODES, own.mode)) return", "if (false) return")]),
    ("an addition may have more groups than a type and a data one", [
        ('access_groups: \\\\["([A-Za-z-]+)", "(Private-Data|Public-Data-Only)"\\\\]', 'access_groups: \\\\["([A-Za-z-]+)", "(Private-Data|Public-Data-Only)"')]),
    ("a slot may stand outside a cascade", [
        ("if (heading < 0 || !ADD_CASCADE.test(before[heading])) return", "if (false) return")]),
    # No step reaches the two checks that put a slot at a cascade's tail ("inside a condition", "before another member"): the order
    # guard writes every new slot at the tail of its cascade before the additions guard reads it, so a slot written elsewhere is
    # where the rules put it and merges. They stay in the guard for the day it is asked of a head the order guard did not rebuild;
    # the additions guard is played alone, on what the builder writes, by "check_drift_publish_guard.py".
    ("a slot may stand under a condition the template does not use", [
        ("if (!conditions.has(wrapped[1])) return", "if (false) return")]),
    ("a slot may name what is not a new active entry, or twice", [
        ("if (new Set(plain).size !== plain.length || new Set(twins).size !== twins.length || slots.some((name) => !active.has(name))) return",
         "if (false) return")]),
    ("a \"Private-Data\" entry may leave the private twin of its router without its slot", [
        ("if (twinned.has(cascades[position]) && dataOf.get(name) === 'Private-Data' && !twins.includes(name)) return", "if (false) return")]),
    ("a private twin may hold an entry of another data group", [
        ("if (dataOf.get(name) !== 'Private-Data') return fail(`a slot of a private twin", "if (false) return fail(`a slot of a private twin")]),
    ("a private twin may hold a slot under another condition than its router's, or one its router does not hold", [
        ("if (at < 0 || slotConditions[at] !== slotConditions[position]) return", "if (false) return")]),
    ("the table of a private twin may hold a row of an entry it gives no slot", [("&& !twinSlotted.has(name)) return", "&& false) return")]),
    # Where the order guard says it first, the pair is broken: neither alone is noticed by a step that has both.
    ("a slot may name an entry once only", [("new Set(plain).size !== plain.length ||", ""),
                                            ("if (seen.has(member.name)) return { problem: `the cascade of ${head.router} holds \"${member.name}\" twice` };", ""),
                                            ("if (ladderSeen.has(member.name)) return", "if (false) return")]),
    ("a row may be written for what is no slot", [("if (!named || !slotted.has(named[1])) return null;", "if (!named) return null;"),
                                                  ("fresh !== null && fresh.has(row[3]) &&", "fresh !== null &&")]),
    ("a row may say what the builder does not", [
        ("return cells.slice(2).every((cell) => ADD_PROVIDER_CELLS.includes(cell) || ADD_ROW_CELLS.includes(cell)) ? named[1] : null;", "return named[1];")]),
    ("a row may name a provider that is none's label", [
        ("ADD_PROVIDER_CELLS.includes(cell) || ADD_ROW_CELLS.includes(cell)", "true")]),
    ("a window row may name a label that is none's", [("return found && ADD_LABELS.includes(found[2]) &&", "return found &&")]),
    ("a window row may be for an entry that states its window", [("windowless.has(found[1]) && slotted.has(found[1])", "slotted.has(found[1])")]),
    ("a window row may be for what is no slot", [("windowless.has(found[1]) && slotted.has(found[1])", "windowless.has(found[1])")]),
    ("a window row may be written outside its table", [
        ("if (close >= 0 && at !== close) return", "if (false) return")]),
    ("a row may be written twice", [("if (seen.has(where)) return", "if (false) return"),
                                    ("if (seen.has(row[3])) return { problem: `the table of ${head.router} holds \"${row[3]}\" twice` };", ""),
                                    ("if (ladderSeen.has(row[3])) return", "if (false) return")]),
    ("a companion may lose a line of its base at its end", [("if (at !== before.length) return `${path} loses or moves a line of its base`;", "")]),
    ("a companion may gain no row", [("if (inserted.size === 0) return", "if (false) return")]),
    ("a row may be written elsewhere than at the end of a table", [
        ("if (!(after[index - 1] ?? '').startsWith('|') || (after[last + 1] ?? '').startsWith('|')) return", "if (false) return")]),
    # inside removalsPatchProblem
    ("a comment is anything with a '#' in it", [("const COMMENT = /^\\s*#/;", "const COMMENT = /#/;")]),
    ("the shape check lets a deletion start inside an entry", [
        ("if (significant[0] !== 'header') return { problem: 'a run of deleted lines starts inside an entry, not at its first line' };", "")]),
    ("the shape check lets an entry be cut short", [
        ("if (next !== undefined && /^ {3,}\\S/.test(next)) {", "if (false) {")]),
    ("the shape check reads a comment after a deletion as the line that tells an entry cut short", [
        ("(BLANK.test(lines[at]) || COMMENT.test(lines[at]))", "BLANK.test(lines[at])")]),
    ("the shape check reads a blank line after a deletion as the line that tells an entry cut short", [
        ("(BLANK.test(lines[at]) || COMMENT.test(lines[at]))", "COMMENT.test(lines[at])")]),
    ("the shape check does not ask that a deleted slot's entry goes too", [
        ("if (!entryNames.has(name)) return", "if (false) return")]),
    ("the shape check accepts a line that is none of its kinds", [
        ("if (odd >= 0) return", "if (false) return")]),
    ("an entry with no note of a person's decision may be declared called by name", [
        ("const kept = ADD_NOTE_VERIFIED.exec(note)?.[1] ?? null;",
         "const kept = ADD_NOTE_VERIFIED.exec(note)?.[1] ?? '2026-11-30';")]),
    ("an entry kept by a person may be declared called by name beside a slot", [
        (" && !slotted.has(each.name)).map((each) => [each.name, each.kept])", ").map((each) => [each.name, each.kept])")]),
    ("a commented-out entry or one of another kind than chat may be declared called by name", [
        ("found.entries.filter((each) => !each.commented && each.chat && ", "found.entries.filter((each) => ")]),
    ("an entry may be declared called by name twice", [("if (declared.has(called)) return", "if (false) return")]),
    ("a declaration called by name may be written anywhere", [("if (at !== namedEnd) return", "if (false) return")]),
    ("a declaration of LITELLM_CALLED_BY_NAME may say anything", [
        ("found[2] === `${en}, ${ADD_NAMED_KEPT_REASON(kept.get(found[1]))}`", "true")]),
    ("a row called by name may give any reason", [
        ("cell === `${fr}, ${ADD_SPECIALISED_KEPT_REASON(day)}`", "true")]),
    ("a row called by name may fill its other cells with anything", [
        ("return cell === (Object.hasOwn(ADD_NAMED_CELLS, column) ? ADD_NAMED_CELLS[column] : 'à compléter');", "return true;")]),
    ("a row called by name may name any provider", [
        ("if (column === 'Fournisseur') return ADD_PROVIDER_CELLS.includes(cell);",
         "if (column === 'Fournisseur') return true;")]),
    ("a declaration called by name may name an entry the base has", [
        ("if (called !== null && !baseWords.has(called)) {", "if (called !== null) {")]),
]


# The break that proves the pass over the real template can fail: a guard that reads as part of an entry only the
# lines of a few keys, as the gate did before the entries grew others, refuses the deletion of most real models.
REAL_BREAK = ("const INSIDE = /^ {4,}(?![{][%#{])\\S/;",
              "const INSIDE = /^ {4,}(?:model_info|access_groups|litellm_params|model|litellm_credential_name|api_base):/;")


def run_selftest():
    script, env = load_step()
    cases = scenarios()
    failures = 0
    if script.count(REAL_BREAK[0]) != 1:
        print("selftest: FAILED (the pass over the real template) -- the script no longer holds exactly one: %r"
              % REAL_BREAK[0])
        failures += 1
    else:
        found, read = real_problems(script.replace(*REAL_BREAK), env)
        if found:
            print("selftest: ok -- the pass over the real template sees a guard that reads only some keys under an "
                  "entry (%d of %d deletions refused)" % (len(found), read))
        else:
            print("selftest: FAILED (the pass over the real template) -- a guard that reads only some keys under an "
                  "entry refuses none of its %d deletions" % read)
            failures += 1
    base_wrong = judge(cases, play(script, env, cases))
    if base_wrong:
        print("selftest: FAILED -- the unmodified script already fails %d scenario(s):" % len(base_wrong))
        for name, why in base_wrong:
            print("  - %s: %s" % (name, why))
        return 1
    print("selftest: ok -- the %d scenarios hold for the unmodified script" % len(cases))
    for purpose, edits, *rest in MUTATIONS:
        changed_env = dict(env)
        for variable, value in (rest[0] if rest else {}).items():
            if variable not in env:
                print("selftest: FAILED (%s) -- the step has no variable %s" % (purpose, variable))
                failures += 1
                break
            changed_env[variable] = value
        else:
            broken = script
            missing = [old for old, _new in edits if broken.count(old) != 1]
            if missing:
                print("selftest: FAILED (%s) -- the script no longer holds exactly one: %r"
                      % (purpose, missing[0]))
                failures += 1
                continue
            for old, new in edits:
                broken = broken.replace(old, new)
            results = play(broken, changed_env, cases)
            # An "unexpected" error is the made-up GitHub noticing a wrong call, which is a catch. Any
            # other throw means the break left a script that no longer runs, which fails every
            # scenario and would count as noticing a guard nobody tested.
            crashed = [got["crashed"] for got in results
                       if got["crashed"] and not got["crashed"].startswith("Error: unexpected ")]
            if crashed:
                print("selftest: FAILED (%s) -- the broken script throws, so it proves nothing: %s"
                      % (purpose, crashed[0].splitlines()[0]))
                failures += 1
                continue
            wrong = judge(cases, results)
            if wrong:
                print("selftest: ok -- %s (caught by: %s)" % (purpose, wrong[0][0]))
            else:
                print("selftest: FAILED (%s) -- no scenario noticed" % purpose)
                failures += 1
    return 1 if failures else 0


def main():
    if "--selftest" in sys.argv[1:]:
        return run_selftest()
    script, env = load_step()
    cases = scenarios()
    results = play(script, env, cases)
    wrong = dict(judge(cases, results))
    for name, _expected, _scenario, _failed, _needle in cases:
        print("%s %s" % ("FAIL" if name in wrong else "ok  ", name))
        if name in wrong:
            print("       %s" % wrong[name])
    real, read = real_problems(script, env)
    for problem in real:
        print("FAIL %s" % problem)
    if wrong:
        print("%d of %d scenario(s) went otherwise than the step should have gone." % (len(wrong), len(cases)))
    if real:
        print("%d of the %d models of %s the drift run would delete alone: the step would leave the pull request to a "
              "person. Make the guard read them as whole entries, or the drift run delete them as the guard reads one."
              % (len(real), read, DRIFT_FILE))
    if wrong or real:
        return 1
    print("%d scenarios: the step merges what it should and nothing else." % len(cases))
    print("%d models of %s deleted alone, as the drift run deletes one: the step reads each as whole entries, and what "
          "it takes out of the companion files as theirs." % (read, DRIFT_FILE))
    return 0


if __name__ == "__main__":
    sys.exit(main())
