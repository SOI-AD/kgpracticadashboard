# ADR-0002: Totals only, no student identity anywhere in this repo

**Status:** Accepted
**Date:** 2026-12-17

## Context

Fork names contain the student's register number, and `submissions/student.json` holds their
name and register number (KGPractica ADR-0021). This repo is public so it can use GitHub Pages
on a free plan, and its Actions logs are public too. Students' personal data is covered by
India's DPDP Act, and some first-year students are under 18.

## Decision

- The dashboard reads only `outcome.json` and `snapshot.json`. It never reads `student.json`.
- Output (`site/data.json`, the page) holds counts only, never fork names, register numbers,
  names, installation ids or snapshot ids.
- Logs print counts and problem kinds only, never fork names. Error messages from schema
  checks don't quote file contents.
- `site/data.json` is generated in the workflow and never committed.
- Tests use fake fixture data only.

## Consequences

- Management sees how the cohort is doing, not who is behind. A per-student trainer view is a
  separate decision: it needs a private place to live and access control.
- Department or batch breakdowns (derivable from the register number) are possible later, as
  totals, with a minimum group size so small groups can't be singled out.
