# frozen_string_literal: true

require 'net/http'
require 'rexml/document'
require 'uri'

module Nzdata
  module_function

  # --- Charities Register --------------------------------------------------

  def parse_charities_register(payload)
    data = payload.is_a?(Hash) ? payload['d'] : nil
    if data.is_a?(Array)
      rows = data
      count = data.length
    elsif data.is_a?(Hash) && data['results'].is_a?(Array)
      rows = data['results']
      count = data['__count'].to_s.match?(/\A\d+\z/) ? data['__count'].to_i : rows.length
    else
      raise NzSourceParseError.new('Charities Register', 'invalid OData response')
    end

    organisations = rows.map do |item|
      unless item.is_a?(Hash) && item['OrganisationId'].is_a?(Integer)
        raise NzSourceParseError.new('Charities Register', 'invalid organisation')
      end

      CharityOrganisation.new(
        item['OrganisationId'],
        item['Name'].to_s,
        item.fetch('CharityRegistrationNumber', '').to_s,
        item.fetch('RegistrationStatus', '').to_s,
        item['DateRegistered'],
        item['DeregistrationDate'],
        item['WebSiteURL'],
        item['EMailAddress1'],
        item['Telephone1'],
        item['PostalAddressCity'],
        item['NZBNNumber'],
        item['CharitablePurpose'],
        item['ModifiedOn']
      )
    end
    CharitiesSearchResult.new(count, organisations)
  end

  def search_charities_register(query)
    escaped = query.gsub("'", "''")
    filter = URI.encode_www_form_component("substringof('#{escaped}',Name)")
    url = 'https://www.odata.charities.govt.nz/Organisations' \
          "?$filter=#{filter}&$top=20&$inlinecount=allpages"
    parse_charities_register(get_json(url, 'Accept' => 'application/json'))
  end

  # --- Electricity Authority -----------------------------------------------

  def parse_electricity_authority_datasets(payload)
    source = 'Electricity Authority datasets'
    root = REXML::Document.new(payload).root
    unless root&.name == 'EnumerationResults'
      raise NzSourceParseError.new(source, 'invalid container listing XML')
    end

    blobs = root.elements.find { |element| element.name == 'Blobs' }
    blob_nodes = blobs ? blobs.elements.select { |element| element.name == 'Blob' } : []
    objects = blob_nodes.map do |blob|
      properties = blob.elements.find { |element| element.name == 'Properties' }
      unless properties
        raise NzSourceParseError.new(source,
                                     'invalid Properties in container listing')
      end

      length = begin
        Integer(electricity_child_text(properties, 'Content-Length'))
      rescue ArgumentError
        raise NzSourceParseError.new(source, 'invalid Content-Length in container listing')
      end
      if length.negative?
        raise NzSourceParseError.new(source,
                                     'invalid Content-Length in container listing')
      end

      ElectricityAuthorityDatasetObject.new(
        electricity_child_text(blob, 'Name'),
        electricity_child_text(blob, 'Url'),
        electricity_child_text(properties, 'Last-Modified'),
        electricity_child_text(properties, 'Etag'),
        length,
        electricity_child_text(properties, 'Content-Type')
      )
    end
    ElectricityAuthorityDatasetListing.new(
      root.attributes['ContainerName'].to_s,
      objects,
      electricity_child_text(root, 'NextMarker')
    )
  rescue REXML::ParseException
    raise NzSourceParseError.new(source, 'invalid container listing XML')
  end

  def fetch_electricity_authority_datasets
    parse_electricity_authority_datasets(
      get_text(
        'https://emidatasets.blob.core.windows.net/publicdata?restype=container&comp=list'
      )
    )
  end

  def electricity_child_text(element, name)
    child = element.elements.find { |item| item.name == name }
    child ? (child.text || '') : ''
  end

  # --- Environment Canterbury ----------------------------------------------

  ECAN_TOTAL_PATTERN = /Showing\s+(\d+)\s*-\s*(\d+)\s+of\s+(\d+)/
  ECAN_ROLLUP_PATTERN = Regexp.new(
    '<div class="rollup"><div class="rollup-inner(?:-alt)?">([\s\S]*?)</div></div>'
  )
  ECAN_METHOD_LINK_PATTERN = %r{href="/Catalogue/Method\?MethodId=(\d+)">([^<]+)</a>}
  ECAN_FORMAT_PATTERN = %r{class="format [^"]*">([^<]+)</div>}
  ECAN_DESCRIPTION_PATTERN = %r{class="description">([\s\S]*?)</div>}
  ECAN_KEYWORDS_PATTERN = %r{class="keywords">([\s\S]*?)</div>}
  ECAN_COPYRIGHT_PATTERN = Regexp.new(
    '<li\\b[^>]*\\bclass\\s*=\\s*["\'][^"\']*\\bcopyright\\b[^"\']*["\'][^>]*>' \
    '([\\s\\S]*?)</li>', Regexp::IGNORECASE
  )

  def ecan_clean(value)
    text = value.to_s.gsub(/<[^>]*>/, ' ')
    {
      '&amp;' => '&', '&lt;' => '<', '&gt;' => '>', '&quot;' => '"',
      '&#0?39;' => "'", '&apos;' => "'", '&nbsp;' => ' '
    }.each { |entity, replacement| text = text.gsub(Regexp.new(entity), replacement) }
    text.gsub(/\s+/, ' ').strip
  end

  def ecan_div_inner_html(html, id)
    opening = /<div\b[^>]*\bid\s*=\s*["']#{Regexp.escape(id)}["'][^>]*>/i.match(html)
    return '' unless opening

    start = opening.end(0)
    depth = 1
    position = start
    tag_pattern = %r{<div\b[^>]*>|</div>}i
    while (match = tag_pattern.match(html, position))
      if match[0].downcase.start_with?('</div')
        depth -= 1
        return html[start...match.begin(0)] if depth.zero?
      else
        depth += 1
      end
      position = match.end(0)
    end
    ''
  end

  def ecan_attributes(tag)
    attributes = {}
    pattern = %r{([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?}
    tag.scan(pattern) do |name, double, single, bare|
      key = name.downcase
      next if ['', 'a'].include?(key)

      attributes[key] = double || single || bare || ''
    end
    attributes
  end

  def ecan_license_url(block)
    block.scan(/<a\b[^>]*>/i) do |tag|
      attributes = ecan_attributes(tag)
      return attributes['href'] if attributes.fetch('rel', '').split.include?('license') &&
                                   !attributes.fetch('href', '').empty?
    end
    ''
  end

  def parse_ecan_catalogue_page(payload)
    source = 'Environment Canterbury open data'
    raise NzSourceParseError.new(source, 'expected an HTML string') unless payload.is_a?(String)

    match = ECAN_TOTAL_PATTERN.match(payload)
    raise NzSourceParseError.new(source, 'payload is not a catalogue results page') unless match

    first, last, total = match.captures.map(&:to_i)
    page_size = total.zero? ? 0 : last - first + 1
    page = page_size.zero? ? 1 : ((first - 1) / page_size) + 1
    last_page = page_size.zero? ? 0 : (total.to_f / page_size).ceil
    datasets = ecan_datasets(payload)
    if total.positive? && datasets.empty?
      raise NzSourceParseError.new(source, 'result count was positive but no datasets were found')
    end

    creative_commons = ecan_div_inner_html(payload, 'CreativeCommons')
    copyright = ECAN_COPYRIGHT_PATTERN.match(payload)
    license_url = ecan_license_url(creative_commons).strip
    license_url = "https:#{license_url}" if license_url.start_with?('//')
    EcanCataloguePage.new(
      page, page_size, total, last_page, license_url,
      ecan_clean(creative_commons).gsub(/\s+([.,])/, '\1'),
      copyright ? ecan_clean(copyright[1]) : '', datasets
    )
  end

  def ecan_datasets(payload)
    payload.scan(ECAN_ROLLUP_PATTERN).filter_map do |(block)|
      link = ECAN_METHOD_LINK_PATTERN.match(block)
      next unless link

      description = ECAN_DESCRIPTION_PATTERN.match(block)
      keywords = ECAN_KEYWORDS_PATTERN.match(block)
      EcanDataset.new(
        link[1].to_i,
        ecan_clean(link[2]),
        ecan_clean(description ? description[1] : ''),
        ecan_clean(keywords ? keywords[1] : '').split(',').map(&:strip).reject(&:empty?),
        block.scan(ECAN_FORMAT_PATTERN).flatten.map { |item| ecan_clean(item) },
        "https://data.ecan.govt.nz/Catalogue/Method?MethodId=#{link[1].to_i}"
      )
    end
  end

  def fetch_ecan_catalogue_page(page)
    parse_ecan_catalogue_page(get_text("https://data.ecan.govt.nz/Catalogue/Search?page=#{page}"))
  end

  def parse_ecan_dataset_rows(payload)
    data = payload.is_a?(Hash) ? payload['data'] : nil
    rows = data.is_a?(Hash) ? data['item'] : nil
    valid = rows.is_a?(Array) && rows.all? do |row|
      row.is_a?(Hash) && row.values.all? do |value|
        value.nil? || value.is_a?(String) || value.is_a?(Numeric)
      end
    end
    return rows if valid

    raise NzSourceParseError.new(
      'Environment Canterbury open data',
      'payload is not a dataset row list; the dataset may need parameters or be retired'
    )
  end

  def fetch_ecan_dataset_rows(method_id)
    parse_ecan_dataset_rows(get_json("https://data.ecan.govt.nz/data/#{method_id}/JSON"))
  end

  # --- GeoNet felt rapid ---------------------------------------------------

  def parse_geonet_felt_rapid(payload)
    unless payload.is_a?(Hash) && payload['type'] == 'FeatureCollection' &&
           payload['features'].is_a?(Array)
      raise NzSourceParseError.new('GeoNet felt rapid', 'invalid GeoJSON payload')
    end

    points = payload['features'].map do |feature|
      properties = feature['properties']
      coordinates = feature.dig('geometry', 'coordinates')
      unless properties.is_a?(Hash) && coordinates.is_a?(Array) && coordinates.length >= 2
        raise NzSourceParseError.new('GeoNet felt rapid', 'invalid feature')
      end

      GeoNetFeltRapidPoint.new(
        properties['mmi'].to_i, properties['count'].to_i, coordinates[1].to_f, coordinates[0].to_f
      )
    end
    by_mmi = payload['count_mmi']
    unless by_mmi.is_a?(Hash)
      by_mmi = points.each_with_object({}) do |point, totals|
        totals[point.mmi.to_s] = totals.fetch(point.mmi.to_s, 0) + point.count
      end
    end
    count = payload['count'].is_a?(Numeric) ? payload['count'].to_i : points.sum(&:count)
    GeoNetFeltRapidResult.new(count, by_mmi, points)
  end

  def fetch_geonet_felt_rapid
    parse_geonet_felt_rapid(get_json('https://api.geonet.org.nz/intensity?type=reported'))
  end

  # --- Adapters ------------------------------------------------------------

  charities_adapter = Adapter.new(
    'charities-register', 'Charities Register (DIA)', 'none',
    'Search New Zealand registered charities by name through the open OData API.',
    ->(_api_key) { search_charities_register('red cross') },
    ->(payload) { parse_charities_register(payload) },
    lambda {
      parse_charities_register(read_fixture_json('charities-register-red-cross-2026-11-16.json'))
    },
    SourceLicense.new('Creative Commons Attribution 3.0 New Zealand',
                      'https://creativecommons.org/licenses/by/3.0/nz/',
                      'Charities Register Open Data (DIA)')
  )

  electricity_adapter = Adapter.new(
    'electricity-authority', 'Electricity Authority downloadable datasets', 'none',
    'First page of the public Electricity Authority dataset container listing.',
    ->(_api_key) { fetch_electricity_authority_datasets },
    ->(payload) { parse_electricity_authority_datasets(payload.to_s) },
    lambda {
      parse_electricity_authority_datasets(
        read_fixture_text('electricity-authority-datasets-2026-11-08.xml')
      )
    }
  )

  ecan_adapter = Adapter.new(
    'environment-canterbury-open-data', 'Environment Canterbury open data', 'none',
    'Catalogue of Environment Canterbury environmental monitoring datasets for Canterbury.',
    ->(_api_key) { fetch_ecan_catalogue_page(1) },
    ->(payload) { parse_ecan_catalogue_page(payload) },
    lambda {
      parse_ecan_catalogue_page(
        read_fixture_text('environment-canterbury-open-data-catalogue-2026-11-18.html')
      )
    }
  )

  geonet_felt_adapter = Adapter.new(
    'geonet-felt-rapid', 'GeoNet felt rapid reports', 'none',
    'Reported shaking locations and Modified Mercalli intensity totals.',
    ->(_api_key) { fetch_geonet_felt_rapid },
    ->(payload) { parse_geonet_felt_rapid(payload) },
    -> { parse_geonet_felt_rapid(read_fixture_json('geonet-felt-rapid-2026-11-16.json')) },
    SourceLicense.new('Creative Commons Attribution 3.0 New Zealand',
                      'https://creativecommons.org/licenses/by/3.0/nz/',
                      'GeoNet, a collaboration between NHC Toka Tū Ake and ' \
                      'Earth Sciences New Zealand')
  )

  port_adapters.push(
    geonet_felt_adapter, charities_adapter, ecan_adapter, electricity_adapter
  )
end
