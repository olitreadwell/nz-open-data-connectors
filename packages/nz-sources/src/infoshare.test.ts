import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it, vi } from 'vitest';

import { NzSourceApiError, NzSourceParseError } from './errors';
import { infoshareAdapter, parseInfoshareSearchResults, searchInfoshareTables } from './infoshare';

const FIXTURE = readFileSync(
  path.join(process.cwd(), 'src/fixtures/infoshare-search-employment-2026-11-06.html'),
  'utf8'
);

const SEARCH_PAGE = `<!DOCTYPE html><html><body><form id="aspnetForm">
<input type="hidden" name="__VIEWSTATE" value="view-state" />
<input type="hidden" name="__VIEWSTATEGENERATOR" value="generator" />
<input type="hidden" name="__EVENTVALIDATION" value="validation" />
<input name="ctl00$MainContent$ctlSearch$tbSearchText" />
</form></body></html>`;

/** Builds a response that sets a cookie, as the Infoshare session does. */
function htmlResponse(body: string, cookies: string[] = []): Response {
  const headers = new Headers({ 'content-type': 'text/html' });
  for (const cookie of cookies) {
    headers.append('set-cookie', cookie);
  }
  return new Response(body, { status: 200, headers });
}

/** Builds a results page with the given total and table rows. */
function searchResultsHtml(total: number, rows: string[]): string {
  const noun = total === 1 ? 'result' : 'results';
  return `
    <p>Your search returned ${String(total)} ${noun}</p>
    <input id="ctl00_MainContent_hfSearchText" value="employment" />
    ${rows.join('\n')}
  `;
}

/** Builds one search result row. Pass null to omit the table path line. */
function tableRow(index: number, title: string, tablePath: string | null): string {
  const pathLine = tablePath === null ? '' : `<br />\n      <i>Table path: ${tablePath}</i>`;
  return `<a id="ctl00_MainContent_rptSearchResults_ctl0${String(index)}_lbSelectTable" href="#">${title}</a><br />
      <i>Last updated: 04 November 2026 10:45am</i>${pathLine}`;
}

describe('parseInfoshareSearchResults', () => {
  it('parses the committed Infoshare search fixture', () => {
    const result = parseInfoshareSearchResults(FIXTURE);
    expect(result.query).toBe('employment');
    expect(result.totalResults).toBe(180);
    expect(result.tables).toHaveLength(20);
    expect(result.tables[0]?.title).toContain('Filled Jobs');
    expect(result.tables[0]?.tablePath).toBe(
      'Work income and spending\\Quarterly Employment Survey - QEM'
    );
    expect(result.tables[0]?.lastUpdated).toBe('04 November 2026 10:45am');
  });

  it('returns a table title and folder path for every fixture result', () => {
    const result = parseInfoshareSearchResults(FIXTURE);

    for (const table of result.tables) {
      expect(table.title.trim().length).toBeGreaterThan(0);
      expect(table.tablePath.trim().length).toBeGreaterThan(0);
    }
  });

  it('rejects a payload that is not HTML text', () => {
    expect(() => parseInfoshareSearchResults({ results: [] })).toThrow(NzSourceParseError);
  });

  it('rejects HTML that is not an Infoshare results page', () => {
    expect(() => parseInfoshareSearchResults('<html><body>Not found</body></html>')).toThrow(
      NzSourceParseError
    );
  });

  it('keeps a table row with an empty table path and the rows around it', () => {
    const payload = searchResultsHtml(3, [
      tableRow(1, 'Filled Jobs', 'Work income and spending\\QEM'),
      tableRow(2, 'Bad Path Row', ''),
      tableRow(3, 'Household Labour Force', 'Work income and spending\\HLF'),
    ]);

    const result = parseInfoshareSearchResults(payload);

    expect(result.tables).toHaveLength(3);
    expect(result.tables[1]).toMatchObject({ title: 'Bad Path Row', tablePath: '' });
    expect(result.tables[0]?.tablePath).toBe('Work income and spending\\QEM');
    expect(result.tables[2]?.tablePath).toBe('Work income and spending\\HLF');
  });

  it('treats a missing table path line as an empty table path', () => {
    const payload = searchResultsHtml(1, [tableRow(1, 'Filled Jobs', null)]);

    const result = parseInfoshareSearchResults(payload);

    expect(result.tables).toHaveLength(1);
    expect(result.tables[0]?.tablePath).toBe('');
  });

  it('rejects a results page with fewer table rows than the result count', () => {
    const payload = searchResultsHtml(2, [tableRow(1, 'Filled Jobs', 'QEM')]);

    expect(() => parseInfoshareSearchResults(payload)).toThrow(NzSourceParseError);
  });
});

describe('searchInfoshareTables', () => {
  it('runs the search form and parses the results page', async () => {
    const calls: RequestInit[] = [];
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      calls.push(init ?? {});
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      if (init?.method === 'POST') {
        return new Response('', {
          status: 302,
          headers: {
            location: '/SearchResults.aspx',
            'set-cookie': 'ASP.NET_SessionId=after; path=/',
          },
        });
      }
      if (url.endsWith('/SearchResults.aspx')) {
        return htmlResponse(FIXTURE);
      }
      return htmlResponse(SEARCH_PAGE, ['ASP.NET_SessionId=before; path=/']);
    }) as typeof fetch;

    const result = await searchInfoshareTables('employment', { fetchImpl });

    expect(result.totalResults).toBe(180);
    expect(result.tables).toHaveLength(20);
    expect(calls).toHaveLength(3);
    const post = calls.find((call) => call.method === 'POST');
    expect(post?.redirect).toBe('manual');
    expect(post?.body).toBeInstanceOf(URLSearchParams);
    expect((post?.body as URLSearchParams).get('ctl00$MainContent$ctlSearch$tbSearchText')).toBe(
      'employment'
    );
  });

  it('sends the session cookie back to the results page', async () => {
    const cookieHeaders: string[] = [];
    const fetchImpl = vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const headers = (init?.headers ?? {}) as Record<string, string>;
      cookieHeaders.push(headers.cookie ?? '');
      const url = typeof input === 'string' ? input : input instanceof URL ? input.href : input.url;
      if (init?.method === 'POST') {
        return new Response('', {
          status: 302,
          headers: { location: '/SearchResults.aspx' },
        });
      }
      if (url.endsWith('/SearchResults.aspx')) {
        return htmlResponse(FIXTURE);
      }
      return htmlResponse(SEARCH_PAGE, ['ASP.NET_SessionId=session-1; path=/']);
    }) as typeof fetch;

    await searchInfoshareTables('employment', { fetchImpl });

    expect(cookieHeaders[0]).toBe('');
    expect(cookieHeaders[1]).toContain('ASP.NET_SessionId=session-1');
    expect(cookieHeaders[2]).toContain('ASP.NET_SessionId=session-1');
  });

  it('throws an API error when the search page is unreachable', async () => {
    const fetchImpl = (async () => new Response('nope', { status: 500 })) as typeof fetch;
    await expect(searchInfoshareTables('employment', { fetchImpl })).rejects.toThrow(
      NzSourceApiError
    );
  });
});

describe('infoshareAdapter', () => {
  it('loads the committed fixture', () => {
    const result = infoshareAdapter.loadFixture();
    expect(result.query).toBe('employment');
    expect(result.tables).toHaveLength(20);
  });

  it('is keyless', () => {
    expect(infoshareAdapter.auth).toBe('none');
  });
});
