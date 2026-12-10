import { z } from 'zod';

import { NzSourceParseError } from './errors.js';
import { httpGet } from './http.js';
import { readFixtureJson } from './fixtures.js';
import type { NzDataAdapter } from './types.js';

/** Registry id for the public Koordinates catalogue adapter. */
export const KOORDINATES_SOURCE_ID = 'koordinates';

/** One layer in the public Koordinates catalogue. */
export interface KoordinatesLayer {
  id: number;
  title: string;
  url: string;
  type: string;
  firstPublishedAt: string;
  publishedAt: string;
  featuredAt: string | null;
  servicesUrl: string;
  publicAccess: string;
  capabilities: string[];
  permissions: string[];
}

const KOORDINATES_LAYER_SCHEMA = z.object({
  id: z.number(),
  title: z.string(),
  url: z.string(),
  type: z.string(),
  first_published_at: z.string(),
  published_at: z.string(),
  featured_at: z.string().nullable().optional().default(null),
  services: z.string(),
  public_access: z.string(),
  user_capabilities: z.array(z.string()).optional().default([]),
  user_permissions: z.array(z.string()).optional().default([]),
});

const KOORDINATES_SEARCH_RESPONSE_SCHEMA = z.array(KOORDINATES_LAYER_SCHEMA);

/**
 * Parses a public Koordinates layer search payload into layers.
 *
 * @param payload - Raw JSON from the Koordinates layer search endpoint.
 * @returns Layer records with publication dates and access level.
 */
export function parseKoordinatesLayers(payload: unknown): KoordinatesLayer[] {
  const parsed = KOORDINATES_SEARCH_RESPONSE_SCHEMA.safeParse(payload);
  if (!parsed.success) {
    throw new NzSourceParseError('Koordinates', parsed.error.message);
  }
  return parsed.data.map((layer) => ({
    id: layer.id,
    title: layer.title,
    url: layer.url,
    type: layer.type,
    firstPublishedAt: layer.first_published_at,
    publishedAt: layer.published_at,
    featuredAt: layer.featured_at,
    servicesUrl: layer.services,
    publicAccess: layer.public_access,
    capabilities: layer.user_capabilities,
    permissions: layer.user_permissions,
  }));
}

/**
 * Searches the public Koordinates catalogue for layers. Keyless; throws on an
 * unreachable API.
 *
 * @param query - Layer search text, e.g. "meshblock".
 * @param fetchImpl - Fetch implementation override for tests.
 * @returns Layer records matching the query.
 */
export async function searchKoordinatesLayers(
  query: string,
  fetchImpl: typeof globalThis.fetch = globalThis.fetch
): Promise<KoordinatesLayer[]> {
  // The platform endpoint filters on `q`; a `search` parameter returns the
  // unfiltered first page.
  const url = `https://koordinates.com/services/api/v1/layers?q=${encodeURIComponent(query)}`;
  const response = await httpGet('Koordinates', url, { fetchImpl: fetchImpl });
  return parseKoordinatesLayers(await response.json());
}

/** Koordinates adapter: public layer search across the whole platform. */
export const koordinatesAdapter: NzDataAdapter<KoordinatesLayer[]> = {
  id: KOORDINATES_SOURCE_ID,
  name: 'Koordinates public catalogue',
  auth: 'none',
  description:
    'Searches public layers across the Koordinates platform, including New Zealand publishers.',
  fetchLive: (options) => searchKoordinatesLayers('meshblock', options?.fetchImpl),
  parse: parseKoordinatesLayers,
  loadFixture: () =>
    parseKoordinatesLayers(readFixtureJson('koordinates-layer-search-meshblock-2026-12-11.json')),
};
