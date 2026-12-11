<p align="center">
  <img alt="Project logo" src="docs/images/logo.png" width="320">
</p>

<h3 align="center">SafeOps</h3>

<p align="center"><strong>Map of the VAmPI application</strong></p>

<p align="center">
  <a href="https://github.com/Noaepitech/SafeOpsMirror/actions/workflows/sec_ci.yml"><img alt="Security CI" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FNoaepitech%2FSafeOpsMirror%2Fbadges%2Fsecurity-ci.json&style=for-the-badge&labelColor=1f2328"></a>
  <a href="https://github.com/Noaepitech/SafeOpsMirror/actions/workflows/sec_ci.yml"><img alt="Critical vulnerabilities" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FNoaepitech%2FSafeOpsMirror%2Fbadges%2Fcritical.json&style=for-the-badge&labelColor=1f2328"></a>
  <a href="https://github.com/Noaepitech/SafeOpsMirror/actions/workflows/sec_ci.yml"><img alt="High vulnerabilities" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FNoaepitech%2FSafeOpsMirror%2Fbadges%2Fhigh.json&style=for-the-badge&labelColor=1f2328"></a>
</p>

> Last updated: 2026-12-09 – Modified by Ely

This README maps the application we take over for the SafeOps project: [VAmPI](https://github.com/erev0s/VAmPI), a deliberately vulnerable REST API, pinned at commit `f16052d`.
It documents the tech stack, the components, the data model, the data flow and the exposure points.

## Table of contents

1. [Tech stack](#1-tech-stack)
2. [Components](#2-components)
3. [Data model](#3-data-model)
4. [Data flow](#4-data-flow)
5. [Routes and exposure](#5-routes-and-exposure)
6. [Other exposure points](#6-other-exposure-points)
7. [Build, configure and run locally](#7-build-configure-and-run-locally)
8. [CI and CD workflows](#8-ci-and-cd-workflows)

## 1. Tech stack

| Layer | Technology | Version |
| --- | --- | --- |
| Language | Python | 3.12 (from the `Dockerfile`) |
| Web framework | Flask | 2.2.2 |
| API / routing | Connexion (routes generated from the OpenAPI spec) | 2.14.2 |
| ORM | SQLAlchemy | 2.0.2 |
| Database | SQLite (embedded, single file) | – |
| Packaging | Docker, Docker Compose | – |

All Python dependencies are pinned in `requirements.txt`.

## 2. Components

| File | Role |
| --- | --- |
| `app.py` | Entry point: starts the application. |
| `config.py` | Application configuration: loads the routes (`vuln_app.add_api('openapi3.yml')`), defines the database path, and defines the secret key (in clear text). |
| `openapi_specs/openapi3.yml` | OpenAPI specification: defines all the routes of the API. |
| `api_views/main.py` | Main API functions (home page, database creation). |
| `api_views/users.py` | Functions of the `/users` routes (register, login, token validation...). |
| `api_views/books.py` | Functions of the `/books` routes. |
| `api_views/json_schemas.py` | Expected structure of the requests (input validation). |
| `models/user_model.py` | Data model of users. |
| `models/books_model.py` | Data model of books. |
| `database/` | Location of the SQLite file `database.db`. |
| `Dockerfile` | Builds the Docker image of the application: multi-stage, Docker Hardened Image (`dhi.io`) pinned by digest, non-root user, health check, no shell in the final image. Building needs a free Docker account: `docker login dhi.io`. |
| `docker-compose.yml` | Starts two instances of the image, a secure one (`vulnerable=0`) and a vulnerable one (`vulnerable=1`), each on its own network, published on `127.0.0.1` only (ports 5001 and 5002), with all capabilities dropped, `no-new-privileges` and a read-only filesystem. |

## 3. Data model

**Users**

| id | username | password | email | admin |
| --- | --- | --- | --- | --- |
| primary key | string | string | string | boolean |

The password is stored **in clear text**. Proof, in `models/user_model.py` (line 84):

```python
def register_user(username, password, email, admin=False):
    new_user = User(username=username, password=password, email=email, admin=admin)
```

**Books**

| id | book_title | secret_content | user_id |
| --- | --- | --- | --- |
| primary key | string | string | foreign key |

## 4. Data flow

![VAmPI data flow](docs/images/vampi-data-flow.png)

Text version:

```
Client request
  -> login -> JWT created (encode_auth_token)
  -> API (openapi3.yml)
  -> request validated (json_schemas.py)
  -> JWT checked (decode_auth_token) on protected routes
  -> books.py / users.py / main.py
  -> database (SQLite file database.db)
  -> response to the client
```

## 5. Routes and exposure

| Route | Description | Method | Auth | Exposure | Risks |
| --- | --- | --- | --- | --- | --- |
| `/` | VAmPI home | GET | No | – | – |
| `/createdb` | Creates and populates the database with dummy data | GET | No | Database | Integrity of the data, availability of the application |
| `/users/v1` | Displays all users with basic information | GET | No | User data | Confidentiality |
| `/users/v1/_debug` | Retrieves all details of all users | GET | No | User data | Confidentiality |
| `/users/v1/register` | Registers a user | POST | No | Authentication entry point | A user can register as admin (`"admin": true`) |
| `/users/v1/login` | Logs a user in | POST | No | Authentication entry point | Brute force, dictionary attack |
| `/me` | Displays the currently authenticated user | GET | Yes | – | – |
| `/users/v1/{username}` | Displays a user by username | GET | No | User data | Confidentiality |
| `/users/v1/{username}` | Deletes a user (admins only) | DELETE | Yes | – | – |
| `/users/v1/{username}/email` | Updates a user's email | PUT | Yes | – | – |
| `/users/v1/{username}/password` | Updates a user's password | PUT | Yes | – | – |
| `/books/v1` | Retrieves books | GET | No | Site data | Confidentiality |
| `/books/v1` | Adds a new book | POST | Yes | – | – |
| `/books/v1/{book_title}` | Retrieves a book and its secret (owner only) | GET | Yes | – | – |

## 6. Other exposure points

| Element | File | Risk |
| --- | --- | --- |
| Host set to `0.0.0.0` (`VAMPI_HOST`) | `Dockerfile` | Needed for the published ports. The container listens on every interface. Outside Docker, `app.py` listens on `127.0.0.1` unless `VAMPI_HOST` is set. |
| Debug mode enabled by `VAMPI_DEBUG=1` | `app.py` | Off by default. When on, internal data is visible through stack traces, and the interactive Flask debugger can allow remote code execution. |
| Secret key read from `SECRET_KEY`, else random at each start | `config.py` | Without `SECRET_KEY`, tokens stop working after a restart and differ between workers. A `SECRET_KEY` set in clear text in a compose file or an image would be visible. |
| Passwords stored in clear text | `models/user_model.py` | Passwords can be stolen from the database. |
| `ENV vulnerable=1` in clear text | `Dockerfile` | Configuration values are visible and can be modified if the container is compromised. |

## 7. Build, configure and run locally

### 7.1 Prerequisites

- Git, and a clone of this repository.
- Docker with Compose v2 (`docker compose version` must work).
- A free Docker account. The base image comes from Docker Hardened Images, so log in once: `docker login dhi.io`.

Running the application without Docker is not documented here. If you try, it needs Python 3.12: the pinned SQLAlchemy 2.0.2 fails at import on Python 3.13.

### 7.2 Build

```bash
docker compose build
```

### 7.3 Configure

The defaults work as they are. To change a setting, export the variable in your shell or put it in a `.env` file at the root of the repository (the file is ignored by Git; never commit it).

| Variable | Default | Effect |
| --- | --- | --- |
| `VAMPI_SECURE_PORT` | `5001` | Host port of the secure instance (`vulnerable=0`). |
| `VAMPI_VULNERABLE_PORT` | `5002` | Host port of the vulnerable instance (`vulnerable=1`). |
| `VAMPI_TOKEN_TTL` | `3600` | Lifetime of an authentication token, in seconds. |
| `VAMPI_SECRET_KEY` | empty | Secret key of the application. When empty, the application draws a random key at each start, so tokens stop working after a restart. |

Both ports are published on `127.0.0.1` only, so the application is not reachable from other machines.

### 7.4 Run

```bash
docker compose up -d
docker compose ps
```

Wait until both services show `healthy` (about 10 seconds). Then create the database, which is empty at start:

```bash
curl http://127.0.0.1:5001/createdb
curl http://127.0.0.1:5002/createdb
```

The API answers on `http://127.0.0.1:5001` (secure) and `http://127.0.0.1:5002` (vulnerable). The interactive documentation is at `/ui/` on each port.

The database lives in memory inside each container: it is lost when the container restarts, and `/createdb` recreates it.

### 7.5 Stop

```bash
docker compose down
```

### 7.6 Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| The build fails on `dhi.io` with an authentication error | Run `docker login dhi.io` with your Docker account. |
| `port is already allocated` | Another program uses port 5001 or 5002: set `VAMPI_SECURE_PORT` or `VAMPI_VULNERABLE_PORT`. |
| A service stays `starting` | Look at `docker compose logs vampi-secure`. |

## 8. CI and CD workflows

Two workflows protect the repository, both on GitHub-hosted runners (new virtual machine for each run), with no permission by default and each job opening only what it needs. The mechanisms, thresholds and limits are described in [`SECURITY.md`](SECURITY.md) (sections 4 and 6); this section gives the overview. The runs and their CVE counts are in [`docs/pipeline-runs.md`](docs/pipeline-runs.md).

| Workflow | File | Trigger | Role |
| --- | --- | --- | --- |
| Security CI | [`sec_ci.yml`](.github/workflows/sec_ci.yml) | `push` and `pull_request` on `main` | Gates every change: secrets, SAST, dependencies, Dockerfile, documented exceptions |
| Security CD | [`sec_cd.yml`](.github/workflows/sec_cd.yml) | `push` of a tag `v*` | Builds, scans, signs and attests the image published on GHCR |

### 8.1 Security CI

Every job starts at the same time, except the three that need a result (arrows).

```mermaid
flowchart LR
    T1([push or pull request on main]) --> dependencies
    T1 --> secrets
    T1 --> sast
    T1 --> hadolint
    T1 --> ignore-files
    T1 --> sca
    sca -->|pull request| sca-comment
    sast --> sarif-upload
    sca --> sarif-upload
    secrets -->|push on main| badges
    sast -->|push on main| badges
    sca -->|push on main| badges
```

| Job | Responsibility | Fails when |
| --- | --- | --- |
| `dependencies` | Installs `requirements.txt` with a pip cache, to keep the cache warm | The installation fails |
| `secrets` | Betterleaks scans the repository and its history | A secret is found and not documented as accepted |
| `sast` | ruff with the security rules (`S`), alerts also shown as annotations | Any alert |
| `hadolint` | Lints the `Dockerfile`, report as an artifact | Hadolint exits with an error |
| `ignore-files` | Checks that every accepted finding (`.trivyignore`, `.betterleaksignore`, inline allow) has a rationale, a triage id, a date and an unexpired review date | An entry is incomplete or expired |
| `sca` | Trivy scans the installed dependencies, one annotation per finding, report as an artifact, counts in the job summary | A critical or high finding is not accepted |
| `sca-comment` | Posts the CVE count per severity and the table of findings as one comment on the pull request | Never blocks |
| `sarif-upload` | Sends the ruff and Trivy findings (SARIF) to the Security tab of the source repository | Never blocks |
| `badges` | On `main` only: publishes the counts on the `badges` branch, read by the badges at the top of this file | Never blocks |

### 8.2 Security CD

The image is signed only if it passed the scan. The last three jobs run in parallel once the scan is done.

```mermaid
flowchart LR
    T2([tag v*]) --> verify-tag --> build-push --> scan-image
    scan-image --> sign-image
    scan-image --> attest-provenance
    scan-image --> sbom-release --> attest-sbom
```

| Job | Responsibility |
| --- | --- |
| `verify-tag` | Checks that the tag is `vX.Y.Z`, that the tagged commit is in `main` (so reviewed through a pull request) and that `sec_ci.yml` passed on it, before anything is built |
| `build-push` | Builds the image and pushes it to GHCR, by digest |
| `scan-image` | Trivy scans the pushed image, by digest |
| `sbom-release` | Generates the CycloneDX SBOM and attaches it to the release |
| `sign-image` | Signs the image with Cosign (keyless) and verifies the signature |
| `attest-provenance` | Attests the build provenance and verifies it |
| `attest-sbom` | Attaches the SBOM to the image as a signed attestation and verifies it |

The diagrams follow the `needs` of the workflows on `main` (2026-12-11). If a job is added or its dependencies change, update them in the same pull request.
