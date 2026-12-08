# frozen_string_literal: true

require 'time'

module Nzdata
  module_function

  # --- EV Roam -------------------------------------------------------------

  def ev_roam_seconds(value)
    return nil unless value.is_a?(Numeric)

    millis = value.to_i % 1000
    "#{Time.at(value / 1000.0).utc.strftime('%Y-%m-%dT%H:%M:%S')}.#{format('%03d', millis)}Z"
  end

  def ev_roam_true?(value)
    value.to_s.downcase == 'true'
  end

  def parse_ev_roam_charging_stations(payload)
    unless payload.is_a?(Hash) && payload['features'].is_a?(Array)
      raise NzSourceParseError.new('EV Roam', 'invalid feature service response')
    end

    stations = payload['features'].map { |feature| ev_roam_station(feature) }
    EvRoamResult.new(stations.length, stations)
  end

  def ev_roam_station(feature)
    attributes = feature['attributes']
    unless attributes.is_a?(Hash) && attributes['OBJECTID'].is_a?(Integer)
      raise NzSourceParseError.new('EV Roam', 'invalid feature')
    end

    geometry = feature['geometry'].is_a?(Hash) ? feature['geometry'] : {}
    latitude = ev_roam_coordinate(attributes, geometry, 'y')
    longitude = ev_roam_coordinate(attributes, geometry, 'x')
    EvRoamChargingStation.new(
      attributes['OBJECTID'], attributes.fetch('name', '').to_s,
      attributes.fetch('operator', '').to_s, attributes.fetch('owner', '').to_s,
      attributes.fetch('address', '').to_s,
      ev_roam_true?(attributes.fetch('is24Hours', '')),
      attributes['carParkCount'].is_a?(Integer) ? attributes['carParkCount'] : nil,
      ev_roam_true?(attributes.fetch('hasCarparkCost', '')),
      attributes.fetch('maxTimeLimit', '').to_s,
      ev_roam_true?(attributes.fetch('hasTouristAttraction', '')),
      latitude,
      longitude,
      attributes.fetch('currentType', '').to_s,
      ev_roam_seconds(attributes['dateFirstOperational']),
      attributes['numberOfConnectors'].is_a?(Integer) ? attributes['numberOfConnectors'] : nil,
      attributes.fetch('connectorsList', '').to_s,
      ev_roam_true?(attributes.fetch('hasChargingCost', ''))
    )
  end

  def ev_roam_coordinate(attributes, geometry, axis)
    value = geometry[axis]
    value = attributes[axis == 'y' ? 'latitude' : 'longitude'] unless value.is_a?(Numeric)
    value.is_a?(Numeric) ? value.to_f : 0.0
  end

  def fetch_ev_roam_charging_stations
    url = 'https://services.arcgis.com/CXBb7LAjgIIdcsPt/arcgis/rest/services/' \
          'EV_Roam_charging_stations/FeatureServer/0/query' \
          '?where=1%3D1&outFields=*&returnGeometry=true&outSR=4326&f=json'
    parse_ev_roam_charging_stations(get_json(url))
  end

  # --- Waka Kotahi holiday hotspots ---------------------------------------

  def parse_nzta_holiday_hotspots(payload)
    source = 'Waka Kotahi'
    raise NzSourceParseError.new(source, 'invalid hotspot map') unless payload.is_a?(Hash)

    hotspots = []
    payload.each_value do |collection|
      unless collection.is_a?(Hash) && collection['type'] == 'FeatureCollection' &&
             collection['features'].is_a?(Array)
        raise NzSourceParseError.new(source, 'invalid holiday collection')
      end

      collection['features'].each do |feature|
        properties = feature['properties']
        coordinates = feature.dig('geometry', 'coordinates')
        unless properties.is_a?(Hash) && coordinates.is_a?(Array) && coordinates.length >= 2
          raise NzSourceParseError.new(source, 'invalid hotspot')
        end

        hotspots << NztaHolidayHotspot.new(
          properties['holidayName'].to_s, properties['RegionTitle'].to_s,
          properties['Title'].to_s, coordinates[1].to_f, coordinates[0].to_f
        )
      end
    end
    hotspots
  end

  def fetch_nzta_holiday_hotspots
    parse_nzta_holiday_hotspots(
      get_json('https://www.journeys.nzta.govt.nz/api/hotspots', 'Accept' => 'application/json')
    )
  end

  # --- Adapters ------------------------------------------------------------

  nzta_adapter = Adapter.new(
    'nzta', 'Waka Kotahi holiday hotspots', 'none',
    'Predicted busy holiday journey hotspots from the NZTA journeys API.',
    ->(_api_key) { fetch_nzta_holiday_hotspots },
    ->(payload) { parse_nzta_holiday_hotspots(payload) },
    -> { parse_nzta_holiday_hotspots(read_fixture_json('nzta-holiday-hotspots-2026-08-25.json')) }
  )

  ev_roam_adapter = Adapter.new(
    'ev-roam', 'EV Roam charging stations (NZTA)', 'none',
    'Public electric vehicle charging station locations and connector details.',
    ->(_api_key) { fetch_ev_roam_charging_stations },
    ->(payload) { parse_ev_roam_charging_stations(payload) },
    lambda {
      parse_ev_roam_charging_stations(
        read_fixture_json('ev-roam-charging-stations-2026-11-16.json')
      )
    },
    SourceLicense.new('Creative Commons Attribution 4.0 International',
                      'https://creativecommons.org/licenses/by/4.0/',
                      'Waka Kotahi NZ Transport Agency')
  )

  port_adapters.push(nzta_adapter, ev_roam_adapter)
end
