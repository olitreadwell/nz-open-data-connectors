# NZ Open Data Connectors

TypeScript connectors for New Zealand public data, in `packages/nz-sources`,
with an HTTP API and a CLI on top. Python and Ruby ports live in `python/`
and `ruby/`.

Every adapter works without an API key. DigitalNZ and LINZ accept an optional
key from the environment to unlock more. Keys stay server-side.

## Adapters

All thirty-two were probed keyless from an Auckland connection. Fourteen were
checked on 2026-10-08, Infoshare on 2026-11-06, MBIE open data on 2026-11-07,
ten more on 2026-11-08, five more on 2026-11-16, and Environment Canterbury on
2026-11-18; all answered. Fixture
dates are the capture dates.

| Source | Adapter id | Status |
| --- | --- | --- |
| GeoNet (Earth Sciences New Zealand) | `geonet` | Live, keyless |
| GeoNet felt rapid reports | `geonet-felt-rapid` | Live, keyless; latest reported shaking points and MMI totals |
| data.govt.nz catalogue | `data-govt-nz` | Live, keyless |
| data.govt.nz datastore (MSD benefits) | `data-govt-datastore` | Live, keyless |
| MBIE open data | `mbie-open-data` | Live, keyless; MBIE datasets in the national catalogue |
| Aotearoa Data Explorer search | `ade-search` | Live, keyless |
| Stats NZ Infoshare | `infoshare` | Live, keyless; HTML table search |
| DigitalNZ (National Library) | `digitalnz` | Live, keyless; optional `DIGITAL_NZ_API_KEY` raises the rate limit |
| New Zealand Gazette | `nz-gazette` | Live, keyless; DigitalNZ collection, newest first |
| Trade Me categories | `trademe` | Live, keyless |
| NZ Organisms Register | `nzor` | Fixture-backed, keyless; the hosts have failed TLS since 2026-09-21; licence is CC BY-NC-SA 3.0 NZ, so not for commercial use |
| LINZ Data Service | `linz` | Live, keyless; optional `LINZ_API_KEY` |
| ArcGIS Hub open data | `arcgis` | Live, keyless; Auckland Council is the default host |
| LAWA river quality sites | `lawa` | Live, keyless |
| MfE Data Service | `mfe` | Live, keyless |
| LRIS land and soil layers | `lris` | Live, keyless |
| Waka Kotahi holiday hotspots | `nzta` | Live, keyless; sends `Accept: application/json` |
| Waka Kotahi open data hub | `nzta-open-data` | Live, keyless; DCAT 1.1 catalogue, fixture captured 2026-10-05 |
| LRIS topographic basemaps | `lris-basemaps` | Live, keyless; OGC WMS capabilities |
| NIWA River Environment Classification | `niwa-rec` | Live, keyless; OGC WMS capabilities |
| Stats NZ Geographic Data Service | `stats-nz-geographic` | Live, keyless; layer search on datafinder |
| Whanganui District Council GeoNode | `whanganui-geospatial` | Live, keyless; first page of datasets |
| Christchurch City open data | `christchurch-open-data` | Live, keyless; DCAT 1.1 catalogue |
| Auckland Transport open GIS data | `auckland-transport-open-data` | Live, keyless; DCAT 1.1 catalogue |
| Canterbury Maps open data | `canterbury-maps` | Live, keyless; DCAT 1.1 catalogue |
| Wellington City open data | `wellington-city-open-data` | Live, keyless; DCAT 1.1 catalogue |
| Environment Canterbury open data | `environment-canterbury-open-data` | Live, keyless; first catalogue page, with the full total |
| Electricity Authority datasets | `electricity-authority` | Live, keyless; first page of the public Azure Blob container listing |
| NZPAM Geodata Catalogue | `nzpam-geodata` | Live, keyless; 13 public ArcGIS REST services |
| Auckland Museum collections | `auckland-museum` | Live, keyless; Elasticsearch collection search |
| Charities Register (DIA) | `charities-register` | Live, keyless; OData organisation name search |
| EV Roam charging stations (NZTA) | `ev-roam` | Live, keyless; ArcGIS FeatureServer, 639 stations |

A key that is set but blank is treated as unset. An empty `LINZ_API_KEY` or
`DIGITAL_NZ_API_KEY` is trimmed away at the boundary, so the request goes out
keyless instead of sending `api_key=` and collecting a 403 from DigitalNZ.

## Keyed sources

These catalogue APIs need a key, subscription, or account. They are not in the
public keyless adapter set. The private connector set can add them once the
credentials exist.

| Source | What it needs | Catalogue entry |
| --- | --- | --- |
| DOC Developer Portal | API key or subscription | `https://api.doc.govt.nz/` |
| MSD API Developer Portal | API key or subscription | `https://api.msd.govt.nz/` |
| Te Papa Collections API | Registration | `https://data.tepapa.govt.nz/docs/register.html` |
| ACC Developer Resource Centre | API key or subscription | `https://developer.acc.co.nz/` |
| MBIE business APIs (NZBN, Companies, Insolvency, PPSR, IPONZ, Market Rent) | API key through the MBIE portal | `https://portal.api.business.govt.nz/` |
| NIWA API | API key or account | `https://developer.niwa.co.nz/` |
| Reserve Bank of New Zealand API | API key | `https://api.rbnz.govt.nz/` |
| New Zealand Legislation API | API key from the Parliamentary Counsel Office | `https://www.legislation.govt.nz/learn-more/legislation-data/developer-api/` |
| Auckland Transport API | Subscription key | `https://api.at.govt.nz/` |
| Inland Revenue developer guides | Account or key | `https://www.ird.govt.nz/digital-service-providers/guides-and-docs` |
| RealMe Developer | Integration account | `https://developers.realme.govt.nz/how-realme-works` |

## Checklist

- [x] Keyless adapters, each with a live fetch, a strict parse, and a
      committed fixture
- [x] Shared HTTP layer (`httpGet`, `httpPost`): one User-Agent, 30 second timeout,
      `retryable` on 429, 5xx and network failures
- [x] HTTP API with an OpenAPI spec, Swagger UI, and a contract test
- [x] CLI that prints JSON or CSV
- [x] Dockerfile with a non-root user and a health check
- [x] Python and Ruby ports for part of the adapter set
- [ ] Publish the ports to PyPI and RubyGems
- [ ] Port the remaining adapters (`arcgis`, `auckland-museum`,
      `auckland-transport-open-data`, `canterbury-maps`, `charities-register`,
      `christchurch-open-data`, `electricity-authority`,
      `environment-canterbury-open-data`, `ev-roam`,
      `geonet-felt-rapid`, `infoshare`, `lawa`, `lris`, `lris-basemaps`,
      `mbie-open-data`, `mfe`, `niwa-rec`, `nz-gazette`, `nzpam-geodata`,
      `nzta`, `nzta-open-data`, `stats-nz-geographic`,
      `wellington-city-open-data`, `whanganui-geospatial`)
- [x] Return source-supplied licence and attribution metadata per record:
      `arcgis`, `auckland-museum`, `auckland-transport-open-data`,
      `canterbury-maps`, `christchurch-open-data`, `data-govt-nz`, `digitalnz`,
      `mbie-open-data`, `nz-gazette`, `nzta-open-data`,
      `wellington-city-open-data` and `whanganui-geospatial`
- [x] Return source-supplied service and page rights metadata where the
      source has no per-record field: `environment-canterbury-open-data`
      (CC BY 4.0 link, licence statement and copyright notice),
      `lris-basemaps` and `niwa-rec` (fees, access constraints and contact
      organisation from the WMS service block)
- [x] Add adapter-level licence metadata in TypeScript for sources that publish one
      unconditional source-wide licence but no licence field in the API
      payload: `charities-register`, `ev-roam`, `geonet`,
      `geonet-felt-rapid` and `nzor`. Each TypeScript adapter exposes
      `license.title`, `license.url` and `license.attribution`, and the API,
      CLI and MCP source lists include the same value. The licence stays on
      the adapter, not each record, because the response carries no licence
      value
- [x] Port adapter-level licence metadata to Python and Ruby for `geonet` and
      `nzor`. Both ports now expose `license.title`, `license.url` and
      `license.attribution` on their `NzDataAdapter` and `Adapter` types, and
      both `NZ_DATA_SOURCES` lists expose the same values on their adapters as
      TypeScript
- [x] Decided not to add an adapter-level licence for a default that the page
      can override: `electricity-authority`, `infoshare` and
      `stats-nz-geographic`. Each publisher says CC BY 4.0 applies unless a
      page or item says otherwise. A fixed `license` would claim one licence
      for every page. The adapters return the item details the source supplies:
      the object name and URL for `electricity-authority`, the table title and
      folder path for `infoshare`, and the layer ID and API detail URL for
      `stats-nz-geographic`. The Infoshare adapter does not expose a stable
      table URL or table ID, so use the title and folder path to find the table
      before reuse. For `stats-nz-geographic`, `url` is the API detail
      endpoint, not the human page; fetch it and read `url_html` or
      `url_canonical` for the layer page. `license` stays reserved for
      unconditional source-wide values, and the registry test pins the adapter
      set that carries it. See `docs/CONNECTOR_DISCOVERY.md`.
- [x] Decided not to expose publisher terms from `ade-search`. The live
      search response on 2026-11-26 carried only `numFound`, `start`,
      `dataflows`, `facets` and `highlighting`; each dataflow carried table
      metadata and no licence or terms field. The terms belong to the table,
      not the search index, and the adapter returns `dataflowId` so a caller
      can open the table. See `docs/CONNECTOR_DISCOVERY.md`.
- [x] Decided not to expose publisher terms from `data-govt-datastore`. The
      live `datastore_search` response on 2026-11-27 carried rows, fields and
      paging data, with no licence field. The licence belongs to the parent
      dataset: `resource_show` returns `package_id` and no licence, and
      `package_show` on that package returns `license_id`, `license_title`
      and `license_url`. Reaching it from a resource ID takes two extra API
      calls. The registered adapter fetches one fixed resource, but the
      TypeScript `fetchDataGovtDatastoreRows` helper and the MCP
      `nz_datastore_rows` tool accept any resource ID, so a fixed
      adapter-level licence would only describe the default resource. The
      TypeScript adapter returns `resourceId`, and the Python and Ruby
      adapters return `resource_id`, so a caller can open the resource page.
      See `docs/CONNECTOR_DISCOVERY.md`.
- [x] Decided not to expose publisher terms from `lawa`, `linz` or `lris`.
      The live LAWA map-service response on 2026-11-28 carried site fields and
      no licence or terms field. Its terms page allows personal, educational
      and non-commercial use with acknowledgement unless a dataset says
      CC BY 4.0, and warns that some datasets have no explicit licence and may
      have restrictions, so a static adapter-level licence would be wrong. The
      LINZ and LRIS layer search responses on the same date carried no licence
      field. The two sampled layer detail responses carried `license`, but
      reaching it takes one extra API call per layer and the licence varies by
      layer. The live LAWA rows returned relative
      monitoring-site paths, not terms pages, so a caller must resolve them
      against `https://www.lawa.org.nz` and check the LAWA terms separately.
      LRIS returns a layer URL. The LINZ adapter tolerates a missing `url` and
      returns an empty string, but `id` can still address the layer detail
      endpoint. See
      `docs/CONNECTOR_DISCOVERY.md`.
- [x] Decided not to add a licence or terms value for `lris-basemaps`, `mfe`,
      `niwa-rec`, `nzpam-geodata`, `nzta` or `trademe`. The live responses on
      2026-11-29 carried no licence that applies to a whole adapter. The `mfe` layer search
      carries no licence; its layer detail does, and the two sampled layers used
      CC BY 3.0 NZ and CC BY 4.0 International, so one search-level value
      would be wrong. The LRIS and NIWA WMS service blocks carry fees, access
      constraints and contact organisation, but no licence. The NZPAM service
      folder carries no licence; the sampled service detail carries `copyrightText`
      but no `licenseInfo` or `accessInformation`. The NZTA hotspot response
      carries one prediction disclaimer on every feature and no licence. The
      Trade Me category response carries no licence or terms field. The
      `lris-basemaps` and `niwa-rec` adapters return the WMS service metadata
      and layer names; the layer output omits `MetadataURL`, so it carries no
      per-layer terms link. The `mfe` adapter returns each layer's `id` and
      `url`, and the `trademe` adapter returns the category tree. The `nzta`
      adapter returns only hotspot fields, and the `nzpam-geodata` adapter
      returns service names and types with no service URL, so a caller checks
      those terms on the publisher's site. See
      `docs/CONNECTOR_DISCOVERY.md`.
- [x] Decided not to add keyed adapters for NZBN / Companies Office, NIWA API,
      RBNZ and NZ Legislation. Each needs a key, subscription or account, and
      this repo stays keyless-first. The public NZBN and Companies Office
      search pages are HTML, not a data API. See
      `docs/CONNECTOR_DISCOVERY.md`.
- [x] Checked the two entries in that list that are not keyed. Koordinates
      public layer search answers keyless and already feeds `mfe`, `lris` and
      `stats-nz-geographic`. Auckland Transport's public open GIS data is
      already covered by `auckland-transport-open-data`; only its separate
      subscription API is keyed.
- [ ] Add a keyless Koordinates catalogue adapter. The public layer search
      answers keyless, but no adapter searches the whole platform. See
      `docs/CONNECTOR_DISCOVERY.md`.

## Not wired up

Checked during the 2026-08-25 and 2026-11-08 discovery passes, with a
blocked-source recheck on 2026-12-05. See `docs/CONNECTOR_DISCOVERY.md` for the
endpoints and the exact responses.

| Source | Why not |
| --- | --- |
| educationcounts.govt.nz | 403 to non-browser clients |
| figure.nz | no usable public API found |
| data1850.nz | no API |
| incidents.fireandemergency.nz | dead |
| RBNZ `api.rbnz.govt.nz` and `/statistics` | 403 "Website unavailable"; needs a key |
| NZBN / Companies Office APIs | public search is HTML; the JSON APIs sit behind the MBIE portal account and subscription |
| data.doc.govt.nz | dead |
| Horizons `data-horizonsrc.opendata.arcgis.com` | recovered on 2026-12-05: DCAT 1.1 feed returns 71 datasets keyless; separate adapter candidate |
| Environment Southland `data.es.govt.nz` | recovered on 2026-12-05: groundwater Data API returns JSON keyless; separate adapter candidate |
| Regional council hubs (Waikato, HBRC, Marlborough, West Coast) | still blocked: timeouts, 404s, or a self-signed certificate |
| Former council hub hosts (Auckland Council, BOPRC, NRC, GDC, TRC, Tasman) | DNS still does not resolve |
| MetService | no keyless JSON endpoint found; `/publicData/` still 404 |
| NIWA `api.niwa.co.nz` | redirects to the NIWA developer portal, which asks for sign-in; needs a key |
| NIWA DataHub | CKAN paths return 404; the canonical shop host does not resolve |
| GNS `api.gns.cri.nz` | DNS still does not resolve |
| New Zealand Legislation API | the PCO developer page says "You need an API key"; `https://www.legislation.govt.nz/api` returns 404 |
| Koordinates public catalogue | public layer search answers keyless; separate keyless adapter candidate |
| Auckland Transport API | subscription key; the public open GIS hub is already covered by `auckland-transport-open-data` |
| Government consultation listing API | `https://www.govt.nz/api/v2/consultation/list` returns HTTP 500 for public requests; catalogue page still lists it |
| Government A-Z directory API | `https://www.govt.nz/api/v2/organisation/list` returns HTTP 500 for public requests; catalogue page still lists it |
| NZTA driver licence holders | ArcGIS FeatureServer now answers `Token Required`; keep the dataset/CSV route instead |

See `docs/ARCHITECTURE.md` for the design and
`docs/CONNECTOR_DISCOVERY.md` for what has been checked live.
