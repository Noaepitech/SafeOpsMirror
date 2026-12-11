# Pipeline runs history

Runs of the Security CI and Security CD workflows, from the first red run to the current green state, with the CVE count per severity (SAF-52). Counts are taken from the `trivy-report` artifact of each run.

How to read it:

- **Critical / High / Medium / Low** is the number of distinct findings (identifier, package, version) in the Trivy report, accepted findings included. The only high finding is accepted and documented in [`security-debt.md`](security-debt.md). `n/a`: the SCA gate did not exist yet.
- **Duration** is the time from the start of the run to its last update, rounded: it is an order of magnitude, not a measure by job.
- The project moved from the Epitech repository to a team mirror on 2026-12-09 (SAF-57): runs up to the morning of 2026-12-09 are in the Epitech repository, the others in the mirror. The workflow code is the same.
- This is a selection of the runs that changed something, not the full list: the other runs are the same pull requests after a new commit, or cancelled runs.

## Security CI

| Date (UTC) | Run | Trigger | Result | Duration | Critical / High / Medium / Low | What changed |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-08 | [48091951215](https://github.com/EpitechBachelorPromo2027/B-DEV-500-NAN-5-1-safeops-1/actions/runs/48091951215) | PR `ci/secret-scan-betterleaks` | failure | 18 s | n/a | First red run: the new secret gate stops the pull request (the SCA gate does not exist yet). |
| 2026-12-08 | [48093267960](https://github.com/EpitechBachelorPromo2027/B-DEV-500-NAN-5-1-safeops-1/actions/runs/48093267960) | PR `ci/secret-scan-betterleaks` | success | 16 s | n/a | Same pull request, second commit: secret gate green. |
| 2026-12-08 | [48102515031](https://github.com/EpitechBachelorPromo2027/B-DEV-500-NAN-5-1-safeops-1/actions/runs/48102515031) | PR `ci/sast-ruff` | success | 20 s | n/a | SAST gate (ruff, security rules) added, green. |
| 2026-12-08 | [48102835000](https://github.com/EpitechBachelorPromo2027/B-DEV-500-NAN-5-1-safeops-1/actions/runs/48102835000) | PR `ci/sca-trivy` | failure | 37 s | 1 / 8 / 14 / 3 | SCA gate added: first scan of the dependencies, 26 findings, 1 critical and 8 high block the job. |
| 2026-12-08 | [48104890965](https://github.com/EpitechBachelorPromo2027/B-DEV-500-NAN-5-1-safeops-1/actions/runs/48104890965) | PR `fix/sca-dependencies` | success | 43 s | 0 / 1 / 12 / 2 | Flask and PyJWT upgraded, remaining debt recorded: 0 critical, 1 high accepted, 15 findings left. |
| 2026-12-09 | [48282578435](https://github.com/EpitechBachelorPromo2027/B-DEV-500-NAN-5-1-safeops-1/actions/runs/48282578435) | push `main` (f77d14a) | success | 42 s | 0 / 1 / 12 / 2 | The fix reaches `main`. |
| 2026-12-09 | [48283764766](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48283764766) | PR `test/red-gate-proof` | failure | 43 s | 0 / 1 / 12 / 2 | Deliberate red run (SAF-36, branch named "red gate proof, do not merge"): `Secret scan` and `SAST` fail, which shows that the gates block. |
| 2026-12-09 | [48287557172](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48287557172) | push `main` (90ec9c8) | success | 30 s | 0 / 1 / 12 / 2 | Dockerfile lint gate (hadolint) merged. |
| 2026-12-09 | [48327706490](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48327706490) | push `main` (f01b38a) | success | 42 s | 0 / 1 / 12 / 2 | CVE counts as job summary, pull request comment and README badges; the `badges` job runs on `main` for the first time. |
| 2026-12-09 | [48335723556](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48335723556) | push `main` (5017af1) | success | 46 s | 0 / 1 / 12 / 2 | Annotations per CVE and per ruff finding; check of the accepted findings (`ignore-files`) already in `main`. |
| 2026-12-09 | [48336612752](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48336612752) | PR `ci/scan-without-pip` | success | 54 s | 0 / 1 / 7 / 1 | The pip of the scan's virtual environment is removed: 6 findings less, on a package that is not delivered. |
| 2026-12-09 | [48339579744](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48339579744) | push `main` (23bce37) | success | 61 s | 0 / 1 / 7 / 1 | State after these changes: 9 findings, 0 critical, 1 high accepted. |
| 2026-12-11 | [48817988443](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48817988443) | PR `ci/sarif-upload` | success | 57 s | 0 / 1 / 7 / 1 | First SARIF upload to GitHub code scanning (SAF-60): 8 Trivy alerts in the Security tab, the accepted high finding left out, no ruff alert. |

Reading: the first scan found 26 findings, 1 critical and 8 high. The dependencies upgrade brought it to 15 with no critical, then the removal of the scan's own pip to 9. The only high finding left is accepted with a documented reason and a review date (`SECURITY.md`, section 4).

## Security CD

| Tag | Run | Result | Duration | What happened |
| --- | --- | --- | --- | --- |
| v0.1.0 | [48308766948](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48308766948) | failure | 2 min 32 s | Failed at the provenance attestation: no credentials for ghcr.io. |
| v0.1.1 | [48311218963](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48311218963) | failure | 2 min 27 s | Same failure. |
| v0.1.2 | [48316683093](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48316683093) | cancelled | 17 s | Cancelled after 17 s, before the login fix (PR 7) was merged. |
| v0.1.3 | [48317523546](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48317523546) | success | 2 min 23 s | First complete run: build, scan, SBOM on the release, signature, attestation. |
| v0.1.4 | [48337450254](https://github.com/Noaepitech/SafeOpsMirror/actions/runs/48337450254) | success | 2 min 59 s | SBOM also attached to the image as a signed attestation (PR 11, job `attest-sbom`). |

Reading: two red runs and one cancelled run before the first complete delivery, all on the same cause (login to the registry). Since v0.1.3 the pipeline publishes a signed image with its provenance, the SBOM is attached to the release and, since v0.1.4, to the image.
