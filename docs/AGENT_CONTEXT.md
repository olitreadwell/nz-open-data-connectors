# Agent context

Handoff context for a fresh agent thread working in this repo. Read
`AGENTS.md` first, then this file, then `docs/ARCHITECTURE.md` if you need
the full map.

## What this repo is

TypeScript connectors for New Zealand public data, with Python and Ruby ports.
One design, three languages. `packages/nz-sources` holds the adapters,
`packages/stats-nz` reads the Aotearoa Data Explorer (ADE) API,
`packages/api` exposes both over HTTP, and `packages/cli` exposes them as
`nzdata`. npm workspaces, one package per concern.

## Current state

- `main` is the integration branch. Pull requests target `main`.
- All adapters are keyless. DigitalNZ and LINZ accept an optional key
  from the environment to unlock more.
- Every adapter fetches through `packages/nz-sources/src/http.ts` (`httpGet`
  and `httpPost`): one `User-Agent`, a 30 second timeout, and `retryable` set
  on HTTP 429, HTTP 5xx and network failures.
- Adapters live in `packages/nz-sources/src/*.ts` next to their tests, with
  committed fixtures in `packages/nz-sources/src/fixtures/`. Fixture filenames
  carry the capture date.
- The Python and Ruby ports cover a subset of the adapters plus the Stats NZ
  client. Porting the others is separate work.
- `npm run check`, the Python gate and `bundle exec rake check` (Ruby) are
  green.

## Commands

```sh
npm run check          # format + lint + type-check + tests with coverage
npm run test:smoke     # live tests against real APIs (needs RUN_SMOKE=1)
cd python && .venv/bin/ruff check src tests && .venv/bin/mypy && .venv/bin/pytest
cd ruby && bundle exec rake check
```

The Python venv comes from `uv sync --extra dev`; a plain `uv sync` leaves out
pytest, ruff and mypy.

## Quality gates

- No `console.log` in committed code (warn/error allowed)
- No `any` escape hatches
- Every exported function has an explicit return type
- Every export has a doc comment above it
- 60% coverage threshold per package, enforced by `npm run check`
- Python: `ruff` + `mypy` + pytest coverage gate, deps pinned in `uv.lock`
- Ruby: `rubocop` + SimpleCov gate via `bundle exec rake check`
- Never fabricate a data source, a stat, or a "this worked" claim
- Fixtures are real snapshots from the live APIs, dated in their filenames

## Conventions

- Adapters live in `packages/nz-sources`, Stats NZ client in
  `packages/stats-nz`
- HTTP wrapper is `packages/api`, CLI is `packages/cli`
- Keys are read from env only, server-side. API and CLI never accept keys
  from callers
- Tests never hit the network unless `RUN_SMOKE=1` is set
- Test files sit next to their source file (`geonet.test.ts` tests
  `geonet.ts`)
- Use 2-3 word, domain-prefixed names for exports
- Pick one spelling per concept and use it everywhere
- A new adapter is registered in `packages/nz-sources/src/registry.ts` and
  exported from `packages/nz-sources/src/index.ts` in the same change
- A new adapter lands in TypeScript first. The ports follow only when someone
  ports the adapter

## Open items

1. Publish the ports. `nzdata` is free on PyPI and RubyGems, and the publish
   workflows fire on `python-v*` and `ruby-v*` tags. Trusted publishing has to
   be enabled on PyPI before the first tag.
2. The `arcgis`, `auckland-museum`, `auckland-transport-open-data`,
   `canterbury-maps`, `christchurch-open-data`, `data-govt-nz`, `digitalnz`,
   `environment-canterbury-open-data`, `lris-basemaps`, `mbie-open-data`,
   `niwa-rec`, `nz-gazette`, `nzta-open-data`,
   `wellington-city-open-data` and `whanganui-geospatial` adapters pass
   source-supplied licence, rights or access metadata through, with the
   attribution fields the source supplies. `charities-register`, `ev-roam`,
   `geonet`, `geonet-felt-rapid` and `nzor` publish one unconditional
   source-wide licence and no licence field in the payload, so their
   TypeScript adapters expose `license.title`, `license.url` and
   `license.attribution` at adapter level. The API, CLI and MCP source lists
   include the same value, and the Python and Ruby ports expose it for `geonet`
   and `nzor`. The default-licence decision is closed: `electricity-authority`,
   `infoshare` and `stats-nz-geographic` apply CC BY 4.0 unless a page or item
   says otherwise, so they expose no `license` and return the item details the
   source supplies. The Infoshare adapter returns a title and folder path; it
   does not expose a stable table URL or ID. For `stats-nz-geographic`, `url`
   is the API detail endpoint, not the human page; fetch it and read `url_html`
   or `url_canonical` for the layer page. `license` stays for unconditional
   source-wide values. The publisher-terms question is closed.
   `ade-search` is decided:
   its search response carries no terms field, so the adapter returns the
   table ID and the caller checks Stats NZ's terms for that table.
   `data-govt-datastore` is also decided: its row response carries no licence
   field, and the dataset licence takes two extra catalogue calls to reach, so
   the adapter returns the resource ID and the caller opens the resource page.
   `lawa`, `linz` and `lris` are also decided: the LAWA response carries no
   licence field, and its terms vary by dataset, including datasets with no
   explicit licence. The LINZ and LRIS search responses carry no licence field
   and each layer's licence takes one extra detail call. The live LAWA rows
   returned relative monitoring-site paths, not terms pages. LRIS returns a
   layer URL. The LINZ adapter tolerates a missing `url` and returns an empty
   string, but `id` can still address the layer detail endpoint. The terms
   page is
   <https://www.lawa.org.nz/terms>.
   `lris-basemaps`, `mfe`, `niwa-rec`, `nzpam-geodata`, `nzta` and `trademe`
   are also decided: their responses carry no adapter-wide licence, so no
   licence value is added. The `mfe` adapter returns the layer `id` and `url`;
   the `lris-basemaps` and `niwa-rec` adapters return WMS service metadata and
   layer names; the `trademe` adapter returns the category tree. The `nzta`
   and `nzpam-geodata` adapters return no terms path, so a caller checks those
   publisher terms directly.
   The licence position per source is in `docs/CONNECTOR_DISCOVERY.md`.
3. Port the missing adapters to Python and Ruby (`arcgis`, `auckland-museum`,
   `auckland-transport-open-data`, `canterbury-maps`, `charities-register`,
   `christchurch-open-data`, `electricity-authority`, `ev-roam`,
   `geonet-felt-rapid`, `infoshare`, `lawa`, `lris`, `lris-basemaps`,
   `mbie-open-data`, `mfe`, `niwa-rec`, `nz-gazette`, `nzpam-geodata`, `nzta`,
   `nzta-open-data`, `stats-nz-geographic`, `wellington-city-open-data`,
   `whanganui-geospatial`).
4. Keyed connector backlog is closed. NZBN / Companies Office, NIWA API, RBNZ
   and NZ Legislation each need a key, subscription or account, so they stay
   out of this keyless repo. Koordinates public layer search is keyless and
   already used by `mfe`, `lris` and `stats-nz-geographic`; a general
   Koordinates catalogue adapter is a separate keyless candidate. Auckland
   Transport's public open GIS data is covered by
   `auckland-transport-open-data`; its subscription API stays keyed. See
   `docs/CONNECTOR_DISCOVERY.md`.
5. `docs/a11y.md`, `docs/api.md`, `docs/audits.md`, `docs/ci-optimization.md`
   and `docs/template-sync.md` are copied from `olitreadwell/template` and
   still describe the Next.js template (`pnpm`, `/api/hello`). Editing them
   here is overwritten on the next template sync, so the fix belongs in the
   template repo.

## Docs index

- `AGENTS.md` - agent instructions and repo map
- `docs/ARCHITECTURE.md` - how the pieces fit together
- `docs/CONNECTOR_DISCOVERY.md` - live checks and the licence position per source
- `docs/SECURITY.md` - key handling and security checklist
- `docs/GLOSSARY.md` - plain-language terms
- `docs/RELEASING.md` - versioning and tags
- `docs/AGENT_CONTEXT.md` - this file
- `COUNTRY.md` - adapter status and what is not wired up
