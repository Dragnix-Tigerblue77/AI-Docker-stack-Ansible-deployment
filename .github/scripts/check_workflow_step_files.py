#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Hold every github-script step that runs a file of ".github/scripts/steps/" to the one wiring that runs it as the
workflow's own commit wrote it, and hand the checks that play those scripts what each step runs.

WHY THIS CHECK EXISTS
---------------------
A github-script step receives its script in one environment variable, which Linux caps at 128 KiB, and the
scripts of the model-drift run and of the merge gate are thousands of lines long. They are therefore files, which
Node can parse, a diff shows as code and the checks load as they are. A job that holds a token that writes runs
such a file under one condition: it is code of the very commit the workflow's own definition was read from, which
is as trusted as the workflow's text and no more. So the job's first step checks out that directory alone, at
"github.sha", and keeps no credential on the disk; the step loads its file and runs the function it exports. No
code of a pull request, no installed package and no other file of the repository reaches such a job that way.

The checks that play these scripts with Node ("check_drift_publish_guard.py", "check_auto_merge_gate.py",
"check_drift_rebuild.py") read the workflows through "resolve", which puts back in each step the script its file
holds, so that they play what the step runs, and refuses a step wired any other way.

WHAT IT CHECKS
--------------
In every workflow of ".github/workflows/":
- a github-script step whose script names a file of the directory is exactly the two lines that load that file
  and run it with what github-script hands a script;
- its job's first step checks out that directory alone, at "github.sha", without keeping its credentials, under no
  condition of its own, so that it ran before any step of the job could;
- the file exists, starts with comment lines only and then the line that exports the function, and ends with the
  line that closes it, so that loading it defines the function and runs nothing.
Every file of the directory is run by exactly one step, and Node parses every one of them ("node --check").

WHAT IT DELIBERATELY DOES NOT CHECK
-----------------------------------
What the scripts do: the checks that play them do. A step whose script is written in the workflow itself: a few
lines stay there, and "check_workflow_script_size.py" measures them. The body of a file is not indented under the
function it exports, on purpose: its multi-line strings would carry the indentation into the texts they write.

Run it from the repository root (it needs "node" on the PATH):

    python3 .github/scripts/check_workflow_step_files.py --selftest
    python3 .github/scripts/check_workflow_step_files.py
"""

import copy
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.stderr.write("PyYAML is required by this check (see requirements.txt): pip install -r requirements.txt\n")
    raise SystemExit(2)

ROOT = pathlib.Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
DIRECTORY = ".github/scripts/steps"
# The checkout every job that runs one of these files starts with: the directory alone, at the commit the workflow
# was read from, and no credential left in ".git/config" for the steps after it.
CHECKOUT_WITH = {"ref": "${{ github.sha }}", "persist-credentials": False,
                 "sparse-checkout": "/%s/" % DIRECTORY, "sparse-checkout-cone-mode": False}
CHECKOUT_USES = re.compile(r"actions/checkout@v[0-9]+")
GITHUB_SCRIPT = re.compile(r"actions/github-script@v[0-9]+")
LOADER = re.compile(r"const run = require\('\./%s/([A-Za-z0-9_]+\.js)'\);\n"
                    r"return await run\(\{ github, context, core, getOctokit \}\);\n" % re.escape(DIRECTORY))
# What "resolve" puts back in a step: the function's body, which is what github-script itself would run.
EXPORT = "module.exports = async ({ github, context, core, getOctokit }) => {\n"
CLOSE = "};\n"


def loader(name):
    """The script of a step that runs the file "name" of the directory."""
    return ("const run = require('./%s/%s');\n" % (DIRECTORY, name)
            + "return await run({ github, context, core, getOctokit });\n")


def body(text, name):
    """The body of the function a file exports, after checking that loading the file defines it and nothing else."""
    lines = text.splitlines(keepends=True)
    try:
        start = lines.index(EXPORT)
    except ValueError:
        raise SystemExit("%s/%s: no line %r" % (DIRECTORY, name, EXPORT.strip()))
    if any(not line.startswith("//") for line in lines[:start]):
        raise SystemExit("%s/%s: only comment lines may come before %r" % (DIRECTORY, name, EXPORT.strip()))
    if len(lines) < start + 2 or lines[-1] != CLOSE:
        raise SystemExit("%s/%s: the file must end with the line %r that closes the function"
                         % (DIRECTORY, name, CLOSE.strip()))
    return "".join(lines[start + 1:-1])


def checkout_problem(step):
    if not isinstance(step, dict) or not CHECKOUT_USES.fullmatch(str(step.get("uses", ""))):
        return "its first step is not a checkout"
    if set(step) - {"name", "uses", "with"}:
        return "its checkout carries %s" % ", ".join(sorted(set(step) - {"name", "uses", "with"}))
    if step.get("with") != CHECKOUT_WITH:
        return "its checkout is not %s" % CHECKOUT_WITH
    return None


def resolve(document, where, root=ROOT, used=None):
    """Put back in every step of "document" that runs a file of the directory the script that file holds; refuse
    one wired any other way. "used" collects the files run, as (file, where it is run)."""
    for job_name, job in (document.get("jobs") or {}).items():
        steps = job.get("steps") or []
        for index, step in enumerate(steps):
            if not isinstance(step, dict) or not GITHUB_SCRIPT.fullmatch(str(step.get("uses", ""))):
                continue
            script = (step.get("with") or {}).get("script", "")
            if DIRECTORY not in script:
                continue
            label = "%s, job %s, step %r" % (where, job_name, step.get("name"))
            matched = LOADER.fullmatch(script)
            if not matched:
                raise SystemExit("%s: a step that runs a file of %s must be the two lines %r"
                                 % (label, DIRECTORY, loader("<file>.js")))
            problem = checkout_problem(steps[0]) if index else "the step that runs the file is the job's first"
            if problem:
                raise SystemExit("%s: %s" % (label, problem))
            name = matched.group(1)
            path = root / DIRECTORY / name
            if not path.is_file():
                raise SystemExit("%s: %s/%s does not exist" % (label, DIRECTORY, name))
            step["with"]["script"] = body(path.read_text(encoding="utf-8"), name)
            if used is not None:
                used.append((name, label))
    return document


def load(path, root=ROOT, used=None):
    """A workflow, read and resolved."""
    return resolve(yaml.safe_load(path.read_text(encoding="utf-8")), path.name, root, used)


def problems(root=ROOT):
    used = []
    for path in sorted((root / ".github" / "workflows").glob("*.yml")):
        load(path, root, used)
    found = []
    runs = {}
    for name, label in used:
        runs.setdefault(name, []).append(label)
    files = sorted(path.name for path in (root / DIRECTORY).glob("*.js")) if (root / DIRECTORY).is_dir() else []
    for name in files:
        if len(runs.get(name, [])) != 1:
            found.append("%s/%s is run by %d step(s), not one: %s"
                         % (DIRECTORY, name, len(runs.get(name, [])), "; ".join(runs.get(name, [])) or "none"))
    node = shutil.which("node")
    if node is None:
        found.append("node is not on the PATH: the files cannot be parsed")
    else:
        for name in files:
            done = subprocess.run([node, "--check", str(root / DIRECTORY / name)], capture_output=True, text=True)
            if done.returncode:
                found.append("%s/%s does not parse: %s" % (DIRECTORY, name, (done.stderr.strip().splitlines() or ["?"])[-1]))
    return found, files


SELFTEST_FILE = "// The script of a step.\n// What it does.\n" + EXPORT + "return 'ok';\n" + CLOSE
SELFTEST_JOB = {
    "runs-on": "ubuntu-latest",
    "steps": [
        {"name": "Check out the scripts", "uses": "actions/checkout@v7", "with": dict(CHECKOUT_WITH)},
        {"name": "Run it", "uses": "actions/github-script@v9", "with": {"script": loader("it.js")}},
        {"name": "Inline", "uses": "actions/github-script@v9", "with": {"script": "return 'inline';\n"}},
    ],
}


def selftest_case(change_job=None, change_file=None, extra_file=None):
    """Whether a made-up repository, its one job and its one file changed as asked, is accepted."""
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / DIRECTORY).mkdir(parents=True)
        job = copy.deepcopy(SELFTEST_JOB)
        if change_job:
            change_job(job)
        (root / ".github" / "workflows" / "w.yml").write_text(yaml.safe_dump({"on": "push", "jobs": {"j": job}}),
                                                               encoding="utf-8")
        text = change_file(SELFTEST_FILE) if change_file else SELFTEST_FILE
        (root / DIRECTORY / "it.js").write_text(text, encoding="utf-8")
        if extra_file:
            (root / DIRECTORY / extra_file[0]).write_text(extra_file[1], encoding="utf-8")
        try:
            found, _ = problems(root)
        except SystemExit:
            return False
        return not found


def selftest():
    if shutil.which("node") is None:
        print("selftest: FAILED -- node is not on the PATH")
        return 1
    document = {"jobs": {"j": copy.deepcopy(SELFTEST_JOB)}}
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        (root / DIRECTORY).mkdir(parents=True)
        (root / DIRECTORY / "it.js").write_text(SELFTEST_FILE, encoding="utf-8")
        resolve(document, "w.yml", root)
    steps = document["jobs"]["j"]["steps"]
    if steps[1]["with"]["script"] != "return 'ok';\n" or steps[2]["with"]["script"] != "return 'inline';\n":
        print("selftest: FAILED -- resolve does not put back the body of the file, or touches an inline script")
        return 1

    def step(index, **values):
        return lambda job: job["steps"][index].update(values)

    def checkout(**values):
        return lambda job: job["steps"][0]["with"].update(values)

    def without_checkout(job):
        del job["steps"][0]

    def swapped(job):
        job["steps"][0], job["steps"][1] = job["steps"][1], job["steps"][0]

    def twice(job):
        job["steps"].append(copy.deepcopy(job["steps"][1]))

    run_other = loader("it.js").replace("getOctokit }", "getOctokit, exec }")
    refused = [
        ("the step runs one more line", dict(change_job=step(1, **{"with": {"script": loader("it.js") + "return 1;\n"}}))),
        ("the step hands the file something else", dict(change_job=step(1, **{"with": {"script": run_other}}))),
        ("the step loads a file elsewhere",
         dict(change_job=step(1, **{"with": {"script": loader("it.js").replace(DIRECTORY, ".github/scripts")}}))),
        ("the step names a file that does not exist", dict(change_job=step(1, **{"with": {"script": loader("no.js")}}))),
        ("no checkout", dict(change_job=without_checkout)),
        ("the checkout after the step", dict(change_job=swapped)),
        ("the checkout under a condition", dict(change_job=step(0, **{"if": "${{ always() }}"}))),
        ("the checkout of another commit", dict(change_job=checkout(ref="main"))),
        ("the checkout of a pull request's head",
         dict(change_job=checkout(ref="${{ github.event.workflow_run.head_sha }}"))),
        ("the checkout keeping its credentials", dict(change_job=checkout(**{"persist-credentials": True}))),
        ("the checkout of the whole repository",
         dict(change_job=lambda job: job["steps"][0]["with"].pop("sparse-checkout"))),
        ("the checkout of another directory", dict(change_job=checkout(**{"sparse-checkout": "/.github/"}))),
        ("the checkout in cone mode", dict(change_job=checkout(**{"sparse-checkout-cone-mode": True}))),
        ("the checkout of another action", dict(change_job=step(0, uses="someone/checkout@v7"))),
        ("the file run twice", dict(change_job=twice)),
        ("a file no step runs", dict(extra_file=("other.js", SELFTEST_FILE))),
        ("code before the function", dict(change_file=lambda text: text.replace("// What it does.\n", "run();\n"))),
        ("the function not exported", dict(change_file=lambda text: text.replace("module.exports = ", "const f = "))),
        ("the function not closed last", dict(change_file=lambda text: text + "run();\n")),
        ("a file that does not parse", dict(change_file=lambda text: text.replace("return 'ok';", "return 'ok'(;"))),
    ]
    failures = 0
    if not selftest_case():
        failures += 1
        print("selftest: FAILED -- a repository wired as it should be is refused")
    for label, case in refused:
        if selftest_case(**case):
            failures += 1
            print("selftest: FAILED -- accepted with %s" % label)
    if failures:
        return 1
    print("selftest: ok -- a step that runs a file of %s wired as it should be is accepted, and %d other wirings refused"
          % (DIRECTORY, len(refused)))
    return 0


def main(argv):
    if argv[1:] == ["--selftest"]:
        return selftest()
    if argv[1:]:
        sys.stderr.write("usage: %s [--selftest]\n" % argv[0])
        return 2
    found, files = problems()
    for problem in found:
        print("error: %s" % problem)
    if found:
        return 1
    print("%d file(s) of %s, each run by one step wired as it should be, and parsed by Node." % (len(files), DIRECTORY))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
