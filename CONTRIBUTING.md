This document explains how to contribute to this repository. Following it keeps `main` safe and the history readable.

## 1. Golden rules

- **Never commit or push directly to `main`.** `main` holds the code that can reach production.
- **One feature = one branch.** Every change is developed on its own branch created from `main`.
- **Every change goes through a reviewed Pull Request (PR)** before it is merged.
- **Never commit secrets** (tokens, passwords, keys).

## 2. Workflow

1. Create a branch from an up-to-date `main`.
2. Make your changes in small, focused commits.
3. Push your branch and open a Pull Request.
4. Wait for review (at least one teammate) and fix any comments.
5. Merge only once the review is approved.

## 3. Branches

One branch per feature, created from `main`.

each branch must follow this sentance :

```
<type>/<features-names>
```

Common types: `feat`, `fix`, `docs`, `build`, `ci`, `style`,`refactor`,`test`,`perf`, `chore`
## 4. Commit messages

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

Common types: `feat`, `fix`, `docs`, `build`, `ci`, `style`,`refactor`,`test`

**`BREAKING CHANGE:`** goes in optional footers and indicate when a change oblige other contributor to adpat their code or config

Example (replace with one from this project):

```
fix: delete sql request concatenate
```

```
fix: modify files
```
## 5. Pull Requests

Each PR must describe:

- the feature or fix that was implemented,
- what it does and how it works, to make the review easier.

lead dev reviewing changes and lead dev's changes are reviewing by the chief project , if lead dev validate the merge

## 6. Security rules

no secrets in the repo, pre-commit installed, verify dépendancies vulnérabilities, if secrets is exposed contact lead dev
