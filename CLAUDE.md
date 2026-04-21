# CLAUDE.md

Guidance for Claude Code and other AI assistants working in this repository.

## Repository status

This repository is currently a blank slate. As of the latest commit (`a07fcbf Initial commit`), it contains only:

- `README.md` — a single-line placeholder (`# Ai-orchestra-`)
- `CLAUDE.md` — this file

There is no source code, build system, dependency manifest, test suite, or CI configuration yet. The project name suggests an AI orchestration tool, but no architecture has been committed.

**Implication for assistants:** do not assume the existence of any language, framework, directory layout, or convention. Before writing code, confirm with the user:

1. Which language and runtime to target
2. Which package manager / build tool
3. Directory layout expectations
4. Testing and linting preferences

Once the first real code lands, update the sections below to match reality rather than speculation.

## Branching and git workflow

- Default branch: `main`
- Active feature branch for documentation work: `claude/add-claude-documentation-URUtx`
- Develop on the designated feature branch, not directly on `main`
- Use clear, descriptive commit messages
- Push with `git push -u origin <branch-name>`
- Do **not** open pull requests unless the user explicitly asks

## GitHub integration

Interactions with GitHub go through the `mcp__github__*` MCP tools. Scope is restricted to `erhantimur-dbd/ai-orchestra-`. Do not target any other repository.

Be frugal about posting to GitHub — only comment when genuinely necessary.

## Working style

- Keep changes tightly scoped to what the user asked for. No speculative refactors, no unused abstractions, no backwards-compatibility shims for code that has no users yet.
- Prefer editing existing files over creating new ones.
- Do not create documentation files (README, design docs, etc.) unless the user explicitly requests them. `CLAUDE.md` is the exception — it exists to orient assistants.
- Default to no comments in code. Only explain a non-obvious *why*.
- When asked to add a feature, ask clarifying questions if the stack is still undefined, rather than guessing.

## Updating this file

When the project gains real structure, replace the "Repository status" section with:

- Tech stack (language, framework, key libraries)
- Directory layout and what lives where
- How to install dependencies, run, test, and lint
- Any project-specific conventions (naming, error handling, logging, etc.)
- Entry points and how the main pieces connect

Keep it short and accurate. If a section would be speculative, leave it out.
