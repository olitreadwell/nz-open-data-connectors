# @nz-open-data-connectors/nz-sources

Uniform TypeScript adapters for New Zealand public data sources. Node.js and TypeScript users call them directly.

## What this package does

- Gives every adapter the same shape: a live fetch, a strict parse, and a committed fixture for tests.
- Ships one adapter per supported source. Every one works without an API key.
- Accepts an optional key for DigitalNZ and LINZ.
- Runs its tests offline against real fixture snapshots.

## Install

```sh
npm install @nz-open-data-connectors/nz-sources
```

## Quick start

```ts
import { NZ_DATA_SOURCES, probeAllNzDataSources } from '@nz-open-data-connectors/nz-sources';

for (const source of NZ_DATA_SOURCES) {
  console.log(source.id, source.name, source.auth);
}

const probes = await probeAllNzDataSources({});
for (const probe of probes) {
  console.log(probe.id, probe.ok ? 'ok' : probe.status);
}
```

## Adapters

| id | Source | Auth | What it does |
| --- | --- | --- | --- |
| `geonet` | GeoNet (GNS Science) | none | Recent felt earthquakes. |
| `geonet-felt-rapid` | GeoNet felt rapid reports | none | Latest reported shaking points and MMI totals. |
| `data-govt-nz` | data.govt.nz catalogue | none | Dataset search. |
| `data-govt-datastore` | data.govt.nz datastore | none | Row pulls, defaulting to national MSD benefit data. |
| `ade-search` | Aotearoa Data Explorer (ADE) search index | none | Table ID and title search. |
| `infoshare` | Stats NZ Infoshare | none | Table search with folder path and last-updated date. |
| `digitalnz` | DigitalNZ (National Library) | none | Record and media search. |
| `nz-gazette` | New Zealand Gazette through DigitalNZ | none | Latest Gazette notices, newest first. |
| `trademe` | Trade Me | none | The public category tree. |
| `nzor` | New Zealand Organisms Register (NZOR) | none | Organism name search. |
| `linz` | LINZ Data Service | none | Layer search for property titles, parcels, and boundaries. |
| `arcgis` | ArcGIS Hub portals | none | Collection list and dataset search. |
| `auckland-museum` | Auckland Museum collections online | none | Collection record search. |
| `lawa` | Land, Air, Water Aotearoa (LAWA) | none | River quality monitoring sites. |
| `charities-register` | Charities Register (DIA) | none | Organisation name search through the OData API. |
| `mfe` | Ministry for the Environment (MfE) Data Service | none | Layer search for water, land, and climate data. |
| `lris` | Landcare Research LRIS | none | Layer search for soil, land cover, and ecosystems. |
| `mbie-open-data` | Ministry of Business, Innovation and Employment (MBIE) | none | MBIE datasets and downloadable files in the national catalogue. |
| `nzta` | Waka Kotahi journeys API | none | Predicted busy holiday journey hotspots. |
| `nzta-open-data` | Waka Kotahi open data hub | none | The hub's DCAT 1.1 catalogue. |
| `lris-basemaps` | LRIS topographic basemaps | none | Named basemap layers from the LRIS OGC WMS. |
| `niwa-rec` | NIWA River Environment Classification | none | REC river network layers from the NIWA OGC WMS. |
| `stats-nz-geographic` | Stats NZ Geographic Data Service | none | Layer search on datafinder. |
| `koordinates` | Koordinates public catalogue | none | Layer search across the whole platform. |
| `whanganui-geospatial` | Whanganui District Council GeoNode | none | Municipal geospatial datasets with licence metadata. |
| `christchurch-open-data` | Christchurch City open data hub | none | The hub's DCAT 1.1 catalogue. |
| `auckland-transport-open-data` | Auckland Transport open GIS data | none | The hub's DCAT 1.1 catalogue. |
| `canterbury-maps` | Canterbury Maps open data hub | none | The hub's DCAT 1.1 catalogue. |
| `wellington-city-open-data` | Wellington City open data hub | none | The hub's DCAT 1.1 catalogue. |
| `environment-canterbury-open-data` | Environment Canterbury open data portal | none | First catalogue page of Canterbury environmental datasets, with the catalogue total. |
| `electricity-authority` | Electricity Authority downloadable datasets | none | First page of the public Azure Blob container listing. |
| `ev-roam` | EV Roam charging stations (NZTA) | none | Public EV charging station search. |
| `nzpam-geodata` | NZPAM Geodata Catalogue | none | Public ArcGIS REST services for petroleum and minerals geodata. |

## Notes and limits

- Every adapter works keyless. DigitalNZ and LINZ accept an optional key: `DIGITAL_NZ_API_KEY` and `LINZ_API_KEY`. Keys are read from the environment only.
- A live fetch throws when the upstream API fails or times out. Fixtures are read only through `loadFixture`, so a stale snapshot never appears silently.
- The data.govt.nz catalogue and datastore block non-NZ IP addresses at the CDN. The MBIE adapter uses the same catalogue host, so the live smoke tests skip all three.
- The NZOR hosts have failed the TLS handshake since 2026-09-21. The adapter stays for its committed fixture.
- Infoshare returns the first 20 table matches per search. The adapter does not follow its ASP.NET pagination, so use the total count to decide whether to narrow the query.
- The Koordinates platform search filters on `q`. The `search` parameter returns the unfiltered first page. The adapter's default probe searches for "meshblock". The platform is global, so a query can return layers from outside New Zealand.
- The WMS adapters return service fees, access constraints, contact organisation and named layers. They do not request map tiles.
- Whanganui GeoNode returns the first page of datasets and reports the catalogue total. The adapter does not follow its pagination.
- Whanganui GeoNode falls back to HTTP/1.1 when Node's built-in fetch closes the HTTP/2 stream. The shared `httpGet` timeout and error mapping still apply.
- Canterbury Maps and Wellington City read DCAT 1.1 feeds. Three Wellington City dataset titles arrive as JSON numbers, and the shared DCAT parser normalizes them to strings.
- Environment Canterbury returns 10 datasets per catalogue page and reports the full total. The adapter returns the first page with the portal licence and copyright fields; `fetchEcanDatasetCatalogue` follows all six pages but returns datasets and total only, so call `fetchEcanCataloguePage(1)` for those fields. `fetchEcanDatasetRows` reads one dataset's JSON export, and rejects the retired-dataset message instead of returning a fake row.
- Electricity Authority returns the first page of its public Azure Blob container listing, with `nextMarker` for the next page. The live response carried 3,941 objects.
- NZPAM Geodata reads the public ArcGIS REST folder. The live response listed 13 services; the Utilities and Internal folders return `Token Required` and are not requested.
- Fixtures in `src/fixtures/` are real API snapshots, dated in their filenames.
- Unit tests run offline. Run them with `npm run test -w @nz-open-data-connectors/nz-sources`. Live smoke tests need `RUN_SMOKE=1`.

## Data sources and licences

Each adapter reads one publisher. The table lists the source URL.

| id | Source URL |
| --- | --- |
| `geonet` | `https://api.geonet.org.nz/quake` |
| `geonet-felt-rapid` | `https://api.geonet.org.nz/intensity?type=reported` |
| `data-govt-nz` | `https://catalogue.data.govt.nz/api/3/action/package_search` |
| `data-govt-datastore` | `https://catalogue.data.govt.nz/api/3/action/datastore_search` |
| `ade-search` | `https://explore.data.stats.govt.nz/sfs/api/search` |
| `infoshare` | `https://infoshare.stats.govt.nz/SearchPage.aspx` |
| `digitalnz` | `https://api.digitalnz.org/v3/records.json` |
| `nz-gazette` | `https://api.digitalnz.org/v3/records.json` |
| `trademe` | `https://api.trademe.co.nz/v1/Categories.json` |
| `nzor` | `https://data.nzor.org.nz/names` |
| `linz` | `https://data.linz.govt.nz/services/api/v1/layers` |
| `arcgis` | `https://data-aucklandcouncil.opendata.arcgis.com/api/search/v1/collections` |
| `auckland-museum` | `https://api.aucklandmuseum.com/search/collectionsonline/_search` |
| `lawa` | `https://www.lawa.org.nz/umbraco/api/mapservice/RiverQualitySites` |
| `charities-register` | `https://www.odata.charities.govt.nz/Organisations` |
| `mfe` | `https://data.mfe.govt.nz/services/api/v1/layers` |
| `lris` | `https://lris.scinfo.org.nz/services/api/v1/layers` |
| `mbie-open-data` | `https://catalogue.data.govt.nz/api/3/action/package_search?fq=organization:ministry-of-business-innovation-and-employment` |
| `nzta` | `https://www.journeys.nzta.govt.nz/api/hotspots` |
| `nzta-open-data` | `https://opendata-nzta.opendata.arcgis.com/api/feed/dcat-us/1.1.json` |
| `lris-basemaps` | `https://maps.scinfo.org.nz/basemaps/wms?service=WMS&request=GetCapabilities` |
| `niwa-rec` | `https://geoserver.niwa.co.nz/rec/wms?service=WMS&request=GetCapabilities` |
| `stats-nz-geographic` | `https://datafinder.stats.govt.nz/services/api/v1/layers` |
| `koordinates` | `https://koordinates.com/services/api/v1/layers` |
| `whanganui-geospatial` | `https://geonode.whanganui.govt.nz/api/v2/datasets/?page_size=100` |
| `christchurch-open-data` | `https://opendata-christchurchcity.hub.arcgis.com/api/feed/dcat-us/1.1.json` |
| `auckland-transport-open-data` | `https://data-atgis.opendata.arcgis.com/api/feed/dcat-us/1.1.json` |
| `canterbury-maps` | `https://opendata.canterburymaps.govt.nz/api/feed/dcat-us/1.1.json` |
| `wellington-city-open-data` | `https://data-wcc.opendata.arcgis.com/api/feed/dcat-us/1.1.json` |
| `electricity-authority` | `https://emidatasets.blob.core.windows.net/publicdata?restype=container&comp=list` |
| `ev-roam` | `https://services.arcgis.com/CXBb7LAjgIIdcsPt/arcgis/rest/services/EV_Roam_charging_stations/FeatureServer/0/query` |
| `nzpam-geodata` | `https://gis.nzpam.govt.nz/server/rest/services/Public?f=pjson` |
| `environment-canterbury-open-data` | `https://data.ecan.govt.nz/Catalogue/Search` |

The data is not covered by the package licence. Each publisher sets the licence for its own data. Stats NZ content, including Infoshare and the Geographic Data Service, is licensed under Creative Commons Attribution 4.0 International (CC BY 4.0) unless a page says otherwise. The `arcgis`, `auckland-museum`, `auckland-transport-open-data`, `canterbury-maps`, `christchurch-open-data`, `data-govt-nz`, `digitalnz`, `environment-canterbury-open-data`, `lris-basemaps`, `mbie-open-data`, `niwa-rec`, `nz-gazette`, `nzta-open-data`, `wellington-city-open-data` and `whanganui-geospatial` adapters return the source-supplied licence, rights or access metadata:

- `licenseInfo`, `accessInformation` and `license` for ArcGIS Hub datasets.
- `license` for the Canterbury Maps, Wellington City, Christchurch City and Auckland Transport DCAT feeds.
- `licenseId`, `licenseTitle`, `licenseUrl`, `author` and `organization` for data.govt.nz.
- `rights`, `rightsUrl`, `copyright`, `publisher`, `contentPartner`, `creator`, `contributor` and `usage` for DigitalNZ records, including New Zealand Gazette notices.
- `licenseId`, `licenseTitle`, `licenseUrl`, `author`, `organization` and `rights` for MBIE.
- `license` for the Waka Kotahi DCAT feed.
- `licenseIdentifier` for Whanganui GeoNode datasets.
- `copyrightStatements`, `contributors` and `copyright` for Auckland Museum records.
- `licenseUrl`, `licenseText` and `copyrightNotice` for the Environment Canterbury catalogue page.
- `fees`, `accessConstraints` and `contactOrganization` for the LRIS and NIWA WMS services.

The `charities-register`, `ev-roam`, `geonet`, `geonet-felt-rapid` and `nzor`
adapters publish one unconditional source-wide licence and carry no licence
field in the API payload. Each TypeScript adapter exposes `license.title`,
`license.url` and `license.attribution`. The API, CLI and MCP source lists
include the same value. The Python and Ruby ports expose the same fields for
`geonet` and `nzor`.

The `electricity-authority`, `infoshare` and `stats-nz-geographic` sources
publish a default licence that a page or item can override, so they expose no
adapter-level `license`. They return the item details the source supplies: the
object name and URL for `electricity-authority`, the table title and folder path
for `infoshare`, and the layer ID and API detail URL for `stats-nz-geographic`.
The Infoshare adapter does not expose a stable table URL or table ID, so use the
title and folder path to find the table before reuse. For
`stats-nz-geographic`, `url` is the API layer detail endpoint, not the human
page; fetch it and read `url_html` or `url_canonical` for the layer page.

The `koordinates` layer search carries no licence. Each layer detail does, and
the adapter returns `id` and `url`, so open the detail or its `url_html` page.

The `data-govt-datastore` response carries rows and no licence field. Its
licence sits on the parent dataset, which takes two extra catalogue calls to
reach, so the adapter returns `resourceId` and you open the resource page for
the dataset licence.

The `lawa` response carries no licence or terms field. Its terms page permits
personal, educational and non-commercial use with acknowledgement, says a
dataset may carry CC BY 4.0 instead, and warns that some datasets have no
explicit licence and may have restrictions. The `lawa` adapter returns the raw
`Url` value. Every non-background row in the live response used a relative
monitoring-site path such as `/explore-data/...`, and that page is not the
terms page. Resolve the path against <https://www.lawa.org.nz> and check
<https://www.lawa.org.nz/terms> separately. The `linz` and `lris` layer search
responses carry no licence field. The two sampled layer detail responses
carried `license`, but reaching it takes one extra call per layer. The LRIS
adapter requires `url` in its search response. The `linz` adapter tolerates a
missing `url` and returns an empty string; the 100-row live check returned
`url` on every row. The `id` is always present, so you can build
`https://data.linz.govt.nz/services/api/v1/layers/<id>/` for the layer detail
when `url` is empty. When present, the URL is the layer detail endpoint. Check
the terms for the dataset you use.

The `lris-basemaps` and `niwa-rec` WMS responses carry `Fees`,
`AccessConstraints` and a contact organisation but no licence. The adapters
return those values and the layer list, not a per-layer `MetadataURL`. The
`mfe` layer search carries no licence; a layer detail does, and the two
recorded samples used CC BY 3.0 NZ and CC BY 4.0 International, so the adapter
returns `id` and `url` for the detail. The `nzta` hotspot response carries a
prediction `Disclaimer` and no licence, and the adapter returns hotspot fields
only. The `trademe` category response carries no licence or terms field, and
the adapter returns the category tree. Check each publisher's terms.

Source field names follow the API: CKAN, DigitalNZ and GeoNode use snake_case, and ArcGIS Hub uses camelCase. Adapter output names use camelCase. Most MBIE datasets carry CC BY 4.0 or CC BY-NZ 3.0; some carry other or no licence metadata. The Waka Kotahi, Canterbury Maps, Wellington City, Christchurch City and Auckland Transport DCAT feeds carry a licence value per dataset; the values vary, so check each one. The Electricity Authority copyright statement licenses its material for reuse under CC BY 4.0 unless an item says otherwise; the dataset listing itself has no licence field. The NZPAM ArcGIS REST response has no licence field and the adapter returns no service URL; open the Geodata Catalogue and check the publisher's terms. The Environment Canterbury open data portal states that all data is licensed under Creative Commons Attribution 4.0 International unless a dataset says otherwise, and asks users to attribute Environment Canterbury as the source. The catalogue page carries a CC BY 4.0 link and statement and a copyright notice, but no per-dataset licence field.

The original 2026-11-08 check covered the sources above. The Auckland Museum and New Zealand Gazette terms were checked on 2026-11-16; the Charities Register, EV Roam and GeoNet felt rapid terms on 2026-11-17; Environment Canterbury on 2026-11-18; LAWA, LINZ and LRIS on 2026-11-28; and LRIS basemaps, MfE, NIWA REC, NZPAM, NZTA and Trade Me on 2026-11-29. Check the source page before you reuse any dataset.

## Package licence

MIT. See LICENSE.

## Links

- npm: https://www.npmjs.com/package/@nz-open-data-connectors/nz-sources
- source: https://github.com/olitreadwell/nz-open-data-connectors/tree/main/packages/nz-sources
- docs: https://github.com/olitreadwell/nz-open-data-connectors/blob/main/docs/CONNECTOR_DISCOVERY.md
