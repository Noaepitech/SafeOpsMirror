# Security debt register

Every vulnerability that stays in the application, with its risk and the reason it stays (SAF-39, SAF-13 criterion 3). Entries in `.trivyignore` point here. Each entry is reviewed in a pull request by the lead dev and a second reviewer.

Source of the counts: `trivy rootfs` on the environment installed from `requirements.txt`, Trivy 0.76.2, vulnerability database of 2026-12-08, Python 3.12. Counts change daily with the database.

## Why these stay

Every fix below is in Werkzeug 3.x or Flask 3.x. `requirements.txt` pins `connexion==2.14.2`, which requires Werkzeug below 2.3 (pip resolver message, 2026-12-08). Moving to a connexion version that accepts Werkzeug 3 means changing how the application is wired, which the project brief forbids (no rewrite of the application). Flask 2.2.5 and PyJWT 2.15.0 are the highest versions that resolve with the current pins.

Already fixed by SAF-35 on 2026-12-08: Flask 2.2.2 to 2.2.5 (1 high), PyJWT 2.6.0 to 2.15.0 (1 critical, 5 high, 2 medium). Checked on the running application: registration, login, an authenticated call and a rejected invalid token.

## Entries

| Id | CVE | Package | Severity | Fixed in | Risk for this application | Status |
| --- | --- | --- | --- | --- | --- | --- |
| D-001 | CVE-2024-34069 | Werkzeug 2.2.3 | High | 3.0.3 | The advisory describes code execution through the Werkzeug debugger when a developer visits a malicious site. The debugger is only served when `VAMPI_DEBUG=1` (`app.py`); the Dockerfile and `docker-compose.yml` do not set it, and `/console` returned 404 on the application started without it (2026-12-08). Not reachable in the shipped configuration; reachable on a developer machine started with debug on. | Accepted, in `.trivyignore`, review 2027-01-04 |
| D-002 | CVE-2023-46136, CVE-2024-49767 | Werkzeug 2.2.3 | Medium | 2.3.8 or 3.0.1, and 3.0.6 | Denial of service by resource consumption (multipart parsing). Deduced from the advisory titles, not tested: applies to endpoints that parse multipart form data; the API takes JSON. | Open, non-blocking |
| D-003 | CVE-2024-49766, CVE-2025-66221, CVE-2026-102598, CVE-2026-21860, CVE-2026-27199 | Werkzeug 2.2.3 | Medium | 3.0.6 to 3.1.9 | `safe_join` and Windows device names. Deduced from the advisory titles, not tested: the container runs on Alpine Linux, so the Windows path handling should not apply; it could on a Windows developer machine. | Open, non-blocking |
| D-004 | CVE-2026-27205 | Flask 2.2.5 | Low | 3.1.3 | Information disclosure through caching of session data. Not assessed beyond the advisory title. | Open, non-blocking |

## Unblocking

One path removes all four entries: move to a connexion release that supports Werkzeug 3 and Flask 3, then adapt the code. It is a larger change than SAF-35 allows; to decide with the team and record in the Decision Log if taken. Until then, the review date of D-001 (2027-01-04) forces a new decision.
