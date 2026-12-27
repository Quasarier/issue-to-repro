# issue-to-repro

[![Tests](https://github.com/Quasarier/issue-to-repro/actions/workflows/test.yml/badge.svg)](https://github.com/Quasarier/issue-to-repro/actions/workflows/test.yml)
![Agent Skills](https://img.shields.io/badge/Agent_Skills-SKILL.md-275D51)
![Codex](https://img.shields.io/badge/Codex-demo_passed-267054)
![Copilot](https://img.shields.io/badge/Copilot_CLI-demo_passed-267054)
![OpenCode](https://img.shields.io/badge/OpenCode-demo_passed-267054)
![MIT](https://img.shields.io/badge/license-MIT-5A4678)

Turn a bug report into a minimal reproduction and regression test for a Python CLI. Verify the reported failure, reduce command arguments and identify missing evidence. [View issue-to-repro on skills.sh](https://skills.sh/quasarier/agent-skills/issue-to-repro)

Turn a bug report into a small regression test. The Codex skill identifies missing evidence and defines a passing control. The Python helper repeats the reported behavior and trims optional arguments while preserving the failure.

## Try the free shipping bug

A customer spends 50 and gets charged 55, even though shipping is free at 50. The original [issue](examples/cart/issue.md) mentions currency and region. The [case](examples/cart/case.json) includes a passing control at 51.

From the repository root, use Python 3.11+ with the standard library.

```sh
python scripts/repro.py examples/cart/buggy examples/cart/case.json
python scripts/repro.py examples/cart/buggy examples/cart/case.json --run-trusted --minimize --export check_cart.py
python check_cart.py examples/cart/buggy
python check_cart.py examples/cart/fixed
```

The first command previews the case. The second reproduces the bug with just `--subtotal 50` and creates a new Python file. The third intentionally exits 1 with the wrong total. The fourth passes silently. Choose a new export filename on subsequent runs.

## Install

Run this from a project root with Git, Node.js 22+ and npm. It copies this skill into the project. Remove agent names you do not use. Review existing same-name folders before updating.

```sh
npx --yes skills@1.12.2 add Quasarier/agent-skills --skill issue-to-repro --agent codex claude-code github-copilot opencode --copy -y
```

For manual installation, copy the whole skill folder into the parent directory below. Start a new session in the project.

| Agent | Project directory | How to use |
| --- | --- | --- |
| Codex | `.agents/skills/` | Type `$` and choose the skill. |
| Claude Code | `.claude/skills/` | Enter `/issue-to-repro` followed by the task. |
| GitHub Copilot CLI | `.agents/skills/` | Check `copilot skill list` and request the skill by name. |
| OpenCode | `.agents/skills/` | Ask the agent to load the skill by name. |

## Demo

From the skill directory, ask “Minimize the trusted cart reproduction and check both versions.”

**Sample result** · Only --subtotal 50 is needed to reproduce the wrong fee.

[View all six skills and compatibility details](https://github.com/Quasarier/agent-skills#compatibility)

## What the samples demonstrate

| Report | Smallest verified sample input | Expected | Observed |
| --- | --- | --- | --- |
| [Shipping threshold](examples/cart/issue.md) | `--subtotal 50` | 50 | 55 |
| [Empty average](examples/average/issue.md) | No arguments | 0 | ZeroDivisionError |
| [Search](examples/search/issue.md) | `--ignore-case --query BLUE` | found | missing |
| [Incomplete report](examples/incomplete.md) | Missing input and error details | Request evidence | Unverified |

## Use your own report

The agent interprets the issue and writes a JSON case. The helper accepts a project directory and that case file. Each group in args holds a tokens array. Mark a group optional only when removing it leaves the reported scenario intact. For example, search must keep the ignore-case flag even when removing it yields the same failure.

Each outcome specifies exit and stdout, including the final newline. Nonzero exits require stderr_suffix. Match a distinctive final error line to avoid counting unrelated failures. The control uses a flat list of arguments and its own expected outcome.

By default each candidate runs three times. Use --repeats 2 through 10 to change this. Reduction greedily removes one optional group at a time and repeats until no single removal succeeds. Review the final input for semantic equivalence.

| Exit | Meaning |
| --- | --- |
| 0 | Preview completed or the reported symptom reproduced |
| 1 | Control failed, results varied, expected behavior appeared or a different failure occurred |
| 2 | Invalid case, execution error, timeout or export error |

## Execution boundaries

Use --run-trusted only for trusted projects. The runner executes local Python code with host permissions in fresh temporary copies. It skips .git, .venv, .env files, node_modules and Python caches. Use small projects with dependencies available to the current interpreter. Each process has a 10-second timeout. Output is buffered in memory and may contain sensitive data.

Exported checks run directly in the supplied directory with the caller's environment. Use disposable checkouts and verify the exported check independently. The helper targets deterministic UTF-8 text CLIs. Other runtimes require native test tools.

## Development

Run `python -m unittest discover -s tests -v`. The suite exercises both versions of each project and simulates intermittent results. MIT licensed.
