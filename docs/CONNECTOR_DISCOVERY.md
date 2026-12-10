# Connector discovery notes

Findings from the "more sources" pass. Four new keyless adapters were built
and verified against live APIs. Fixtures are real snapshots captured on
2026-08-25 with the exact curl commands below.

## Adapters built

| Adapter | Source | Endpoint | Fixture |
| --- | --- | --- | --- |
| `lawa` | LAWA (Land, Air, Water Aotearoa) | `https://www.lawa.org.nz/umbraco/api/mapservice/RiverQualitySites` | `lawa-river-quality-sites-2026-08-25.json` |
| `mfe` | MfE Data Service (Koordinates) | `https://data.mfe.govt.nz/services/api/v1/layers?search=water` | `mfe-layer-search-water-2026-08-25.json` |
| `lris` | LRIS, Landcare Research (Koordinates) | `https://lris.scinfo.org.nz/services/api/v1/layers?search=soil` | `lris-layer-search-soil-2026-08-25.json` |
| `nzta` | Waka Kotahi journeys | `https://www.journeys.nzta.govt.nz/api/hotspots` | `nzta-holiday-hotspots-2026-08-25.json` |

All four are keyless, return JSON, and were stable across repeated fetches
(identical payloads on two consecutive calls). All four are registered in
`registry.ts`.

## Exact curl commands

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

# LAWA river quality sites (1.6k sites + region boundaries; adapter drops boundaries)
curl -sS -L -A "$UA" "https://www.lawa.org.nz/umbraco/api/mapservice/RiverQualitySites" \
  -o lawa-river-quality-sites-2026-08-25.json

# MfE Data Service layer search (Koordinates API, same shape as LINZ)
curl -sS -L -A "$UA" "https://data.mfe.govt.nz/services/api/v1/layers?search=water" \
  -o mfe-layer-search-water-2026-08-25.json

# LRIS (Landcare Research) layer search (Koordinates API)
curl -sS -L -A "$UA" "https://lris.scinfo.org.nz/services/api/v1/layers?search=soil" \
  -o lris-layer-search-soil-2026-08-25.json

# Koordinates public catalogue layer search (filters on q)
curl -sS -L -A "$UA" "https://koordinates.com/services/api/v1/layers?q=meshblock" \
  -o koordinates-layer-search-meshblock-2026-12-11.json

# Waka Kotahi holiday hotspots (needs Accept: application/json)
curl -sS -L -A "$UA" -H "Accept: application/json" \
  "https://www.journeys.nzta.govt.nz/api/hotspots" \
  -o nzta-holiday-hotspots-2026-08-25.json
```

## Findings table

| Source | Status | Probe date | Result |
| --- | --- | --- | --- |
| LAWA `lawa.org.nz` | LIVE | 2026-08-25 | Umbraco JSON API under `/umbraco/api/`. `RiverQualitySites`, `swimsites`, `GetAllLakeSites` all return JSON keyless. `FlowSites`, `MonitoringSites`, `flowstats` return `[]`; `airservice/getLatestSample` 404s. |
| MfE Data Service `data.mfe.govt.nz` | LIVE | 2026-08-25 | Koordinates platform. `/services/api/v1/layers?search=...` works keyless. `/arcgis/rest/services?f=pjson` returns "Output format not supported" (no ArcGIS REST). |
| LRIS `lris.scinfo.org.nz` (Landcare Research) | LIVE | 2026-08-25 | Koordinates platform. `/services/api/v1/layers?search=...` works keyless. |
| Koordinates public catalogue `koordinates.com` | LIVE | 2026-12-11 | Public layer search answers keyless. Filter with `q`; `search` returns the unfiltered first page. `?q=meshblock` returned 8 layers, all New Zealand. `?q=water` returned 42 layers across New Zealand, Australia and the United States. `country=NZ` reordered the same set; it did not filter it. |
| Waka Kotahi `journeys.nzta.govt.nz` | LIVE | 2026-08-25 | `/api/hotspots` returns JSON only with `Accept: application/json` header; otherwise 400 "API only accepts JSON requests". Holiday journey hotspots as GeoJSON. |
| Horizons `data.horizons.govt.nz` | RECOVERED | 2026-12-05 | The old host redirects to `https://data-horizonsrc.opendata.arcgis.com/`. Its DCAT 1.1 feed at `/api/feed/dcat-us/1.1.json` returned HTTP 200 JSON, 334,796 bytes and 71 datasets. Separate adapter candidate; no adapter added here. |
| ECan `data.ecan.govt.nz` | LIVE | 2026-11-18 | Portal HTML catalogue at `/Catalogue/Search`, 60 datasets over 6 pages. `/data/<id>/JSON` returns keyless rows. The ArcGIS REST path at the portal host still answers 403; the GIS server is separate. |
| Waikato `data.waikatoregion.govt.nz` | BLOCKED | 2026-12-05 | Connection timed out after 15 seconds. |
| HBRC `data.hbrc.govt.nz` | BLOCKED | 2026-12-05 | The root returns an IIS placeholder page. `/arcgis/rest/services?f=pjson` and `/api/feed/dcat-us/1.1.json` both return HTTP 404. |
| Environment Southland `data.es.govt.nz` | RECOVERED | 2026-12-05 | The host now serves the Environment Southland Data API. `/api/well/F46-0184?format=json` returned HTTP 200 JSON keyless, 320,824 bytes. The API asks for one second between requests. Separate adapter candidate; no adapter added here. |
| Marlborough `data.marlborough.govt.nz` | BLOCKED | 2026-12-05 | The certificate error is gone and the root returns an IIS placeholder page. `/arcgis/rest/services?f=pjson` and `/api/feed/dcat-us/1.1.json` both return HTTP 404. |
| West Coast `data.wcrc.govt.nz` | BLOCKED | 2026-12-05 | Still a self-signed certificate in the certificate chain; curl error 60. |
| Auckland Council `data.lbr.aucklandcouncil.govt.nz` | DEAD | 2026-12-05 | DNS still does not resolve. |
| BOPRC `data.boprc.govt.nz` | DEAD | 2026-12-05 | DNS still does not resolve. |
| NRC `data.nrc.govt.nz` | DEAD | 2026-12-05 | DNS still does not resolve. |
| GDC `data.gdc.govt.nz` | DEAD | 2026-12-05 | DNS still does not resolve. |
| TRC `data.trc.govt.nz` | DEAD | 2026-12-05 | DNS still does not resolve. |
| Tasman `data.tasman.govt.nz` | DEAD | 2026-12-05 | DNS still does not resolve. |
| Metservice | BLOCKED | 2026-12-05 | The homepage returns HTTP 200. `/publicData/` still returns HTTP 404, and no keyless JSON endpoint was found. |
| NIWA `api.niwa.co.nz` | KEYED | 2026-08-25 | Requires API key; skipped. |
| GNS `api.gns.cri.nz` | DEAD | 2026-12-05 | DNS still does not resolve. |

## 2026-12-05 recheck of blocked and dead sources

Rechecked the 14 sources below from this machine on 2026-12-05. Two have
recovered. Horizons now publishes an ArcGIS Hub DCAT feed, and Environment
Southland now publishes a groundwater Data API. Each recovery needs its own
adapter candidate. This pass only records the evidence.

### Exact probe commands

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

probe() {
  local label="$1" url="$2"
  printf '%s: ' "$label"
  curl -sS -L -A "$UA" --connect-timeout 15 --max-time 30 \
    -o /dev/null -w '%{http_code} %{content_type} %{url_effective}\n' "$url"
}

probe "Horizons" "https://data.horizons.govt.nz/"
probe "Horizons DCAT feed" "https://data-horizonsrc.opendata.arcgis.com/api/feed/dcat-us/1.1.json"
curl -sS -L -A "$UA" \
  "https://data-horizonsrc.opendata.arcgis.com/api/feed/dcat-us/1.1.json" |
  jq '.dataset | length'
probe "Waikato" "https://data.waikatoregion.govt.nz/"
probe "HBRC root" "https://data.hbrc.govt.nz/"
probe "HBRC ArcGIS REST" "https://data.hbrc.govt.nz/arcgis/rest/services?f=pjson"
probe "HBRC DCAT feed" "https://data.hbrc.govt.nz/api/feed/dcat-us/1.1.json"
probe "Environment Southland root" "https://data.es.govt.nz/"
probe "Environment Southland groundwater JSON" "https://data.es.govt.nz/api/well/F46-0184?format=json"
probe "Marlborough root" "https://data.marlborough.govt.nz/"
probe "Marlborough ArcGIS REST" "https://data.marlborough.govt.nz/arcgis/rest/services?f=pjson"
probe "Marlborough DCAT feed" "https://data.marlborough.govt.nz/api/feed/dcat-us/1.1.json"
probe "West Coast" "https://data.wcrc.govt.nz/"
probe "Metservice" "https://www.metservice.com/"
probe "Metservice publicData" "https://www.metservice.com/publicData/"

for host in \
  data.lbr.aucklandcouncil.govt.nz \
  data.boprc.govt.nz \
  data.nrc.govt.nz \
  data.gdc.govt.nz \
  data.trc.govt.nz \
  data.tasman.govt.nz \
  api.gns.cri.nz; do
  probe "$host" "https://$host/"
done
```

## Already ruled out (from mission, not retried)

educationcounts.govt.nz (403 bot-blocked), figure.nz (dead),
data1850.nz (no API), incidents.fireandemergency.nz (dead),
api.rbnz.govt.nz (403 keyed), data.doc.govt.nz (dead), data-ccc hub (401),
data-gwrc hub (400).

## 2026-10-05 addition: `nzta-open-data`

One more keyless adapter was built and registered: the Waka Kotahi (NZ Transport
Agency) open data hub catalogue, read from its DCAT 1.1 feed.

| Adapter | Source | Endpoint | Fixture |
| --- | --- | --- | --- |
| `nzta-open-data` | Waka Kotahi (NZTA) open data hub | `https://opendata-nzta.opendata.arcgis.com/api/feed/dcat-us/1.1.json` | `nzta-open-data-2026-10-05.json` |

### Exact curl command (captured 2026-10-05)

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

# NZTA open data hub DCAT 1.1 catalogue feed (HTTP 200, application/json, 244 KB, 36 datasets)
curl -sS -L -A "$UA" \
  "https://opendata-nzta.opendata.arcgis.com/api/feed/dcat-us/1.1.json" \
  -o nzta-open-data-2026-10-05.json
```

The dataset search endpoint was also checked live on 2026-10-05 but is not
used by the adapter:

```sh
# GeoJSON dataset search (HTTP 200, application/geo+json, 91 KB, 11 matches for "traffic")
curl -sS -L -A "$UA" \
  "https://opendata-nzta.opendata.arcgis.com/api/search/v1/collections/dataset/items?q=traffic" \
  -o nzta-search-traffic-2026-10-05.json
```

### Shape notes

- Keyless, no API key, no headers beyond the browser User-Agent.
- Top level is a DCAT 1.1 catalog: `@type: "dcat:Catalog"` plus a `dataset` list.
- Each dataset carries `identifier`, `title`, `description`, `landingPage`,
  `keyword`, `issued`, `modified`, `publisher.name`, `contactPoint`,
  `license`, `theme`, `spatial`, and a `distribution` list.
- `theme` arrives either as a list of strings or as an empty string, so the
  parser normalizes both to a string list.
- Distribution entries carry `title`, `format`, `mediaType`, and `accessURL`.

### Licence

The feed is published by Waka Kotahi on ArcGIS Hub. Dataset licence fields
vary: the first dataset points at Creative Commons Attribution 4.0
(`https://creativecommons.org/licenses/by/4.0`), and some datasets carry
custom NZTA CC-BY 4.0 or non-commercial terms in free text. The adapter
returns the raw `license` value per dataset; check it before reuse.

### Verification status

- Verified live on 2026-10-05 from this machine with the curl above
  (`HTTP 200 application/json; charset=utf-8`, 244426 bytes, 36 datasets).
- The dataset search endpoint was verified live the same day
  (`HTTP 200 application/geo+json; charset=utf-8`, 90847 bytes).
- The unit test uses the committed fixture only. It never hits the network.
- Not verified: behaviour from non-NZ IPs, or whether the licence text is
  stable over time.

## 2026-11-06 addition: `infoshare`

Stats NZ Infoshare is an ASP.NET search application, not a JSON API. The
adapter opens the search page to get a session cookie and the ASP.NET view
state, posts the query, then reads the first results page. It returns the
table title, folder path, and last-updated date for up to 20 tables, plus the
total match count.

| Adapter | Source | Endpoint | Fixture |
| --- | --- | --- | --- |
| `infoshare` | Stats NZ Infoshare | `https://infoshare.stats.govt.nz/SearchPage.aspx` then `https://infoshare.stats.govt.nz/SearchResults.aspx` | `infoshare-search-employment-2026-11-06.html` |

### Exact curl commands (captured 2026-11-06)

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
BASE="https://infoshare.stats.govt.nz"

# Start a session and capture the ASP.NET view state.
curl -sS -L -A "$UA" -c /tmp/infoshare.cookies \
  "$BASE/SearchPage.aspx" -o /tmp/infoshare-search-page.html

VIEWSTATE=$(sed -n 's/.*name="__VIEWSTATE"[^>]*value="\([^"]*\)".*/\1/p' /tmp/infoshare-search-page.html | head -1)
EVENTVALIDATION=$(sed -n 's/.*name="__EVENTVALIDATION"[^>]*value="\([^"]*\)".*/\1/p' /tmp/infoshare-search-page.html | head -1)

# Post the query. A 302 to /SearchResults.aspx is the expected response.
curl -sS -A "$UA" -b /tmp/infoshare.cookies -c /tmp/infoshare.cookies \
  -X POST --data-urlencode "__EVENTTARGET=" --data-urlencode "__EVENTARGUMENT=" \
  --data-urlencode "__VIEWSTATE=$VIEWSTATE" \
  --data-urlencode "__EVENTVALIDATION=$EVENTVALIDATION" \
  --data-urlencode "ctl00\$MainContent\$ctlSearch\$tbSearchText=employment" \
  --data-urlencode "ctl00\$MainContent\$ctlSearch\$rblSearchOptions=rbSearchOptionsOr" \
  --data-urlencode "ctl00\$MainContent\$ctlSearch\$btnSearch.x=10" \
  --data-urlencode "ctl00\$MainContent\$ctlSearch\$btnSearch.y=10" \
  -o /dev/null -w '%{http_code} %{redirect_url}\n' \
  "$BASE/SearchPage.aspx"

# Read the results page with the same session cookie.
curl -sS -L -A "$UA" -b /tmp/infoshare.cookies \
  "$BASE/SearchResults.aspx" \
  -o infoshare-search-employment-2026-11-06.html
```

### Shape notes

- Keyless. No account, API key, or extra header beyond the browser User-Agent.
- The results page is HTML. The adapter reads the result anchors, the
  `Last updated` line, the `Table path` line, the total count, and the echoed
  query from a hidden field.
- Only the first results page is returned (20 rows). Pagination uses ASP.NET
  postbacks, which the adapter does not follow.
- The live check on 2026-11-06 returned 180 tables for "employment" and a
  60,220 byte fixture.

## 2026-11-07 addition: `mbie-open-data`

The MBIE open data page at `https://www.mbie.govt.nz/about/open-data/` sits
behind an Incapsula browser challenge. The datasets are also listed in the
national data.govt.nz catalogue under the MBIE organisation, and that CKAN API
answers keyless. The adapter reads the catalogue view rather than the challenged
page.

| Adapter | Source | Endpoint | Fixture |
| --- | --- | --- | --- |
| `mbie-open-data` | Ministry of Business, Innovation and Employment (MBIE) | `https://catalogue.data.govt.nz/api/3/action/package_search?fq=organization:ministry-of-business-innovation-and-employment&rows=1000` | `mbie-open-data-2026-11-07.json` |

### Exact curl command (captured 2026-11-07)

```sh
# MBIE datasets in the national open data catalogue (HTTP 200, 34 datasets)
curl -sS --max-time 30 \
  "https://catalogue.data.govt.nz/api/3/action/package_search?fq=organization%3Aministry-of-business-innovation-and-employment&rows=1000" \
  -o mbie-open-data-2026-11-07.json
```

### Shape notes

- Keyless. No API key, account, or extra header is needed.
- Top level is the standard CKAN `package_search` response: `success: true`,
  `result.count`, and `result.results`.
- Each dataset carries `name`, `title`, `notes`, `metadata_modified`, `url`,
  `author`, `organization.title`, `license_id`, `license_title`, `license_url`,
  `rights`, and a `resources` list.
- Each resource carries `name`, `format`, `url`, and `size`. `size` can be
  null when the catalogue does not know it.
- Some fields arrive as null or are absent, including `license_title`,
  `license_url`, and `url`. The parser normalizes those to empty strings.
- The live check on 2026-11-07 returned 34 datasets in a 228,396 byte response.
  The committed fixture is the same response, pretty-printed for review. The
  list includes weekly fuel stock updates, energy statistics, tourism
  estimates, rental bond data, immigration statistics, and labour market data.

### Licence

The catalogue returns a licence per dataset. Most MBIE datasets use Creative
Commons Attribution 4.0 International or Creative Commons Attribution 3.0 New
Zealand. A few use "Other licensing (check with source agency)" or have no
licence metadata. The adapter returns `licenseId`, `licenseTitle`, `licenseUrl`,
`rights`, `author` and `organization` so a caller can check the position and
attribution before reuse. For rows where `license_url` is null and `rights` is
present, `rights` is the only licence pointer the source supplies.

### Verification status

- Verified live on 2026-11-07 from this machine with the curl above.
- The MBIE page itself returned the Incapsula challenge to curl, so it was not
  used as the adapter endpoint.
- The unit test uses the committed fixture only. It never hits the network.
- Not verified: behaviour from non-NZ IPs. The catalogue host is the same one
  that data.govt.nz uses, and the existing smoke test skips that host.

## 2026-11-08 addition: six keyless adapters

Six more keyless adapters were built and probed against the live services on
2026-11-08. They are the LRIS topographic basemaps WMS, the NIWA River
Environment Classification WMS, the Stats NZ Geographic Data Service, the
Whanganui District Council GeoNode catalogue, and the Christchurch City and
Auckland Transport ArcGIS Hub DCAT catalogues.

| Adapter | Source | Endpoint | Fixture |
| --- | --- | --- | --- |
| `lris-basemaps` | LRIS, Landcare Research | `https://maps.scinfo.org.nz/basemaps/wms?service=WMS&request=GetCapabilities` | `lris-basemaps-wms-2026-11-08.xml` |
| `niwa-rec` | NIWA | `https://geoserver.niwa.co.nz/rec/wms?service=WMS&request=GetCapabilities` | `niwa-rec-wms-2026-11-08.xml` |
| `stats-nz-geographic` | Stats NZ Geographic Data Service | `https://datafinder.stats.govt.nz/services/api/v1/layers?search=meshblock` | `stats-nz-geographic-meshblock-2026-11-08.json` |
| `whanganui-geospatial` | Whanganui District Council | `https://geonode.whanganui.govt.nz/api/v2/datasets/?page_size=100` | `whanganui-geonode-datasets-2026-11-08.json` |
| `christchurch-open-data` | Christchurch City Council | `https://opendata-christchurchcity.hub.arcgis.com/api/feed/dcat-us/1.1.json` | `christchurch-open-data-2026-11-08.json` |
| `auckland-transport-open-data` | Auckland Transport | `https://data-atgis.opendata.arcgis.com/api/feed/dcat-us/1.1.json` | `auckland-transport-open-data-2026-11-08.json` |

### Exact curl commands

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

# LRIS topographic basemaps WMS capabilities
curl -sS -L -A "$UA" \
  "https://maps.scinfo.org.nz/basemaps/wms?service=WMS&request=GetCapabilities" \
  -o lris-basemaps-wms-2026-11-08.xml

# NIWA River Environment Classification WMS capabilities
curl -sS -L -A "$UA" \
  "https://geoserver.niwa.co.nz/rec/wms?service=WMS&request=GetCapabilities" \
  -o niwa-rec-wms-2026-11-08.xml

# Stats NZ Geographic Data Service layer search
curl -sS -L -A "$UA" \
  "https://datafinder.stats.govt.nz/services/api/v1/layers?search=meshblock" \
  -o stats-nz-geographic-meshblock-2026-11-08.json

# Whanganui District Council GeoNode dataset list
curl -sS -L -A "$UA" \
  "https://geonode.whanganui.govt.nz/api/v2/datasets/?page_size=100" \
  -o whanganui-geonode-datasets-2026-11-08.json

# Christchurch City open data DCAT 1.1 catalogue
curl -sS -L -A "$UA" \
  "https://opendata-christchurchcity.hub.arcgis.com/api/feed/dcat-us/1.1.json" \
  -o christchurch-open-data-2026-11-08.json

# Auckland Transport open GIS DCAT 1.1 catalogue
curl -sS -L -A "$UA" \
  "https://data-atgis.opendata.arcgis.com/api/feed/dcat-us/1.1.json" \
  -o auckland-transport-open-data-2026-11-08.json
```

### Live response evidence

The same requests returned these responses from an Auckland connection on
2026-11-08. Each body was saved as the committed fixture.

| Adapter | HTTP status | Content type | Bytes |
| --- | --- | --- | --- |
| `lris-basemaps` | 200 | `text/xml; charset=UTF-8` | 23905 |
| `niwa-rec` | 200 | `text/xml` | 224131 |
| `stats-nz-geographic` | 200 | `application/json` | 63777 |
| `whanganui-geospatial` | 200 | `application/json` | 1155925 |
| `christchurch-open-data` | 200 | `application/json; charset=utf-8` | 1580589 |
| `auckland-transport-open-data` | 200 | `application/json; charset=utf-8` | 136115 |

### Shape notes

- The two WMS adapters read a WMS 1.3.0 `GetCapabilities` document. They return
  the service title, abstract, fees, access constraints and contact
  organisation plus a flat list of named layers. Each layer carries its title,
  abstract, `queryable` flag, declared CRS list, and
  `EX_GeographicBoundingBox`. CRS codes and bounds are not inherited from a
  parent layer.
- `lris-basemaps` returns 12 named layers. The first is `ext_basemap`, titled
  "Landcare Research NZ Topographic Baselayer".
- `niwa-rec` returns one named layer, `rivers`, titled "REC2 River network".
  Its capabilities document has no service title or abstract.
- `stats-nz-geographic` reads the Koordinates layer search API used by
  datafinder. The response is a JSON array. The adapter keeps the layer id,
  title, url, type, first and latest publication dates, featured date, services
  url, public access level, capabilities, and permissions. The `url` field is
  the API layer detail endpoint, not the human page. The detail response,
  checked live on 2026-11-30, carries `url_html` and `url_canonical` for the
  human page. The default live probe searches for "meshblock" and returns 100
  layers.
- `whanganui-geospatial` reads GeoNode API v2. The response is one page with
  `total`, `page`, `page_size`, and `datasets`. The adapter requests 100 rows,
  reports the catalogue total (257), and keeps each dataset's key, name, title,
  abstract, subtype, date, last updated date, detail and download urls,
  workspace, licence identifier, extent, and owner username and email.
- `christchurch-open-data` and `auckland-transport-open-data` read DCAT 1.1
  catalogues. They share the strict parser introduced for `nzta-open-data`.
  The feeds carry 478 and 45 datasets. Each dataset keeps identifier, title,
  description, landing page, keywords, issued and modified dates, publisher,
  contact, licence, themes, spatial value, and distributions. `theme` arrives
  as a list or a string, and the parser normalizes both to a string list.

### Licence

- `lris-basemaps`: the WMS `Service` block declares `Fees: none`, an empty
  `AccessConstraints` value, and Landcare Research New Zealand Limited as the
  contact organisation. The adapter returns them as `fees`,
  `accessConstraints` and `contactOrganization`. Check the LRIS terms before
  reuse.
- `niwa-rec`: the WMS `Service` block declares `Fees: none`,
  `AccessConstraints: none`, and NIWA IT Systems Development as the contact
  organisation. The adapter returns them as `fees`, `accessConstraints` and
  `contactOrganization`. Check the NIWA terms before reuse.
- `stats-nz-geographic`: Stats NZ content is Creative Commons Attribution 4.0
  International unless the layer page says otherwise.
- `whanganui-geospatial`: each dataset carries a `license.identifier`. On the
  captured first page, most values are `not_specified` or empty. Check the
  dataset page before reuse.
- `christchurch-open-data`: most datasets point at CC BY 4.0. Some carry custom
  council, Landcare, or Sentinel terms, and some have a blank licence value.
  The adapter returns the raw `license` value.
- `auckland-transport-open-data`: 42 of the 45 datasets point at CC BY 4.0.
  Three have a blank licence value. The adapter returns the raw `license`
  value.

### Verification status

- All six curl commands returned HTTP 200 from an Auckland connection on
  2026-11-08. The fixtures are the same response bodies.
- A live probe through the built package returned the following:
  `lris-basemaps` OK, 12 layers, first `ext_basemap`; `niwa-rec` OK, 1 layer,
  first `rivers`; `stats-nz-geographic` OK, 100 layers, first
  "General Electorates 2025"; `whanganui-geospatial` OK, total 257, 100 rows,
  first "Addresses DEPRECATED"; `christchurch-open-data` OK, 478 datasets;
  `auckland-transport-open-data` OK, 45 datasets.
- Node 26's built-in fetch negotiates HTTP/2 with the GeoNode host and the
  stream closes with `NGHTTP2_PROTOCOL_ERROR`. The host answers HTTP/1.1
  normally, so `whanganui-geospatial` tries the default fetch first and falls
  back to an HTTP/1.1 fetch implementation through the shared `httpGet`
  helper when the transport fails. The adapter probe succeeded after that
  change. This is recorded because the same host may need the same treatment
  in another runtime.
- The unit tests use the committed fixtures only. They never hit the network.
- Not verified: behaviour from non-NZ IPs, or whether the licence values are
  stable over time.

## 2026-11-18 addition: Environment Canterbury open data

`environment-canterbury-open-data` reads the Environment Canterbury open data
portal. The portal has no JSON catalogue endpoint, so the adapter reads the
server-rendered catalogue page and each dataset rollup.

| Item | Value |
| --- | --- |
| Catalogue | `https://data.ecan.govt.nz/Catalogue/Search?page=<n>` |
| Dataset rows | `https://data.ecan.govt.nz/data/<methodId>/JSON` |
| Fixtures | `environment-canterbury-open-data-catalogue-2026-11-18.html`, `environment-canterbury-open-data-air-quality-sites-2026-11-18.json` |

- The catalogue reports 60 datasets, 10 per page, across 6 pages. The adapter
  returns the first page and the full total. `fetchEcanDatasetCatalogue`
  follows every page and drops duplicate method ids.
- The data export needs no agreement cookie or key. Dataset `23` ("Air quality
  sites monitored") returns 18 rows. Datasets that need parameters, such as
  `171` and `98`, answer HTTP 500 without them.
- Retired datasets such as `60` and `91` answer HTTP 200 with
  `{"data":{"item":{"Msg":"This data service has become out of date..."}}}`.
  The row parser rejects that shape.
- The portal states that all data is CC BY 4.0 unless a dataset says otherwise,
  and asks for Environment Canterbury attribution. The catalogue page carries
  the licence link, licence statement and copyright notice, and the adapter
  returns them as `licenseUrl`, `licenseText` and `copyrightNotice`. It carries
  no per-dataset licence field.
- Not verified: whether the HTML catalogue markup stays stable, or whether any
  dataset overrides the portal-wide CC BY 4.0 statement.

## 2026-11-08 addition: four keyless adapters (batch 2)

Four more keyless adapters were built and probed against the live services on
2026-11-08. They are the Canterbury Maps and Wellington City DCAT 1.1 feeds,
the Electricity Authority public dataset container listing, and the NZPAM
public ArcGIS REST services folder. The generic `arcgis` adapter also accepts
the Canterbury and Wellington ArcGIS Hub hosts; these dedicated adapters use
the richer DCAT feed.

| Adapter | Source | Endpoint | Fixture |
| --- | --- | --- | --- |
| `canterbury-maps` | Canterbury Maps | `https://opendata.canterburymaps.govt.nz/api/feed/dcat-us/1.1.json` | `canterbury-maps-2026-11-08.json` |
| `wellington-city-open-data` | Wellington City Council | `https://data-wcc.opendata.arcgis.com/api/feed/dcat-us/1.1.json` | `wellington-city-open-data-2026-11-08.json` |
| `electricity-authority` | Electricity Authority | `https://emidatasets.blob.core.windows.net/publicdata?restype=container&comp=list` | `electricity-authority-datasets-2026-11-08.xml` |
| `nzpam-geodata` | NZPAM Geodata Catalogue | `https://gis.nzpam.govt.nz/server/rest/services/Public?f=pjson` | `nzpam-geodata-services-2026-11-08.json` |

### Exact curl commands

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

# Canterbury Maps DCAT 1.1 catalogue
curl -sS -L -A "$UA" \
  "https://opendata.canterburymaps.govt.nz/api/feed/dcat-us/1.1.json" \
  -o canterbury-maps-2026-11-08.json

# Wellington City DCAT 1.1 catalogue
curl -sS -L -A "$UA" \
  "https://data-wcc.opendata.arcgis.com/api/feed/dcat-us/1.1.json" \
  -o wellington-city-open-data-2026-11-08.json

# Electricity Authority public Azure Blob container listing
curl -sS -L -A "$UA" \
  "https://emidatasets.blob.core.windows.net/publicdata?restype=container&comp=list" \
  -o electricity-authority-datasets-2026-11-08.xml

# NZPAM public ArcGIS REST services folder
curl -sS -L -A "$UA" \
  "https://gis.nzpam.govt.nz/server/rest/services/Public?f=pjson" \
  -o nzpam-geodata-services-2026-11-08.json
```

### Live response evidence

The same requests returned these responses from an Auckland connection on
2026-11-08. Each body was saved as the committed fixture.

| Adapter | HTTP status | Content type | Bytes |
| --- | --- | --- | --- |
| `canterbury-maps` | 200 | `application/json; charset=utf-8` | 1917893 |
| `wellington-city-open-data` | 200 | `application/json; charset=utf-8` | 5054548 |
| `electricity-authority` | 200 | `application/xml` | 2624943 |
| `nzpam-geodata` | 200 | `text/plain;charset=UTF-8` | 1096 |

### Shape notes

- `canterbury-maps` returns 480 datasets. The first is "Effluent Dairy
  Discharge Area (Active) - Consented Activities", published by Canterbury
  Regional Council, with a `license` value of
  `https://creativecommons.org/licenses/by/3.0`. It carries six distributions;
  the second is an ArcGIS GeoServices REST API distribution.
- `wellington-city-open-data` returns 481 datasets. The first is "Heritage
  Trees", published by Wellington City Council, with a `license` value of
  `Creative Commons 3.0 (NZ)`. Three dataset titles arrive as JSON numbers in
  the live feed. The shared DCAT parser normalizes those titles to strings.
- `electricity-authority` returns the first page of an Azure Blob container
  listing. The captured page carries 3,941 objects and a `NextMarker` for the
  next page. Each object carries `Name`, `Url`, `Last-Modified`, `Etag`,
  `Content-Length` and `Content-Type`. Folders appear as zero-byte objects.
- `nzpam-geodata` returns ArcGIS REST version `11.5`, no subfolders in
  `Public`, and 13 services. The first is
  `Public/CMA_Minerals_Excluded_Land` (`MapServer`). The folder also includes
  `FeatureServer` endpoints for `GeodataCatalogue_Layers`,
  `Permits_Minerals_Layers` and `Permits_Petroleum_Layers`. The `Utilities`
  and `Internal` folders return `Token Required` (error 499) and are not used.

### Licence

- `canterbury-maps`: the DCAT feed carries a per-dataset `license` value. The
  first captured dataset points at Creative Commons Attribution 3.0. Check the
  dataset licence before reuse.
- `wellington-city-open-data`: the DCAT feed carries a per-dataset `license`
  value. The first captured dataset says Creative Commons 3.0 (NZ). Check the
  dataset licence before reuse.
- `electricity-authority`: the container listing carries no per-object licence
  field. The Electricity Authority copyright, disclaimer and transparency
  statement says its copyright material is licensed for reuse under CC BY 4.0
  unless indicated otherwise. That statement was checked on 2026-11-08.
- `nzpam-geodata`: the ArcGIS REST response carries no licence field. Check the
  NZPAM terms before reuse.

### Skipped in this pass

| Source | Exact failure |
| --- | --- |
| NIWA DataHub | `https://data.niwa.co.nz/api/3/action/package_search?rows=1` returned HTTP 404 HTML with a canonical `store.niwa.co.nz` URL. `store.niwa.co.nz` did not resolve from this machine. No data API was found. |
| New Zealand Legislation | The developer API documentation says "You need an API key", issued by emailing `contact@pco.govt.nz`. `https://www.legislation.govt.nz/api` returned HTTP 404. Per-document `.xml` files are keyless, but no keyless search or index API was found. |
| Figure.NZ | The list says the old public API has been withdrawn. The homepage and chart pages are HTML. A chart `/download` URL returned HTTP 200 `image/png`, not a data file. No keyless JSON or CSV dataset API was found. |
| Reserve Bank of New Zealand | `https://www.rbnz.govt.nz/statistics` returned HTTP 403 with "Website unavailable". |
| NZPAM CKAN API | `https://geodata.nzpam.govt.nz/api/3/action/package_search?rows=1` returned HTTP 403. The public ArcGIS REST folder was used instead. |

## Licences and attribution

The MIT licence in this repo covers the code, not the data. Every source keeps
its own terms, and the publisher's licence is the one that applies.

The table uses source field names when it describes an API response, and the
adapter's camelCase output name when it describes what this library returns.
CKAN, DigitalNZ and GeoNode source fields use snake_case; ArcGIS Hub source
fields use camelCase. For example, CKAN's `license_id` becomes `licenseId`,
and DigitalNZ's `rights_url` becomes `rightsUrl`.

| Adapter | Publisher | Licence position |
| --- | --- | --- |
| `geonet` | GeoNet, a collaboration between NHC Toka Tū Ake and Earth Sciences New Zealand | Creative Commons Attribution 3.0 New Zealand, verified on `geonet.org.nz/about` on 2026-10-08. Returned in the TypeScript, Python and Ruby adapters' `license` metadata |
| `geonet-felt-rapid` | GeoNet, a collaboration between NHC Toka Tū Ake and Earth Sciences New Zealand | Creative Commons Attribution 3.0 New Zealand, verified on `geonet.org.nz/about` on 2026-11-17. Returned in the TypeScript adapter's `license` metadata |
| `data-govt-nz` | data.govt.nz, per dataset | The CKAN API returns `license_id`, `license_title`, `license_url`, `author` and `organization.title` per dataset, and the committed fixture carries both CC-BY-4.0 and CC-BY-NZ-3.0. The adapter returns `licenseId`, `licenseTitle`, `licenseUrl`, `author` and `organization` as the publisher |
| `data-govt-datastore` | data.govt.nz, per resource | Decided on 2026-11-27 not to return a licence from the row response. `datastore_search` carries rows, fields and paging data, with no licence field. The licence sits on the parent dataset: `resource_show` returns `package_id` and `package_show` returns `license_id`, `license_title` and `license_url`. The TypeScript adapter returns `resourceId`; the Python and Ruby adapters return `resource_id`. Open the resource page for the dataset licence |
| `mbie-open-data` | Ministry of Business, Innovation and Employment (MBIE), via data.govt.nz | Per dataset. The CKAN response carries `license_id`, `license_title`, `license_url`, `rights`, `author` and `organization.title`, and the adapter returns `licenseId`, `licenseTitle`, `licenseUrl`, `rights`, `author` and `organization`. Most datasets are CC-BY-4.0 or CC-BY-NZ-3.0; a few are "other" or blank. For rows where `license_url` is null and `rights` is present, `rights` is the only licence pointer |
| `ade-search` | Stats NZ, Aotearoa Data Explorer | Per table. The search response carries no licence or terms field, and the adapter returns `dataflowId` so you can open the table. Decided on 2026-11-26 not to add publisher terms to the search result: the search index is not the data, and the terms belong to the table. Check the Stats NZ terms for the table you pull |
| `infoshare` | Stats NZ, Infoshare | Decided on 2026-11-30 not to add a static licence. Stats NZ content is CC BY 4.0 unless the table page says otherwise, verified on `stats.govt.nz/about-us/copyright` on 2026-11-06. The search result carries title, table path and last-updated text, with no licence field. `tablePath` is the folder path inside Infoshare. The adapter does not expose a stable table URL or table ID, although the raw results page's `__VIEWSTATE` field carries a `CommandArgument` `.px` table path such as `Work income and spending\Quarterly Employment Survey - QEM\QEM559201.px`. Use the title and folder path to find the table before reuse |
| `digitalnz` | DigitalNZ (National Library), plus each contributing partner | Each record carries `rights`, `rights_url`, `copyright`, `content_partner`, `publisher`, `creator`, `contributor` and `usage`. Read them before reuse: they range from Creative Commons to all rights reserved. The adapter returns `rights`, `rightsUrl`, `copyright`, `publisher`, `creator`, `contributor` and `usage`, plus `contentPartner` as attribution. When `display_content_partner` is empty, `contentPartner` falls back to `content_partner`, then `publisher` |
| `nz-gazette` | New Zealand Gazette through DigitalNZ | Each Gazette record carries the DigitalNZ rights fields. Read them before reuse |
| `trademe` | Trade Me | Decided on 2026-11-29 not to add a licence. The live category response carried `Name`, `Number`, `Path`, `Subcategories`, `AreaOfBusiness` and `IsLeaf`, with no licence or terms field. The adapter returns the category tree. Check the Trade Me API terms |
| `nzor` | NZOR, the New Zealand Organisms Register | Creative Commons Attribution-NonCommercial-ShareAlike 3.0 New Zealand. Not for commercial use. Returned in the TypeScript, Python and Ruby adapters' `license` metadata. The adapter remains fixture-backed because the hosts have failed TLS since 2026-09-21, so the licence has not been rechecked live since that date |
| `linz` | Toitū Te Whenua LINZ Data Service | Decided on 2026-11-28 not to add a licence to the search result. The live layer search response carried `id`, `url`, `type`, `title`, dates, `services`, `thumbnail_url`, `public_access` and user permissions, with no licence field. The sampled NZ Property Boundaries layer detail response carried `license` with `id`, `title`, `type`, `jurisdiction`, `version`, `url`, `url_html` and `url_fulltext`; that layer was CC BY 4.0. Reaching it takes one extra call per layer, and the licence varies by layer. The adapter returns `url` when present. The adapter also tolerates a missing `url` and defaults it to an empty string; the 100-row live check returned `url` on every row. The `id` is always present, so a caller can still build `https://data.linz.govt.nz/services/api/v1/layers/<id>/` for the layer detail and its `license`, or follow `url_html` when `url` is present |
| `arcgis` | The portal owner: Auckland Council (default), Wellington City Council, Canterbury Maps, or Waka Kotahi | Per portal and per dataset. Dataset items carry `licenseInfo`, `accessInformation` and `license`, and the adapter returns all three |
| `auckland-museum` | Auckland Museum collections online | Museum terms, with CC BY on records that carry it. Source records carry `copyright` and `dc_contributor`; the adapter returns every copyright statement as `copyrightStatements`, every contributor as `contributors`, and the first statement as `copyright`. Check the record page for the full terms and credit |
| `lawa` | LAWA, on behalf of participating regional councils and Crown agencies | Decided on 2026-11-28 not to add a static licence. The live `RiverQualitySites` response carried site fields and no licence or terms field. The LAWA terms page permits personal, educational and non-commercial use with acknowledgement, says a dataset may carry CC BY 4.0 instead, and warns that some datasets have no explicit licence and may have restrictions, so the licence varies by dataset. The adapter returns the raw `Url` value, which was a relative monitoring-site path such as `/explore-data/...`, not the terms page. Resolve it against `https://www.lawa.org.nz` and check the LAWA terms separately |
| `charities-register` | Charities Register Open Data (DIA) | CC BY 3.0 NZ, per `catalogue.data.govt.nz/dataset/charities-register-open-data`, checked 2026-11-17. Returned in the TypeScript adapter's `license` metadata |
| `mfe` | Ministry for the Environment, on the Koordinates platform | Decided on 2026-11-29 not to add a licence to the search result. The layer search carried no licence field. The two layer details recorded in the curl block carried a `license` object, and they used two licences: CC BY 3.0 NZ (id 9) and CC BY 4.0 International (id 171). Reaching it takes one extra call per layer. The adapter returns `id` and `url`, so open the layer detail or its `url_html` page |
| `lris` | Landcare Research, on the Koordinates platform | Decided on 2026-11-28 not to add a licence to the search result. The live layer search response carried `id`, `url`, `type`, `title`, dates, `services`, `thumbnail_url`, `public_access` and user permissions, with no licence field. The sampled S-map Soil Classification layer detail response carried `license` with `id`, `title`, `type`, `jurisdiction`, `version`, `url`, `url_html` and `url_fulltext`; that layer was CC BY-NC-ND 4.0. Reaching it takes one extra call per layer, and the licence varies by layer. The adapter returns `url` and `publicAccess`, so open the layer detail or its `url_html` page for the licence |
| `nzta` | Waka Kotahi NZ Transport Agency | Decided on 2026-11-29 not to add a licence. The hotspot response carried no licence or terms field. The committed 2026-08-25 fixture has 83 features, each carrying the same prediction `Disclaimer`, which is not a reuse licence. The adapter returns `holidayName`, `regionTitle`, `title`, `latitude` and `longitude`. Check the Waka Kotahi terms |
| `nzta-open-data` | Waka Kotahi open data hub | Per dataset. The DCAT feed carries a `license` value and the adapter passes it through; the first dataset is CC BY 4.0 and others carry custom terms |
| `lris-basemaps` | Landcare Research, on the LRIS basemaps WMS | Decided on 2026-11-29 not to add a static licence. The WMS `Service` block declares `Fees: none`, an empty `AccessConstraints` value and Landcare Research New Zealand Limited as the contact organisation. It also lists a `copyright` layer, but its metadata carries no licence or reuse statement. The adapter returns `fees`, `accessConstraints`, `contactOrganization` and the layer list. Check the LRIS terms |
| `niwa-rec` | NIWA, on the REC WMS | Decided on 2026-11-29 not to add a static licence. The WMS `Service` block declares `Fees: none`, `AccessConstraints: none` and NIWA IT Systems Development as the contact organisation, with no licence field. The adapter returns `fees`, `accessConstraints`, `contactOrganization` and the `rivers` layer. Check the NIWA terms |
| `stats-nz-geographic` | Stats NZ Geographic Data Service, on the Koordinates platform | Decided on 2026-11-30 not to add a static licence. Stats NZ content is CC BY 4.0 unless the layer page says otherwise. The layer search carries `id`, `url`, title, dates, services and access fields, with no licence field. The adapter returns `id` and `url`. `url` is the API layer detail endpoint (`https://datafinder.stats.govt.nz/services/api/v1/layers/<id>/`), not the human page; fetch it and read `url_html` or `url_canonical` for the layer page, then check the terms |
| `koordinates` | Koordinates public catalogue | Per layer. The search carries no licence field. The layer detail carries `license`; the first fixture layer (id 8578) used CC BY 3.0 NZ. The adapter returns `id` and `url`, so open the detail or its `url_html` page |
| `whanganui-geospatial` | Whanganui District Council, on GeoNode | Per dataset. The GeoNode API returns `license.identifier`, and the adapter passes it through as `licenseIdentifier`. Most captured values are `not_specified` or empty |
| `christchurch-open-data` | Christchurch City Council open data hub | Per dataset. The DCAT feed carries a `license` value and the adapter passes it through. Most datasets point at CC BY 4.0; some carry custom council, Landcare, or Sentinel terms, and some are blank |
| `auckland-transport-open-data` | Auckland Transport open GIS data hub | Per dataset. The DCAT feed carries a `license` value and the adapter passes it through. 42 of the 45 captured datasets point at CC BY 4.0; three are blank |
| `canterbury-maps` | Canterbury Maps, Environment Canterbury and partners | Per dataset. The DCAT feed carries a `license` value and the adapter passes it through. The first captured dataset points at Creative Commons Attribution 3.0 |
| `wellington-city-open-data` | Wellington City Council open data hub | Per dataset. The DCAT feed carries a `license` value and the adapter passes it through. The first captured dataset says Creative Commons 3.0 (NZ) |
| `electricity-authority` | Electricity Authority | Decided on 2026-11-30 not to add a static licence. The container listing has no per-object licence. The Authority's copyright statement says its copyright material is licensed for reuse under CC BY 4.0 unless indicated otherwise, checked 2026-11-08. The adapter returns each object's `name` and `url`; check the Authority's copyright statement and the object before reuse |
| `ev-roam` | EV Roam charging stations (NZTA) | CC BY 4.0, per `catalogue.data.govt.nz/dataset/ev-roam-charging-stations3`, checked 2026-11-17. Returned in the TypeScript adapter's `license` metadata |
| `nzpam-geodata` | New Zealand Petroleum and Minerals (NZPAM) | Decided on 2026-11-29 not to add a licence. The public service folder carries no licence field. The one service detail response recorded in the curl block carried `copyrightText` but no `licenseInfo` or `accessInformation`. The adapter returns `currentVersion`, `folders` and each service's `name` and `type`, with no service URL. Open the service metadata or the Geodata Catalogue. Check the NZPAM terms |
| `environment-canterbury-open-data` | Environment Canterbury | The portal states that all data is CC BY 4.0 unless a dataset says otherwise, and asks for Environment Canterbury attribution. The catalogue page carries a CC BY 4.0 link, licence statement and copyright notice, returned as `licenseUrl`, `licenseText` and `copyrightNotice`. It carries no per-dataset licence field, checked 2026-11-18 |

Three things follow from the table. First, `arcgis`, `auckland-museum`,
`auckland-transport-open-data`, `canterbury-maps`, `christchurch-open-data`,
`data-govt-nz`, `digitalnz`, `environment-canterbury-open-data`,
`lris-basemaps`, `mbie-open-data`, `niwa-rec`, `nz-gazette`, `nzta-open-data`,
`wellington-city-open-data` and `whanganui-geospatial` return the licence,
rights or attribution metadata their source supplies. Second,
`charities-register`, `ev-roam`, `geonet`, `geonet-felt-rapid` and `nzor`
publish one unconditional source-wide licence and carry no licence field in
the payload, so their TypeScript adapters expose `license.title`, `license.url`
and `license.attribution`. The API, CLI and MCP source lists include the same
value. The Python and Ruby ports expose the same fields for `geonet` and
`nzor`. Third, NZOR is the one source here that rules out commercial use, so
treat results from it accordingly.

The default-licence decision is closed. `electricity-authority`, `infoshare`
and `stats-nz-geographic` publish a default that a page or item can override,
so they expose no adapter-level `license`. A fixed value would claim a licence
for every page. The source supplies different item details: the object name and
URL for `electricity-authority`, the table title and folder path for
`infoshare`, and the layer ID and API detail URL for `stats-nz-geographic`. The
Infoshare adapter does not expose a stable table URL or table ID, so use the
title and path to find the table. For `stats-nz-geographic`, `url` is the API
layer detail endpoint, not the human page; fetch it and read `url_html` or
`url_canonical` for the layer page. The `license` field stays reserved for
unconditional source-wide values, and `packages/nz-sources/src/registry.test.ts`
pins the adapter set that carries it. The publisher-terms decisions are closed.
`ade-search`, `data-govt-datastore`, `lawa`, `linz`, `lris`,
`lris-basemaps`, `mfe`, `niwa-rec`, `nzpam-geodata`, `nzta` and `trademe` are
decided: the responses carry no adapter-wide terms field, or the terms vary
and take an extra call. The `mfe` adapter returns the layer `id` and `url`,
the `lris-basemaps` and `niwa-rec` adapters return WMS service metadata and
layer names, and the `trademe` adapter returns the category tree. The `nzta`
and `nzpam-geodata` adapters return no terms path: `nzta` returns hotspot
fields only, and `nzpam-geodata` returns service names and types without
service URLs. The LINZ adapter tolerates a missing `url` by returning an
empty string, but `id` can still address the layer detail endpoint. A caller
who needs to republish data from any of these adapters has to check the
publisher.

When you republish, credit the publisher, not this library. The connectors
fetch and shape the data; they add nothing to it.

### `ade-search` publisher terms

Decided on 2026-11-26 not to add publisher terms to the `ade-search` result.
The live search response carried `numFound`, `start`, `dataflows`, `facets`
and `highlighting`. Each dataflow carried `dataflowId`, `version`,
`agencyId`, `name`, `dimensions`, `indexationDate`, `lastUpdated`, `id` and
`datasourceId`, plus one array per dimension. No licence or terms field was
present. The terms belong to the table, not the search index, and the adapter
returns `dataflowId` so a caller can open the table page.

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

curl -sS -L -A "$UA" \
  "https://explore.data.stats.govt.nz/sfs/api/search?tenant=public&q=median%20annual%20earnings&limit=1"
```

### `data-govt-datastore` publisher terms

Decided on 2026-11-27 not to add a licence to the `data-govt-datastore`
result. The live `datastore_search` response carried `resource_id`, `total`,
`records`, `fields`, `_links` and paging counters. It carried no licence or
terms field. The licence belongs to the parent dataset, not the row response.
For the default resource, `resource_show` returned `package_id` and no licence
field, and `package_show` on that package returned `license_id: CC-BY-4.0`,
`license_title`, `license_url` and an empty `rights` value.

Reaching the licence from a resource ID takes two extra API calls. The
registered adapter fetches one fixed resource, but the TypeScript
`fetchDataGovtDatastoreRows` helper and the MCP `nz_datastore_rows` tool accept
any resource ID, so a fixed adapter-level licence would only describe the
default resource. The TypeScript adapter returns `resourceId`, and the Python
and Ruby adapters return `resource_id`, so a caller who needs to republish can
open the resource page for the dataset licence.

```sh
curl -sS \
  "https://catalogue.data.govt.nz/api/3/action/datastore_search?resource_id=9144a616-9ab1-4475-972b-ac42c1f891b7&limit=1"

curl -sS \
  "https://catalogue.data.govt.nz/api/3/action/resource_show?id=9144a616-9ab1-4475-972b-ac42c1f891b7"

curl -sS \
  "https://catalogue.data.govt.nz/api/3/action/package_show?id=b6c3a3c2-3fb4-48bb-a0cc-46406c8ef64c"
```

### `lawa`, `linz` and `lris` publisher terms

Decided on 2026-11-28 not to add a static licence or terms value to these
adapters, and not to add a per-layer licence to the two layer searches.

The live `RiverQualitySites` response carried 1,632 rows and 24 fields, such as
`Id`, `Name`, `Url`, `Code`, `Latitude` and `Longitude`. It carried no licence
or terms field. The LAWA terms page says that content may be used for
personal, educational or non-commercial purposes with acknowledgement, that a
dataset licensed under CC BY 4.0 may be used for any purpose, and that some
datasets have no explicit licence and may have restrictions. A static LAWA
licence would therefore be wrong. The adapter returns the raw `Url` value,
which in the live response was a relative monitoring-site path such as
`/explore-data/...`, not the terms page. Resolve it against
`https://www.lawa.org.nz`. The terms page is <https://www.lawa.org.nz/terms>.

The live LINZ and LRIS layer search responses each carried 100 rows with
`id`, `url`, `type`, `title`, `first_published_at`, `published_at`,
`featured_at`, `services`, `thumbnail_url`, `public_access`,
`user_capabilities` and `user_permissions`. Neither response carried a licence
field. The two sampled layer detail responses, NZ Property Boundaries and S-map
Soil Classification, each carried a `license` object with `id`, `title`,
`type`, `jurisdiction`, `version`, `url`, `url_html` and `url_fulltext`. The
first was CC BY 4.0 and the second was CC BY-NC-ND 4.0, so the licence varies
by layer. Reaching it takes one extra call per search result. The LRIS adapter
requires `url` in its search response. The LINZ adapter treats `url` as
optional and defaults it to an empty string, so a result can parse without a
URL; the 100-row live check returned `url` on every row. When present, the URL
is the layer detail endpoint, so a caller can read `license` or follow
`url_html` to the human page. The `id` is always present, so a caller can also
build the detail path as
`https://data.linz.govt.nz/services/api/v1/layers/<id>/`.

```sh
curl -sS -L -A "$UA" \
  "https://www.lawa.org.nz/umbraco/api/mapservice/RiverQualitySites"

curl -sS -L -A "$UA" \
  "https://data.linz.govt.nz/services/api/v1/layers?search=property"

curl -sS -L -A "$UA" \
  "https://data.linz.govt.nz/services/api/v1/layers/122657/"

curl -sS -L -A "$UA" \
  "https://lris.scinfo.org.nz/services/api/v1/layers?search=soil"

curl -sS -L -A "$UA" \
  "https://lris.scinfo.org.nz/services/api/v1/layers/125060/"
```

### `lris-basemaps`, `mfe`, `niwa-rec`, `nzpam-geodata`, `nzta` and `trademe` publisher terms

Decided on 2026-11-29 not to add a licence or terms value to these six
adapters. The live responses did not carry one reusable licence that fits each
adapter. The `mfe`, `linz` and `lris` adapters return a layer `id` or `url`
that reaches the layer detail. The `lris-basemaps` and `niwa-rec` adapters
return service metadata and layer names, but no `MetadataURL`. The `nzta` and
`nzpam-geodata` adapters return no terms path, so check those publisher terms
directly.

`lris-basemaps`: the WMS `Service` block declared `Fees: none`, an empty
`AccessConstraints` value and Landcare Research New Zealand Limited as the
contact organisation. The capabilities document also lists a `copyright`
layer. Its `GetMetadata&layer=copyright` record names the publisher and the
contact, but carries no licence or reuse statement. The adapter returns
`fees`, `accessConstraints`, `contactOrganization` and every named layer,
including `copyright`. The layer output omits the WMS `MetadataURL`, so it
carries no per-layer terms link. Check the LRIS terms before reuse.

`niwa-rec`: the WMS `Service` block declared `Fees: none`,
`AccessConstraints: none` and NIWA IT Systems Development as the contact
organisation. The document carried no licence, copyright, terms or metadata
layer. The adapter returns `fees`, `accessConstraints`, `contactOrganization`
and the `rivers` layer. Check the NIWA terms before reuse.

`mfe`: the layer search response carried `id`, `url`, `type`, `title`, dates,
`thumbnail_url`, `services`, `public_access`, `user_capabilities` and
`user_permissions`, with no licence field. The two layer detail responses
recorded below carried a `license` object, and they used two licences: CC BY 3.0
New Zealand (id 9) and CC BY 4.0 International (id 171). One search-level
value would be wrong. Reaching the licence takes one extra call per layer.
The adapter returns `id`, `title`, `url` and `publicAccess`, so open the layer
detail or its `url_html` page.

`nzpam-geodata`: the public service folder carried `currentVersion`, `folders`
and `services`, with no licence field. The one service detail response
recorded below carried `copyrightText`, which named NZP&M. It carried no
`licenseInfo` or `accessInformation`. Reaching the text takes one extra call
per service. The adapter returns `currentVersion`, `folders` and each
service's `name` and `type`, with no service URL, so open the service metadata
or the Geodata Catalogue. Check the NZPAM terms before reuse.

`nzta`: the holiday hotspot response carried GeoJSON features with no licence
or terms field. The committed 2026-08-25 fixture has 83 features, and each
carries the same `Disclaimer`: a
statement that the times are predictions and a link to the Journey Planner.
That is a prediction disclaimer, not a reuse licence. The adapter returns
`holidayName`, `regionTitle`, `title`, `latitude` and `longitude`, with no URL
or terms path. Check the Waka Kotahi terms before reuse.

`trademe`: the category response carried `Name`, `Number`, `Path`,
`Subcategories`, `AreaOfBusiness` and `IsLeaf`, with no licence or terms field.
The adapter returns `name`, `number`, `path`, `isLeaf` and `subcategories`.
Check the Trade Me API terms before reuse.

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

curl -sS -L -A "$UA" \
  "https://maps.scinfo.org.nz/basemaps/wms?service=WMS&request=GetCapabilities"

curl -sS -L -A "$UA" \
  "https://maps.scinfo.org.nz/basemaps/wms?request=GetMetadata&layer=copyright"

curl -sS -L -A "$UA" \
  "https://data.mfe.govt.nz/services/api/v1/layers?search=water"

curl -sS -L -A "$UA" \
  "https://data.mfe.govt.nz/services/api/v1/layers/117733/"

curl -sS -L -A "$UA" \
  "https://data.mfe.govt.nz/services/api/v1/layers/51845/"

curl -sS -L -A "$UA" \
  "https://geoserver.niwa.co.nz/rec/wms?service=WMS&request=GetCapabilities"

curl -sS -L -A "$UA" \
  "https://gis.nzpam.govt.nz/server/rest/services/Public?f=pjson"

curl -sS -L -A "$UA" \
  "https://gis.nzpam.govt.nz/server/rest/services/Public/CMA_Minerals_Excluded_Land/MapServer?f=pjson"

curl -sS -L -A "$UA" -H 'Accept: application/json' \
  "https://www.journeys.nzta.govt.nz/api/hotspots"

curl -sS -L -A "$UA" \
  "https://api.trademe.co.nz/v1/Categories.json"
```

## 2026-11-16 addition: five keyless catalogue APIs

These adapters cover entries from the Government API catalogue that answer
without a key. Fixtures are dated captures from the exact curl commands below.

| Adapter | Source | Endpoint | Fixture |
| --- | --- | --- | --- |
| `charities-register` | Charities Register Open Data (DIA) | `https://www.odata.charities.govt.nz/Organisations` | `charities-register-red-cross-2026-11-16.json` |
| `auckland-museum` | Auckland Museum collections online | `https://api.aucklandmuseum.com/search/collectionsonline/_search` | `auckland-museum-ice-axe-2026-11-16.json` |
| `ev-roam` | EV Roam charging stations (NZTA) | `https://services.arcgis.com/CXBb7LAjgIIdcsPt/arcgis/rest/services/EV_Roam_charging_stations/FeatureServer/0/query` | `ev-roam-charging-stations-2026-11-16.json` |
| `geonet-felt-rapid` | GeoNet felt rapid reports | `https://api.geonet.org.nz/intensity?type=reported` | `geonet-felt-rapid-2026-11-16.json` |
| `nz-gazette` | New Zealand Gazette through DigitalNZ | `https://api.digitalnz.org/v3/records.json` | `nz-gazette-2026-11-16.json` |

### Exact curl commands (captured 2026-11-16)

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

# Charities Register name search, OData v2 verbose JSON.
curl -sS -L -A "$UA" -H 'Accept: application/json' --get \
  'https://www.odata.charities.govt.nz/Organisations' \
  --data-urlencode "\$filter=substringof('red cross',Name)" \
  --data-urlencode '$top=20' \
  --data-urlencode '$inlinecount=allpages' \
  -o charities-register-red-cross-2026-11-16.json

# Auckland Museum collections online, Elasticsearch response shape.
curl -sS -L -A "$UA" -H 'Accept: application/json' \
  'https://api.aucklandmuseum.com/search/collectionsonline/_search?q=ice%20axe%20edmund%20hillary&size=20' \
  -o auckland-museum-ice-axe-2026-11-16.json

# EV Roam public charging stations, WGS84 geometry.
curl -sS -L -A "$UA" \
  'https://services.arcgis.com/CXBb7LAjgIIdcsPt/arcgis/rest/services/EV_Roam_charging_stations/FeatureServer/0/query?where=1%3D1&outFields=*&returnGeometry=true&outSR=4326&f=json' \
  -o ev-roam-charging-stations-2026-11-16.json

# GeoNet felt rapid reports.
curl -sS -L -A "$UA" \
  'https://api.geonet.org.nz/intensity?type=reported' \
  -o geonet-felt-rapid-2026-11-16.json

# New Zealand Gazette notices, newest first through DigitalNZ.
curl -sS -L -A "$UA" \
  'https://api.digitalnz.org/v3/records.json?per_page=20&and%5Bprimary_collection%5D%5B%5D=New%20Zealand%20Gazette&sort=date' \
  -o nz-gazette-2026-11-16.json
```

### Shape notes

- Charities Register answers OData v2. Without `$inlinecount`, `d` is a row
  array. With it, `d` is `{ results, __count }`. The parser accepts both.
- Auckland Museum answers an Elasticsearch search body. It needs HTTPS even
  though the documentation still shows HTTP. The v2 API removed API keys.
  `hits.total` can be a number or `{ value }`; both are accepted.
- EV Roam answers an ArcGIS FeatureServer query with 639 features. Boolean
  fields arrive as the strings `True` and `False`. Geometry is requested in
  WGS84 (`outSR=4326`).
- GeoNet felt rapid returns a GeoJSON FeatureCollection with `count` and
  `count_mmi` totals plus one point per reported shaking location.
- DigitalNZ v3 answers keyless. The Gazette collection filter is
  `and[primary_collection][]=New Zealand Gazette`; `sort=date` returns newest
  notices first. A DigitalNZ key only raises the rate limit.

### Licence and verification

- Charities Register Open Data: CC BY 3.0 NZ, per
  `catalogue.data.govt.nz/dataset/charities-register-open-data`, checked
  2026-11-17.
- Auckland Museum collections data: museum terms, with `CC BY` on records that
  carry it. The adapter returns every copyright statement and contributor;
  check the record page for the full terms and credit.
- EV Roam: CC BY 4.0, per
  `catalogue.data.govt.nz/dataset/ev-roam-charging-stations3`, checked
  2026-11-17.
- GeoNet felt rapid: Creative Commons Attribution 3.0 New Zealand, verified on
  `geonet.org.nz/about` on 2026-11-17.
- New Zealand Gazette through DigitalNZ: check the DigitalNZ record rights.

All five endpoints returned HTTP 200 from an Auckland connection on
2026-11-16. Unit tests use the committed fixtures only and never hit the
network.

### Catalogue entries checked but not added

| Entry | Response |
| --- | --- |
| Government consultation listing API | `https://www.govt.nz/api/v2/consultation/list` returns HTTP 500 HTML through the public gateway |
| Government A-Z directory API | `https://www.govt.nz/api/v2/organisation/list` returns HTTP 500 HTML through the public gateway |
| Driver licence holders dataset and API | ArcGIS FeatureServer answers `{"error":{"code":499,"message":"Token Required"}}`; the CSV and GeoJSON downloads still work |
| TMS daily traffic counts API | FeatureServer answers, but the layer has 9,174,210 rows; a full pull needs pagination |
| API New Zealand Schools | HTTP 403 to non-browser clients |
| Te Papa Collections API | registration required |
| DOC Developer Portal | API key or subscription required |
| MSD API Developer Portal | API key or subscription required |
| ACC Developer Resource Centre | keyed provider APIs, not a general open dataset |
| Tertiary Education Commission developer portal | DNS does not resolve |

## 2026-12-10 decision: keyed source backlog

This closes the `COUNTRY.md` checklist item that named NZBN / Companies
Office, NIWA, RBNZ, NZ Legislation, Koordinates and Auckland Transport. The
repo stays keyless-first, so no keyed adapter was added. Two entries needed a
separate check because they are not fully keyed.

The probes below ran from an Auckland connection on 2026-12-10 with the same
browser User-Agent as the other discovery passes.

| Entry | Live result | Decision |
| --- | --- | --- |
| NZBN / Companies Office | `https://portal.api.business.govt.nz/explore-apis` returned HTTP 200 and says "Explore the API documentation and subscribe to gain access." The portal lists Companies and NZBN. `https://www.nzbn.govt.nz/` and `https://www.companiesoffice.govt.nz/` returned HTML search pages, not a JSON API. | Keyed through the MBIE portal. Not added |
| NIWA API | `https://api.niwa.co.nz/` redirected to `https://developer.niwa.co.nz/`. The portal menu carries "Sign In" and "APIs". The 2026-08-25 probe recorded an API key requirement. | Keyed. Not added. The keyless `niwa-rec` WMS adapter already covers the public REC service |
| RBNZ | `https://api.rbnz.govt.nz/` and `https://www.rbnz.govt.nz/statistics` both returned HTTP 403 with the page title "Website unavailable". | Keyed. Not added |
| NZ Legislation | `https://www.legislation.govt.nz/learn-more/legislation-data/developer-api/` returned HTTP 200 and says "You need an API key to use our API. To request an API key, please email contact@pco.govt.nz." `https://www.legislation.govt.nz/api` returned HTTP 404. | Keyed. Not added |
| Koordinates | `https://koordinates.com/services/api/v1/layers?search=water` returned HTTP 200 JSON with 100 layers. The first layer had `id` 120770, type `layer`, and `public_access` `download`. | Public layer search is keyless. Narrowed to a separate keyless catalogue adapter candidate |
| Auckland Transport | `https://dev-portal.at.govt.nz/` says registration is free and "Once you sign up you can use the subscription key", through `Ocp-Apim-Subscription-Key` or `subscription-key`. `https://api.at.govt.nz/` returned HTTP 404 JSON `{"statusCode":404,"message":"Resource not found"}` without a key. | Keyed API. Not added. The keyless `auckland-transport-open-data` open GIS adapter already covers the public hub |

### Exact probe commands

```sh
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

curl -sS -L -A "$UA" "https://portal.api.business.govt.nz/explore-apis"
curl -sS -L -A "$UA" "https://www.nzbn.govt.nz/"
curl -sS -L -A "$UA" "https://www.companiesoffice.govt.nz/"

curl -sS -L -A "$UA" "https://api.niwa.co.nz/"
SITE=$(curl -sS -L -A "$UA" "https://developer.niwa.co.nz/siteid")
curl -sS -L -A "$UA" "https://developer.niwa.co.nz/portals/api/sites/$SITE/liveportal/menus"
curl -sS -L -A "$UA" "https://api.rbnz.govt.nz/"
curl -sS -L -A "$UA" "https://www.rbnz.govt.nz/statistics"

curl -sS -L -A "$UA" "https://www.legislation.govt.nz/learn-more/legislation-data/developer-api/"
curl -sS -L -A "$UA" "https://www.legislation.govt.nz/api"

curl -sS -L -A "$UA" "https://koordinates.com/services/api/v1/layers?search=water"

curl -sS -L -A "$UA" "https://dev-portal.at.govt.nz/"
curl -sS -L -A "$UA" "https://api.at.govt.nz/"
```

`COUNTRY.md` now marks the keyed entries as decided and keeps one narrow
unchecked item for a keyless Koordinates catalogue adapter. The existing
`mfe`, `lris` and `stats-nz-geographic` adapters already use the Koordinates
layer search shape, so that candidate is keyless work, not a keyed adapter.

The item was closed on 2026-12-11 with the `koordinates` adapter.

## 2026-12-11 Koordinates public catalogue adapter

The public Koordinates layer search answers keyless at
`https://koordinates.com/services/api/v1/layers`. The `koordinates` adapter
searches the whole platform, not one publisher site. It keeps the layer id,
title, URL, type, first and latest publication dates, featured date, service
URL, public access level, capabilities and permissions. The default live probe
searches for "meshblock".

The endpoint filters on `q`. A `search` parameter returns the unfiltered first
page: `?search=zzzzzz` and `?search=water` both returned the same 100 layers,
while `?q=zzzzzz` returned 0. The committed fixture is the `?q=meshblock`
response, captured on 2026-12-11. It carries 8 layers, all New Zealand.

The platform is global. `?q=water` returned 42 layers from New Zealand,
Australia and the United States. Adding `country=NZ` or `country=AU` returned
the same 42 layer ids in a different order, so it is a ranking hint, not a
filter. The adapter does not claim to return only New Zealand data.

The search carries no licence field. The layer detail endpoint does. For the
first fixture layer (id 8578), the detail carried `license` with `Creative
Commons Attribution 3.0 New Zealand`, plus `url_html` and `url_canonical` for
the human page. The adapter returns `id` and `url`, so a caller opens the
detail or its `url_html` page and checks that layer's terms.
