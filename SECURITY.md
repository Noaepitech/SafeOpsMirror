# Security

This document lists the security mechanisms of the project. For each mechanism it states:

- **Purpose**: which gap it closes.
- **Method and tool**: how it works and what it relies on.
- **Limitations**: what it does not check.

Sources are the project's Decision Log and the `hook-benchmark` document (Linear). The benchmark ran on VAmPI commit `f16052d`, measured on 2026-12-03.

| Section | Status |
| --- | --- |
| [1. Git workflow](#1-git-workflow) | Written |
| [2. `.gitignore`](#2-gitignore) | Written |
| [3. Pre-commit hooks](#3-pre-commit-hooks) | Written |
| [4. Thresholds and false positives](#4-thresholds-and-false-positives) | Written (SAF-17, SAF-38) |
| [5. Container](#5-container) | Written |
| [6. CI and CD](#6-ci-and-cd) | Written (SAF-51, SAF-17) |

## 1. Git workflow

### Purpose

Keep `main` safe and the history readable, and make sure no change reaches `main` without a review.

### Method and tool

The rules are written in [CONTRIBUTING.md](CONTRIBUTING.md) and repeated in the [pull request template](.github/pull_request_template.md):

- No direct commit or push on `main`.
- One branch per change, created from an up-to-date `main` and named `<type>/<feature-name>`.
- Commit messages follow Conventional Commits.
- Every change goes through a Pull Request, reviewed by at least one teammate. The lead dev reviews contributors; the project lead reviews the lead dev.
- No secrets in the repository. If a secret is exposed, contact the lead dev.
- No merge while a CI gate is red or missing. The reviewer checks the `Security CI` checks before approving (CONTRIBUTING.md, section 7.1; SAF-36).
- The PR template asks for the linked issue, a summary, the security impact and a checklist.

GitHub enforces the merge rules with a **branch protection rule on `main`** of the team source repository, [`Noaepitech/SafeOpsMirror`](https://github.com/Noaepitech/SafeOpsMirror). The required checks and the "no bypass" setting are in place since 2026-12-11:

| Setting | Effect |
| --- | --- |
| Pull request with one approval, from someone other than the last pusher | No direct push to `main`, and nobody merges their own change alone. |
| Required status checks | The merge is blocked while one of these five checks is red or missing: `Secret scan (Betterleaks)`, `SAST (ruff, security rules)`, `SCA (Trivy, installed dependencies)`, `Dockerfile lint (hadolint)`, `Accepted findings are documented`. |
| Branch up to date before merging | The checks run on the code as it will be after the merge. |
| No bypass | The rule also applies to administrators. |

**Tested on 2026-12-11.** [Pull request 3](https://github.com/Noaepitech/SafeOpsMirror/pull/3) adds a fake password on purpose: the secret scan and the SAST are red, and GitHub blocks the merge. A pull request with green checks and no approval is blocked too.

The other CI jobs are not required because they check nothing: `dependencies` fills the cache, `sca-comment` posts a comment, `sarif-upload` sends reports to the Security tab and `badges` runs on `main` only.

### Limitations

- **The rule lives in the GitHub settings, not in the repository.** An administrator cannot merge around it, but can still edit or remove it. Such a change is not visible in a pull request.
- **GitHub requires one approval.** The second approval asked for ignore and debt entries (section 4.3) still relies on the team.
- **A pull request runs its own version of `sec_ci.yml`.** A change that weakens a gate while keeping the job name stays green. The reviewer reads the workflow diffs for that.
- **A required check is matched by its job name.** If a job of `sec_ci.yml` is renamed, the rule must be updated, otherwise the pull requests wait for a check that never runs.
- **The Epitech repository is not protected.** It belongs to the Epitech organization and the team has no admin rights on it (Decision Log, 2026-12-03). The rule covers the team source repository only.
- **Changes merged before 2026-12-11** were not covered by the required checks: they relied on the reviewer and on the team rule.

## 2. `.gitignore`

### Purpose

Avoid versioning files that must stay local: secrets, generated files, local databases, and editor or system files. It reduces the risk of leaking a secret and keeps the history free of noise.

### Method and tool

A [`.gitignore`](.gitignore) at the repository root. Each block is commented with its reason.

| Block | Examples | Reason |
| --- | --- | --- |
| Secrets | `.env`, `.env.*`, `*.pem`, `*.key`, `*.p12`, `id_rsa*`, `credentials.json`, `.netrc` | Tokens, passwords, private keys and credentials must never be committed. |
| Python artifacts | `__pycache__/`, `*.py[cod]`, `.venv/`, `build/`, `dist/`, `.pytest_cache/` | Generated at runtime or local to a machine. |
| Local databases | `*.db`, `*.sqlite`, `*.sqlite3`, `*.db-wal` | Runtime data that can hold real or test records. |
| Logs and temporary files | `*.log`, `*.tmp`, `*.bak`, `*.swp` | Local noise. |
| IDE files | `.idea/`, `.vscode/` | Personal settings. |
| OS files | `.DS_Store`, `Thumbs.db` | Generated by the file manager. |
| Local tooling | `.claude/settings.local.json` | Personal settings. |

`.env.example` and `.env.sample` are not ignored, so a template can be shared.

### Limitations

- It only applies to files **not yet tracked**. A file already committed stays tracked, and its content stays in the history.
- It does not read file contents. A secret written inside a tracked file (source code, YAML) is not detected; this is the job of the secret-scanning hook and of the CI gates.
- `git add -f` bypasses it.
- The patterns are name-based and may be too broad or too narrow. For example `*.crt` and `*.key` also hide legitimate public certificates; such a file must be force-added on purpose.
- `*.db` excludes the VAmPI SQLite file. If a database file is needed in the repository, it must be added deliberately.
- `.env.example` and `.env.sample` are tracked: they must never contain real values.

## 3. Pre-commit hooks

The hooks run on each developer's machine before a commit is created.

> **Status.** The hooks are configured in [`.pre-commit-config.yaml`](.pre-commit-config.yaml) (SAF-15) and the installation steps are in [CONTRIBUTING.md](CONTRIBUTING.md), section 6. They were selected by the team (Decision Log, 2026-12-03 and 2026-12-07, SAF-10). A hook only runs on a machine where it is installed. The `hadolint` hook ran on the Dockerfile imported in PR #13 (SAF-18): it raised 4 alerts, all fixed in that PR.

### 3.1 Selected hooks

| Hook | Repository | Stage | Purpose | Tag |
| --- | --- | --- | --- | --- |
| `no-commit-to-branch` (`--branch main`) | pre-commit/pre-commit-hooks | pre-commit | Refuse a commit made directly on `main`. | v6.0.0 |
| `check-yaml` | pre-commit/pre-commit-hooks | pre-commit | Refuse invalid YAML. | v6.0.0 |
| `check-json` | pre-commit/pre-commit-hooks | pre-commit | Refuse invalid JSON. | v6.0.0 |
| `check-added-large-files` | pre-commit/pre-commit-hooks | pre-commit | Refuse large files added by mistake, such as a database. | v6.0.0 |
| `detect-private-key` | pre-commit/pre-commit-hooks | pre-commit | Refuse private key headers (RSA, SSH, PGP). | v6.0.0 |
| `betterleaks` | betterleaks/betterleaks | pre-commit | Detect secrets (tokens, JWTs, passwords). Built on the first run by `pre-commit` with its own Go toolchain. | v1.10.1 |
| `ruff-check` | astral-sh/ruff-pre-commit | pre-commit | Lint Python. With the `S` rules enabled, also flags hardcoded secrets (S105) and insecure patterns. | v0.17.6 |
| `hadolint` | hadolint/hadolint | pre-commit | Lint the Dockerfile. Needs the local binary (`hadolint-docker` needs Docker). | v2.15.1 |
| `conventional-pre-commit` | compilerla/conventional-pre-commit | commit-msg | Check that the message follows Conventional Commits. | v4.5.0 |

### 3.2 Method

- **Pinning.** Each hook is pinned by the 40-character commit SHA in `rev`, with the tag in a `# frozen: <tag>` comment. A Git tag can be moved; a SHA cannot. The SHAs are in `.pre-commit-config.yaml` and in the Decision Log (2026-12-03). The tags in the table above were checked on 2026-12-07.
- **Review of updates.** A SHA proves the code is the one that was reviewed, not that it is safe. Every change of `rev` must be reviewed.
- **No network.** A hook must run offline, so tools that need the network are left to CI.
- **`commit-msg` stage.** The configuration sets `default_install_hook_types: [pre-commit, commit-msg]`, so installing the hooks also installs the commit message check. CONTRIBUTING.md, section 6.2, gives the exact commands.
- **Choice of `conventional-pre-commit`.** It was preferred to commitlint because it needs no Node or npm, which reduces the supply-chain surface (Decision Log, 2026-12-07).
- **Ruff configuration.** The `S` rules are enabled in the configuration (`--extend-select S`); without them the hardcoded-key check does not run.
- **Tests.** PR #9 reports local tests in which a commit on `main`, invalid YAML, invalid JSON, a fake GitHub token, a hardcoded `SECRET_KEY`, a private key header, a 700 KB file and a non-conventional commit message were all refused.

### 3.3 Limitations

Measured on VAmPI `f16052d` (benchmark of 2026-12-03). A hook is only as good as what the benchmark measured.

| Gap | Detail |
| --- | --- |
| Secrets missed by `betterleaks` | On the sources at commit `f16052d`, it misses the hardcoded `SECRET_KEY` (`config.py`, line 13) and finds only the JWT in `openapi3.yml` (line 193): 1 valid alert out of 2, with 1 false positive. `ruff` S105 detects the `SECRET_KEY`; the `S` rules are enabled in `.pre-commit-config.yaml`. |
| Dockerfile issues missed by `hadolint` | It misses the root execution (DS-0002) and the missing `HEALTHCHECK` (DS-0026). It detects only DS-0025 (1 of 3 baseline findings) and raises 3 alerts outside the baseline. |
| `detect-private-key` | Basic safety net based on key header patterns. It complements `betterleaks` and does not replace it. |
| Network-dependent checks | `pip-audit`, the semgrep registry rules and the Trivy database cannot run in a hook. Dependency vulnerabilities (SCA) and most SAST are not covered by hooks. |
| Logic flaws | No benchmarked tool detects V1 (mass assignment) or V2 (BOLA). They need code review or dynamic testing. |
| Local tools | `hadolint` needs its binary installed on each machine (`hadolint-docker` needs Docker). `betterleaks` needs no local Go: `pre-commit` builds it on the first run, which takes a few minutes. A missing tool on a machine means the check cannot run there. |
| Bypass | A hook can be skipped with `git commit --no-verify`, or by not installing it. CONTRIBUTING.md forbids it, but nothing on the server side blocks such a commit (see section 1). |
| `conventional-pre-commit` | No fine control of line length or case. |

Each gap is meant to be covered by a CI gate (`sec_ci.yml`); see section 6. The benchmark mentions for example `detect-secrets` or semgrep with local rules for the secrets missed by `betterleaks`, and Trivy config or checkov for the root user. These are proposals from the benchmark, not decisions yet.

## 4. Thresholds and false positives

> **Status.** The threshold strategy below is decided (SAF-13, Decision Log, 2026-12-07, by Ely and Noa) and written up here (SAF-17). The CI and CD gates that apply it are in the repository; their consistency with this section is checked in section 6.6.

### 4.1 Purpose

The subject asks for a threshold strategy that is defined, documented and justified. It says when a mechanism must stop a change, how to handle false positives without lowering the thresholds, and which vulnerabilities may stay. The CI and CD gates read it, so a gate never needs a decision of its own.

### 4.2 Method: what blocks

For each question the team picked the most cautious option it can reach.

| Mechanism | Blocks when | Does not block |
| --- | --- | --- |
| Pre-commit hooks | Any hook fails. | |
| Dependency scan (SCA, CI) | A **critical or high** vulnerability, whether or not a fix exists. | Medium and low: reported, tracked in the security debt register (SAF-39). |
| Secret scan (CI) | **Any** secret found, with no severity threshold. | |
| SAST (CI) | **Any** alert from an enabled security rule, with no severity filter. | |
| Image scan (CD) | A **critical or high** vulnerability stops the publication. The image is scanned by digest and its signature is verified (SAF-46). | Medium and low: reported. |

- **Why no SAST severity filter.** Severity labels are not comparable from one SAST tool to another.
- **What "blocking" means.** For the CI gates, the check fails and GitHub blocks the merge, because the check is required on `main` (section 1). For the image scan, the delivery stops before the signature. A hook can be skipped with `--no-verify` (section 3.3).
- **Tools.** The tool of each gate is chosen and justified in the issue that sets it up (SAF-28, SAF-29, SAF-30). The thresholds above apply whatever the tool.

### 4.3 False positives

- **No silent tolerance.** Every false positive is triaged and justified. There is no numeric tolerance (for example "5 % of alerts").
- **No lowering of the global thresholds.** The threshold never changes for one special case, and a gate is never disabled. Instead, each finding gets **one entry** in the ignore file of its tool, with a reason, a date, a link to the Findings Triage Log and a review date (SAF-38).
- **Review.** Every ignore or debt entry is reviewed in the pull request by the lead dev and by a second reviewer (two approvals).
- **Existing example.** The `Password` status line in `api_views/users.py` is marked `betterleaks:allow` with a triage comment (entry F-001, SAF-34), to be reviewed by 2027-01-04 (the same date as F-002 and D-001, so that one review covers all three; SAF-92).

### 4.4 Acceptable vulnerabilities

A vulnerability may stay only if one of these holds, and it is then written in the security debt register, [`docs/security-debt.md`](docs/security-debt.md) (SAF-39):

1. No fix is published.
2. It is not exploitable in our usage, and the proof is given.
3. A fix is known but breaks the application, with a ticket and a deadline.

The flaws that the SAST finds in VAmPI (V4, V8, V9) are fixed with minimal changes in the code (SAF-34), without rewriting the application. A flaw that cannot be fixed that way falls under case 3.

### 4.5 Rationale and sources

- Each answer is the most cautious reachable option, which fits the kick-off targets: 0 vulnerabilities ignored without a justification, 0 gates disabled without a justification, 100 % of debts documented.
- **Critical and high, not all severities.** Blocking on every severity cannot be reached without rewriting the application, which the brief forbids. The dependency scan of SAF-3 found 1 critical and 6 high vulnerabilities in the dependencies.
- **Critical and high, even without a fix.** Blocking only when a fix exists would let an unfixable vulnerability through without a decision. Such a case goes through the debt register instead.
- Sources: Decision Log, entry "Stratégie de seuils (SAF-13)" (2026-12-07), the Threshold Strategy Research document, the SAF-3 scan report, the VAmPI baseline and the Project Brief (Linear).

### 4.6 Limitations

- The required checks depend on a GitHub setting that an administrator can change (section 1).
- A hook can be bypassed with `git commit --no-verify`.
- No tool detects the logic flaws V1 and V2.
- Critical and high with no exception can block a release on a CVE without a fix until a justified entry has been reviewed.
- CVE counts change every day with the vulnerability database, and the image scan needs the network.
- The consistency between this section and the thresholds configured in the workflows was checked by reading on 2026-12-09 (section 6.6). It must be checked again when a gate or a threshold changes.

### 4.7 False-positive files

One file per tool that has an accepted finding (SAF-38). A tool with no accepted finding has no file: an empty file would only suggest an exception that does not exist.

| Tool | File | Accepted today | Notes |
| --- | --- | --- | --- |
| Trivy (SCA, image) | [`.trivyignore`](.trivyignore) | 1: CVE-2024-34069 (D-001, F-003) | Read by Trivy by default, in the SCA job and in the CD image scan. Each entry ends with `exp:<date>`: after that date the gate fails again. |
| Betterleaks (secrets) | [`.betterleaksignore`](.betterleaksignore) | 1: `README.md` line 59 of commit `75c6b5f` (F-002) | One fingerprint per finding (`commit:file:rule:line`). |
| Betterleaks, inline | `api_views/users.py` line 205 | 1: the `'Updated.'` status message (F-001) | A `betterleaks:allow` comment, needed so the pre-commit hook accepts a new commit. |
| ruff (SAST) | none | 0 | No `# noqa` and no per-file ignore: the code passes the `S` rules as it is. |
| hadolint | none | 0 | No `# hadolint ignore` and no `.hadolint.yaml`. |

**Entry format.** Whatever the file, an entry carries, in the comment above it or on its line:

1. the reason, in a sentence (why it is not a real vulnerability, or why it stays);
2. `Accepted YYYY-MM-DD`;
3. the id of its entry in the Findings Triage Log (`F-000`, a Linear document of the Continuous Integration project);
4. a review date: `exp:YYYY-MM-DD` on the line for Trivy, `Review YYYY-MM-DD` (or `Review by`) for the others;
5. for `.trivyignore`, the id of the debt register entry (`D-000`, [`docs/security-debt.md`](docs/security-debt.md)).

**Check.** The CI job `ignore-files` runs [`.github/scripts/check_ignore_entries.py`](.github/scripts/check_ignore_entries.py). It fails if an entry of the two ignore files, or an inline suppression (`betterleaks:allow`, `# noqa`, `# nosec`, `hadolint ignore`, `trivy:ignore`) in a Python file or the Dockerfile, lacks a date, a triage id or a review date, or if the review date has passed. An expired review therefore turns the check red until someone reviews the entry in a pull request, with two approvals (section 4.3).

**Limitations.**

- The check reads comments: it proves that an entry is documented, not that the reason is right. The two-approval review is what judges the reason.
- An id such as `F-001` is checked for its format, not for the existence of the entry in the Findings Triage Log, which is outside the repository.
- It does not read other ways to hide a finding: a path excluded in a tool option, a rule removed from a command line, a file added to `.gitignore`. The reviewer reads the workflow and hook diffs for that.
- The check is required on `main` (section 1), so one expired review date blocks every pull request, even one that does not touch the entry.
- The README entry (F-002) is still needed. Re-tested on 2026-12-15 with Betterleaks 1.10.1: `betterleaks git` without the ignore file reports only `README.md` line 59 of commit `75c6b5f` (one `generic-password` finding), and nothing on `users.py`, where the inline comment (F-001) already hides the finding. The two entries are separate: F-001 is read by the pre-commit hook (staged files), F-002 by the CI scan of the Git history.

## 5. Container

> **Status.** Written for SAF-31 from the state of `main` on 2026-12-07 (Dockerfile SAF-21, `.dockerignore` SAF-22, `docker-compose.yml` SAF-26, README run section SAF-24). Figures come from Trivy 0.76.2 and its vulnerability database of that day; they change every day.

### 5.1 Purpose

Reduce what an attacker can do if the application is compromised, and keep unneeded files and tools out of the image.

### 5.2 Method and tool

| Measure | Where | What it does |
| --- | --- | --- |
| Docker Hardened Image base, pinned by tag and digest | `Dockerfile` | `dhi.io/python:3.12-alpine3.23` for the final image and its `-dev` variant for the build. The final image has no shell and no pip. The comparison of candidate bases is in the Decision Log (2026-12-07, SAF-21). |
| Multi-stage build | `Dockerfile` | Dependencies are installed in the build stage under `/install`; only the installed packages are copied to the final image. |
| Non-root user | `Dockerfile` | `USER 65532:65532` (numeric, as hadolint DL3066 requires). `database.db` is created in a directory owned by that user. |
| Health check | `Dockerfile` | `python -c urllib` against the application, so no tool is added to the image. |
| Build context | `.dockerignore` | Excludes `.git`, `.github`, documentation, reports, Markdown files, Docker files, secrets patterns (`.env`, keys, certificates, credentials files) and Python caches. |
| Isolated services | `docker-compose.yml` | One network per instance, so the secure and vulnerable instances cannot reach each other. Ports published on `127.0.0.1` only. |
| Runtime restrictions | `docker-compose.yml` | `cap_drop: ALL`, `no-new-privileges`, read-only root filesystem, a `tmpfs` for `/vampi/database`. |
| No secret in files | `docker-compose.yml`, `config.py` | Settings come from environment variables. Without `SECRET_KEY`, the application draws a random key at each start. |
| Linting | pre-commit | `hadolint` on the Dockerfile (section 3). |
| Scanning | `reports/` | Trivy, run by hand for now (5.3). The CI and CD scans come with SAF-30 and SAF-43. |

### 5.3 Trivy scans

Three scans of the repository, same command (`trivy fs --scanners vuln,secret,misconfig`, table output):

| Scan | Date | Dependency vulnerabilities (`requirements.txt`) | Secrets | Dockerfile findings | Report |
| --- | --- | --- | --- | --- | --- |
| #1 (Inspection, SAF-3) | 2026-12-03 | 15 (1 critical, 6 high, 6 medium, 2 low) | 1 (`openapi3.yml`) | 3 | `reports/trivy-2026-12-03.txt` |
| #2 (Contribution, SAF-19) | 2026-12-07 | 15 | 0 | 2 | `reports/trivy-2026-12-07.txt` |
| #3 (Collaboration, SAF-31) | 2026-12-07 | 15 (1 critical, 6 high, 6 medium, 2 low) | 0 | 0 | `reports/trivy-20261207T154400Z.txt` |

Scan #3 also covers the built image (`trivy image --scanners vuln,secret`, same date, `reports/trivy-image-20261207T154400Z.txt`):

| | Image before SAF-21 (`python:3.11-alpine`, root) | Image now (`dhi.io/python:3.12-alpine3.23`) |
| --- | --- | --- |
| Size (Docker "Size") | 190.8 MB | 166.7 MB |
| System package vulnerabilities | 49 (23 high) | 0 |
| Python package vulnerabilities | 33 | 23 (1 critical, 7 high, 13 medium, 2 low) |

The 15 dependency vulnerabilities and the 23 in the image are the same pinned dependencies counted at two scopes (the image also counts transitive packages). None is fixed yet: that is SAF-35 and the debt register (SAF-39). Under the threshold strategy (section 4), the critical and high ones would fail the SCA and image gates once those exist.

### 5.4 Limitations

- **Trivy needs its database**, so a scan needs the network and cannot run in a hook. Counts change daily: always read the date.
- **A repository scan reads declared dependencies only.** The image scan counts more packages; the two totals do not compare.
- **Misconfiguration checks cover the Dockerfile.** They do not read `docker-compose.yml`: the compose settings above were checked by running the services, not by a scanner.
- **The restrictions live in the compose file.** A plain `docker run` of the image does not apply `cap_drop`, `read_only` or the networks.
- **The base image needs a Docker account** (`docker login dhi.io`). The Community tier has no fix-time guarantee for critical and high CVE, per the Docker documentation. Digests are refreshed by hand. The CI will need a read-only token (SAF-41).
- **Signature, provenance and SBOM are not part of the image build.** They are added by the CD after the build (section 6.3). A local `docker build` produces an unsigned image with no attestation.
- **`ENV vulnerable=1` stays in the image** (the compose file overrides it per service). The vulnerable instance is deliberately vulnerable, even when hardened around it.
- **The database is in memory** (`tmpfs`) and lost on restart.
- **Measured on arm64 only.** Both manifests exist; amd64 was not run.
- **One isolated `/createdb` HTTP 500** was seen once on the alpine variant during testing, not reproduced in 8 trials (Decision Log, SAF-21).

## 6. CI and CD

> **Status.** Written for SAF-51 and SAF-17, then aligned with the workflow files on `main` at commit `06945b0` (2026-12-10), and updated for the `sarif-upload` job (SAF-60, 2026-12-11): 9 CI jobs and 7 CD jobs. The CI is [`sec_ci.yml`](.github/workflows/sec_ci.yml); the CD is [`sec_cd.yml`](.github/workflows/sec_cd.yml). Durations and counts come from the GitHub Actions runs named in each table and change with every run.

### 6.1 Overview

| | CI (`sec_ci.yml`) | CD (`sec_cd.yml`) |
| --- | --- | --- |
| Trigger | `push` on `main` and `pull_request` on `main`. | `push` of a tag `v*` only. A merge on `main` runs the CI and nothing else (Decision Log, 2026-12-08, SAF-37). |
| Purpose | Stop a change with a secret, an insecure code pattern, a critical or high dependency vulnerability or a Dockerfile lint finding. | Build the image, scan it, sign it, attest its provenance, attach its SBOM to a release and attest it on the image. |
| Jobs | `dependencies`, `secrets`, `sast`, `hadolint`, `ignore-files`, `sca`, `sca-comment`, `sarif-upload`, `badges`. | `verify-tag`, `build-push`, `scan-image`, `sbom-release`, `sign-image`, `attest-provenance`, `attest-sbom`. |
| Concurrency | One run per branch or pull request: a new push cancels the previous run. | A delivery in progress is never cancelled, because stopping halfway could leave an image pushed and not signed. |

### 6.2 CI gates

Each gate follows the thresholds of section 4. A gate fails the job, and GitHub then blocks the merge (section 1).

| Job | Purpose | Method and tool | Limitations |
| --- | --- | --- | --- |
| `secrets` (SAF-28) | Block any secret that reaches the repository. | Betterleaks 1.10.1, the same version as the hook, installed from the release archive after a SHA-256 check. `betterleaks git` scans the full history of the checked-out ref (`fetch-depth: 0`), not only the last commit. Any finding fails the job. The report is redacted, so the artifact `betterleaks-report` never holds the secret. Accepted findings are listed with their reason in `.betterleaksignore`. | Same blind spots as the hook: it misses the hardcoded `SECRET_KEY` of V8 (the SAST gate covers it, rule S105) and one secret of the seeded benchmark set (Decision Log, 2026-12-08). It scans the history of the pushed ref only. |
| `sast` (SAF-29) | Block insecure code patterns in the Python code. | ruff 0.17.6, the same version and rules as the hook (`--extend-select S`), installed after a SHA-256 check. Any alert fails the job, with no severity filter. Report in the artifact `ruff-report`; the findings are also printed as annotations on file and line. | The `S` rules are a port of the Bandit rules, so this is not a second opinion. No detection of the logic flaws V1 and V2, and no rule for `debug=True` on this application. It reads Python only: no Dockerfile, no workflow, no YAML. ruff skips some folders by default. |
| `hadolint` (SAF-56) | Rerun the Dockerfile lint of the hook, so a skipped hook is still caught. | hadolint 2.15.1, same version as the hook, SHA-256 checked. Any finding fails the job. Report in the artifact `hadolint-report`. | Does not see root execution (DS-0002) or the missing `HEALTHCHECK` (DS-0026). It is not a threshold of the subject, which asks for secrets, SAST and SCA. |
| `sca` (SAF-30) | Block critical and high vulnerabilities in the dependencies. | Trivy 0.76.2, SHA-256 checked. `trivy rootfs` scans the packages installed from `requirements.txt` in a virtual environment, so transitive dependencies are included (for example Werkzeug). The venv's own `pip` is removed before the scan, because the image does not ship it (PR 12). The full report (all severities, accepted findings included) is written first, then a second pass fails the job on critical and high findings, whether or not a fix exists. `.trivyignore` holds the accepted ones, with an expiry date. The table of counts goes to the job summary (SAF-33). A script annotates each finding (SAF-59): an error per blocking critical or high finding, a notice per finding accepted in `.trivyignore` (with its debt entry and review date), a warning per package for the others, and a table of every finding in the job summary and the pull request comment. | Needs the network and the Trivy database, which is downloaded on each run (it is not cached here). Counts change daily with the database. It scans declared and installed Python packages only, not the system packages of the image (that is the CD image scan). GitHub shows at most 10 annotations per level and per step, so non-blocking findings are grouped per package (the table lists each one); a transitive dependency has no line in `requirements.txt`, so its annotation is on the file; annotations do not persist after the run (the SARIF upload of section 6.8 does). The error annotation was tested on the script only, as no finding blocks today. |
| `sca-comment` (SAF-33) | Put the counts where the reviewer reads, in the conversation of the pull request. | Posts one comment per pull request from the artifact of the `sca` job, updated on every push (found again by a hidden marker and by its author). Only on pull requests. `continue-on-error`. | A failed comment does not turn the check red. It does not work for a pull request from a fork (read-only token). Comments live on the source repository and are not mirrored to Epitech. |
| `sarif-upload` (SAF-60) | Keep the SAST and SCA findings in the Security tab, after the run is over. | Uploads the SARIF files of `sast` and `sca` to GitHub code scanning. Not a gate. `continue-on-error`. Details in section 6.8. | See section 6.8. |
| `badges` (SAF-33) | Show the state of the gates and the critical and high counts in the README. | Only on a push to `main`, after `secrets`, `sast` and `sca`. A script writes three shields.io endpoint files from the Trivy report and force-pushes them as a single commit to the `badges` branch, never to `main`. `continue-on-error`. | Depends on shields.io, a third party, and needs a public repository. If the push fails, the badges stay as they were. The `badges` branch must not be protected against force pushes. The counts describe the last run on `main`. |
| `ignore-files` (SAF-38) | Keep every accepted finding documented and reviewed. | `python3 .github/scripts/check_ignore_entries.py` (section 4.7). Fails if an entry of `.trivyignore` or `.betterleaksignore`, or an inline suppression, lacks an acceptance date, a triage entry or a review date, or if the review date has passed. No third-party tool and no network. | It checks that the justification exists and is dated, not that it is right: a reviewer still judges it. It reads the two ignore files and the inline suppressions of the Python files and the Dockerfile only. |
| `dependencies` | Install the dependencies once with the pip cache. | `setup-python` with `cache: pip`, keyed on the hash of `requirements.txt`. | Nothing consumes its result: it only checks that the pinned dependencies install, and warms the cache. |

### 6.3 CD steps

The CD has run on the tags `v0.1.0` to `v0.1.3` (2026-12-09): `v0.1.0` and `v0.1.1` failed at the provenance attestation (`No credentials found for registry ghcr.io`), `v0.1.2` was cancelled, and `v0.1.3` succeeded on all six jobs it had then, after the GHCR login fix of PR #7. `attest-sbom` was added afterwards and is part of the CD since `v0.1.4`.

| Job | Purpose | Method and tool | Limitations |
| --- | --- | --- | --- |
| `verify-tag` | Make sure only reviewed and green code is delivered. | Checks the tag format (`vX.Y.Z`), that the tagged commit is in the history of `main`, and that `sec_ci.yml` succeeded on this commit (push on `main`). | A tag can be pushed on any commit by anyone with write access: there is no tag protection, so this job is the only control. The check on `main` relies on the history, which is only as reliable as the rules of section 1. |
| `build-push` | Build the image and push it by digest to GHCR. | Multi-stage Dockerfile of section 5, built with Buildx and the GitHub Actions layer cache. The hardened base image needs a read-only `dhi.io` token (secrets `DHI_USERNAME`, `DHI_TOKEN`). The image is tagged with the tag and the commit SHA. | The base image needs a Docker account, and the token is an extra secret to guard. The `dhi.io` Community tier has no fix-time guarantee for critical and high CVE (section 5.4). |
| `scan-image` | Block a vulnerable image before it is signed. | Trivy, by digest, through `aquasecurity/trivy-action`. The full report (all severities) is written first and never fails, then critical and high vulnerabilities fail the job, with the default `.trivyignore`. The counts go to the job summary. Report in the artifact `trivy-image-report`. | The action runs Trivy 0.70.0 (seen in the log of the run of `v0.1.3`), not the 0.76.2 pinned in the CI: two versions of the same tool give different counts. The image scan runs only on a tag, not on a pull request. |
| `sbom-release` | Give consumers the list of components. | Trivy generates a CycloneDX SBOM of the image, attached to the GitHub release of the tag (created if missing). | The SBOM file attached to the release is not signed itself: the signed copy is the attestation of `attest-sbom` on the image. Its content depends on what Trivy detects in the image. |
| `attest-sbom` | Let a consumer verify who produced the SBOM of an image. | Downloads the SBOM generated by `sbom-release` (artifact `sbom-cyclonedx`, no second SBOM), runs `cosign attest --type cyclonedx` by digest (OIDC token of the workflow, no stored key), then `cosign verify-attestation` with the identity `sec_cd.yml` on this tag and the GitHub issuer. | Runs after `sbom-release`, so a failed release upload stops it. The verification runs in the same workflow that signed. The attestation vouches for the file, not for the completeness of what Trivy detects. |
| `sign-image` | Prove the image comes from this workflow. | Cosign keyless signature by digest (OIDC token of the workflow, no stored key), then verification: identity is `sec_cd.yml` on this tag, issuer is GitHub. Needs the scan to pass first. | The verification runs in the same workflow that signed. A consumer must run the same `cosign verify` to check it. |
| `attest-provenance` | Record how the image was built. | `actions/attest-build-provenance` (SLSA provenance, signed by the workflow, stored in GHCR and in GitHub), then `gh attestation verify`. | Needs a public repository or a plan that supports attestations. The two first runs failed here (see above). |

### 6.4 Workflow hardening

- **Token permissions.** Each workflow sets `permissions: {}` at the top. Each job opens only what it needs:

| Job | Permissions |
| --- | --- |
| CI: `dependencies`, `secrets`, `sast`, `hadolint`, `ignore-files`, `sca` | `contents: read` |
| CI: `sca-comment` | `pull-requests: write` |
| CI: `sarif-upload` | `contents: read`, `security-events: write` |
| CI: `badges` | `contents: write` (pushes the `badges` branch only) |
| CD: `verify-tag` | `contents: read`, `actions: read` |
| CD: `build-push` | `contents: read`, `packages: write` |
| CD: `scan-image` | `contents: read`, `packages: read` |
| CD: `sbom-release` | `contents: write`, `packages: read` |
| CD: `sign-image` | `packages: write`, `id-token: write` |
| CD: `attest-provenance` | `packages: write`, `id-token: write`, `attestations: write` |
| CD: `attest-sbom` | `packages: write`, `id-token: write` |

  The jobs that install or run third-party code (`sca`) keep `contents: read`; write permissions in the CI are on small jobs that run only a script of the repository, the `gh` client or, for `sarif-upload`, the upload action of GitHub. `actions/checkout` uses `persist-credentials: false`, except in `badges`, which needs the token to push.
- **Pinning.** Every `uses:` is pinned by the 40-character commit SHA, with the tag in a comment (checked on 2026-12-09: no action is referenced by a tag or a branch). Every tool downloaded in the CI is pinned by version and by SHA-256 checksum, verified with `sha256sum --check` before use.
- **Ephemeral runners.** All 16 jobs of both workflows (9 in the CI, 7 in the CD) run on `runs-on: ubuntu-24.04`, a GitHub-hosted runner created for the job and destroyed afterwards. **No self-hosted runner is used** (checked on 2026-12-11 by reading every `runs-on` line).
- **Timeouts.** Each job has a `timeout-minutes` (2 to 10), so a stuck job cannot run for hours. The CD timeouts on its longest chain (`verify-tag` 2, `build-push` 4, `scan-image` 3, `sbom-release` 2, then `attest-sbom` 2) add up to 13 minutes. This is a ceiling, not a duration: it is above the 10-minute target, which holds only because the jobs end early in practice (6.5). The CI ceiling is 15 minutes (`sca` 10, then `sca-comment`, `sarif-upload` or `badges` 5).
- **No secret in the repository.** The CD uses `GITHUB_TOKEN`, the OIDC token (no stored signing key) and one read-only `dhi.io` token as a repository secret.
- **Reports.** Each gate uploads its full report as an artifact, with a UTC timestamp in the file name. Artifacts expire according to the repository retention.

Limitations: no scan of the workflow files themselves (for example with a workflow linter); the third-party actions are pinned but not audited; the `dhi.io` token and the shields.io dependency are trust points outside the repository.

### 6.5 Caching and duration

Target of the subject: pipelines in less than 10 minutes, with aggressive caching and no monolithic pipeline.

- **Parallel jobs.** The CI jobs have no `needs` between them, except `sca-comment` (after `sca`), `sarif-upload` (after `sast` and `sca`) and `badges` (after the three gates). The six jobs without `needs` start together, so the duration is that of the slowest job, `sca`. In the CD, `sbom-release`, `sign-image` and `attest-provenance` run in parallel after `scan-image`, and `attest-sbom` follows `sbom-release`.
- **Caches.** pip: `setup-python` with `cache: pip`, hit confirmed in the logs of the run of `f01b38a` for `dependencies` and `sca` (`Cache restored successfully`). Docker layers: `cache-from` and `cache-to: type=gha` in `build-push`; the log of `v0.1.3` shows `importing cache manifest from gha`. Trivy binary: `trivy-action` with `cache: true`; the log of `v0.1.3` shows a hit on the binary (second and third use) and no hit on the vulnerability database. The CI `sca` job installs Trivy from the release archive and downloads the database on each run, without cache.
- **Measured durations.** From the start of the run to its last update (GitHub Actions run data, 2026-12-09):

| Workflow | Run | Result | Duration |
| --- | --- | --- | --- |
| CI, push on `main` | `3e00f9e`, run 48285020805 | success | 53 s |
| CI, push on `main` | `90ec9c8`, run 48287557172 | success | 30 s |
| CI, push on `main` | `72ae438`, run 48316511992 | success | 28 s |
| CI, push on `main` | `f01b38a`, run 48327706490 | success | 42 s |
| CD, tag `v0.1.3` | run 48317523546 | success | 2 min 23 s (build 70 s, image scan 33 s), before `attest-sbom` existed |
| CD, tag `v0.1.4` | tag of 2026-12-09, with `attest-sbom` | success | about 3 min (approximate, read on the run page; run id not recorded) |

  The four CI runs above are from before the `ignore-files` and `sarif-upload` jobs. With both, the run of pull request 18 took 57 s (run 48817988443, 2026-12-11). The CD ceiling (13 minutes, section 6.4) is different from the observed duration. Four consecutive CI runs on `main` and the two successful CD runs are far under 10 minutes. The slowest CI job is `sca` (23 to 41 s). The CD figures cover two successful runs only; the cache state changes from one run to another.

### 6.6 Consistency with the thresholds (SAF-17)

Checked by reading the workflow files on 2026-12-09. A red run for each gate is not recorded in this document.

| Threshold of section 4 | Configured in | Match |
| --- | --- | --- |
| Any secret blocks. | `secrets`: `betterleaks git`, no severity filter, non-zero exit on a finding. | Yes. |
| Any alert of an enabled security rule blocks, with no severity filter. | `sast`: `ruff check --extend-select S`, exit code kept. | Yes. |
| SCA: critical and high block, with or without a fix. | `sca`: `trivy rootfs --severity CRITICAL,HIGH --exit-code 1`, no `--ignore-unfixed`. | Yes. Findings accepted in `.trivyignore` do not block (D-001, expires 2027-01-04). `UNKNOWN` severity does not block. |
| Medium and low: reported, not blocking. | The count table in the job summary and the pull request comment. | Yes. |
| Image: critical and high block publication, scanned by digest, signature verified. | `scan-image` (`IMAGE_REF` with the digest, `severity: CRITICAL,HIGH`, `exit-code: "1"`); `sign-image` runs after it and verifies with `cosign verify`. | Yes, seen on `v0.1.3`. The tool version differs from the CI (6.3). |
| Pre-commit: any hook failure blocks. | `.pre-commit-config.yaml`. | Yes, locally only (section 3.3). |
| Ignore entries have a reason and a review date. | `.trivyignore` (`exp:`) and `.betterleaksignore` (comments). | Yes. Written by hand, checked by the `ignore-files` job (section 4.7, SAF-38). |

### 6.7 Signature verification (SAF-46)

#### Purpose

Only an image that is signed, and whose signature has been verified, is published. The signature is a Cosign keyless signature: it binds the image digest to the identity of the GitHub Actions workflow that built it (OIDC), with no long-lived key to store.

#### Method and tool

`cosign verify`, run on the image **digest** (not a tag, which can move). The command below checks that the signature was made by the `sec_cd.yml` workflow of this repository on a version tag (`v0.1.4` in the demo) and that the certificate was issued by GitHub's OIDC provider.

```bash
cosign verify \
  ghcr.io/noaepitech/safeopsmirror@sha256:3ebccde74c0ab47390167a8fc927fc00d6d810de5fa315df3d1af91b19057a15 \
  --certificate-identity-regexp "^https://github.com/Noaepitech/SafeOpsMirror/.github/workflows/sec_cd.yml@refs/tags/v" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

The pipeline runs the same check in the `sign-image` job (section 6.3) before the release is considered published.

Expected results:

| Case | Command change | Result |
| --- | --- | --- |
| Valid image | none | Success: Cosign prints the verified claims and the certificate details. |
| Wrong identity | `Noaepitech` replaced by `AutreCompte` in `--certificate-identity-regexp` | Failure: `no matching CertificateIdentity found` (tested). |
| Unsigned image | `alpine:3.20` instead of the digest above | Failure: `no signatures found` (tested). No Cosign signature found for this image, so the check stops before comparing any identity. |

#### Limitations

- It proves **who built** the image (which workflow, which ref) and that the digest was not changed afterwards. It does not prove the image is free of vulnerabilities: that is the job of the image scan (`scan-image`, section 6.3).
- The regexp accepts any tag starting with `v`. A tighter pattern (an exact version) is stricter but must be updated at each release.
- The check needs the network (GHCR and the Sigstore transparency log).
- It trusts GitHub's OIDC issuer and the workflow file as merged: a malicious change merged into `sec_cd.yml` would still produce a valid signature. The pull request review is the protection: GitHub requires one approval before a merge (section 1).

### 6.8 GitHub Security: SARIF upload (SAF-60)

#### Purpose

Give one view of the SAST and SCA findings in the Security tab of the source repository. The annotations (SAF-59) belong to one run or one pull request. Code scanning keeps the history of an alert, shows when it appeared and when it was fixed, and lets a maintainer dismiss it with a reason. The upload adds a view; it changes no gate and no threshold.

#### Method and tool

- **Reports.** SARIF is the standard JSON format that code scanning reads. `sast` writes `ruff.sarif` with the same rules as its gate. `sca` converts its JSON report to `trivy.sarif` with `trivy convert`, without a second scan. Both files are in the existing artifacts `ruff-report` and `trivy-report`.
- **Upload.** The job `sarif-upload` downloads the two artifacts and sends them with `github/codeql-action/upload-sarif`, pinned by SHA, with one category per tool (`ruff`, `trivy`). CodeQL itself is not used: the SAST is ruff.
- **Permission.** `security-events: write` is granted to this job only, so the jobs that install or run the scanners cannot write alerts.
- **Accepted findings.** The findings accepted in `.trivyignore` are not sent. That file stays the only place where a finding is accepted (section 4.7), and the alert appears when its `exp:` date is reached. They stay visible in the JSON report, the annotations and the pull request comment.

#### Limitations

- **Not blocking.** The job is not a required check, and its failure does not fail the workflow. A refused upload shows only in the log of the job. The gates are `sast` and `sca`.
- **The Security tab is not visible on the Epitech mirror.** The alerts live on the source repository and are not mirrored.
- **It depends on the repository settings.** Code scanning must be available on the repository. This is a GitHub setting, outside the code.
- **GitHub adds its own checks on a pull request** (`Trivy` and `ruff`), which by default fail on a new alert of error, critical or high severity in the changed code. They are not required. GitHub rates severity from the CVSS score, so it can differ from Trivy: CVE-2024-49767 is medium for Trivy and has a score of 7.5, which is high for GitHub.
- **A Trivy alert points to the metadata file of the installed package**, which is not in the repository, so GitHub cannot show the line of code.
- **No upload from a fork.** The token of a pull request from a fork is read-only.

**Tested on 2026-12-11.** On [pull request 18](https://github.com/Noaepitech/SafeOpsMirror/pull/18), GitHub accepted both uploads. The Security tab shows 8 Trivy alerts (1 high, 6 medium, 1 low with the GitHub severities) and no ruff alert. The accepted CVE-2024-34069 is absent, as intended. The job took 21 s and the whole CI run 57 s.
