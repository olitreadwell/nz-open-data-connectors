# Changelog

## 0.2.0 (2026-11-16)

- Connectors: add keyless adapters for the Charities Register OData search,
  Auckland Museum collections search, EV Roam charging stations, GeoNet felt
  rapid reports, and New Zealand Gazette notices through DigitalNZ.
- MCP: depend on `nz-sources` 0.2.0 so `fetch_source` can reach the new
  adapters.

## Unreleased

- Python and Ruby ports: carry all 32 TypeScript adapters, each with a fetcher,
  parser, committed fixture and offline test. The port registries now match
  the TypeScript registry id list exactly.
- Connectors: expose source-wide `license` metadata for Charities Register,
  EV Roam, GeoNet, GeoNet felt rapid reports and NZOR. The API, CLI and MCP
  source lists include it. `nz-sources` is 0.3.0.
- API: document the optional `license` object on `/api/sources` in the
  OpenAPI schema, including its absolute HTTP(S) URL.
- CLI and MCP: include `license` in `nzdata sources` and `list_sources`.
  `connectors-cli` and `nz-mcp` are 0.2.0.
- Connectors: add keyless adapters for Auckland Transport, Canterbury Maps,
  Christchurch open data, the Electricity Authority, LRIS basemaps, and MBIE
  open data.
- Connectors: add keyless adapters for NIWA REC, NZPAM geodata, Stats NZ
  geographic data, Wellington City open data, and Whanganui geospatial data.
- Connectors: add a keyless Environment Canterbury open data adapter for the
  portal catalogue and its dataset JSON exports.
- Connectors: `httpGet` accepts opt-in `retries` and `retryDelayMs`. Retries
  default to zero; when enabled, only 429, 5xx, timeout and network failures
  retry, and the delay doubles after each attempt.
- Python and Ruby ports: match TypeScript redirect credential handling and CSV and SDMX parsing.
- MCP: add named tools for every registered source, probe only requested ids, reject unknown ids, and read the server version from package.json.

## 0.1.3 (2026-11-03)

- `nz-sources` and `stats-nz` now build against Zod 4. The shared HTTP helper
  accepts a caller-supplied User-Agent, never sends a blank API key, and the
  Stats NZ subscription key reaches the LINZ adapter.
- The data.govt.nz row schema and the SDMX-JSON attribute default are valid
  under Zod 4.
- Update the transitive body-parser package to clear the high audit finding.

- npm packages moved off the placeholder `@nzlab` scope and onto this repo's
  own `@nz-open-data-connectors/*`, in every package name, import, tsconfig,
  eslint config, and lockfile entry. The root `build`, `dev`, and `start`
  scripts now target this repo's own workspaces, and the broken root `typecheck` script
  (bare `tsc --noEmit`, which printed help and exited 1) is gone. Use
  `npm run type-check`.
- Live smoke suites carry an explicit 30s per-test budget. Vitest's 5000ms
  default expired on the New Zealand network (the keyless sweep takes about
  7s, the Stats NZ catalogue about 3.6s) even when every source answered.
- DigitalNZ media search: `nzdata media --query <q> --type <type>` and
  `GET /api/digitalnz/media?q=<q>&type=<type>` for images, newspapers,
  videos, audio, literature, and artwork, with preview image URLs. Mirrored
  in the Python and Ruby ports (`search_digital_nz_media`)
- Template sync: `scripts/sync-from-template.mjs` + local
  `template-manifest.json` pull relevant quality-gate files from
  `olitreadwell/template` (issue templates, security checks, code review,
  audit docs) without importing the Next.js/pnpm stack
- CI: smoke tests probe DigitalNZ keyless (the stored key is rejected with
  HTTP 403); code review job runs only when an LLM key is configured
- TS: publishable npm build pipeline (`npm run build`, `tsconfig.build.json`,
  `publish-npm.yml`) - merged from `chore/ts/npm_build_pipeline/5`
- Ruby: CI matrix across Ruby 3.0 and 3.3 with gem build validation -
  merged from `chore/ruby/ci_matrix/7`
- Renovate: `renovate.json` with `config:recommended`
- Connectors: five new keyless adapters - ArcGIS Hub open data (Auckland, Wellington, Canterbury, NZTA), LAWA river quality sites, MfE Data Service, LRIS land and soil layers, Waka Kotahi holiday hotspots
- API: CORS enabled by default (`CORS_ORIGIN` override), per-IP rate limiting (`RATE_LIMIT_MAX` / `RATE_LIMIT_WINDOW_MS`), zod validation on the probe route, and an OpenAPI contract test that keeps routes and the spec in sync
- Ops: `CONTRIBUTING.md`, per-source connector reference in the README, `npm run audit`, and an advisory dependency audit job in CI
- CI: scheduled nightly live smoke workflow (`smoke.yml`) against the real NZ APIs, plus manual `workflow_dispatch`
- Dockerfile: containerized API with non-root user, health check, and run steps in the README
- API: structured JSON request logs, `/metrics` in Prometheus format, and optional Sentry error tracking (`SENTRY_DSN`, off by default)
- API: e2e test boots the real server over HTTP; error responses are clean JSON
- Docs: plain-language architecture, security, glossary, and releasing guides; `AGENTS.md` rewritten for LLM agents; JSDoc added to every public export
- CI: `v*` tags now create a GitHub Release with auto-generated notes
- Dependencies pinned to exact versions in every `package.json`; `npm run check` now enforces the coverage gate locally
- Python port: pinned deps + `uv.lock`, `ruff` lint, `mypy` type check, coverage gate in CI
- Ruby port: `rubocop` lint, SimpleCov coverage gate in CI (`bundle exec rake check`)
- `npm run check` now includes `format:check`; CI gained a format check job

## 0.1.0 (2026-08-24)

- Initial release: TypeScript connectors with HTTP API and CLI wrappers
- Python port (`nzdata` on PyPI) and Ruby port (`nzdata` gem)
