# ADR-0001: Build the dashboard from students' forks, with no server

**Status:** Accepted
**Date:** 2026-12-17

## Context

Management wants a live view of how students are doing in KGPractica courses. KGPractica has
no backend by design (its product invariant 2): each student's progress is sent to
`submissions/` in their own public fork of the course repo. Its invariant 6 also keeps cohort
management out of the student app, and its ADR-0012 expects trainer-side tools to be separate.

Options considered:

1. Add a dashboard inside the KGPractica app: breaks invariant 6.
2. A hosted server with a database and GitHub webhooks: real-time, but needs hosting, upkeep
   and money, and pushes to forks don't notify the course repo anyway.
3. A scheduled job that reads the forks through the GitHub API and publishes a static page.

## Decision

Option 3, in this separate repo:

- A GitHub Actions workflow runs every hour and on demand.
- It lists forks with the REST API and reads `submissions/outcome.json` and
  `submissions/snapshot.json` with GraphQL, 40 forks per call.
- Every file is validated against KGPractica's own schemas (copied in `src/kgdash/schemas/`)
  before it is counted. Files that fail are counted as invalid, never guessed at.
- Output is `site/data.json` plus a static page on GitHub Pages.

## Consequences

- "Live" means refreshed every hour, not real time. Good enough for management; the page shows
  when it was last updated.
- No server, no database, no cost. Fits KGPractica's no-backend rule.
- About 6 API calls per course per run at today's size (~200 forks). If a course passes a few
  thousand forks, add incremental fetching (only forks pushed since the last run) and revisit.
- When KGPractica changes a schema, the copy here must be updated in the same PR.
