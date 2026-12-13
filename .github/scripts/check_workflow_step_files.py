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

Two scripts ask the same guards, and a file they share holds those once: a script loads it first, naming every name
it exports, and the file loads nothing itself and exports every name it declares. Loading it is then the same as
having its code where the loading line stands, which is how "resolve" hands it to the checks.

The checks that play these scripts with Node ("check_drift_publish_guard.py", "check_auto_merge_gate.py",
"check_drift_rebuild.py", "check_free_provider_watch.py") read the workflows through "resolve", which puts back in
each step the script its file holds, the code of a shared file in place of the line that loads it, so that they play
what the step runs, and refuses a step wired any other way.

WHAT IT CHECKS
--------------
In every workflow of ".github/workflows/":
- a github-script step whose script names a file of the directory is exactly the two lines that load that file
  and run it with what github-script hands a script;
- its job's first step checks out that directory alone, at "github.sha", without keeping its credentials, under no
  condition of its own, so that it ran before any step of the job could; a time cap is the one key it may carry
  besides, since a checkout that runs out of time fails the job rather than letting the next step run;
- the file exists, starts with comment lines only and then the line that exports the function, and ends with the
  line that closes it, so that loading it defines the function and runs nothing;
- a shared file it loads is loaded as the function's first statement, which names every name the shared file
  exports, and nowhere else; the shared file loads nothing, and ends with the statement that exports every name it
  declares at the start of a line, once each, and nothing else.
Every file of the directory is run by exactly one step or, shared, loaded by a script and run by none, and Node
parses every one of them ("node --check").

WHAT IT DELIBERATELY DOES NOT CHECK
-----------------------------------
What the scripts do: the checks that play them do. A step whose script is written in the workflow itself: a few
lines stay there, and "check_workflow_script_size.py" measures them. The body of a file is not indented under the
function it exports, on purpose: its multi-line strings would carry the indentation into the texts they write.
Whether the code of a shared file reads a name that only the script loading it declares, which works where the code
is put back and fails where it is loaded: the checks play each guard of it on its own, where such a name is
undefined. A declaration a shared file writes indented, or one that a multi-line string starts at the start of a
line, is read as written: the first is not taken for a name it declares, the second is, and either one makes the
lists differ, so the file is refused rather than misread.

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
# A shared file: loaded first by a script, naming every name it exports, one statement each way.
SHARED_LOAD = re.compile(r"const \{\n((?:  [^\n]*\n)+)\} = require\('\./([A-Za-z0-9_]+\.js)'\);\n")
SHARED_EXPORT = "module.exports = {\n"
NAMES_LINE = re.compile(r"  [A-Za-z_$][\w$]*(?:, [A-Za-z_$][\w$]*)*,\n")
DECLARATION = re.compile(r"^(?:const|let|var|class|function\*?|async function\*?)\s+([A-Za-z_$][\w$]*)", re.M)
RELATIVE_LOAD = re.compile(r"""require\(\s*['"`]\.""")


def loader(name):
    """The script of a step that runs the file "name" of the directory."""
    return ("const run = require('./%s/%s');\n" % (DIRECTORY, name)
            + "return await run({ github, context, core, getOctokit });\n")


def names(listed, where):
    """The names of a list written one or more to a line, each followed by a comma, after refusing a repeat."""
    lines = listed.splitlines(keepends=True)
    if not lines or not all(NAMES_LINE.fullmatch(line) for line in lines):
        raise SystemExit("%s: the names must be written two spaces in, separated by \", \" and each followed by a comma"
                         % where)
    found = re.findall(r"[A-Za-z_$][\w$]*", listed)
    repeated = sorted({each for each in found if found.count(each) > 1})
    if repeated:
        raise SystemExit("%s: %s named twice" % (where, ", ".join(repeated)))
    return found


def shared_code(text, name):
    """The code of a shared file and the names it exports, after checking that it loads nothing and exports every
    name it declares, so that loading it is the same as having its code in place."""
    where = "%s/%s" % (DIRECTORY, name)
    lines = text.splitlines(keepends=True)
    start = next((index for index, line in enumerate(lines) if not line.startswith("//")), len(lines))
    rest = "".join(lines[start:])
    at = rest.rfind(SHARED_EXPORT)
    if at < 0 or (at and rest[at - 1] != "\n") or not rest.endswith("};\n"):
        raise SystemExit("%s: a shared file ends with the statement %r ... \"};\" and nothing after it"
                         % (where, SHARED_EXPORT.strip()))
    code = rest[:at]
    exported = names(rest[at + len(SHARED_EXPORT):-len("};\n")], where + ", the names it exports")
    if "module.exports" in code or "exports." in code:
        raise SystemExit("%s: a shared file exports in its last statement only" % where)
    if RELATIVE_LOAD.search(code) or "require(" in code:
        raise SystemExit("%s: a shared file loads nothing" % where)
    declared = DECLARATION.findall(code)
    if sorted(declared) != sorted(exported):
        raise SystemExit("%s: it declares %s and exports %s: a shared file exports every name it declares, once"
                         % (where, ", ".join(sorted(set(declared) - set(exported))) or "nothing more",
                            ", ".join(sorted(set(exported) - set(declared))) or "nothing more"))
    return code.strip("\n") + "\n", exported


def body(text, name, root=ROOT, shared=None):
    """The body of the function a file exports, after checking that loading the file defines it and nothing else,
    with the code of the shared file it loads in place of the statement that loads it. "shared" collects the shared
    files loaded."""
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
    script = "".join(lines[start + 1:-1])
    loaded = SHARED_LOAD.match(script)
    rest = script[loaded.end():] if loaded else script
    if RELATIVE_LOAD.search(rest):
        raise SystemExit("%s/%s: a file of the directory is loaded only by the function's first statement, "
                         "\"const { ... } = require('./<file>.js');\"" % (DIRECTORY, name))
    if not loaded:
        return script
    other = loaded.group(2)
    if other == name or not (root / DIRECTORY / other).is_file():
        raise SystemExit("%s/%s: it loads %s, which is not another file of %s" % (DIRECTORY, name, other, DIRECTORY))
    code, exported = shared_code((root / DIRECTORY / other).read_text(encoding="utf-8"), other)
    wanted = names(loaded.group(1), "%s/%s, the names it takes from %s" % (DIRECTORY, name, other))
    if sorted(wanted) != sorted(exported):
        raise SystemExit("%s/%s: it takes %s from %s, which exports %s: a script takes every name a shared file exports"
                         % (DIRECTORY, name, ", ".join(sorted(wanted)), other, ", ".join(sorted(exported))))
    if shared is not None:
        shared.append((other, name))
    return code + rest


CHECKOUT_KEYS = {"name", "uses", "with", "timeout-minutes"}


def checkout_problem(step):
    if not isinstance(step, dict) or not CHECKOUT_USES.fullmatch(str(step.get("uses", ""))):
        return "its first step is not a checkout"
    if set(step) - CHECKOUT_KEYS:
        return "its checkout carries %s" % ", ".join(sorted(set(step) - CHECKOUT_KEYS))
    if step.get("with") != CHECKOUT_WITH:
        return "its checkout is not %s" % CHECKOUT_WITH
    return None


def resolve(document, where, root=ROOT, used=None, shared=None):
    """Put back in every step of "document" that runs a file of the directory the script that file holds; refuse
    one wired any other way. "used" collects the files run, as (file, where it is run), and "shared" the shared files
    they load, as (shared file, file that loads it)."""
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
            step["with"]["script"] = body(path.read_text(encoding="utf-8"), name, root, shared)
            if used is not None:
                used.append((name, label))
    return document


def load(path, root=ROOT, used=None, shared=None):
    """A workflow, read and resolved."""
    return resolve(yaml.safe_load(path.read_text(encoding="utf-8")), path.name, root, used, shared)


def problems(root=ROOT):
    used, shared = [], []
    for path in sorted((root / ".github" / "workflows").glob("*.yml")):
        load(path, root, used, shared)
    found = []
    runs = {}
    for name, label in used:
        runs.setdefault(name, []).append(label)
    loads = {}
    for name, by in shared:
        loads.setdefault(name, []).append(by)
    files = sorted(path.name for path in (root / DIRECTORY).glob("*.js")) if (root / DIRECTORY).is_dir() else []
    for name in files:
        if name not in loads and len(runs.get(name, [])) != 1:
            found.append("%s/%s is run by %d step(s), not one: %s"
                         % (DIRECTORY, name, len(runs.get(name, [])), "; ".join(runs.get(name, [])) or "none"))
    node = shutil.which("node")
    if node is None:
        found.append("node is not on the PATH: the files cannot be parsed")
    else:
        for name in files:
            done = subprocess.run([node, "--check", str(root / DIRECTORY / name)], capture_output=True, text=True)
            if done.returncode:
                said = done.stderr.strip().splitlines()
                found.append("%s/%s does not parse: %s"
                             % (DIRECTORY, name, next((line for line in said if "Error" in line), said[0] if said else "?")))
    return found, files


SELFTEST_FILE = "// The script of a step.\n// What it does.\n" + EXPORT + "return 'ok';\n" + CLOSE
SELFTEST_SHARED = ("// What both scripts ask.\n\nconst LIMIT = 2;\nfunction under(value) {\n  return value < LIMIT;\n}\n\n"
                   "module.exports = {\n  LIMIT, under,\n};\n")
SELFTEST_LOADS = ("// The script of a step.\n" + EXPORT + "const {\n  LIMIT, under,\n} = require('./shared.js');\n"
                  "return under(1);\n" + CLOSE)
SELFTEST_JOB = {
    "runs-on": "ubuntu-latest",
    "steps": [
        {"name": "Check out the scripts", "uses": "actions/checkout@v7", "with": dict(CHECKOUT_WITH)},
        {"name": "Run it", "uses": "actions/github-script@v9", "with": {"script": loader("it.js")}},
        {"name": "Inline", "uses": "actions/github-script@v9", "with": {"script": "return 'inline';\n"}},
    ],
}


def selftest_case(change_job=None, change_file=None, extra_file=None, shared=None):
    """Whether a made-up repository, its one job and its one file changed as asked, is accepted. With "shared",
    the file loads "shared.js", which holds that text."""
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        (root / ".github" / "workflows").mkdir(parents=True)
        (root / DIRECTORY).mkdir(parents=True)
        job = copy.deepcopy(SELFTEST_JOB)
        if change_job:
            change_job(job)
        (root / ".github" / "workflows" / "w.yml").write_text(yaml.safe_dump({"on": "push", "jobs": {"j": job}}),
                                                               encoding="utf-8")
        text = SELFTEST_LOADS if shared is not None else SELFTEST_FILE
        text = change_file(text) if change_file else text
        (root / DIRECTORY / "it.js").write_text(text, encoding="utf-8")
        if shared is not None:
            (root / DIRECTORY / "shared.js").write_text(shared, encoding="utf-8")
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
    document = {"jobs": {"j": copy.deepcopy(SELFTEST_JOB)}}
    with tempfile.TemporaryDirectory() as directory:
        root = pathlib.Path(directory)
        (root / DIRECTORY).mkdir(parents=True)
        (root / DIRECTORY / "it.js").write_text(SELFTEST_LOADS, encoding="utf-8")
        (root / DIRECTORY / "shared.js").write_text(SELFTEST_SHARED, encoding="utf-8")
        resolve(document, "w.yml", root)
    if document["jobs"]["j"]["steps"][1]["with"]["script"] != ("const LIMIT = 2;\nfunction under(value) {\n"
                                                               "  return value < LIMIT;\n}\nreturn under(1);\n"):
        print("selftest: FAILED -- resolve does not put the code of a shared file in place of the statement that loads it")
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
        ("the checkout allowed to fail", dict(change_job=step(0, **{"continue-on-error": True}))),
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
        ("a shared file that loads another",
         dict(shared=SELFTEST_SHARED.replace("const LIMIT = 2;", "const LIMIT = require('fs').constants.F_OK;"))),
        ("a shared file that declares a name it does not export",
         dict(shared=SELFTEST_SHARED.replace("const LIMIT = 2;\n", "const LIMIT = 2;\nconst MORE = 3;\n"))),
        ("a shared file that exports a name it does not declare",
         dict(shared=SELFTEST_SHARED.replace("  LIMIT, under,\n", "  LIMIT, under, MORE,\n"))),
        ("a shared file that exports a name twice",
         dict(shared=SELFTEST_SHARED.replace("  LIMIT, under,\n", "  LIMIT, under, LIMIT,\n"))),
        ("a shared file with code after its exports", dict(shared=SELFTEST_SHARED + "under(3);\n")),
        ("a shared file that exports elsewhere",
         dict(shared=SELFTEST_SHARED.replace("const LIMIT = 2;\n", "const LIMIT = 2;\nexports.LIMIT = LIMIT;\n"))),
        ("a script that takes some of the names only",
         dict(shared=SELFTEST_SHARED, change_file=lambda text: text.replace("  LIMIT, under,\n", "  under,\n"))),
        ("a script that loads the shared file after its first statement",
         dict(shared=SELFTEST_SHARED, change_file=lambda text: text.replace(EXPORT, EXPORT + "const x = 1;\n"))),
        ("a script that loads a shared file that does not exist",
         dict(shared=SELFTEST_SHARED, change_file=lambda text: text.replace("./shared.js", "./none.js"))),
        ("a script that loads a file of the directory some other way",
         dict(change_file=lambda text: text.replace("return 'ok';", "return require('./other.js');"),
              extra_file=("other.js", "module.exports = 1;\n"))),
        ("a shared file a step runs too",
         dict(shared=SELFTEST_SHARED, change_job=lambda job: job["steps"].append(
             {"name": "Run the shared file", "uses": "actions/github-script@v9", "with": {"script": loader("shared.js")}}))),
    ]
    failures = 0
    if not selftest_case():
        failures += 1
        print("selftest: FAILED -- a repository wired as it should be is refused")
    if not selftest_case(shared=SELFTEST_SHARED):
        failures += 1
        print("selftest: FAILED -- a script that loads a shared file as it should is refused")
    if not selftest_case(change_job=step(0, **{"timeout-minutes": 5})):
        failures += 1
        print("selftest: FAILED -- a checkout with a time cap is refused")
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
    print("%d file(s) of %s, each run by one step wired as it should be or shared by the scripts as it should be, and "
          "parsed by Node." % (len(files), DIRECTORY))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
