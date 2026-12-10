#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Run the step of LiteLLM_model_drift_rebuild.yml against a made-up GitHub, one situation at a time.

WHY THIS CHECK EXISTS
---------------------
That step decides whether the drift run starts again, which reads every provider's catalogue and
rewrites the pull requests it opens. Nothing else ever executes its script: a condition dropped in an
edit would either start a run on every merge for nothing, or never start one, which shows only as pull
requests waiting for the next day again. This check reads the step's script from the file the step
runs and its environment from the workflow, runs it with Node over a
GitHub that answers what each situation says, and compares what it started with what it should have.

WHAT IT RUNS
------------
A run is started, once, on the default branch, when a pull request of one of the three branches the
gate merges is open, from this repository, not a draft, with no section asking a person to read it,
and behind the default branch -- two of them still start one run -- and when no run of the drift
workflow is queued or running on the default branch's current commit: one running on an older
commit, or one already finished on the current one, does not hold it back. Nothing is started when
every pull request is level, when the one behind is a draft, asks a person to read it (the heading
followed by spaces included), comes from a fork that names its branch the same, or is the pull
request of the additions to verify, nor when a run already builds on the current commit. A run
started that GitHub does not list yet ends the step with a notice, not a failure, and starts no
second one.

Every call the step makes is checked against what it should be about -- the repository, the branch
read, the comparison, the workflow started and its ref -- and one that asks for anything else throws.

"--selftest" breaks the step a condition at a time and requires a situation above to notice each.

Run it from the repository root (it needs "node" on the PATH):

    python3 .github/scripts/check_drift_rebuild.py --selftest
    python3 .github/scripts/check_drift_rebuild.py
"""

import json
import pathlib
import shutil
import subprocess
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_workflow_step_files as step_files  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKFLOW = ROOT / ".github" / "workflows" / "LiteLLM_model_drift_rebuild.yml"
MAIN_SHA = "1111111111111111111111111111111111111111"
OLD_SHA = "2222222222222222222222222222222222222222"

HARNESS = r"""
const input = JSON.parse(require('fs').readFileSync(0, 'utf8'));
// The step waits between two looks at the runs; here no time passes.
global.setTimeout = (resolve) => resolve();
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;

async function play(script, scenario) {
  const run = new AsyncFunction('github', 'context', 'core', 'process', script);
  const dispatches = [];
  const notices = [];
  let failed = null;
  const expect = (what, got, want) => {
    if (got !== want) throw new Error(`unexpected ${what}: ${JSON.stringify(got)}, expected ${JSON.stringify(want)}`);
  };
  const about = (args) => { expect('owner', args.owner, 'o'); expect('repo', args.repo, 'r'); };
  const branches = [input.env.REMOVALS_BRANCH, input.env.SHEETS_BRANCH, input.env.ADDITIONS_BRANCH];
  const github = {
    rest: {
      repos: {
        getBranch: async (args) => { about(args); expect('branch', args.branch, 'main'); return { data: { commit: { sha: input.main_sha } } }; },
        compareCommitsWithBasehead: async (args) => {
          about(args);
          const pull = scenario.pulls.find((each) => args.basehead === `${input.main_sha}...${each.head.sha}`);
          if (!pull) throw new Error(`unexpected comparison ${args.basehead}`);
          return { data: { behind_by: pull.behind_by } };
        },
      },
      pulls: {
        list: async (args) => {
          about(args);
          expect('state', args.state, 'open');
          expect('base', args.base, 'main');
          const branch = branches.find((name) => args.head === `o:${name}`);
          if (!branch) throw new Error(`unexpected head ${args.head}`);
          // What GitHub answers for "owner:branch": every open pull request whose head is called so, a fork's included.
          return { data: scenario.pulls.filter((pull) => pull.head.ref === branch) };
        },
      },
      actions: {
        listWorkflowRuns: async (args) => {
          about(args);
          expect('workflow', args.workflow_id, input.env.DRIFT_WORKFLOW);
          expect('runs branch', args.branch, 'main');
          return { data: { workflow_runs: dispatches.length > 0 && scenario.listed !== false
            ? [{ status: 'queued', head_sha: input.main_sha, html_url: 'started' }, ...scenario.runs]
            : scenario.runs } };
        },
        createWorkflowDispatch: async (args) => {
          about(args);
          dispatches.push({ workflow: args.workflow_id, ref: args.ref });
          return {};
        },
      },
    },
  };
  const core = {
    notice: (message) => notices.push(String(message)),
    setFailed: (message) => { failed = String(message); },
  };
  const context = { repo: { owner: 'o', repo: 'r' }, payload: { repository: { default_branch: 'main' } } };
  let crashed = null;
  try {
    await run(github, context, core, { env: input.env });
  } catch (error) {
    crashed = String(error && error.stack || error);
  }
  return { dispatches, failed, crashed, notices };
}

(async () => {
  const out = [];
  for (const each of input.plays) out.push(await play(each.script, input.scenarios[each.scenario]));
  process.stdout.write(JSON.stringify(out));
})();
"""


def step():
    """The script and the environment of the one github-script step of the workflow."""
    workflow = step_files.load(WORKFLOW)
    steps = [each for job in workflow["jobs"].values() for each in job.get("steps", [])
             if str(each.get("uses", "")).startswith("actions/github-script@")]
    if len(steps) != 1:
        raise SystemExit("%s: expected one github-script step, found %d." % (WORKFLOW.name, len(steps)))
    return steps[0]["with"]["script"], {key: str(value) for key, value in steps[0]["env"].items()}


def pull(number, branch, behind_by, draft=False, body="", fork=False):
    return {"number": number, "draft": draft, "body": body, "behind_by": behind_by,
            "head": {"ref": branch, "sha": "%040x" % number, "repo": {"full_name": "f/r" if fork else "o/r"}}}


def scenarios(env):
    """(what it proves, scenario, whether a run must be started)."""
    removals, sheets, additions = env["REMOVALS_BRANCH"], env["SHEETS_BRANCH"], env["ADDITIONS_BRANCH"]
    heading = env["REVIEW_HEADING"]
    queued_now = {"status": "queued", "head_sha": MAIN_SHA, "html_url": "queued"}
    return [
        ("no pull request open: nothing started", {"pulls": [], "runs": []}, False),
        ("every pull request level with main: nothing started",
         {"pulls": [pull(1, removals, 0), pull(2, sheets, 0), pull(3, additions, 0)], "runs": []}, False),
        ("the deletions behind main: one run started", {"pulls": [pull(1, removals, 2)], "runs": []}, True),
        ("the sheet corrections behind main: one run started", {"pulls": [pull(2, sheets, 1)], "runs": []}, True),
        ("the ready additions behind main: one run started", {"pulls": [pull(3, additions, 1)], "runs": []}, True),
        ("two behind main: still one run started",
         {"pulls": [pull(1, removals, 1), pull(3, additions, 4)], "runs": []}, True),
        ("one behind and one level: one run started",
         {"pulls": [pull(1, removals, 0), pull(2, sheets, 3)], "runs": []}, True),
        ("a draft behind main: nothing started", {"pulls": [pull(3, additions, 2, draft=True)], "runs": []}, False),
        ("a pull request asking a person to read it: nothing started",
         {"pulls": [pull(1, removals, 2, body="Intro\n\n%s\n\n- a comment to read\n" % heading)], "runs": []}, False),
        ("the heading followed by spaces, as the gate reads it: nothing started",
         {"pulls": [pull(1, removals, 2, body="%s   \n- a line\n" % heading)], "runs": []}, False),
        ("the heading quoted inside a line, which the gate does not read: one run started",
         {"pulls": [pull(1, removals, 2, body="The gate refuses a body with the heading\n> %s\n" % heading)], "runs": []}, True),
        ("a fork's pull request with the same branch name: nothing started",
         {"pulls": [pull(9, removals, 5, fork=True)], "runs": []}, False),
        ("the pull request of the additions to verify, not merged by the gate: nothing started",
         {"pulls": [pull(4, "claude/LiteLLM-model-additions-to-verify", 3)], "runs": []}, False),
        ("a run already queued on main's commit: nothing started",
         {"pulls": [pull(1, removals, 2)], "runs": [queued_now]}, False),
        ("a run already running on main's commit: nothing started",
         {"pulls": [pull(1, removals, 2)], "runs": [dict(queued_now, status="in_progress")]}, False),
        ("a run running on an older commit: one run started",
         {"pulls": [pull(1, removals, 2)], "runs": [{"status": "in_progress", "head_sha": OLD_SHA, "html_url": "old"}]}, True),
        ("a run finished on main's commit: one run started",
         {"pulls": [pull(1, removals, 2)], "runs": [dict(queued_now, status="completed")]}, True),
        ("a run started that GitHub does not list yet: one run started, and no failure",
         {"pulls": [pull(1, removals, 2)], "runs": [], "listed": False}, True),
    ]


# Each condition of the step, broken: some situation above must start a run where it should not, or
# start none where it should.
BREAKS = [
    ("a draft taken", "if (pull.draft) continue;", ""),
    ("a fork taken", "if (pull.head.repo?.full_name !== `${owner}/${repo}` || pull.head.ref !== name) continue;", ""),
    ("the review section ignored", "if (review.test(pull.body ?? '')) {", "if (false) {"),
    ("a level pull request taken as behind", "if (comparison.behind_by > 0)", "if (comparison.behind_by >= 0)"),
    ("a run already building on main ignored", "run.status !== 'completed' && run.head_sha === mainSha", "false"),
    ("any run on main taken as building on main", "run.status !== 'completed' && run.head_sha === mainSha", "run.head_sha === mainSha"),
    ("a run on an older commit taken as building on main", "run.status !== 'completed' && run.head_sha === mainSha", "run.status !== 'completed'"),
    ("the review heading read anywhere in a line", "`^${process.env.REVIEW_HEADING", "`${process.env.REVIEW_HEADING"),
]


def play(plays, scenario_list, env):
    node = shutil.which("node")
    if node is None:
        raise SystemExit("check_drift_rebuild.py needs node on the PATH.")
    payload = {"env": env, "main_sha": MAIN_SHA, "plays": plays,
               "scenarios": [scenario for _, scenario, _ in scenario_list]}
    done = subprocess.run([node, "-e", HARNESS], input=json.dumps(payload), capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise SystemExit("node failed:\n" + done.stderr)
    return json.loads(done.stdout)


def wrong(scenario_list, results):
    """What each situation got wrong, as lines; empty when every one did what it should."""
    found = []
    for (purpose, _, starts), result in zip(scenario_list, results):
        if result["crashed"]:
            found.append("%s: the step threw: %s" % (purpose, result["crashed"].splitlines()[0]))
        elif result["failed"]:
            found.append("%s: the step failed: %s" % (purpose, result["failed"]))
        elif starts and result["dispatches"] != [{"workflow": "LiteLLM_model_drift.yml", "ref": "main"}]:
            found.append("%s: expected one run of LiteLLM_model_drift.yml on main, got %r" % (purpose, result["dispatches"]))
        elif not starts and result["dispatches"]:
            found.append("%s: expected no run, got %r" % (purpose, result["dispatches"]))
    return found


def main():
    script, env = step()
    scenario_list = scenarios(env)
    if "--selftest" in sys.argv[1:]:
        plays, labels = [], []
        for label, old, new in BREAKS:
            if script.count(old) != 1:
                print("selftest: FAILED -- %s: the step no longer holds %r once; update BREAKS." % (label, old))
                return 1
            broken = script.replace(old, new, 1)
            plays.extend({"script": broken, "scenario": index} for index in range(len(scenario_list)))
            labels.append(label)
        results = play(plays, scenario_list, env)
        failures = 0
        for position, label in enumerate(labels):
            chunk = results[position * len(scenario_list):(position + 1) * len(scenario_list)]
            if wrong(scenario_list, chunk):
                print("selftest: ok -- some situation notices the step with %s" % label)
            else:
                failures += 1
                print("selftest: FAILED -- no situation notices the step with %s" % label)
        return 1 if failures else 0

    results = play([{"script": script, "scenario": index} for index in range(len(scenario_list))], scenario_list, env)
    found = wrong(scenario_list, results)
    for (purpose, _, _), result in zip(scenario_list, results):
        if not any(line.startswith(purpose + ":") for line in found):
            print("ok -- %s" % purpose)
    for line in found:
        print("FAILED -- %s" % line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
