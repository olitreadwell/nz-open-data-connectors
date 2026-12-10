import { describe, expect, it } from 'vitest';

import { NzSourceApiError, NzSourceParseError } from './errors';
import { koordinatesAdapter, parseKoordinatesLayers, searchKoordinatesLayers } from './koordinates';
import { readFixtureJson } from './fixtures';

const FIXTURE = readFixtureJson('koordinates-layer-search-meshblock-2026-12-11.json');

const FIRST_LAYER_ID = 8578;
const LAYER_COUNT = 8;

describe('parseKoordinatesLayers', () => {
  it('parses the Koordinates layer search fixture into layers', () => {
    const layers = parseKoordinatesLayers(FIXTURE);
    expect(layers).toHaveLength(LAYER_COUNT);
    const first = layers[0];
    expect(first?.id).toBe(FIRST_LAYER_ID);
    expect(first?.title).toBe('NZ Meshblocks (2013 Census)');
    expect(first?.url).toContain(String(FIRST_LAYER_ID));
    expect(first?.type).toBe('layer');
    expect(first?.firstPublishedAt).toContain('2016-02-15');
    expect(first?.publishedAt).toContain('2016-02-15');
    expect(first?.featuredAt).toBeNull();
    expect(first?.servicesUrl).toContain(`/${FIRST_LAYER_ID}/services/`);
    expect(first?.publicAccess).toBe('download');
    expect(first?.capabilities).toContain('can-export');
    expect(first?.permissions).toContain('download');
  });

  it('rejects a payload that is not a layer search response', () => {
    expect(() => parseKoordinatesLayers({ type: 'FeatureCollection' })).toThrow(NzSourceParseError);
  });
});

describe('searchKoordinatesLayers', () => {
  it('filters on q and parses the response', async () => {
    let requestedUrl = '';
    const fetchImpl = (async (input: string | URL | Request) => {
      requestedUrl =
        typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      return new Response(JSON.stringify(FIXTURE), { status: 200 });
    }) as typeof fetch;

    const layers = await searchKoordinatesLayers('meshblock', fetchImpl);

    expect(layers).toHaveLength(LAYER_COUNT);
    expect(requestedUrl).toBe('https://koordinates.com/services/api/v1/layers?q=meshblock');
  });

  it('throws an API error on a non-ok response', async () => {
    const fetchImpl = (async () => new Response('nope', { status: 500 })) as typeof fetch;
    await expect(searchKoordinatesLayers('meshblock', fetchImpl)).rejects.toThrow(NzSourceApiError);
  });
});

describe('koordinatesAdapter', () => {
  it('loads the committed fixture', () => {
    const layers = koordinatesAdapter.loadFixture();
    expect(layers).toHaveLength(LAYER_COUNT);
  });
});
