#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Tigerblue77 and the AI Docker stack Ansible deployment contributors
# SPDX-License-Identifier: AGPL-3.0-only

"""Refuse a workflow job that runs a script of the repository before installing what the script imports.

WHY THIS CHECK EXISTS
---------------------
A job of a workflow starts on an interpreter that holds the standard library and nothing else, and
each job installs what its own steps need: the whole of "requirements.txt", or only the pins a job
that holds keys may run. A script of ".github/scripts/" that imports PyYAML at its top stops at once
on an interpreter without it. Nothing else here sees that before the job runs for real: every check
runs the scripts in a job that installed everything, and a workflow that runs on a schedule only, as
the model-drift run does, first meets its new job on main. That is how the drift run's job that asks
LiteLLM which kinds of model it routes failed on its first run, before any catalogue was read.

WHAT IT CHECKS
--------------
In every workflow of ".github/workflows/", each job is read step by step, in order. A step installs
what its "run" installs with pip: the whole of "requirements.txt" ("-r requirements.txt"), or a pin
it names (the drift run's jobs read each pin from the file, "grep -E '^PyYAML=='"). A step that uses
a local action ("./.github/actions/...") installs what that action's own steps install. A step runs
a script when its "run" starts ".github/scripts/<name>.py" with the bare "python3" or "python": the
interpreter the job set up, not a virtual environment's, which installs for itself. What a script
needs is every import it makes as it loads -- at the top of the file, inside a "try" or an "if" there
too, not inside a function -- that is neither the standard library nor another script of
".github/scripts/" (whose own imports made as it loads it then needs too), mapped to the
distribution "requirements.txt" pins ("yaml" is PyYAML). The script must run after a step, or
earlier in the same step, that installs each of them.

WHAT IT DELIBERATELY DOES NOT CHECK
-----------------------------------
An import inside a function: the scripts load heavy tools that way on purpose, for the one path
that needs them (the compose check imports ansible-core only to render), and a job that never takes
that path never needs them. A script loaded by path at run time ("importlib.util.spec_from_file_location")
is not followed either: no source names it as an import. Whether the version installed is the one
pinned is pip's to refuse and Dependabot's to move.
"""

import ast
import pathlib
import re
import sys

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.stderr.write("PyYAML is required by this check (see requirements.txt): pip install -r requirements.txt\n")
    raise SystemExit(2)

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".github" / "scripts"
WORKFLOWS = ROOT / ".github" / "workflows"

# The distribution that provides a module the scripts import, where the two names differ.
DISTRIBUTIONS = {"yaml": "PyYAML", "jinja2": "Jinja2", "ansible": "ansible-core"}
EVERYTHING = "requirements.txt"
RUNS = re.compile(r"(?:^|[\s;&|(])python3?(?:\s+-[A-Za-z]+)*\s+\.github/scripts/([\w.-]+)\.py\b", re.M)
INSTALLS_ALL = re.compile(r"pip3?\s+install\b[^\n]*-r\s+requirements\.txt")
PIP = re.compile(r"pip3?\s+install\b[^\n]*")


def script_needs(name, sources, seen=None):
    """The distributions script "name" needs, its local imports' included, from "sources" (name -> text)."""
    seen = set() if seen is None else seen
    if name in seen or name not in sources:
        return set()
    seen.add(name)
    modules = set()
    pending = list(ast.parse(sources[name]).body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            continue
        if isinstance(node, ast.Import):
            modules |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            modules.add(node.module.split(".")[0])
        pending.extend(ast.iter_child_nodes(node))
    needs = set()
    for module in modules:
        if module in sources:
            needs |= script_needs(module, sources, seen)
        elif module not in sys.stdlib_module_names and module != "__future__":
            needs.add(DISTRIBUTIONS.get(module, module))
    return needs


def installed_by(text):
    """What a "run" text installs, with where each install starts: [(offset, set of distributions)]."""
    found = []
    for match in PIP.finditer(text):
        line = match.group(0)
        if INSTALLS_ALL.search(line):
            found.append((match.start(), {EVERYTHING}))
            continue
        names = set(re.findall(r"\^([A-Za-z0-9_.-]+)==", line))
        names |= {word.split("==")[0] for word in re.findall(r"(?<![\w^'\"-])([A-Za-z][A-Za-z0-9_.-]*==[\w.]+)", line)}
        if names:
            found.append((match.start(), names))
    return found


def action_runs(uses, actions):
    """The "run" texts of the steps of a local action, from "actions" (path -> parsed action.yml)."""
    action = actions.get(uses.removeprefix("./").rstrip("/"))
    steps = ((action or {}).get("runs") or {}).get("steps") or []
    return [step.get("run", "") for step in steps if isinstance(step, dict)]


def job_problems(workflow, job_name, job, sources, actions):
    problems = []
    have = set()
    for index, step in enumerate(job.get("steps") or []):
        if not isinstance(step, dict):
            continue
        label = step.get("name") or "step %d" % (index + 1)
        uses = step.get("uses", "")
        if isinstance(uses, str) and uses.startswith("./"):
            for text in action_runs(uses, actions):
                for _, names in installed_by(text):
                    have |= names
        text = step.get("run", "")
        if not isinstance(text, str):
            continue
        installs = installed_by(text)
        for run in RUNS.finditer(text):
            script = run.group(1)
            if script not in sources:
                continue
            here = set(have)
            for offset, names in installs:
                if offset < run.start():
                    here |= names
            if EVERYTHING in here:
                continue
            missing = sorted(script_needs(script, sources) - here)
            if missing:
                problems.append('%s, job "%s", step "%s": runs %s.py, which imports what %s provides, and no earlier step '
                                "of the job installs it" % (workflow, job_name, label, script, " and ".join(missing)))
        for _, names in installs:
            have |= names
    return problems


def problems_of(workflows, sources, actions):
    """Every problem of "workflows" (file name -> parsed workflow)."""
    problems = []
    for workflow, parsed in sorted(workflows.items()):
        for job_name, job in ((parsed or {}).get("jobs") or {}).items():
            if isinstance(job, dict):
                problems += job_problems(workflow, job.get("name", job_name), job, sources, actions)
    return problems


def read_repository():
    sources = {path.stem: path.read_text(encoding="utf-8") for path in SCRIPTS.glob("*.py")}
    workflows = {path.name: yaml.safe_load(path.read_text(encoding="utf-8")) for path in sorted(WORKFLOWS.glob("*.yml"))}
    actions = {}
    for path in (ROOT / ".github" / "actions").glob("*/action.yml"):
        actions[str(path.parent.relative_to(ROOT))] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return workflows, sources, actions


SELFTEST_SOURCES = {
    "plain": "import json\nimport sys\n",
    "reads_yaml": "import sys\ntry:\n    import yaml\nexcept ImportError:\n    raise SystemExit(2)\n",
    "renders": "if True:\n    import jinja2\n",
    "lazy": "def render():\n    import ansible\n    return ansible\n",
    "uses_local": "import reads_yaml\n",
}


def selftest_cases():
    def job(*steps):
        return {"w.yml": {"jobs": {"j": {"name": "the job", "steps": list(steps)}}}}
    run_yaml = {"name": "run it", "run": "python3 .github/scripts/reads_yaml.py --flag > out.json"}
    pin = {"run": "pip install \"$(grep -E '^PyYAML==' requirements.txt)\""}
    return [
        ("a stdlib-only script with nothing installed", job({"run": "python3 .github/scripts/plain.py"}), None),
        ("a script that imports PyYAML with nothing installed", job(run_yaml), "PyYAML"),
        ("the same after the whole of requirements.txt", job({"run": "pip install -r requirements.txt"}, run_yaml), None),
        ("the same after its pin read from requirements.txt", job(pin, run_yaml), None),
        ("the same after a pin written out", job({"run": "pip install PyYAML==6.0.4"}, run_yaml), None),
        ("the same before the step that installs it", job(run_yaml, pin), "PyYAML"),
        ("an install and the run in one step, in that order",
         job({"run": "pip install \"$(grep -E '^PyYAML==' requirements.txt)\"\npython3 .github/scripts/reads_yaml.py"}), None),
        ("a run and the install in one step, in that order",
         job({"run": "python3 .github/scripts/reads_yaml.py\npip install \"$(grep -E '^PyYAML==' requirements.txt)\""}), "PyYAML"),
        ("an import of Jinja2 under an \"if\" with only PyYAML installed", job(pin, {"run": "python3 .github/scripts/renders.py"}), "Jinja2"),
        ("an import inside a function, which loading does not reach", job({"run": "python3 .github/scripts/lazy.py"}), None),
        ("a script whose local import needs PyYAML", job({"run": "python3 -I .github/scripts/uses_local.py"}), "PyYAML"),
        ("a local action that installs everything", job({"uses": "./.github/actions/env"}, run_yaml), None),
        ("a virtual environment's interpreter, which installs for itself",
         job({"run": "\"$RUNNER_TEMP/venv/bin/python\" -I .github/scripts/reads_yaml.py"}), None),
        ("a script the repository does not hold", job({"run": "python3 .github/scripts/gone.py"}), None),
    ]


def run_selftest():
    actions = {".github/actions/env": {"runs": {"steps": [{"run": "pip install -r requirements.txt"}]}}}
    failures = 0
    for label, workflows, needle in selftest_cases():
        problems = problems_of(workflows, SELFTEST_SOURCES, actions)
        ok = not problems if needle is None else any(needle in problem for problem in problems)
        if not ok:
            failures += 1
            print("selftest: FAILED -- %s: %s" % (label, problems or "no problem found"))
    if failures:
        return 1
    print("check_workflow_installs selftest: %d case(s) as expected." % len(selftest_cases()))
    return 0


def main(argv):
    if argv[1:] == ["--selftest"]:
        return run_selftest()
    if argv[1:]:
        print("usage: check_workflow_installs.py [--selftest]", file=sys.stderr)
        return 2
    problems = problems_of(*read_repository())
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print("Workflow installs: every job installs what the scripts it runs import, before it runs them.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
