# Local-First Agent Safety Contract

This is a public-safe template for agent-assisted Obsidian workflows.

## Boundaries

- Agents may inspect repository code and synthetic examples.
- Agents must not read secrets, browser sessions, Keychain data, cookies, or private note trees.
- Agents must not upload private vault content or local machine paths.
- Agents may generate drafts into a review inbox.
- Agents must not directly modify canonical wiki notes without explicit approval.
- Destructive actions require explicit user approval.

## Writeback Rule

Generated output should pass a result gate before it becomes a writeback candidate.

Minimum gate checks:

- task finished with status `done`
- result file exists
- result file is non-empty
- result file lives inside the workspace root
- result file does not contain obvious fatal execution markers

## Public Release Rule

Before publishing a repository, run a scanner for:

- token-like strings
- private key headers
- absolute `/Users/...` paths
- credential assignments
- real private vault directories
