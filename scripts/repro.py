"""Replay a structured bug report for a trusted Python command-line program."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def validate_outcome(value):
    if not isinstance(value, dict) or type(value.get("exit")) is not int or not isinstance(value.get("stdout"), str):
        raise ValueError("Each outcome needs integer exit and string stdout")
    if value["exit"] and not str(value.get("stderr_suffix") or "").strip():
        raise ValueError("Nonzero exits need a distinctive stderr_suffix")
    if "stderr_suffix" in value and not isinstance(value["stderr_suffix"], str):
        raise ValueError("stderr_suffix must be text")


def validate(project, case):
    entry = Path(case["entry"])
    if entry.is_absolute() or entry.suffix != ".py" or not (project / entry).resolve().is_relative_to(project):
        raise ValueError("Use a relative .py entry inside the project")
    if not (project / entry).is_file():
        raise ValueError("Missing Python entry point")
    for value in [case["expected"], case["observed"], case["control"]["expected"]]:
        validate_outcome(value)
    if case["expected"] == case["observed"]:
        raise ValueError("Expected and observed outcomes must differ")
    if not isinstance(case["args"], list):
        raise ValueError("args must be a list of groups")
    for group in case["args"]:
        if not group["tokens"] or type(group.get("optional", False)) is not bool:
            raise ValueError("Use nonempty token groups and boolean optional flags")
    for tokens in [case["control"]["args"], *(group["tokens"] for group in case["args"])]:
        if not isinstance(tokens, list) or not all(isinstance(t, str) for t in tokens):
            raise ValueError("Arguments must be lists of strings")


def matches(actual, wanted):
    return (actual["exit"] == wanted["exit"] and actual["stdout"] == wanted["stdout"]
            and actual["stderr"].rstrip().endswith(wanted.get("stderr_suffix", "").rstrip()))


def execute(project, entry, args):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "project"
        def exclude(folder, names):
            omitted = set(shutil.ignore_patterns(".git", ".env*", ".venv", "__pycache__", "node_modules")(folder, names))
            for name in set(names) - omitted:
                if (Path(folder) / name).is_symlink():
                    raise ValueError("Review symlinks before execution")
            return omitted
        shutil.copytree(project, root, ignore=exclude)
        env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "TEMP", "TMP") if k in os.environ}
        env.update(HOME=temp, USERPROFILE=temp, PYTHONUTF8="1")
        result = subprocess.run([sys.executable, "-B", str(root / entry), *args], cwd=root,
                                stdin=subprocess.DEVNULL, capture_output=True, encoding="utf8",
                                env=env, timeout=10)
        return dict(exit=result.returncode, stdout=result.stdout, stderr=result.stderr)


def flatten(groups):
    return [token for group in groups for token in group["tokens"]]


def replay(project, case, repeats, minimize):
    def runs(args):
        return [execute(project, case["entry"], args) for _ in range(repeats)]

    def classify(actual):
        expected = matches(actual, case["expected"])
        observed = matches(actual, case["observed"])
        if expected and observed:
            raise ValueError("Overlapping expected and observed signatures")
        return "reported" if observed else "expected" if expected else "different"

    control = case["control"]
    checks = runs(control["args"])
    report = dict(python=sys.version.split()[0], control=checks, repeats=repeats)
    if not all(matches(item, control["expected"]) for item in checks):
        return dict(report, status="control_failed")
    groups = case["args"].copy()
    results = runs(flatten(groups))
    labels = {classify(item) for item in results}
    report["original"] = results
    if labels != {"reported"}:
        status = "inconsistent" if len(labels) > 1 else "not_reproduced" if "expected" in labels else "different_failure"
        return dict(report, status=status)
    if minimize:
        while True:
            for index, group in enumerate(groups):
                if not group.get("optional"):
                    continue
                trial = groups[:index] + groups[index+1:]
                outcomes = runs(flatten(trial))
                if all(classify(item) == "reported" for item in outcomes):
                    groups = trial
                    break
            else:
                break
    final = runs(flatten(groups))
    status = "reproduced" if all(classify(item) == "reported" for item in final) else "inconsistent"
    return dict(report, status=status, args=flatten(groups), final=final)


def export(path, entry, args, expected):
    source = f"""# Run with python check.py PROJECT_DIRECTORY
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
expected = {expected!r}
result = subprocess.run([sys.executable, "-B", str(root / {entry!r}), *{args!r}],
                        cwd=root, capture_output=True, encoding="utf8", timeout=10,
                        stdin=subprocess.DEVNULL)
if (result.returncode != expected["exit"] or result.stdout != expected["stdout"]
        or not result.stderr.rstrip().endswith(expected.get("stderr_suffix", "").rstrip())):
    raise SystemExit(f"Regression: exit={{result.returncode}}, stdout={{result.stdout!r}}, stderr={{result.stderr!r}}")
"""
    with Path(path).open("x", encoding="utf8") as stream:
        stream.write(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("case", type=Path)
    parser.add_argument("--run-trusted", action="store_true")
    parser.add_argument("--minimize", action="store_true")
    parser.add_argument("--export")
    parser.add_argument("--repeats", type=int, choices=range(2, 11), default=3)
    options = parser.parse_args()
    try:
        project = options.project.resolve()
        case = json.loads(options.case.read_text(encoding="utf-8-sig"))
        validate(project, case)
        if not options.run_trusted:
            if options.export or options.minimize:
                parser.error("Execution options require --run-trusted")
            print(json.dumps(dict(status="preview", case=case), indent=2))
            return 0
        report = replay(project, case, options.repeats, options.minimize)
        if options.export and report["status"] == "reproduced":
            export(options.export, case["entry"], report["args"], case["expected"])
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "reproduced" else 1
    except (OSError, ValueError, TypeError, KeyError, subprocess.TimeoutExpired, shutil.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
