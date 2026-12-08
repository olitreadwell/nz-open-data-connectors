# frozen_string_literal: true

require 'uri'

module Nzdata
  module_function

  # --- Auckland Museum -----------------------------------------------------

  def parse_auckland_museum_records(payload)
    unless payload.is_a?(Hash) && payload['hits'].is_a?(Hash)
      raise NzSourceParseError.new('Auckland Museum', 'invalid search response')
    end

    hits = payload['hits']
    total = hits['total']
    total = total['value'] if total.is_a?(Hash)
    raise NzSourceParseError.new('Auckland Museum', 'invalid total') unless total.is_a?(Integer)

    rows = hits['hits']
    unless rows.is_a?(Array)
      raise NzSourceParseError.new('Auckland Museum', 'invalid search response')
    end

    AucklandMuseumSearchResult.new(total, rows.map { |hit| auckland_museum_record(hit) })
  end

  def auckland_museum_record(hit)
    item = hit.is_a?(Hash) ? hit['_source'] : nil
    raise NzSourceParseError.new('Auckland Museum', 'invalid search hit') unless item.is_a?(Hash)

    titles = item.dig('appellation', 'Primary Title')
    title = (titles.is_a?(Array) && titles.first) || Array(item['dc_title']).first.to_s
    contributors = Array(item['dc_contributor']).grep(String)
    copyrights = Array(item['copyright']).grep(String)
    modified = Array(item['lastModifiedOn']).grep(String)
    AucklandMuseumRecord.new(
      hit['_id'].to_s,
      title.to_s,
      Array(item['dc_description']).first.to_s,
      item.fetch('type', '').to_s,
      Array(item['department']).grep(String),
      Array(item['dc_identifier']).grep(String),
      copyrights.first.to_s,
      copyrights,
      contributors,
      item['primaryRepresentation'],
      modified.first
    )
  end

  def fetch_auckland_museum_records(query, size = 20)
    url = 'https://api.aucklandmuseum.com/search/collectionsonline/_search' \
          "?q=#{URI.encode_www_form_component(query)}&size=#{size}"
    parse_auckland_museum_records(get_json(url, 'Accept' => 'application/json'))
  end

  # --- DCAT catalogue wrappers ---------------------------------------------

  def parse_auckland_transport_open_data_catalogue(payload)
    parse_dcat_catalogue(payload, 'Auckland Transport open data')
  end

  def fetch_auckland_transport_open_data_catalogue
    fetch_dcat_catalogue(
      'Auckland Transport open data',
      'https://data-atgis.opendata.arcgis.com/api/feed/dcat-us/1.1.json'
    )
  end

  def parse_canterbury_maps_catalogue(payload)
    parse_dcat_catalogue(payload, 'Canterbury Maps')
  end

  def fetch_canterbury_maps_catalogue
    fetch_dcat_catalogue(
      'Canterbury Maps',
      'https://opendata.canterburymaps.govt.nz/api/feed/dcat-us/1.1.json'
    )
  end

  def parse_christchurch_open_data_catalogue(payload)
    parse_dcat_catalogue(payload, 'Christchurch open data')
  end

  def fetch_christchurch_open_data_catalogue
    fetch_dcat_catalogue(
      'Christchurch open data',
      'https://opendata-christchurchcity.hub.arcgis.com/api/feed/dcat-us/1.1.json'
    )
  end

  def parse_nzta_open_data_catalogue(payload)
    parse_dcat_catalogue(payload, 'NZTA open data')
  end

  def fetch_nzta_open_data_catalogue
    fetch_dcat_catalogue(
      'NZTA open data',
      'https://opendata-nzta.opendata.arcgis.com/api/feed/dcat-us/1.1.json'
    )
  end

  def parse_wellington_city_open_data_catalogue(payload)
    parse_dcat_catalogue(payload, 'Wellington City open data')
  end

  def fetch_wellington_city_open_data_catalogue
    fetch_dcat_catalogue(
      'Wellington City open data',
      'https://data-wcc.opendata.arcgis.com/api/feed/dcat-us/1.1.json'
    )
  end

  # --- Adapters ------------------------------------------------------------

  auckland_museum_adapter = Adapter.new(
    'auckland-museum',
    'Auckland Museum',
    'none',
    'Search Auckland Museum collections online records and linked media.',
    ->(_api_key) { fetch_auckland_museum_records('ice axe edmund hillary', 20) },
    ->(payload) { parse_auckland_museum_records(payload) },
    lambda {
      parse_auckland_museum_records(read_fixture_json('auckland-museum-ice-axe-2026-11-16.json'))
    }
  )

  arcgis_hub_adapter = Adapter.new(
    'arcgis',
    'ArcGIS Hub open data',
    'none',
    'Searches NZ open data published on ArcGIS Hub (Auckland Council, WCC, Canterbury, NZTA).',
    ->(_api_key) { fetch_arcgis_hub_collections },
    ->(payload) { parse_arcgis_hub_result(payload) },
    lambda {
      ArcgisHubResult.new(
        'datasets',
        [],
        parse_arcgis_hub_datasets(
          read_fixture_json(
            'arcgis-hub-data-aucklandcouncil.opendata.arcgis.com-datasets-parks-2026-08-25.json'
          )
        )
      )
    }
  )

  auckland_transport_adapter = Adapter.new(
    'auckland-transport-open-data',
    'Auckland Transport open data',
    'none',
    'DCAT 1.1 catalogue of Auckland Transport open GIS datasets.',
    ->(_api_key) { fetch_auckland_transport_open_data_catalogue },
    ->(payload) { parse_auckland_transport_open_data_catalogue(payload) },
    lambda {
      parse_auckland_transport_open_data_catalogue(
        read_fixture_json('auckland-transport-open-data-2026-11-08.json')
      )
    }
  )

  canterbury_maps_adapter = Adapter.new(
    'canterbury-maps',
    'Canterbury Maps open data',
    'none',
    'DCAT 1.1 catalogue of Environment Canterbury and partner geospatial datasets.',
    ->(_api_key) { fetch_canterbury_maps_catalogue },
    ->(payload) { parse_canterbury_maps_catalogue(payload) },
    -> { parse_canterbury_maps_catalogue(read_fixture_json('canterbury-maps-2026-11-08.json')) }
  )

  christchurch_adapter = Adapter.new(
    'christchurch-open-data',
    'Christchurch City open data',
    'none',
    'DCAT 1.1 catalogue of Christchurch City Council open datasets.',
    ->(_api_key) { fetch_christchurch_open_data_catalogue },
    ->(payload) { parse_christchurch_open_data_catalogue(payload) },
    lambda {
      parse_christchurch_open_data_catalogue(
        read_fixture_json('christchurch-open-data-2026-11-08.json')
      )
    }
  )

  nzta_open_data_adapter = Adapter.new(
    'nzta-open-data',
    'Waka Kotahi open data hub',
    'none',
    'DCAT 1.1 catalogue of Waka Kotahi (NZTA) transport and road datasets.',
    ->(_api_key) { fetch_nzta_open_data_catalogue },
    ->(payload) { parse_nzta_open_data_catalogue(payload) },
    -> { parse_nzta_open_data_catalogue(read_fixture_json('nzta-open-data-2026-10-05.json')) }
  )

  wellington_adapter = Adapter.new(
    'wellington-city-open-data',
    'Wellington City open data',
    'none',
    'DCAT 1.1 catalogue of Wellington City Council geospatial datasets.',
    ->(_api_key) { fetch_wellington_city_open_data_catalogue },
    ->(payload) { parse_wellington_city_open_data_catalogue(payload) },
    lambda {
      parse_wellington_city_open_data_catalogue(
        read_fixture_json('wellington-city-open-data-2026-11-08.json')
      )
    }
  )

  port_adapters.push(
    arcgis_hub_adapter,
    auckland_museum_adapter,
    auckland_transport_adapter,
    canterbury_maps_adapter,
    christchurch_adapter,
    nzta_open_data_adapter,
    wellington_adapter
  )
end
