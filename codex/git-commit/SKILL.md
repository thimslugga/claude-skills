---
name: git-commit
description: |
    "Create safe, focused Git commits with Conventional Commit messages. Use when committing code changes, writing commit messages, saving work, or formatting Git history."
---

# Git Commit

Create one focused, reviewable commit at a time. Follow repository-specific
commit rules when they exist; otherwise use Conventional Commits.

## Workflow

1. Inspect the work and current branch before staging:

   ```bash
   git status
   git branch --show-current
   git diff --staged
   git diff
   ```

   If the repository forbids direct commits to its default branch, stop and
   ask before changing branches. Do not create or switch branches implicitly.

2. Stage only the intended files. Prefer explicit paths:

   ```bash
   git add <files>
   ```

   Do not commit secrets, credentials, local environment files, generated
   dependency directories, or large binaries without explicit approval.

3. Run the relevant validation when practical, then create the commit:

   ```bash
   git commit -m "fix(auth): prevent duplicate session refreshes"
   # Use the configured editor for a body or footer.
   git commit
   ```

4. Verify the result:

   ```bash
   git log -1 --format="%h %s"
   git show --stat HEAD
   ```

## Message Format

```text
<type>[optional scope][!]: <subject>

[optional body]

[optional footer(s)]
```

Use a concise lowercase `scope` when it makes the affected area clearer; it
is optional. Keep the header to 72 characters or fewer and wrap body lines at
72 characters.

Write the subject in imperative, present tense, without initial capitalization
or a trailing period. State the change, not a vague outcome.

```text
feat(auth): add passkey sign-in
fix: prevent duplicate webhook delivery
refactor(validation): extract shared parser
```

Avoid messages such as `update code`, `fix bug`, or `chore: make changes`.

## Types

| Type | Use for |
|---|---|
| `feat` | New user-facing capability |
| `fix` | Bug correction |
| `refactor` | Code restructuring without behavior change |
| `perf` | Measurable performance improvement |
| `test` | Test changes |
| `docs` | Documentation changes |
| `style` | Formatting or non-functional style changes |
| `build` | Build system or external dependency changes |
| `ci` | Continuous-integration configuration |
| `chore` | Routine maintenance |
| `deps` | Repository-defined dependency-update type, when used locally |
| `security` | Repository-defined security-fix or hardening type, when used locally |
| `revert` | Reversal of a previous commit |

`feat`, `fix`, and breaking changes are the Conventional Commits signals most
commonly used by release automation. Other types are allowed, subject to the
repository's commitlint or release configuration.

## Bodies and Footers

Add a body for non-obvious or consequential changes. Explain what changed and
why, including the prior behavior when useful. Place trailers after a blank
line at the end:

```text
fix(auth): prevent duplicate session refreshes

Serialize refresh attempts so concurrent expired requests share one
refresh.

Fixes #101
Co-authored-by: Name <email>
```

Use `Fixes #N` or `Closes #N` only when the repository host should close that
issue when the commit is merged.

## Breaking Changes and Reverts

Mark an incompatible API or behavior change with `!` and/or a
`BREAKING CHANGE:` footer:

```text
feat(api)!: remove deprecated v1 endpoints

BREAKING CHANGE: Clients must use /api/v2 endpoints.
```

For a revert, describe the reverted header and identify the original commit:

```text
revert: feat(api): add bulk export endpoint

This reverts commit abc123def456.
Reason: Caused a production performance regression.
```

## References

See `references/commit_examples.md` for additional examples and the
[Conventional Commits specification](https://www.conventionalcommits.org/en/v1.0.0/#specification).
