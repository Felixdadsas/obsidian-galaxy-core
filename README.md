# Obsidian Galaxy Core

Public-safe safety kit for building a local-first Obsidian knowledge system that agents can inspect without leaking private vault content.

This repository is extracted from a private Obsidian Galaxy workflow, but it does not include the private vault, local paths, credentials, browser sessions, email data, or personal notes.

## What This Is

- A safety contract for local-first agent workflows
- A repeatable project layout for Obsidian-adjacent automation
- A task packet schema for bounded delegation
- A result gate for checking agent writeback candidates
- A local doctor command for basic setup checks
- A public-safe scanner for obvious secret and path leaks
- A fake demo vault for testing documentation and examples

## What This Is Not

- It is not a real personal vault
- It does not include private notes or real research/email data
- It does not call external LLM APIs by default
- It does not require GitHub, Obsidian, or cloud sync to run the safety checks

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .

./scripts/doctor.sh
./scripts/scan_secrets.sh .
```

## Suggested Vault Layout

```text
00_System/      automation, scripts, local databases
01_Raw/         local input landing zone, never public
02_Wiki/        Obsidian notes, never modified directly by agents
03_Inbox/       generated drafts awaiting human review
04_Archive/     source archive, never public
```

The public demo uses `examples/demo_vault/` with synthetic files only.

## Safety Model

The default rule is simple: agents may inspect and generate drafts, but they should not write directly into the canonical vault graph. Generated content should land in a review inbox and pass a gate before any writeback.

Core boundaries:

- Keep private vault content out of GitHub
- Keep credentials in environment variables or a local secret manager, not in files
- Keep generated notes in an inbox until reviewed
- Prefer local indexing and deterministic checks before remote API calls
- Treat absolute local paths as private implementation details
- Run scans before publishing or sharing artifacts

## Commands

```bash
./scripts/doctor.sh
./scripts/scan_secrets.sh .
./scripts/gate_result.sh --task-id demo --result-json templates/result.example.json --workspace-root "$PWD"
```

## Repository Hygiene

Before publishing changes, run:

```bash
./scripts/scan_secrets.sh .
python3 -m compileall galaxy_safety
python3 -m galaxy_safety.doctor --root .
```

## License

MIT. See `LICENSE`.
