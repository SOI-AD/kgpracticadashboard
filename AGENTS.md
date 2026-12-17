# Instructions for AI coding agents

Read `README.md` and `docs/adr/` first. Decisions there are binding; change one only with a new ADR.

## Privacy rules (ADR-0002), never break these
- Never read, fetch or log `submissions/student.json`.
- Never print, log, commit or put in output any fork name, register number, student name,
  installation id or snapshot id. Logs and `site/data.json` hold counts only.
- Never commit `site/data.json`, real student files, or tokens. Tests use `tests/factories.py`.

## Engineering rules
- Python 3.12 with uv. Runtime dependencies stay minimal (today: `jsonschema` only).
- `metrics.py` stays pure (no network, no files) so it is easy to test.
- Every change comes with tests; `uv run pytest` must pass before a PR.
- Work on a branch, open a PR, get a review. `main` is protected.
- Outside data is validated against the schemas in `src/kgdash/schemas/` before use.
  When KGPractica changes a schema, update the copy and `SOURCE.md` in the same PR.
- The page (`site/index.html`) builds the DOM with `textContent`, never `innerHTML` with data.
