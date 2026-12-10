#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Refuse a workflow step that hands an action a value too long for Linux to start it with.

WHY THIS CHECK EXISTS
---------------------
The runner hands an action each of its inputs as an environment variable, "INPUT_<NAME>=<value>", and
each variable of an "env" the same way, and Linux refuses to start a process one of whose strings
reaches MAX_ARG_STRLEN, 32 pages of 4 KiB. The step then fails before its first line, with "Argument
list too long", and nothing else here sees it coming: the checks that play a github-script step run
its script with Node directly, through no environment variable. That is how the step of the
model-drift run that opens its pull requests stopped starting, once its script had grown past the
limit, with every check green. A script that long is written to a file by a "run" step, whose text
the runner writes to a file of its own, and loaded from there, as that step now does.

WHAT IT CHECKS
--------------
In every workflow of ".github/workflows/" and every local action of ".github/actions/": the "env" of
the workflow, of each job and of each step, and the "with" of each step that uses an action. Each
value, as written and with its name, must stay a margin below the limit. The margin is for the
expressions: a value is measured as it is written, and the runner hands over what an expression in
it evaluates to, which may be longer; those this repository writes in such values (a token, a SHA,
an output) are a few hundred bytes at most. The plain run prints the longest value, and the room it
leaves, so that a step growing towards the limit is seen before it reaches it.

WHAT IT DELIBERATELY DOES NOT CHECK
-----------------------------------
A "run" script, which the runner writes to a file. What an expression evaluates to at run time, which
only the run knows. The total of a process's environment and arguments, ARG_MAX, whose limit is many
times that of one string.
"""

import pathlib
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.stderr.write("PyYAML is required by this check (see requirements.txt): pip install -r requirements.txt\n")
    raise SystemExit(2)

ROOT = pathlib.Path(__file__).resolve().parents[2]
SOURCES = (ROOT / ".github" / "workflows", ROOT / ".github" / "actions")

# MAX_ARG_STRLEN: one string of a process's environment, its terminating NUL included.
LIMIT = 32 * 4096
MARGIN = 4096
CEILING = LIMIT - MARGIN


def size(name, value):
    """The bytes the string "<name>=<value>" takes in a process's environment."""
    return len(("%s=%s" % (name, value)).encode("utf-8")) + 1


def input_name(name):
    """The variable the runner hands an input in: spaces made underscores, the whole upper-cased."""
    return "INPUT_" + str(name).replace(" ", "_").upper()


def values(document):
    """[(where, variable, value)] of every value of the document that reaches an action's environment."""
    out = []

    def env(where, mapping):
        for name, value in (mapping or {}).items() if isinstance(mapping, dict) else ():
            out.append((where, str(name), "" if value is None else str(value)))

    def steps(where, listed):
        for index, step in enumerate(listed or []):
            if not isinstance(step, dict):
                continue
            here = "%s, step %s" % (where, step.get("name") or step.get("id") or index + 1)
            env(here, step.get("env"))
            if "uses" in step:
                for name, value in (step.get("with") or {}).items() if isinstance(step.get("with"), dict) else ():
                    out.append((here, input_name(name), "" if value is None else str(value)))

    if not isinstance(document, dict):
        return out
    env("the workflow", document.get("env"))
    for job_name, job in (document.get("jobs") or {}).items():
        if isinstance(job, dict):
            env("job %s" % job_name, job.get("env"))
            steps("job %s" % job_name, job.get("steps"))
    runs = document.get("runs")
    if isinstance(runs, dict):
        steps("the action", runs.get("steps"))
    return out


def problems(documents):
    """[str] for each value of [(path, document)] that is too long, and the longest value as (bytes, where,
    variable, path), or None."""
    found = []
    longest = None
    for path, document in documents:
        for where, name, value in values(document):
            length = size(name, value)
            if longest is None or length > longest[0]:
                longest = (length, where, name, path)
            if length > CEILING:
                found.append("%s, %s: %s takes %d bytes, over the %d this check allows (Linux refuses %d): write "
                             "it to a file in a \"run\" step and load the file" % (path, where, name, length, CEILING,
                                                                                    LIMIT))
    return found, longest


def documents():
    out = []
    for folder in SOURCES:
        if not folder.is_dir():
            continue
        for path in sorted(folder.rglob("*")):
            if path.suffix in (".yml", ".yaml") and path.is_file():
                out.append((str(path.relative_to(ROOT)), yaml.safe_load(path.read_text(encoding="utf-8"))))
    return out


def selftest():
    def workflow(step, job_env=None, top_env=None):
        job = {"runs-on": "ubuntu-latest", "steps": [step]}
        if job_env is not None:
            job["env"] = job_env
        document = {"jobs": {"publish": job}}
        if top_env is not None:
            document["env"] = top_env
        return document

    script_room = CEILING - size("INPUT_SCRIPT", "")
    cases = [
        ("a short script", workflow({"uses": "actions/github-script@v9", "with": {"script": "return 1;\n"}}), 0),
        ("a script at the ceiling", workflow({"uses": "actions/github-script@v9", "with": {"script": "x" * script_room}}),
         0),
        ("a script one byte over", workflow({"uses": "actions/github-script@v9",
                                             "with": {"script": "x" * (script_room + 1)}}), 1),
        ("bytes, not characters", workflow({"uses": "actions/github-script@v9",
                                            "with": {"script": "é" * (script_room // 2 + 1)}}), 1),
        ("a long run script", workflow({"run": "x" * (LIMIT * 2)}), 0),
        ("a long input of a run step, which hands over none", workflow({"run": "true", "with": {"script": "x" * LIMIT}}),
         0),
        ("a step env", workflow({"run": "true", "env": {"BODY": "x" * LIMIT}}), 1),
        ("a job env", workflow({"run": "true"}, job_env={"BODY": "x" * LIMIT}), 1),
        ("a workflow env", workflow({"run": "true"}, top_env={"BODY": "x" * LIMIT}), 1),
        ("an input whose name holds a space", workflow({"uses": "./.github/actions/x", "with": {"a b": "x" * LIMIT}}), 1),
        ("a composite action's step", {"runs": {"using": "composite", "steps": [
            {"uses": "actions/github-script@v9", "with": {"script": "x" * LIMIT}}]}}, 1),
        ("a value that is no string", workflow({"uses": "actions/checkout@v6", "with": {"fetch-depth": 0}}), 0),
    ]
    failures = 0
    for label, document, expected in cases:
        found, _ = problems([("case.yml", document)])
        if len(found) != expected:
            failures += 1
            print("selftest FAILED: %s: %d problem(s), expected %d: %s" % (label, len(found), expected, found))
    if input_name("github token") != "INPUT_GITHUB_TOKEN" or input_name("github-token") != "INPUT_GITHUB-TOKEN":
        failures += 1
        print("selftest FAILED: an input's variable is not named as the runner names it")
    # "A=b" and its NUL, then the two bytes of an "é": the cases above measure against the same function.
    if size("A", "b") != 4 or size("A", "é") != 5:
        failures += 1
        print("selftest FAILED: a value is not measured as its name, '=', its UTF-8 bytes and a NUL")
    if failures:
        return 1
    print("selftest: ok -- %d cases, the names of inputs and the measure of a value" % len(cases))
    return 0


def main(argv):
    if argv[1:] == ["--selftest"]:
        return selftest()
    if argv[1:]:
        print("usage: check_workflow_script_size.py [--selftest]", file=sys.stderr)
        return 2
    found, longest = problems(documents())
    for problem in found:
        print("error: %s" % problem)
    if found:
        return 1
    if longest is not None:
        length, where, name, path = longest
        print("Workflow values: the longest is %s of %s, %s, %d bytes of the %d allowed (%d to spare)."
              % (name, path, where, length, CEILING, CEILING - length))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
