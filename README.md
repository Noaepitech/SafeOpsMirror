# SafeOps – Map of the VAmPI application

> Last updated: 2026-12-02 – Modified by Noa

This README maps the application we take over for the SafeOps project: [VAmPI](https://github.com/erev0s/VAmPI), a deliberately vulnerable REST API, pinned at commit `f16052d`.
It documents the tech stack, the components, the data model, the data flow and the exposure points.

## Table of contents

1. [Tech stack](#1-tech-stack)
2. [Components](#2-components)
3. [Data model](#3-data-model)
4. [Data flow](#4-data-flow)
5. [Routes and exposure](#5-routes-and-exposure)
6. [Other exposure points](#6-other-exposure-points)

## 1. Tech stack

| Layer | Technology | Version |
| --- | --- | --- |
| Language | Python | 3.11 (from the `Dockerfile`) |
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
| `Dockerfile` | Builds the Docker image of the application. |
| `docker-compose.yaml` | Starts two services: a secure one and a vulnerable one, depending on the `vulnerable` environment variable, each exposed on its own port (5001 and 5002). |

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
| `/users/v1/{username}` | Displays a user by username | GET | No | User data | Confidentiality, SQL injection |
| `/users/v1/{username}` | Deletes a user (admins only) | DELETE | Yes | – | – |
| `/users/v1/{username}/email` | Updates a user's email | PUT | Yes | – | – |
| `/users/v1/{username}/password` | Updates a user's password | PUT | Yes | – | – |
| `/books/v1` | Retrieves books | GET | No | Site data | Confidentiality |
| `/books/v1` | Adds a new book | POST | Yes | – | – |
| `/books/v1/{book_title}` | Retrieves a book and its secret (owner only) | GET | Yes | – | – |

## 6. Other exposure points

| Element | File | Risk |
| --- | --- | --- |
| Host set to `0.0.0.0` | `app.py` | The application is reachable from every device on the network if the firewall does not block the port. |
| Application started in debug mode | `app.py` | Internal data is visible through stack traces, and the interactive Flask debugger can allow remote code execution. |
| Secret key `'random'` in clear text | `config.py` | The secret is visible in the code and in the Git history. |
| Passwords stored in clear text | `models/user_model.py` | Passwords can be stolen from the database. |
| `ENV vulnerable=1` and `ENV tokentimetolive=60` in clear text | `Dockerfile` | Configuration values are visible and can be modified if the container is compromised. |
| Container runs as root (no `USER` instruction) | `Dockerfile` | If the container is compromised, the attacker has full rights inside the container. |
| `bash`, `nano` and `g++` are installed in the build stage only (`apk add` without `--no-cache`) | `Dockerfile` | They are not in the final image (checked on a local build of commit `f16052d`, 2026-12-07), so they do not add attack surface at runtime. Only the build stage is affected. |
