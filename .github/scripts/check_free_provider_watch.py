#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Hold ".github/free_provider_watch.json" to the registry, and run the step of free_provider_watch.yml against a
made-up list and a made-up GitHub, one situation at a time.

WHY THIS CHECK EXISTS
---------------------
The weekly watch reads a public list of free LLM API tiers and keeps one issue of the providers the registry has
not read. What the registry has read is ".github/free_provider_watch.json": a provider there that no file of the
registry names would hide one nobody examined, so each entry names the file of the registry that holds its verdict
and a name that file must contain. The step itself holds a token that writes issues and reads a list anybody can
publish: nothing else ever executes it, so a check dropped in an edit would report a trial, report nothing, quote
the list's own text into an issue, or touch an issue somebody else wrote, and nothing would say so.

WHAT IT CHECKS
--------------
The file: a JSON object, its keys in order, each key an identifier of the list (lowercase letters, digits and
dashes), each value exactly "registry" (docs/PROVIDERS.md or docs/GATEWAY.md), "name" (text that file contains),
"category" and "free_type" (lowercase words, or null) and "card_required" (true, false or null).

The step, against situations it must tell apart: a list it cannot read, read as something other than JSON, larger
than it accepts, or holding a provider in another shape (an identifier with a space or given twice, a word that
carries markdown) fails the run and touches no issue. A provider of the list with an offer that lasts and no entry
in the file is reported; a trial is not. A provider of the file whose category, type of offer or card the list now
gives otherwise is reported, and so is one the list no longer names. When something is reported, the issue the
workflow wrote is updated, reopened and assigned, or created assigned when there is none; an issue of another
author, one without the marker, or a pull request with the same title is never taken for it. When nothing is
reported, an open issue of the workflow is closed with a comment, and nothing else happens.

Every call the step makes is checked against what it should be about -- the repository, the file and the commit it
reads, the issues it lists -- and one that asks for anything else throws.

"--selftest" refuses made-up files that break each rule above, and breaks the step a condition at a time, requiring
a situation to notice each.

Run it from the repository root (it needs "node" on the PATH and PyYAML):

    python3 .github/scripts/check_free_provider_watch.py --selftest
    python3 .github/scripts/check_free_provider_watch.py
"""

import base64
import json
import pathlib
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_workflow_step_files as step_files  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "free_provider_watch.yml"
WATCHED = ".github/free_provider_watch.json"
REGISTRIES = ("docs/PROVIDERS.md", "docs/GATEWAY.md")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,59}")
WORD = re.compile(r"[a-z][a-z-]{0,29}")
FIELDS = ("registry", "name", "category", "free_type", "card_required")
COMMIT = "3333333333333333333333333333333333333333"
PAGE = "https://freellmapihub.com/p/"
TITLE = "Fournisseurs gratuits à examiner"
MARKER = "<!-- free-provider-watch -->"


def watched_problems(text, registries):
    """What is wrong with the watched file "text", as lines; "registries" maps each registry file to its text."""
    try:
        data = json.loads(text)
    except ValueError as error:
        return ["%s is not JSON: %s" % (WATCHED, error)]
    if not isinstance(data, dict):
        return ["%s is not a JSON object" % WATCHED]
    found = []
    if list(data) != sorted(data):
        found.append("%s: its keys are not in order" % WATCHED)
    for slug, each in data.items():
        where = "%s, %r" % (WATCHED, slug)
        if not SLUG.fullmatch(slug):
            found.append("%s: not an identifier of the list (lowercase letters, digits and dashes)" % where)
        if not isinstance(each, dict) or sorted(each) != sorted(FIELDS):
            found.append("%s: its fields are not exactly %s" % (where, ", ".join(FIELDS)))
            continue
        if each["registry"] not in registries:
            found.append("%s: its registry %r is none of %s" % (where, each["registry"], ", ".join(REGISTRIES)))
        elif not isinstance(each["name"], str) or not each["name"].strip() or each["name"] not in registries[each["registry"]]:
            found.append("%s: %s does not name %r" % (where, each["registry"], each["name"]))
        for field in ("category", "free_type"):
            if each[field] is not None and not (isinstance(each[field], str) and WORD.fullmatch(each[field])):
                found.append("%s: its %s is neither a lowercase word nor null" % (where, field))
        if each["card_required"] not in (True, False, None):
            found.append("%s: its card_required is neither true, false nor null" % where)
    return found


HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

async function play(script, scenario) {
  const run = new AsyncFunction('github', 'context', 'core', 'process', script);
  const writes = [];
  const notices = [];
  let failed = null;
  const expect = (what, got, want) => {
    if (got !== want) throw new Error(`unexpected ${what}: ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`);
  };
  const about = (args) => { expect('owner', args.owner, 'o'); expect('repo', args.repo, 'r'); };
  global.fetch = async (url, options) => {
    expect('list fetched', url, input.source);
    if (options?.redirect !== 'error') throw new Error('the list is fetched without refusing redirects');
    if (scenario.answer.throws) throw new Error('network down');
    const headers = new Map(Object.entries(scenario.answer.headers ?? {}));
    return {
      ok: scenario.answer.status >= 200 && scenario.answer.status < 300,
      status: scenario.answer.status,
      headers: { get: (name) => headers.get(name) ?? null },
      text: async () => scenario.answer.body,
    };
  };
  const listForRepo = async () => { throw new Error('issues listed without paginate'); };
  const github = {
    paginate: async (fn, args) => {
      if (fn !== listForRepo) throw new Error('paginate called on something other than the issues of the repository');
      about(args);
      expect('state', args.state, 'all');
      return scenario.issues;
    },
    rest: {
      repos: {
        getContent: async (args) => {
          about(args);
          expect('path', args.path, input.watched);
          expect('ref', args.ref, input.commit);
          return { data: { content: Buffer.from(scenario.watched, 'utf8').toString('base64') } };
        },
      },
      issues: {
        listForRepo,
        create: async (args) => { about(args); writes.push({ op: 'create', title: args.title, body: args.body, assignees: args.assignees }); return { data: { number: 99 } }; },
        update: async (args) => { about(args); writes.push({ op: 'update', number: args.issue_number, title: args.title ?? null, body: args.body ?? null, state: args.state ?? null, state_reason: args.state_reason ?? null }); return { data: {} }; },
        createComment: async (args) => { about(args); writes.push({ op: 'comment', number: args.issue_number }); return { data: {} }; },
        addAssignees: async (args) => { about(args); writes.push({ op: 'assign', number: args.issue_number, assignees: args.assignees }); return { data: {} }; },
      },
    },
  };
  const core = {
    notice: (message) => notices.push(String(message)),
    warning: (message) => notices.push(String(message)),
    setFailed: (message) => { failed = String(message); },
  };
  const context = { repo: { owner: 'o', repo: 'r' }, sha: input.commit, serverUrl: 'https://github.com', runId: 7 };
  let crashed = null;
  try {
    await run(github, context, core, { env: {} });
  } catch (error) {
    crashed = String(error && error.stack || error);
  }
  return { writes, failed, crashed, notices };
}

(async () => {
  const out = [];
  for (const each of input.plays) out.push(await play(each.script, input.scenarios[each.scenario]));
  process.stdout.write(JSON.stringify(out));
})();
"""


def step():
    """The script of the one github-script step of the workflow, as the step runs it."""
    workflow = step_files.load(WORKFLOW)
    steps = [each for job in workflow["jobs"].values() for each in job.get("steps", [])
             if str(each.get("uses", "")).startswith("actions/github-script@")]
    if len(steps) != 1:
        raise SystemExit("%s: expected one github-script step, found %d." % (WORKFLOW.name, len(steps)))
    return steps[0]["with"]["script"]


def provider(slug, category="ongoing", free_type="renewing-quota", card=False, **extra):
    return dict({"slug": slug, "name": slug.title(), "category": category, "free_type": free_type,
                 "card_required": card, "notes": "Anything [a link](https://example.invalid) @someone"}, **extra)


def listing(*providers):
    return json.dumps({"version": "1", "providers": list(providers)})


def watched(*entries):
    return json.dumps({slug: {"registry": "docs/PROVIDERS.md", "name": slug, "category": category,
                              "free_type": free_type, "card_required": card}
                       for slug, category, free_type, card in sorted(entries)})


def issue(number, login="github-actions[bot]", title=TITLE, body=MARKER + "\nold", state="open", pull=False):
    found = {"number": number, "user": {"login": login}, "title": title, "body": body, "state": state}
    if pull:
        found["pull_request"] = {"url": "x"}
    return found


OK = {"status": 200}
KNOWN = ("groq", "ongoing", "renewing-quota", False)


def scenarios():
    """(what it proves, scenario, what must happen): "fail" (a failure and no write), "none" (no write, no failure),
    "close N" (a comment on N, then N closed), "create" (one issue created, assigned), "update N" (N rewritten, open,
    then assigned), each with the texts the body must hold."""
    known = watched(KNOWN)
    same = listing(provider("groq"))
    new = provider("newco")
    return [
        ("the list answers HTTP 500, even with a list in its body: a failure, no issue touched",
         {"answer": {"status": 500, "body": listing(provider("groq"), new)}, "watched": known, "issues": []}, ("fail",)),
        ("the list cannot be reached: a failure", {"answer": {"throws": True}, "watched": known, "issues": []}, ("fail",)),
        ("the list is not JSON: a failure", {"answer": dict(OK, body="<html>"), "watched": known, "issues": []}, ("fail",)),
        ("the list says it is larger than 5 MiB: a failure",
         {"answer": dict(OK, body=listing(provider("groq"), new), headers={"content-length": str(6 * 1024 * 1024)}),
          "watched": known, "issues": []}, ("fail",)),
        ("the list is larger than 5 MiB: a failure",
         {"answer": dict(OK, body=listing(provider("groq"), provider("newco", padding="x" * (5 * 1024 * 1024)))),
          "watched": known, "issues": []}, ("fail",)),
        ("a provider whose identifier has a space: a failure",
         {"answer": dict(OK, body=listing(provider("groq"), provider("new co"))), "watched": known, "issues": []}, ("fail",)),
        ("a provider given twice: a failure",
         {"answer": dict(OK, body=listing(provider("groq"), new, provider("newco", free_type="perpetual"))),
          "watched": known, "issues": []}, ("fail",)),
        ("a type of offer that carries markdown: a failure",
         {"answer": dict(OK, body=listing(provider("groq"), provider("newco", free_type="x](https://example.invalid)"))),
          "watched": known, "issues": []}, ("fail",)),
        ("a watched file that is not JSON: a failure", {"answer": dict(OK, body=same), "watched": "{", "issues": []}, ("fail",)),
        ("nothing new and no issue: nothing done", {"answer": dict(OK, body=same), "watched": known, "issues": []}, ("none",)),
        ("nothing new and the issue closed: nothing done",
         {"answer": dict(OK, body=same), "watched": known, "issues": [issue(5, state="closed")]}, ("none",)),
        ("nothing new and the issue open: closed, with a comment",
         {"answer": dict(OK, body=same), "watched": known, "issues": [issue(5)]}, ("close 5",)),
        ("a trial never examined: nothing done",
         {"answer": dict(OK, body=listing(provider("groq"), provider("trialco", category="trial", free_type="trial-credit"))),
          "watched": known, "issues": []}, ("none",)),
        ("an offer that lasts never examined: an issue created, assigned, naming it and quoting nothing of the list",
         {"answer": dict(OK, body=listing(provider("groq"), new)), "watched": known, "issues": []},
         ("create", "[`newco`](%snewco)" % PAGE, "Jamais examinés")),
        ("a type of offer changed: reported",
         {"answer": dict(OK, body=listing(provider("groq", free_type="recurring-credit"))), "watched": known, "issues": []},
         ("create", "Offre changée", "`recurring-credit`")),
        ("a card now required: reported",
         {"answer": dict(OK, body=listing(provider("groq", card=True))), "watched": known, "issues": []},
         ("create", "Offre changée", "carte : oui")),
        ("a trial that turned into an offer that lasts: reported",
         {"answer": dict(OK, body=listing(provider("groq"), provider("cerebras"))),
          "watched": watched(KNOWN, ("cerebras", "trial", "trial-credit", True)), "issues": []},
         ("create", "Offre changée", "[`cerebras`]")),
        ("a watched provider the list no longer names: reported",
         {"answer": dict(OK, body=listing(provider("groq"))),
          "watched": watched(KNOWN, ("oldco", "ongoing", "perpetual", None)), "issues": []},
         ("create", "Retirés de la liste", "`oldco`")),
        ("something new and the issue closed: reopened and rewritten, then assigned",
         {"answer": dict(OK, body=listing(provider("groq"), new)), "watched": known, "issues": [issue(5, state="closed")]},
         ("update 5", "[`newco`]")),
        ("something new and two issues of the workflow: the older one rewritten",
         {"answer": dict(OK, body=listing(provider("groq"), new)), "watched": known, "issues": [issue(8), issue(5)]},
         ("update 5", "[`newco`]")),
        ("the same title by somebody else: not taken for the issue",
         {"answer": dict(OK, body=listing(provider("groq"), new)), "watched": known, "issues": [issue(5, login="someone")]},
         ("create", "[`newco`]")),
        ("the workflow's title without the marker: not taken for the issue",
         {"answer": dict(OK, body=listing(provider("groq"), new)), "watched": known, "issues": [issue(5, body="no marker")]},
         ("create", "[`newco`]")),
        ("a pull request with the title and the marker: not taken for the issue",
         {"answer": dict(OK, body=listing(provider("groq"), new)), "watched": known, "issues": [issue(5, pull=True)]},
         ("create", "[`newco`]")),
    ]


# Each condition of the step, broken: some situation above must notice it.
BREAKS = [
    ("an unanswered list read", "if (!answer.ok) throw", "if (false) throw"),
    ("the size the list announces ignored", "Number(answer.headers.get('content-length') ?? 0) > MAX_BYTES", "false"),
    ("the size of the list ignored", "if (text.length > MAX_BYTES) return", "if (false) return"),
    ("any identifier accepted", "!SLUG.test(each.slug) || ", ""),
    ("an identifier given twice accepted", " || current.has(each.slug)) {", ") {"),
    ("any text taken as a word", "(typeof value === 'string' && WORD.test(value))", "typeof value === 'string'"),
    ("a trial reported", "current.get(slug).category === 'ongoing' && ", ""),
    ("a provider examined reported again", " && !Object.hasOwn(watched, slug)", ""),
    ("a changed card missed", "FIELDS.some(", "FIELDS.slice(0, 2).some("),
    ("a provider gone from the list missed", ".filter((slug) => !current.has(slug))", ".filter(() => false)"),
    ("a pull request taken for the issue", "!issue.pull_request &&", ""),
    ("another author's issue taken for it", "issue.user?.login === 'github-actions[bot]' &&", ""),
    ("an issue without the marker taken for it", "(issue.body ?? '').includes(marker))", "true)"),
    ("the newer issue rewritten", ".sort((a, b) => a.number - b.number)[0]", ".sort((a, b) => b.number - a.number)[0]"),
    ("the issue left open when nothing is left", "state: 'closed', state_reason: 'completed'", "state: 'open'"),
    ("a closed issue left closed", "owner, repo, issue_number: existing.number, title, body, state: 'open',",
     "owner, repo, issue_number: existing.number, title, body,"),
    ("a new issue left unassigned", "owner, repo, title, body, assignees: [assignee],", "owner, repo, title, body,"),
    ("an existing issue left unassigned", "owner, repo, issue_number: existing.number, assignees: [assignee],",
     "owner, repo, issue_number: existing.number, assignees: [],"),
]


def play(plays, scenario_list):
    node = shutil.which("node")
    if node is None:
        raise SystemExit("check_free_provider_watch.py needs node on the PATH.")
    payload = {"source": "https://freellmapihub.com/providers.json", "watched": WATCHED, "commit": COMMIT,
               "plays": plays, "scenarios": [scenario for _, scenario, _ in scenario_list]}
    done = subprocess.run([node, "-e", HARNESS], input=json.dumps(payload), capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise SystemExit("node failed:\n" + done.stderr)
    return json.loads(done.stdout)


def judge(want, result):
    """What is wrong with one result, or None."""
    if result["crashed"]:
        return "the step threw: %s" % result["crashed"].splitlines()[0]
    kind, texts = want[0], want[1:]
    writes = result["writes"]
    if kind == "fail":
        return None if result["failed"] and not writes else "expected a failure and no write, got %r and %r" % (result["failed"], writes)
    if result["failed"]:
        return "the step failed: %s" % result["failed"]
    if kind == "none":
        return None if not writes else "expected no write, got %r" % writes
    if kind.startswith("close "):
        number = int(kind.split()[1])
        expected = [{"op": "comment", "number": number},
                    {"op": "update", "number": number, "title": None, "body": None, "state": "closed", "state_reason": "completed"}]
        return None if writes == expected else "expected issue %d commented on and closed, got %r" % (number, writes)
    if kind == "create":
        if len(writes) != 1 or writes[0]["op"] != "create" or writes[0]["title"] != TITLE or writes[0].get("assignees") != ["tigerblue77"]:
            return "expected one issue created and assigned, got %r" % writes
        body = writes[0]["body"]
    else:
        number = int(kind.split()[1])
        if (len(writes) != 2 or writes[0]["op"] != "update" or writes[0]["number"] != number or writes[0]["state"] != "open"
                or writes[0]["title"] != TITLE or writes[1] != {"op": "assign", "number": number, "assignees": ["tigerblue77"]}):
            return "expected issue %d rewritten, opened and assigned, got %r" % (number, writes)
        body = writes[0]["body"]
    if not body.startswith(MARKER):
        return "the body does not start with the marker"
    for text in texts:
        if text not in body:
            return "the body does not hold %r" % text
    for foreign in ("example.invalid", "@someone", "Newco"):
        if foreign in body:
            return "the body quotes the list's own text %r" % foreign
    return None


def wrong(scenario_list, results):
    return ["%s: %s" % (purpose, problem) for (purpose, _, want), result in zip(scenario_list, results)
            for problem in [judge(want, result)] if problem]


SELFTEST_REGISTRIES = {"docs/PROVIDERS.md": "| Groq | ... |", "docs/GATEWAY.md": "| Deepgram | ... |"}
GOOD = {"registry": "docs/PROVIDERS.md", "name": "Groq", "category": "ongoing", "free_type": "renewing-quota",
        "card_required": None}
SELFTEST_FILES = [
    ("a sound file", json.dumps({"groq": GOOD}), True),
    ("not JSON", "{", False),
    ("not an object", "[]", False),
    ("keys out of order", json.dumps({"groq": GOOD, "deepgram": dict(GOOD, registry="docs/GATEWAY.md", name="Deepgram")}), False),
    ("an identifier with a capital", json.dumps({"Groq": GOOD}), False),
    ("a field missing", json.dumps({"groq": {key: value for key, value in GOOD.items() if key != "name"}}), False),
    ("a field more", json.dumps({"groq": dict(GOOD, note="x")}), False),
    ("a registry that is not one", json.dumps({"groq": dict(GOOD, registry="README.md")}), False),
    ("a name its registry does not hold", json.dumps({"groq": dict(GOOD, name="Groqq")}), False),
    ("a name held by the other registry only", json.dumps({"groq": dict(GOOD, name="Deepgram")}), False),
    ("an empty name", json.dumps({"groq": dict(GOOD, name="")}), False),
    ("a type of offer that is no word", json.dumps({"groq": dict(GOOD, free_type="Renewing quota")}), False),
    ("a card that is a string", json.dumps({"groq": dict(GOOD, card_required="no")}), False),
]


def main():
    script = step()
    scenario_list = scenarios()
    if "--selftest" in sys.argv[1:]:
        failures = 0
        for label, text, sound in SELFTEST_FILES:
            problems = watched_problems(text, SELFTEST_REGISTRIES)
            if bool(problems) == sound:
                failures += 1
                print("selftest: FAILED -- %s: %s" % (label, problems or "accepted"))
            else:
                print("selftest: ok -- %s %s" % (label, "accepted" if sound else "refused"))
        plays, labels = [], []
        for label, old, new in BREAKS:
            if script.count(old) != 1:
                print("selftest: FAILED -- %s: the step no longer holds %r once; update BREAKS." % (label, old))
                return 1
            broken = script.replace(old, new, 1)
            plays.extend({"script": broken, "scenario": index} for index in range(len(scenario_list)))
            labels.append(label)
        results = play(plays, scenario_list)
        for position, label in enumerate(labels):
            chunk = results[position * len(scenario_list):(position + 1) * len(scenario_list)]
            if wrong(scenario_list, chunk):
                print("selftest: ok -- some situation notices the step with %s" % label)
            else:
                failures += 1
                print("selftest: FAILED -- no situation notices the step with %s" % label)
        return 1 if failures else 0

    found = watched_problems((ROOT / WATCHED).read_text(encoding="utf-8"),
                             {name: (ROOT / name).read_text(encoding="utf-8") for name in REGISTRIES})
    results = play([{"script": script, "scenario": index} for index in range(len(scenario_list))], scenario_list)
    played = wrong(scenario_list, results)
    if not found:
        print("ok -- %s names only providers the registry holds" % WATCHED)
    for (purpose, _, _), result in zip(scenario_list, results):
        if not any(line.startswith(purpose + ":") for line in played):
            print("ok -- %s" % purpose)
    for line in found + played:
        print("FAILED -- %s" % line)
    return 1 if found or played else 0


if __name__ == "__main__":
    sys.exit(main())
