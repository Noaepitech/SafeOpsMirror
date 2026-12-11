# Contributing to SafeOps

> Last updated: 2026-12-11 – Modified by Noa

This document explains how to contribute to this repository. Following it keeps `main` safe and the history readable.

## Table of contents

1. [Golden rules](#1-golden-rules)
2. [Workflow](#2-workflow)
3. [Types](#3-types)
4. [Branches](#4-branches)
5. [Commit messages](#5-commit-messages)
6. [Local hooks (pre-commit)](#6-local-hooks-pre-commit)
7. [Pull Requests](#7-pull-requests)
8. [Security rules](#8-security-rules)

## 1. Golden rules

- **Never commit or push directly to `main`.** `main` holds the code that can reach production.
- **One feature = one branch.** Every change is developed on its own branch created from `main`.
- **Every change goes through a reviewed Pull Request (PR)** before it is merged.
- **No merge while a CI gate is red or missing.** Every check of the `Security CI` workflow must pass on the PR (section 7.1).
- **Never commit secrets** (tokens, passwords, keys).
- **Never bypass the hooks.** `git commit --no-verify` (or `-n`) is forbidden. A blocked commit is fixed, not forced.

On the team source repository (`Noaepitech/SafeOpsMirror`), GitHub enforces the pull request, the approval and the green checks with a branch protection rule on `main`, administrators included (`SECURITY.md`, section 1). The other rules rely on every member, backed by the local hooks of section 6 and by the review.

## 2. Workflow

1. Update `main`:

   ```bash
   git switch main
   git pull
   ```

2. Create your branch from it (see section 4):

   ```bash
   git switch -c <type>/<feature-name>
   ```

3. Make your changes in small, focused commits (see section 5).
4. Push your branch and open a Pull Request:

   ```bash
   git push -u origin <type>/<feature-name>
   ```

5. Wait for review and fix any comments on the same branch.
6. If GitHub says that the branch is out of date, click **Update branch** and wait for the checks to run again.
7. Merge only once the review is approved **and** every CI check is green (section 7.1).

## 3. Types

The same list of types is used for branches and for commits:

`feat`, `fix`, `docs`, `build`, `ci`, `style`, `refactor`, `test`, `perf`, `chore`

## 4. Branches

One branch per feature, created from `main`. Each branch name must follow this pattern:

```
<type>/<feature-name>
```

Example: `fix/sql-injection-get-user`

## 5. Commit messages

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

`BREAKING CHANGE:` goes in the optional footers. It indicates that the change forces other contributors to adapt their code or configuration.

**Good example** (says what was changed):

```
fix: remove SQL query concatenation
```

**Bad example** (says nothing about the change):

```
fix: modify files
```

This format is checked automatically by the `conventional-pre-commit` hook (section 6): a message without a valid type is rejected before the commit is created.

## 6. Local hooks (pre-commit)

The hooks run on your machine at each `git commit`. They stop mistakes (a commit on `main`, a secret, an invalid YAML file, an unclear message) before they enter the history, which can never be fully cleaned afterwards. They only protect the team if **every member installs them**.

The configuration lives in `.pre-commit-config.yaml` at the root of the repository. Every hook is pinned to a commit SHA, with its version tag as a comment.

### 6.1 Prerequisites

| Tool | Why | Check |
| --- | --- | --- |
| Git | version control | `git --version` |
| Python 3.10 or later | runs `pre-commit`, `ruff` and `conventional-pre-commit` | `python --version` (Windows: `py --version`) |
| `pre-commit` | installs and runs the hooks | `pre-commit --version` |
| `hadolint` v2.15.1 | lints the Dockerfile; the hook calls the binary installed on your machine | `hadolint --version` |

Go is not needed: `pre-commit` downloads its own Go toolchain to build the `betterleaks` hook.

Install `pre-commit`:

```bash
pip install pre-commit        # Windows: py -m pip install pre-commit
```

Install `hadolint`: download the binary for your system from the [v2.15.1 release](https://github.com/hadolint/hadolint/releases/tag/v2.15.1), rename it `hadolint` (`hadolint.exe` on Windows) and put it in a folder of your `PATH`. On macOS, `brew install hadolint` also works.

### 6.2 Installation (once per clone)

Install the hooks only on a branch that contains `.pre-commit-config.yaml` (it is on `main`). Once the hooks are installed, any commit on a branch without this file is refused.

From the root of the repository:

```bash
pre-commit install --hook-type pre-commit --hook-type commit-msg
```

The two `--hook-type` options matter: `pre-commit install` alone does not install the commit message hook.

Then run every hook once on the whole repository. The first run downloads and builds the hooks, so it takes a few minutes:

```bash
pre-commit run --all-files
```

The installation is correct when every hook shows `Passed` or `Skipped`.

### 6.3 Hooks in use

| Hook | Stage | What it blocks |
| --- | --- | --- |
| `no-commit-to-branch` | commit | any commit on `main` |
| `check-added-large-files` | commit | files larger than 500 KB |
| `check-yaml` | commit | invalid YAML files |
| `check-json` | commit | invalid JSON files |
| `detect-private-key` | commit | private key headers (RSA, SSH, PGP) |
| `betterleaks` | commit | secrets (tokens, passwords, API keys) |
| `ruff-check` | commit | Python lint and security issues |
| `hadolint` | commit | Dockerfile bad practices |
| `conventional-pre-commit` | commit-msg | commit messages that do not follow section 5 |

The hooks only check the files staged in the commit. Their known limits are listed in `SECURITY.md`.

### 6.4 Daily use

- The hooks run by themselves at each `git commit`.
- To check your changes before committing: `pre-commit run`.
- To check the whole repository: `pre-commit run --all-files`.

### 6.5 When a hook blocks your commit

1. Read the hook's output: it names the file, the line and the reason.
2. Fix the problem in the file.
3. Stage the fix with `git add` and run `git commit` again.

Never use `--no-verify` to get past a hook. If you think a result is a false positive, say so in your PR so that the team decides how to handle it.

## 7. Pull Requests

Each PR must describe:

- the feature or fix that was implemented,
- what it does and how it works, to make the review easier.

Review rules:

- The lead dev reviews the changes and validates the merge.
- The lead dev's own changes are reviewed by the project chief.

### 7.1 CI gates

The `Security CI` workflow (`.github/workflows/sec_ci.yml`) runs on every push and every pull request to `main`. Its gates are the secret scan, the SAST, the dependency scan, the Dockerfile lint and the check of the accepted findings. They fail when their threshold is crossed (`SECURITY.md`, section 4).

- **Do not merge a PR while a gate is red.** A red check is not skipped, retried until it passes, or waved through: it is fixed, or the finding is triaged and recorded as a justified entry (`SECURITY.md`, section 4.3).
- **Do not merge a PR while a gate is missing.** A check that did not run (workflow not triggered, job cancelled) counts as red.
- **The reviewer checks the gates before approving**, and says so in the review. An approval does not replace a green check.
- **GitHub enforces this.** The five gates are required checks on `main`: the merge is blocked while one of them is red or missing. If you rename a job in `sec_ci.yml`, the protection rule must be updated too.
- **A PR that fails on purpose** (for example one that adds a gate before the fix that makes it pass) states it in its description. It cannot be merged while it is red: add the fix to the same PR, or merge the fix first.

## 8. Security rules

- No secrets in the repository.
- `pre-commit` must be installed with both hook types (section 6.2).
- Never bypass a hook with `--no-verify`.
- If a secret is exposed, contact the lead dev immediately.
