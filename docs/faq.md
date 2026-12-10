# FAQ

Questions that come up about this repo.

## Do I need an API key?

No. All adapters work keyless. DigitalNZ and LINZ accept an optional key from
the environment to unlock more: `DIGITAL_NZ_API_KEY` raises the DigitalNZ rate
limit and `LINZ_API_KEY` unlocks LINZ layer search. Keys are read server-side
and are never accepted from API or CLI callers.

A key that is set but blank counts as unset. `normalizeSourceApiKey` trims
every key that arrives from an environment variable or a caller, so an empty
`LINZ_API_KEY=` or `DIGITAL_NZ_API_KEY=` goes out keyless rather than as
`api_key=` with a 403 coming back.

## Can I reuse the data?

The MIT licence here covers the code, not the data. Each publisher keeps its
own terms. GeoNet content is Creative Commons Attribution 3.0 New Zealand.
NZOR content is Creative Commons Attribution-NonCommercial-ShareAlike 3.0 New
Zealand, so it is not for commercial use. data.govt.nz, MBIE open data, the
Waka Kotahi, Canterbury Maps, Wellington City, Christchurch City and Auckland
Transport open data hubs, and the Whanganui GeoNode catalogue carry a licence
value per dataset. Charities Register data is CC BY 3.0 NZ and EV Roam data is
CC BY 4.0. GeoNet, including the felt rapid adapter, NZOR, Charities Register
and EV Roam publish one source-wide licence and no licence field in the
payload. The TypeScript source list returns `license.title`, `license.url` and
`license.attribution` for those five adapters. The Python and Ruby ports expose
the same fields on the `geonet` and `nzor` adapters. Stats NZ and the
Electricity Authority apply CC BY 4.0 unless a page or item says otherwise.
`electricity-authority`, `infoshare` and `stats-nz-geographic` return no
adapter-level `license` for that reason. They return the object, table or layer
details the source supplies. The Infoshare adapter does not expose a stable
table URL or ID, so search by title and folder path. For
`stats-nz-geographic`, `url` is the API detail endpoint; fetch it and read
`url_html` or `url_canonical` for the layer page. The `koordinates` search
result carries no licence; each layer detail does, and the adapter returns `id`
and `url` so a caller can open it. DigitalNZ records,
including New Zealand Gazette notices, carry `rights`, `rights_url`, `copyright`,
`publisher`, `creator`, `contributor` and `usage` values. Auckland Museum
source records carry `copyright` and
`dc_contributor`; the adapter returns every value as `copyrightStatements` and
`contributors`, plus the first statement as `copyright`. The Environment
Canterbury catalogue page carries a CC BY 4.0 link, licence statement and
copyright notice, returned as `licenseUrl`, `licenseText` and
`copyrightNotice`. The LRIS basemaps and NIWA REC WMS services declare fees,
access constraints and a contact organisation, returned as `fees`,
`accessConstraints` and `contactOrganization`. ArcGIS Hub datasets carry
`licenseInfo`, `accessInformation` and `license` values. Source field names
follow the API: CKAN, DigitalNZ and GeoNode use snake_case, and ArcGIS Hub uses
camelCase.
Adapter output names use camelCase, such as `rights_url` becoming `rightsUrl`.
`docs/CONNECTOR_DISCOVERY.md` lists the position for every source.

Credit the publisher when you republish, not this library. The connectors fetch
and shape the data; they add nothing to it.

## Why do the tests use fixtures instead of the live APIs?

Fixtures make the suite fast, offline, and the same on every machine. Each
fixture is a real snapshot of a live response, stored in
`packages/nz-sources/src/fixtures/`. Live calls are opt-in through
`npm run test:smoke` with `RUN_SMOKE=1`. If a source changes shape, the live
smoke run is what catches it.

## Will calling the API get me blocked?

Every adapter sends a descriptive `User-Agent`
(`nz-open-data-connectors (Language=TypeScript)`), waits at most 30
seconds, and marks HTTP 429, HTTP 5xx and network failures as `retryable` on
the thrown `NzSourceApiError`. Nothing retries automatically, so the caller
decides the backoff.

## Can I use this from Python, R, or Julia?

Yes, two ways. Run the HTTP API (`npm run dev:api`) and call
`GET /api/sources/:id/probe`, or run the CLI and read JSON or CSV from stdout.
There is also a Python port and a Ruby port in `python/` and `ruby/`, neither
published yet, so install those from the repo.

## How do I add a source?

Write one adapter in `packages/nz-sources/src`, give it a live fetch, a strict
parse, and a committed fixture, then register it in
`packages/nz-sources/src/registry.ts` and export it from
`packages/nz-sources/src/index.ts`. The
API and the CLI pick it up from the registry. `docs/ARCHITECTURE.md` describes
the interface.

## A source has moved or died. How do I report it?

Open an issue with the adapter id, the command you ran, and the response you
saw. Dead sources are worth knowing about even when we cannot fix them; see
the "Not wired up" table in `COUNTRY.md` for the ones already ruled out.

## Who maintains this?

Oli Treadwell (`@olitreadwell`). Careful issues and pull requests are welcome.
The open work is listed in `COUNTRY.md` and `docs/AGENT_CONTEXT.md`.
