# frozen_string_literal: true

require 'net/http'
require 'uri'

module Nzdata
  module_function

  # --- Infoshare -----------------------------------------------------------

  INFOSHARE_RESULT_PATTERN = Regexp.new(
    '<a id="ctl00_MainContent_rptSearchResults_ctl\\d+_lbSelectTable"[^>]*>' \
    '([\s\S]*?)</a>\s*<br\s*/?>\s*<i>Last updated:\s*([\s\S]*?)</i>' \
    '(?:\s*<br\s*/?>\s*<i>Table path:\s*([\s\S]*?)</i>)?'
  )
  INFOSHARE_TOTAL_PATTERN = /Your search returned (\d+) results?/
  INFOSHARE_QUERY_PATTERN = /id="ctl00_MainContent_hfSearchText"[^>]*value="([^"]*)"/

  def infoshare_clean(value)
    text = value.to_s.gsub(/<[^>]*>/, '')
    {
      '&amp;' => '&', '&lt;' => '<', '&gt;' => '>', '&quot;' => '"',
      '&#0?39;' => "'", '&apos;' => "'", '&nbsp;' => ' '
    }.each { |entity, replacement| text = text.gsub(Regexp.new(entity), replacement) }
    text.gsub(/\s+/, ' ').strip
  end

  def parse_infoshare_search_results(payload)
    unless payload.is_a?(String)
      raise NzSourceParseError.new('Infoshare', 'expected an HTML string')
    end

    total = INFOSHARE_TOTAL_PATTERN.match(payload)
    query = INFOSHARE_QUERY_PATTERN.match(payload)
    unless total && query
      raise NzSourceParseError.new('Infoshare', 'payload is not a search results page')
    end

    total_results = total[1].to_i
    tables = payload.scan(INFOSHARE_RESULT_PATTERN).filter_map do |title_html, updated, path|
      title = infoshare_clean(title_html)
      next if title.empty?

      InfoshareTable.new(title, infoshare_clean(path).sub(/\\+\z/, ''), infoshare_clean(updated))
    end
    expected = [total_results, 20].min
    if tables.length < expected
      raise NzSourceParseError.new(
        'Infoshare', "expected #{expected} table rows but parsed #{tables.length}"
      )
    end
    InfoshareSearchResult.new(infoshare_clean(query[1]), total_results, tables)
  end

  def infoshare_hidden_field(html, name)
    match = html.match(/name="#{Regexp.escape(name)}"[^>]*value="([^"]*)"/)
    match && match[1]
  end

  def build_infoshare_search_form(html, query)
    view_state = infoshare_hidden_field(html, '__VIEWSTATE')
    validation = infoshare_hidden_field(html, '__EVENTVALIDATION')
    unless view_state && validation
      raise NzSourceParseError.new('Infoshare', 'search page is missing its view state')
    end

    form = {
      '__EVENTTARGET' => '', '__EVENTARGUMENT' => '', '__VIEWSTATE' => view_state,
      '__EVENTVALIDATION' => validation,
      'ctl00$MainContent$ctlSearch$tbSearchText' => query,
      'ctl00$MainContent$ctlSearch$rblSearchOptions' => 'rbSearchOptionsOr',
      'ctl00$MainContent$ctlSearch$btnSearch.x' => '10',
      'ctl00$MainContent$ctlSearch$btnSearch.y' => '10'
    }
    generator = infoshare_hidden_field(html, '__VIEWSTATEGENERATOR')
    form['__VIEWSTATEGENERATOR'] = generator if generator
    form
  end

  def infoshare_http
    uri = URI('https://infoshare.stats.govt.nz/SearchPage.aspx')
    http = Net::HTTP.new(uri.host, uri.port)
    http.use_ssl = true
    [http, uri]
  end

  def infoshare_get(http, uri, cookies)
    request = Net::HTTP::Get.new(uri)
    request['user-agent'] = USER_AGENT
    request['cookie'] = cookies.join('; ') unless cookies.empty?
    http.request(request)
  end

  def infoshare_post(http, uri, form, cookies)
    request = Net::HTTP::Post.new(uri)
    request['user-agent'] = USER_AGENT
    request['content-type'] = 'application/x-www-form-urlencoded'
    request['cookie'] = cookies.join('; ') unless cookies.empty?
    request.body = URI.encode_www_form(form)
    http.request(request)
  end

  def infoshare_cookies(response)
    Array(response.get_fields('set-cookie')).map { |value| value.split(';', 2).first }
  end

  def infoshare_check(response)
    return if response.code.to_i.between?(200, 299)

    raise NzSourceApiError.new('Infoshare', "HTTP #{response.code}")
  end

  def search_infoshare_tables(query)
    http, search_uri = infoshare_http
    search = infoshare_get(http, search_uri, [])
    infoshare_check(search)
    cookies = infoshare_cookies(search)
    form = build_infoshare_search_form(search.body, query)
    post = infoshare_post(http, search_uri, form, cookies)
    return parse_infoshare_search_results(post.body) if post.code.to_i.between?(200, 299)

    results_uri = URI('https://infoshare.stats.govt.nz/SearchResults.aspx')
    results = infoshare_get(http, results_uri, cookies)
    infoshare_check(results)
    parse_infoshare_search_results(results.body)
  rescue StandardError => e
    raise e if e.is_a?(NzSourceApiError) || e.is_a?(NzSourceParseError)

    raise NzSourceApiError.new('Infoshare', e.message)
  end

  # --- LAWA ----------------------------------------------------------------

  def parse_lawa_river_quality_sites(payload)
    raise NzSourceParseError.new('LAWA', 'invalid site list') unless payload.is_a?(Array)

    payload.filter_map do |site|
      unless site.is_a?(Hash) && site['Id'].is_a?(Integer)
        raise NzSourceParseError.new('LAWA', 'invalid site')
      end
      next if site['IsBackground'] == true

      LawaRiverQualitySite.new(
        site['Id'], site['Name'].to_s.strip, site['Latitude'].to_f, site['Longitude'].to_f,
        site['Url'].to_s, site['Code'].to_s, site['IsActive'] == true,
        site['HasScientificData'] == true, site['HasEcologyData'] == true
      )
    end
  end

  def fetch_lawa_river_quality_sites
    parse_lawa_river_quality_sites(
      get_json('https://www.lawa.org.nz/umbraco/api/mapservice/RiverQualitySites')
    )
  end

  # --- MBIE open data ------------------------------------------------------

  def parse_mbie_open_data_datasets(payload)
    source = 'MBIE open data'
    unless payload.is_a?(Hash) && payload['success'] == true && payload['result'].is_a?(Hash)
      raise NzSourceParseError.new(source, 'invalid CKAN response')
    end

    result = payload['result']
    unless result['count'].is_a?(Integer) && result['results'].is_a?(Array)
      raise NzSourceParseError.new(source, 'invalid CKAN response')
    end

    MbieOpenDataSearchResult.new(
      result['count'], result['results'].map { |dataset| mbie_dataset(dataset) }
    )
  end

  def mbie_dataset(dataset)
    organization = dataset['organization']
    MbieOpenDataDataset.new(
      dataset['name'].to_s, dataset['title'].to_s, dataset.fetch('notes', '').to_s,
      dataset['metadata_modified'].to_s, dataset.fetch('url', '').to_s,
      dataset.fetch('author', '').to_s,
      organization.is_a?(Hash) ? organization['title'] : nil,
      dataset.fetch('license_id', '').to_s, dataset.fetch('license_title', '').to_s,
      dataset.fetch('license_url', '').to_s, dataset.fetch('rights', '').to_s,
      Array(dataset.fetch('resources', [])).map { |resource| mbie_resource(resource) }
    )
  end

  def mbie_resource(resource)
    MbieOpenDataResource.new(
      resource.fetch('name', '').to_s, resource.fetch('format', '').to_s,
      resource.fetch('url', '').to_s, resource['size']
    )
  end

  def fetch_mbie_open_data_datasets
    parse_mbie_open_data_datasets(
      get_json(
        'https://catalogue.data.govt.nz/api/3/action/package_search' \
        '?fq=organization%3Aministry-of-business-innovation-and-employment&rows=1000'
      )
    )
  end

  # --- New Zealand Gazette -------------------------------------------------

  def fetch_nz_gazette_notices(api_key = nil)
    params = [['per_page', '20'], ['and[primary_collection][]', 'New Zealand Gazette'],
              ['sort', 'date']]
    params << ['api_key', api_key] if api_key
    url = "https://api.digitalnz.org/v3/records.json?#{URI.encode_www_form(params)}"
    parse_digital_nz_records(get_json(url))
  end

  infoshare_adapter = Adapter.new(
    'infoshare', 'Stats NZ Infoshare table catalogue', 'none',
    'Searches Infoshare tables by keyword, with folder and last-updated details.',
    ->(_api_key) { search_infoshare_tables('employment') },
    ->(payload) { parse_infoshare_search_results(payload) },
    lambda {
      parse_infoshare_search_results(
        read_fixture_text('infoshare-search-employment-2026-11-06.html')
      )
    }
  )

  lawa_adapter = Adapter.new(
    'lawa', 'LAWA river quality sites', 'none',
    'River quality monitoring sites from Land, Air, Water Aotearoa (LAWA).',
    ->(_api_key) { fetch_lawa_river_quality_sites },
    ->(payload) { parse_lawa_river_quality_sites(payload) },
    lambda {
      parse_lawa_river_quality_sites(read_fixture_json('lawa-river-quality-sites-2026-08-25.json'))
    }
  )

  mbie_adapter = Adapter.new(
    'mbie-open-data', 'MBIE open data', 'none',
    'MBIE datasets and downloadable resources from the national open data catalogue.',
    ->(_api_key) { fetch_mbie_open_data_datasets },
    ->(payload) { parse_mbie_open_data_datasets(payload) },
    -> { parse_mbie_open_data_datasets(read_fixture_json('mbie-open-data-2026-11-07.json')) }
  )

  nz_gazette_adapter = Adapter.new(
    'nz-gazette', 'New Zealand Gazette', 'none',
    'Latest New Zealand Gazette notices, newest first, through the DigitalNZ API.',
    ->(api_key) { fetch_nz_gazette_notices(api_key) },
    ->(payload) { parse_digital_nz_records(payload) },
    -> { parse_digital_nz_records(read_fixture_json('nz-gazette-2026-11-16.json')) }
  )

  port_adapters.push(infoshare_adapter, lawa_adapter, mbie_adapter, nz_gazette_adapter)
end
