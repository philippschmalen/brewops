---
name: write-pr
description: Create or update concise pull request titles and descriptions that respect reviewers' time. Use when creating a new PR, updating an existing PR's title or body, or when the /pr command needs PR content guidance.
disable-model-invocation: false
---

# Writing Pull Requests

Write PRs a human can grasp in 10 seconds. TLDR-style, not cryptic.
Describe the behavior of the fix/feature/chore/perf by answering what a human would see or experience. List behavior changes and how to test-run them (for example, by opening an app or running a script).

## Workflow

0. Codex: restricted network → request network access for all `gh` commands → `gh auth status` → confirmed auth failure → `gh auth login`.
1. Inspect `git status --short`, `git diff`, and `git diff --cached`. If uncommitted changes belong to this work, commit them following Conventional Commits (use the `git-commit` skill if available).
2. Inspect branch history and full diff against the base branch (`git log <base>..HEAD --oneline`, `git diff <base>...HEAD`, resolving `<base>` to the target/default branch name). Read the commit messages to extract the _why_ — problem, feature, bug, etc.
3. Check for an existing PR: `gh pr view --json number,url,title,body`.
4. Draft title and body (including testing instructions) to a temporary file such as `/tmp/pr-body.md`.
5. Push the branch if needed. No PR yet → `gh pr create --base "<base>" --title "<title>" --body-file /tmp/pr-body.md`. PR exists → `gh pr edit --title "<title>" --body-file /tmp/pr-body.md`.
6. Report the final PR URL.

## Title

Use Conventional Commits (matching `git-commit`):

```text
<type>(<scope>): <summary>
```

- Same rules as `git-commit`: imperative mood, lowercase start (sentence case, not title case), ≤72 characters, no trailing period, optional short-noun `<scope>`, and `!` before `:` for breaking changes.

Examples:

- `feat(cli): prompt for skill install destination`
- `fix(pipelines): handle missing CRS metadata`
- `docs(readme): update setup instructions`

## Body

Use this shape:

````markdown
## Why

- The problem, bug, or need that drove this change (derive from commit intent, not the diff)
- Any compatibility or migration note that matters

## Changes

```mermaid
graph LR
    A[Module/File] --> B[Module/File]
```

- One line per affected module if the diagram needs a caption

## Testing

- Behavior or feature scenario tested
- Expected user-visible result
````

Skip the `Changes` diagram for one-file or trivial diffs — draw it only when it clarifies how modules relate.

## Visuals

**Screenshots in PRs.** If a PR makes visible UI changes, add before/after screenshots to the PR description. Put screenshots in a `screenshots` branch in a folder named after the PR ID, and display them as `![<image-name>](https://github.com/<owner>/<repo-name>/blob/screenshots/<pr-id>/<image-name>.png?raw=true)`. Determine `<owner>/<repo-name>` from the Git remote where you push the screenshots branch; inspect `git remote -v`.

Drop the screenshot if taking it requires spinning up a Docker container or other sophisticated dev environments. Note this to the user.

If a descriptive image (a diagram, figure, or graph) makes the work easier for humans to understand, include it in the PR body.

## Testing

Prove behavior, not tooling. Do not paste raw outputs of test suites, linters, or type-checkers.
Explain how another developer can verify the implemented _behavior_ with exact steps (prefer a `bash` code block when runnable). Adapt to the repo's development setup (for example, refer to a VS Code Dev Container or `.vscode/launch.json` debug config when present and highlight what changed).

Good bullets:

- `Installed a skill locally and verified it appears under .agents/skills/<name>/SKILL.md.`
- `Opened the settings page and verified the saved preference persists after refresh.`

## Style

- Write in active voice, imperative mood, short statements.
- Flag risks or non-obvious compatibility breaks.
- Skip file-by-file changelogs, generated noise, and implementation trivia.
