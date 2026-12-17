# KGPractica dashboard

A live, read-only dashboard of how students are doing in KGPractica courses, for college
management and trainers. It shows **totals only**: no names, no register numbers.

Every KGPractica student works in their own public fork of a course repo, and the app sends
their progress to `submissions/` in that fork. This project reads those files through the
GitHub API, checks them against KGPractica's own schemas, adds them up per course, and
publishes a static page. There is no server.

```
every hour (GitHub Actions)
  → list each course's forks (REST)
  → read submissions/outcome.json + snapshot.json (GraphQL, 40 forks per call)
  → validate against KGPractica's schemas (src/kgdash/schemas/)
  → totals per course + overall → site/data.json
  → site/index.html (GitHub Pages) shows it
```

## What it shows
Per course and overall: joined (forks), started, not started yet, active in the last 7 days,
course completed, projects finished, modules done, checkpoint pass rate per module, skills
reached, the module where inactive students stopped (drop-off), files that failed checks, and
students with integrity flags.

Numbers are **reported by the app**: KGPractica submissions are tamper-evident, not
tamper-proof (KGPractica ADR-0009). Spot checks by trainers stay necessary.

## Run it locally
Needs [uv](https://docs.astral.sh/uv/) and a GitHub token that can read public repos
(a fine-grained token with "Public repositories (read-only)" access and no permissions).

```bash
uv sync
uv run pytest                                  # tests use fake data only
GITHUB_TOKEN=<token> uv run kgdash-build       # writes site/data.json
# or keep the token in .env (gitignored):  uv run --env-file .env kgdash-build
python3 -m http.server -d site 8000            # open http://localhost:8000
```

## Add a course
Add one line to `courses.json` with the course repo and a short label. Nothing else changes.

## Deploy
`.github/workflows/refresh.yml` runs every hour and on demand: tests → build → GitHub Pages.
Repo settings: **Pages → Source: GitHub Actions**. It uses the secret `DASHBOARD_TOKEN` if set,
else the workflow's own token.

## Decisions
See `docs/adr/`. Rules for AI coding agents: `AGENTS.md`.
