# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Repo Is

A public-safe safety kit for local-first Obsidian agent workflows, extracted from a private setup. It intentionally contains no real vault content, credentials, or local machine paths — only the `galaxy_safety` Python package, shell wrappers, JSON/markdown templates, and a synthetic demo vault (`examples/demo_vault/`, which must stay synthetic).

## Commands

There is no test suite or linter. CI (`.github/workflows/ci.yml`) is the source of truth for verification — run the same steps locally before committing:

```bash
python3 -m pip install -e .            # editable install (stdlib-only, no deps; Python >= 3.10)
python3 -m compileall galaxy_safety    # syntax check
python3 -m galaxy_safety.doctor --root .
python3 -m galaxy_safety.secret_scan .
```

Each module is also runnable via console scripts (`galaxy-doctor`, `galaxy-secret-scan`, `galaxy-result-gate`) or the `scripts/*.sh` wrappers, which just resolve the repo root and forward to `python3 -m galaxy_safety.<module>` (override the interpreter with `PYTHON_BIN`).

Exercise the result gate against the shipped example:

```bash
./scripts/gate_result.sh --task-id demo --result-json templates/result.example.json --workspace-root "$PWD"
```

## Architecture

`galaxy_safety/` holds three independent, stdlib-only CLI modules with a shared shape: each defines `main(argv: list[str] | None = None) -> int` using argparse and communicates outcomes through its exit code.

- **`doctor.py`** — environment/layout checks. Verifies required public files and (optionally, with `--strict-layout`) the recommended private vault directories (`00_System` … `04_Archive`). Exit 1 on any required check failure.
- **`secret_scan.py`** — regex scan for leaks (tokens, private key headers, credential-style assignments, absolute home-directory paths). Exit 1 if any finding; `--json` for machine output. Previews are redacted before printing.
- **`result_gate.py`** — validates an agent result JSON (`{"status": ..., "result_file": ...}`) before writeback: status must be `done`, the result file must exist, be non-empty, live inside `--workspace-root`, and contain no fatal markers (traceback, SyntaxError, etc.). Writes a `<name>.writeback.json` sidecar next to the input with the accept/reject record and prints its path. Exit 1 on rejection.

`templates/` documents the contracts these tools enforce: `task_packet.schema.json` (bounded-delegation task format), `safety_contract.md` (the agent boundaries), and example result/writeback JSON. `templates/` and `examples/` are excluded from the built package (`pyproject.toml`).

## Conventions and Constraints

- **The secret scanner runs against this repo in CI.** Anything you add that matches its patterns — a credential-style variable assigned with `=` or `:`, an absolute `/Users/…` home path, token-like strings — fails the build, even in docs and examples. Keep examples synthetic and pattern-safe (note how `secret_scan.py`'s own regexes are written so they don't match themselves).
- Keep the modules dependency-free: everything is standard library by design, and the safety checks must run without GitHub, Obsidian, or network access.
- The repo's own safety model applies to agents working in it: generated content goes to a review inbox, canonical notes (`02_Wiki/` in a real vault) are never modified directly, and results pass the gate before writeback. See `templates/safety_contract.md`.
