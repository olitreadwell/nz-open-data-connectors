import { afterEach, describe, expect, it, vi } from 'vitest';

import { readFixtureJson, readFixtureText } from './fixtures.js';
import { getNzDataSource, probeAllNzDataSources, probeNzDataSource } from './registry.js';
import { NZ_DATA_SOURCES } from './registry.js';
import type { NzDataAdapter } from './types.js';

const SOURCE_LICENSES = {
  'charities-register': {
    title: 'Creative Commons Attribution 3.0 New Zealand',
    url: 'https://creativecommons.org/licenses/by/3.0/nz/',
    attribution: 'Charities Register Open Data (DIA)',
  },
  'ev-roam': {
    title: 'Creative Commons Attribution 4.0 International',
    url: 'https://creativecommons.org/licenses/by/4.0/',
    attribution: 'Waka Kotahi NZ Transport Agency',
  },
  geonet: {
    title: 'Creative Commons Attribution 3.0 New Zealand',
    url: 'https://creativecommons.org/licenses/by/3.0/nz/',
    attribution: 'GeoNet, a collaboration between NHC Toka Tū Ake and Earth Sciences New Zealand',
  },
  'geonet-felt-rapid': {
    title: 'Creative Commons Attribution 3.0 New Zealand',
    url: 'https://creativecommons.org/licenses/by/3.0/nz/',
    attribution: 'GeoNet, a collaboration between NHC Toka Tū Ake and Earth Sciences New Zealand',
  },
  nzor: {
    title: 'Creative Commons Attribution-NonCommercial-ShareAlike 3.0 New Zealand',
    url: 'https://creativecommons.org/licenses/by-nc-sa/3.0/nz/',
    attribution: 'NZOR, the New Zealand Organisms Register',
  },
} as const;

function jsonResponse(payload: unknown): Response {
  return new Response(JSON.stringify(payload), { status: 200 });
}

function firstSource(): NzDataAdapter<unknown> {
  const source = NZ_DATA_SOURCES[0];
  if (source === undefined) {
    throw new Error('expected at least one registered source');
  }
  return source;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('registry', () => {
  it('sets licence metadata on exactly the adapters that publish a source-wide licence', () => {
    const licensedIds = NZ_DATA_SOURCES.filter((source) => source.license !== undefined)
      .map((source) => source.id)
      .sort();
    expect(licensedIds).toEqual(Object.keys(SOURCE_LICENSES).sort());

    for (const [id, expected] of Object.entries(SOURCE_LICENSES)) {
      const adapter = NZ_DATA_SOURCES.find((source) => source.id === id);
      expect(adapter, `missing adapter ${id}`).toBeDefined();
      expect(adapter?.license).toEqual(expected);
      expect(Object.isFrozen(adapter?.license)).toBe(true);
    }
  });

  it('looks up a source adapter by id', () => {
    expect(getNzDataSource('geonet')?.name).toContain('GeoNet');
    expect(getNzDataSource('does-not-exist')).toBeUndefined();
  });

  it('probes a source with a live fetch and reports ok', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => jsonResponse(readFixtureJson('geonet-quakes-mmi3.json')))
    );
    const probe = await probeNzDataSource(firstSource());
    expect(probe.ok).toBe(true);
    expect(probe.status).toBe('ok');
    expect(probe.sample).toContain('publicId');
  });

  it('reports a failed probe with the error message', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response('nope', { status: 500 }))
    );
    const probe = await probeNzDataSource(firstSource());
    expect(probe.ok).toBe(false);
    expect(probe.status).toContain('HTTP 500');
  });

  it('probes every registered source and reports one result each', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
        const url =
          typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
        const hostname = new URL(url).hostname;
        if (hostname === 'infoshare.stats.govt.nz') {
          if (init?.method === 'POST') {
            return new Response('', {
              status: 302,
              headers: { location: '/SearchResults.aspx' },
            });
          }
          if (url.endsWith('/SearchResults.aspx')) {
            return new Response(readFixtureText('infoshare-search-employment-2026-11-06.html'), {
              status: 200,
            });
          }
          return new Response(
            '<input type="hidden" name="__VIEWSTATE" value="view" />' +
              '<input type="hidden" name="__EVENTVALIDATION" value="event" />',
            { status: 200, headers: { 'set-cookie': 'ASP.NET_SessionId=test; path=/' } }
          );
        }
        if (hostname === 'api.geonet.org.nz' && url.includes('/intensity')) {
          return jsonResponse(readFixtureJson('geonet-felt-rapid-2026-11-16.json'));
        }
        if (hostname === 'api.geonet.org.nz') {
          return jsonResponse(readFixtureJson('geonet-quakes-mmi3.json'));
        }
        if (url.includes('sfs/api/search')) {
          return jsonResponse(readFixtureJson('ade-search-earnings.json'));
        }
        if (url.includes('datastore_search')) {
          return jsonResponse(readFixtureJson('data-govt-datastore-msd-benefits.json'));
        }
        if (url.includes('fq=organization%3Aministry-of-business-innovation-and-employment')) {
          return jsonResponse(readFixtureJson('mbie-open-data-2026-11-07.json'));
        }
        if (hostname === 'catalogue.data.govt.nz') {
          return jsonResponse(readFixtureJson('data-govt-nz-search-sheep.json'));
        }
        if (hostname === 'api.digitalnz.org' && url.includes('New+Zealand+Gazette')) {
          return jsonResponse(readFixtureJson('nz-gazette-2026-11-16.json'));
        }
        if (hostname === 'api.digitalnz.org') {
          return jsonResponse(readFixtureJson('digitalnz-search-sheep.json'));
        }
        if (hostname === 'www.odata.charities.govt.nz') {
          return jsonResponse(readFixtureJson('charities-register-red-cross-2026-11-16.json'));
        }
        if (hostname === 'api.aucklandmuseum.com') {
          return jsonResponse(readFixtureJson('auckland-museum-ice-axe-2026-11-16.json'));
        }
        if (hostname === 'services.arcgis.com') {
          return jsonResponse(readFixtureJson('ev-roam-charging-stations-2026-11-16.json'));
        }
        if (hostname === 'api.trademe.co.nz') {
          return jsonResponse(readFixtureJson('trademe-categories.json'));
        }
        if (hostname === 'data.nzor.org.nz') {
          return new Response(readFixtureText('nzor-names-kiwi.xml'), {
            status: 200,
          });
        }
        if (hostname === 'data.linz.govt.nz') {
          return jsonResponse(readFixtureJson('linz-layer-search.json'));
        }
        if (hostname === 'data-aucklandcouncil.opendata.arcgis.com') {
          return jsonResponse(
            readFixtureJson(
              'arcgis-hub-data-aucklandcouncil.opendata.arcgis.com-collections-2026-08-25.json'
            )
          );
        }
        if (hostname === 'www.lawa.org.nz') {
          return jsonResponse(readFixtureJson('lawa-river-quality-sites-2026-08-25.json'));
        }
        if (hostname === 'data.mfe.govt.nz') {
          return jsonResponse(readFixtureJson('mfe-layer-search-water-2026-08-25.json'));
        }
        if (hostname === 'lris.scinfo.org.nz') {
          return jsonResponse(readFixtureJson('lris-layer-search-soil-2026-08-25.json'));
        }
        if (hostname === 'www.journeys.nzta.govt.nz') {
          return jsonResponse(readFixtureJson('nzta-holiday-hotspots-2026-08-25.json'));
        }
        if (hostname === 'opendata-nzta.opendata.arcgis.com') {
          return jsonResponse(readFixtureJson('nzta-open-data-2026-10-05.json'));
        }
        if (hostname === 'maps.scinfo.org.nz') {
          return new Response(readFixtureText('lris-basemaps-wms-2026-11-08.xml'), {
            status: 200,
          });
        }
        if (hostname === 'geoserver.niwa.co.nz') {
          return new Response(readFixtureText('niwa-rec-wms-2026-11-08.xml'), {
            status: 200,
          });
        }
        if (hostname === 'datafinder.stats.govt.nz') {
          return jsonResponse(readFixtureJson('stats-nz-geographic-meshblock-2026-11-08.json'));
        }
        if (hostname === 'geonode.whanganui.govt.nz') {
          return jsonResponse(readFixtureJson('whanganui-geonode-datasets-2026-11-08.json'));
        }
        if (hostname === 'opendata-christchurchcity.hub.arcgis.com') {
          return jsonResponse(readFixtureJson('christchurch-open-data-2026-11-08.json'));
        }
        if (hostname === 'data-atgis.opendata.arcgis.com') {
          return jsonResponse(readFixtureJson('auckland-transport-open-data-2026-11-08.json'));
        }
        if (hostname === 'opendata.canterburymaps.govt.nz') {
          return jsonResponse(readFixtureJson('canterbury-maps-2026-11-08.json'));
        }
        if (hostname === 'data-wcc.opendata.arcgis.com') {
          return jsonResponse(readFixtureJson('wellington-city-open-data-2026-11-08.json'));
        }
        if (hostname === 'data.ecan.govt.nz') {
          return new Response(
            readFixtureText('environment-canterbury-open-data-catalogue-2026-11-18.html'),
            { status: 200, headers: { 'content-type': 'text/html' } }
          );
        }
        if (hostname === 'emidatasets.blob.core.windows.net') {
          return new Response(readFixtureText('electricity-authority-datasets-2026-11-08.xml'), {
            status: 200,
          });
        }
        if (hostname === 'gis.nzpam.govt.nz') {
          return jsonResponse(readFixtureJson('nzpam-geodata-services-2026-11-08.json'));
        }
        if (hostname === 'koordinates.com') {
          return jsonResponse(
            readFixtureJson('koordinates-layer-search-meshblock-2026-12-11.json')
          );
        }
        return new Response('unexpected url', { status: 404 });
      })
    );
    const probes = await probeAllNzDataSources();
    expect(probes).toHaveLength(NZ_DATA_SOURCES.length);
    const keyless = probes.filter((probe) => probe.auth === 'none');
    expect(keyless.every((probe) => probe.ok)).toBe(true);
  });

  it('probes only the requested sources', async () => {
    const fetchImpl = vi.fn(async () => jsonResponse(readFixtureJson('geonet-quakes-mmi3.json')));
    vi.stubGlobal('fetch', fetchImpl);

    const probes = await probeAllNzDataSources({ ids: ['geonet'] });

    expect(probes.map((probe) => probe.id)).toEqual(['geonet']);
    expect(fetchImpl).toHaveBeenCalledTimes(1);
  });

  it('rejects an unknown id before probing', async () => {
    const fetchImpl = vi.fn();
    vi.stubGlobal('fetch', fetchImpl);

    await expect(probeAllNzDataSources({ ids: ['not-a-source'] })).rejects.toThrow(
      'Unknown NZ source id "not-a-source"'
    );
    expect(fetchImpl).not.toHaveBeenCalled();
  });

  it('returns no probes for an explicit empty id list', async () => {
    const fetchImpl = vi.fn();
    vi.stubGlobal('fetch', fetchImpl);

    const probes = await probeAllNzDataSources({ ids: [] });

    expect(probes).toEqual([]);
    expect(fetchImpl).not.toHaveBeenCalled();
  });
});
