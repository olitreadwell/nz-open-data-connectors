# frozen_string_literal: true

require_relative 'port_support'
require_relative 'port_sources_hub'
require_relative 'port_sources_data'
require_relative 'port_sources_live'
require_relative 'port_sources_geo'
require_relative 'port_sources_transport'

module Nzdata
  NZ_DATA_SOURCES = [
    base_source('geonet'),
    port_adapters.find { |source| source.id == 'geonet-felt-rapid' },
    base_source('data-govt-nz'),
    base_source('data-govt-datastore'),
    base_source('ade-search'),
    port_adapters.find { |source| source.id == 'infoshare' },
    base_source('digitalnz'),
    port_adapters.find { |source| source.id == 'nz-gazette' },
    base_source('trademe'),
    base_source('nzor'),
    base_source('linz'),
    port_adapters.find { |source| source.id == 'arcgis' },
    port_adapters.find { |source| source.id == 'auckland-museum' },
    port_adapters.find { |source| source.id == 'lawa' },
    port_adapters.find { |source| source.id == 'charities-register' },
    port_adapters.find { |source| source.id == 'mbie-open-data' },
    port_adapters.find { |source| source.id == 'mfe' },
    port_adapters.find { |source| source.id == 'lris' },
    port_adapters.find { |source| source.id == 'lris-basemaps' },
    port_adapters.find { |source| source.id == 'niwa-rec' },
    port_adapters.find { |source| source.id == 'stats-nz-geographic' },
    port_adapters.find { |source| source.id == 'whanganui-geospatial' },
    port_adapters.find { |source| source.id == 'christchurch-open-data' },
    port_adapters.find { |source| source.id == 'auckland-transport-open-data' },
    port_adapters.find { |source| source.id == 'nzta' },
    port_adapters.find { |source| source.id == 'nzta-open-data' },
    port_adapters.find { |source| source.id == 'canterbury-maps' },
    port_adapters.find { |source| source.id == 'wellington-city-open-data' },
    port_adapters.find { |source| source.id == 'environment-canterbury-open-data' },
    port_adapters.find { |source| source.id == 'electricity-authority' },
    port_adapters.find { |source| source.id == 'ev-roam' },
    port_adapters.find { |source| source.id == 'nzpam-geodata' }
  ].freeze
end
