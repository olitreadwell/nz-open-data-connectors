# frozen_string_literal: true

module Nzdata
  module_function

  # --- Layer and WMS wrappers ----------------------------------------------

  def parse_lris_layers(payload)
    parse_layer_search(payload, 'LRIS')
  end

  def fetch_lris_layers
    search_layers('LRIS', 'https://lris.scinfo.org.nz/services/api/v1/layers', 'soil')
  end

  def parse_mfe_layers(payload)
    parse_layer_search(payload, 'MfE')
  end

  def fetch_mfe_layers
    search_layers('MfE', 'https://data.mfe.govt.nz/services/api/v1/layers', 'water')
  end

  def parse_lris_basemaps(payload)
    parse_wms_capabilities(payload.to_s, 'LRIS basemaps')
  end

  def fetch_lris_basemaps
    parse_lris_basemaps(
      get_text('https://maps.scinfo.org.nz/basemaps/wms?service=WMS&request=GetCapabilities')
    )
  end

  def parse_niwa_rec_capabilities(payload)
    parse_wms_capabilities(payload.to_s, 'NIWA REC')
  end

  def fetch_niwa_rec_capabilities
    parse_niwa_rec_capabilities(
      get_text('https://geoserver.niwa.co.nz/rec/wms?service=WMS&request=GetCapabilities')
    )
  end

  # --- Stats NZ Geographic Data Service ------------------------------------

  def parse_stats_nz_geographic_layers(payload)
    source = 'Stats NZ Geographic Data Service'
    unless payload.is_a?(Array)
      raise NzSourceParseError.new(source, 'invalid layer search response')
    end

    payload.map do |layer|
      unless layer.is_a?(Hash) && layer['id'].is_a?(Integer)
        raise NzSourceParseError.new(source, 'invalid layer')
      end

      StatsNzGeographicLayer.new(
        layer['id'], layer['title'].to_s, layer['url'].to_s, layer['type'].to_s,
        layer['first_published_at'].to_s, layer['published_at'].to_s, layer['featured_at'],
        layer['services'].to_s, layer['public_access'].to_s,
        Array(layer.fetch('user_capabilities', [])),
        Array(layer.fetch('user_permissions', []))
      )
    end
  end

  def fetch_stats_nz_geographic_layers
    parse_stats_nz_geographic_layers(
      get_json('https://datafinder.stats.govt.nz/services/api/v1/layers?search=meshblock')
    )
  end

  # --- Whanganui GeoNode ---------------------------------------------------

  def parse_whanganui_geonode_datasets(payload)
    source = 'Whanganui GeoNode'
    unless payload.is_a?(Hash) && payload['datasets'].is_a?(Array)
      raise NzSourceParseError.new(source, 'invalid dataset list')
    end

    datasets = payload['datasets'].map { |dataset| whanganui_dataset(dataset, source) }
    total = payload['total']
    page = payload['page']
    page_size = payload['page_size']
    unless [total, page, page_size].all?(Integer)
      raise NzSourceParseError.new(source, 'invalid paging fields')
    end

    WhanganuiGeoNodeResult.new(total, page, page_size, datasets)
  end

  def whanganui_dataset(dataset, source)
    license = dataset['license']
    extent = dataset['extent']
    owner = dataset['owner']
    unless extent.is_a?(Hash) && owner.is_a?(Hash)
      raise NzSourceParseError.new(source, 'invalid dataset')
    end

    WhanganuiGeoNodeDataset.new(
      dataset['pk'].to_s, dataset['name'].to_s, dataset['title'].to_s,
      dataset['abstract'].to_s, dataset['subtype'].to_s, dataset['date'].to_s,
      dataset['last_updated'].to_s, dataset['detail_url'].to_s, dataset['download_url'].to_s,
      dataset['workspace'].to_s,
      license.is_a?(Hash) ? license.fetch('identifier', '').to_s : '',
      WhanganuiGeoNodeExtent.new(Array(extent['coords']).map(&:to_f), extent['srid'].to_s),
      owner['username'].to_s, owner['email'].to_s
    )
  end

  def fetch_whanganui_geonode_datasets
    parse_whanganui_geonode_datasets(
      get_json('https://geonode.whanganui.govt.nz/api/v2/datasets/?page_size=100')
    )
  end

  # --- NZPAM Geodata Catalogue ---------------------------------------------

  def parse_nzpam_geodata_services(payload)
    source = 'NZPAM Geodata Catalogue'
    unless payload.is_a?(Hash) && payload['services'].is_a?(Array)
      raise NzSourceParseError.new(source, 'invalid services payload')
    end

    services = payload['services'].map do |service|
      raise NzSourceParseError.new(source, 'invalid service') unless service.is_a?(Hash)

      NzpamGeodataService.new(service['name'].to_s, service['type'].to_s)
    end
    NzpamGeodataCatalogue.new(
      payload['currentVersion'].to_s,
      Array(payload.fetch('folders', [])),
      services
    )
  end

  def fetch_nzpam_geodata_services
    parse_nzpam_geodata_services(
      get_json('https://gis.nzpam.govt.nz/server/rest/services/Public?f=pjson')
    )
  end

  # --- Adapters ------------------------------------------------------------

  lris_adapter = Adapter.new(
    'lris', 'LRIS (Landcare Research) catalogue', 'none',
    'Searches Landcare Research layers (soil, land cover, ecosystems).',
    ->(_api_key) { fetch_lris_layers },
    ->(payload) { parse_lris_layers(payload) },
    -> { parse_lris_layers(read_fixture_json('lris-layer-search-soil-2026-08-25.json')) }
  )

  mfe_adapter = Adapter.new(
    'mfe', 'MfE Data Service catalogue', 'none',
    'Searches Ministry for the Environment layers (water, land, climate).',
    ->(_api_key) { fetch_mfe_layers },
    ->(payload) { parse_mfe_layers(payload) },
    -> { parse_mfe_layers(read_fixture_json('mfe-layer-search-water-2026-08-25.json')) }
  )

  lris_basemaps_adapter = Adapter.new(
    'lris-basemaps', 'LRIS topographic basemaps', 'none',
    'Landcare Research topographic basemap layers and their WMS metadata.',
    ->(_api_key) { fetch_lris_basemaps },
    ->(payload) { parse_lris_basemaps(payload) },
    -> { parse_lris_basemaps(read_fixture_text('lris-basemaps-wms-2026-11-08.xml')) }
  )

  niwa_adapter = Adapter.new(
    'niwa-rec', 'NIWA River Environment Classification', 'none',
    'River Environment Classification (REC) layers and their WMS metadata.',
    ->(_api_key) { fetch_niwa_rec_capabilities },
    ->(payload) { parse_niwa_rec_capabilities(payload) },
    -> { parse_niwa_rec_capabilities(read_fixture_text('niwa-rec-wms-2026-11-08.xml')) }
  )

  stats_adapter = Adapter.new(
    'stats-nz-geographic', 'Stats NZ Geographic Data Service', 'none',
    'Searches Stats NZ geographic layers published on datafinder.',
    ->(_api_key) { fetch_stats_nz_geographic_layers },
    ->(payload) { parse_stats_nz_geographic_layers(payload) },
    lambda {
      parse_stats_nz_geographic_layers(
        read_fixture_json('stats-nz-geographic-meshblock-2026-11-08.json')
      )
    }
  )

  whanganui_adapter = Adapter.new(
    'whanganui-geospatial', 'Whanganui District Council GeoNode', 'none',
    'Whanganui District Council geospatial datasets and their licence metadata.',
    ->(_api_key) { fetch_whanganui_geonode_datasets },
    ->(payload) { parse_whanganui_geonode_datasets(payload) },
    lambda {
      parse_whanganui_geonode_datasets(
        read_fixture_json('whanganui-geonode-datasets-2026-11-08.json')
      )
    }
  )

  nzpam_adapter = Adapter.new(
    'nzpam-geodata', 'NZPAM Geodata Catalogue', 'none',
    'Public petroleum and minerals geospatial services from the NZPAM ArcGIS server.',
    ->(_api_key) { fetch_nzpam_geodata_services },
    ->(payload) { parse_nzpam_geodata_services(payload) },
    -> { parse_nzpam_geodata_services(read_fixture_json('nzpam-geodata-services-2026-11-08.json')) }
  )

  port_adapters.push(
    mfe_adapter, lris_adapter, lris_basemaps_adapter, niwa_adapter, stats_adapter,
    whanganui_adapter, nzpam_adapter
  )
end
