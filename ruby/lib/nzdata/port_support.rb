# frozen_string_literal: true

require 'rexml/document'
require 'uri'

module Nzdata
  module_function

  DcatDistribution = Struct.new(:title, :format, :media_type, :access_url)
  DcatDataset = Struct.new(:identifier, :title, :description, :landing_page, :keywords,
                           :issued, :modified, :publisher, :contact_name, :contact_email,
                           :license, :themes, :spatial, :distributions)
  DcatCatalogue = Struct.new(:count, :datasets)
  ArcgisHubCollection = Struct.new(:id, :title, :item_type, :description)
  ArcgisHubDataset = Struct.new(:id, :title, :snippet, :type, :url, :owner, :source, :tags,
                                :modified, :created, :num_views, :access, :license_info,
                                :access_information, :license)
  ArcgisHubResult = Struct.new(:kind, :collections, :datasets)
  WmsGeographicBounds = Struct.new(:west, :east, :south, :north)
  WmsLayer = Struct.new(:name, :title, :abstract, :queryable, :crs, :geographic_bounds)
  WmsCapabilities = Struct.new(:version, :service_title, :service_abstract, :fees,
                               :access_constraints, :contact_organization, :layers)
  LayerRecord = Struct.new(:id, :title, :url, :public_access)
  AucklandMuseumRecord = Struct.new(:id, :title, :description, :type, :departments,
                                    :identifiers, :copyright, :copyright_statements,
                                    :contributors, :primary_representation, :last_modified)
  AucklandMuseumSearchResult = Struct.new(:total, :records)
  CharityOrganisation = Struct.new(:organisation_id, :name, :registration_number, :status,
                                   :registration_date, :deregistration_date, :website, :email,
                                   :phone, :city, :nzbn, :charitable_purpose, :last_modified)
  CharitiesSearchResult = Struct.new(:count, :organisations)
  ElectricityAuthorityDatasetObject = Struct.new(:name, :url, :last_modified, :etag,
                                                 :content_length, :content_type)
  ElectricityAuthorityDatasetListing = Struct.new(:container, :objects, :next_marker)
  EcanDataset = Struct.new(:method_id, :title, :description, :keywords, :formats, :url)
  EcanCataloguePage = Struct.new(:page, :page_size, :total, :last_page, :license_url,
                                 :license_text, :copyright_notice, :datasets)
  EvRoamChargingStation = Struct.new(:object_id_value, :name, :operator, :owner, :address,
                                     :is_24_hours, :car_park_count, :has_car_park_cost,
                                     :max_time_limit, :has_tourist_attraction, :latitude,
                                     :longitude, :current_type, :date_first_operational,
                                     :number_of_connectors, :connectors_list, :has_charging_cost)
  EvRoamResult = Struct.new(:count, :stations)
  GeoNetFeltRapidPoint = Struct.new(:mmi, :count, :latitude, :longitude)
  GeoNetFeltRapidResult = Struct.new(:count, :by_mmi, :points)
  InfoshareTable = Struct.new(:title, :table_path, :last_updated)
  InfoshareSearchResult = Struct.new(:query, :total_results, :tables)
  LawaRiverQualitySite = Struct.new(:id, :name, :latitude, :longitude, :url, :code,
                                    :is_active, :has_scientific_data, :has_ecology_data)
  MbieOpenDataResource = Struct.new(:name, :format, :url, :size)
  MbieOpenDataDataset = Struct.new(:name, :title, :notes, :metadata_modified, :url, :author,
                                   :organization, :license_id, :license_title, :license_url,
                                   :rights, :resources)
  MbieOpenDataSearchResult = Struct.new(:count, :datasets)
  NzpamGeodataService = Struct.new(:name, :type)
  NzpamGeodataCatalogue = Struct.new(:current_version, :folders, :services)
  NztaHolidayHotspot = Struct.new(:holiday_name, :region_title, :title, :latitude, :longitude)
  StatsNzGeographicLayer = Struct.new(:id, :title, :url, :type, :first_published_at,
                                      :published_at, :featured_at, :services_url,
                                      :public_access, :capabilities, :permissions)
  WhanganuiGeoNodeExtent = Struct.new(:coords, :srid)
  WhanganuiGeoNodeDataset = Struct.new(:key, :name, :title, :abstract, :subtype, :date,
                                       :last_updated, :detail_url, :download_url, :workspace,
                                       :license_identifier, :extent, :owner_username, :owner_email)
  WhanganuiGeoNodeResult = Struct.new(:total, :page, :page_size, :datasets)

  # --- DCAT 1.1 catalogues -------------------------------------------------

  def normalize_dcat_themes(theme)
    return theme.empty? ? [] : [theme] if theme.is_a?(String)
    return theme.select { |name| name.is_a?(String) && !name.empty? } if theme.is_a?(Array)

    []
  end

  def parse_dcat_catalogue(payload, source)
    unless payload.is_a?(Hash) && payload['@type'] == 'dcat:Catalog'
      raise NzSourceParseError.new(source, 'invalid DCAT catalogue')
    end

    rows = payload['dataset']
    raise NzSourceParseError.new(source, 'missing DCAT dataset list') unless rows.is_a?(Array)

    DcatCatalogue.new(rows.length, rows.map { |dataset| dcat_dataset(dataset, source) })
  end

  def dcat_dataset(dataset, source)
    unless dataset.is_a?(Hash) && dataset['@type'] == 'dcat:Dataset'
      raise NzSourceParseError.new(source, 'invalid DCAT dataset')
    end

    contact = dataset['contactPoint'].is_a?(Hash) ? dataset['contactPoint'] : {}
    publisher = dataset['publisher'].is_a?(Hash) ? dataset['publisher'] : {}
    DcatDataset.new(
      dataset['identifier'].to_s,
      dataset['title'].to_s,
      dataset.fetch('description', '').to_s,
      dataset.fetch('landingPage', '').to_s,
      dataset.fetch('keyword', []),
      dataset.fetch('issued', '').to_s,
      dataset.fetch('modified', '').to_s,
      publisher.fetch('name', '').to_s,
      contact.fetch('fn', '').to_s,
      contact.fetch('hasEmail', '').to_s.sub(/\Amailto:/i, ''),
      dataset.fetch('license', '').to_s,
      normalize_dcat_themes(dataset.fetch('theme', '')),
      dataset.fetch('spatial', '').to_s,
      dataset.fetch('distribution', []).map { |item| dcat_distribution(item) }
    )
  end

  def dcat_distribution(distribution)
    DcatDistribution.new(
      distribution['title'].to_s,
      distribution['format'].to_s,
      distribution['mediaType'].to_s,
      distribution['accessURL'].to_s
    )
  end

  def fetch_dcat_catalogue(source, url)
    parse_dcat_catalogue(get_json(url), source)
  end

  # --- ArcGIS Hub ----------------------------------------------------------

  def normalize_arcgis_hub_host(host)
    trimmed = host.strip.sub(%r{/+\z}, '')
    trimmed.match?(%r{\Ahttps?://}i) ? trimmed : "https://#{trimmed}"
  end

  def parse_arcgis_hub_collections(payload)
    unless payload.is_a?(Hash) && payload['collections'].is_a?(Array)
      raise NzSourceParseError.new('ArcGIS Hub', 'invalid collections payload')
    end

    payload['collections'].map do |collection|
      ArcgisHubCollection.new(
        collection['id'].to_s,
        collection['title'].to_s,
        collection.fetch('itemType', '').to_s,
        collection.fetch('description', '').to_s
      )
    end
  end

  def parse_arcgis_hub_datasets(payload)
    unless payload.is_a?(Hash) && payload['features'].is_a?(Array)
      raise NzSourceParseError.new('ArcGIS Hub', 'invalid dataset payload')
    end

    payload['features'].map do |feature|
      props = feature['properties']
      raise NzSourceParseError.new('ArcGIS Hub', 'invalid dataset payload') unless props.is_a?(Hash)

      ArcgisHubDataset.new(
        feature['id'].to_s,
        props['title'].to_s,
        props.fetch('snippet', '').to_s,
        props['type'].to_s,
        props.fetch('url', '').to_s,
        props.fetch('owner', '').to_s,
        props.fetch('source', '').to_s,
        props.fetch('tags', []),
        props.fetch('modified', 0).to_f,
        props.fetch('created', 0).to_f,
        props.fetch('numViews', 0).to_f,
        props.fetch('access', '').to_s,
        props.fetch('licenseInfo', '').to_s,
        props.fetch('accessInformation', '').to_s,
        props.fetch('license', '').to_s
      )
    end
  end

  def parse_arcgis_hub_result(payload)
    if payload.is_a?(Hash) && payload.key?('collections')
      return ArcgisHubResult.new('collections', parse_arcgis_hub_collections(payload), [])
    end

    ArcgisHubResult.new('datasets', [], parse_arcgis_hub_datasets(payload))
  end

  def fetch_arcgis_hub_collections(host = nil, query = nil)
    base = normalize_arcgis_hub_host(host || 'https://data-aucklandcouncil.opendata.arcgis.com')
    if query.nil?
      return ArcgisHubResult.new(
        'collections',
        parse_arcgis_hub_collections(get_json("#{base}/api/search/v1/collections")),
        []
      )
    end
    encoded = URI.encode_www_form_component(query)
    url = "#{base}/api/search/v1/collections/dataset/items?q=#{encoded}"
    ArcgisHubResult.new('datasets', [], parse_arcgis_hub_datasets(get_json(url)))
  end

  # --- WMS capabilities ----------------------------------------------------

  def wms_child(element, name)
    element&.elements&.find { |child| child.name == name }
  end

  def wms_children(element, name)
    element ? element.elements.select { |child| child.name == name } : []
  end

  def wms_text(element, name)
    child = wms_child(element, name)
    child ? (child.text || '') : ''
  end

  def wms_number(element, field, source)
    Float((element&.text || '').strip)
  rescue ArgumentError, TypeError
    raise NzSourceParseError.new(source, "invalid #{field} in WMS capabilities")
  end

  def parse_wms_capabilities(payload, source)
    root = wms_root(payload, source)
    version = wms_version(root, source)
    service = wms_child(root, 'Service')
    capability = wms_child(root, 'Capability')
    raise NzSourceParseError.new(source, 'missing WMS Service element') unless service
    raise NzSourceParseError.new(source, 'missing WMS Capability element') unless capability

    root_layer = wms_child(capability, 'Layer')
    raise NzSourceParseError.new(source, 'missing WMS Capability/Layer element') unless root_layer

    contact = wms_child(service, 'ContactInformation')
    contact_primary = wms_child(contact, 'ContactPersonPrimary')
    layers = []
    wms_visit_layer(root_layer, layers, source)
    WmsCapabilities.new(
      version,
      wms_text(service, 'Title'),
      wms_text(service, 'Abstract'),
      wms_text(service, 'Fees'),
      wms_text(service, 'AccessConstraints'),
      wms_text(contact_primary, 'ContactOrganization'),
      layers
    )
  rescue REXML::ParseException
    raise NzSourceParseError.new(source, 'invalid WMS capabilities XML')
  end

  def wms_root(payload, source)
    root = REXML::Document.new(payload).root
    unless root&.name == 'WMS_Capabilities'
      raise NzSourceParseError.new(source, 'missing WMS_Capabilities root element')
    end

    root
  end

  def wms_version(root, source)
    version = root.attributes['version'].to_s
    return version if version == '1.3.0'

    raise NzSourceParseError.new(source, "unsupported WMS version \"#{version}\"")
  end

  def wms_visit_layer(layer, layers, source)
    name = wms_text(layer, 'Name')
    layers << wms_layer(layer, source) unless name.empty?
    wms_children(layer, 'Layer').each { |nested| wms_visit_layer(nested, layers, source) }
  end

  def wms_layer(layer, source)
    WmsLayer.new(
      wms_text(layer, 'Name'),
      wms_text(layer, 'Title'),
      wms_text(layer, 'Abstract'),
      layer.attributes['queryable'] == '1',
      wms_children(layer, 'CRS').map { |item| (item.text || '').strip }.reject(&:empty?),
      wms_bounds(layer, source)
    )
  end

  def wms_bounds(layer, source)
    element = wms_child(layer, 'EX_GeographicBoundingBox')
    return nil unless element

    WmsGeographicBounds.new(
      wms_number(wms_child(element, 'westBoundLongitude'), 'westBoundLongitude', source),
      wms_number(wms_child(element, 'eastBoundLongitude'), 'eastBoundLongitude', source),
      wms_number(wms_child(element, 'southBoundLatitude'), 'southBoundLatitude', source),
      wms_number(wms_child(element, 'northBoundLatitude'), 'northBoundLatitude', source)
    )
  end

  # --- Simple layer searches -----------------------------------------------

  def parse_layer_search(payload, source)
    unless payload.is_a?(Array)
      raise NzSourceParseError.new(source, 'invalid layer search response')
    end

    payload.map do |layer|
      unless layer.is_a?(Hash) && layer['id'].is_a?(Integer)
        raise NzSourceParseError.new(source, 'invalid layer search response')
      end

      LayerRecord.new(
        layer['id'],
        layer['title'].to_s,
        layer['url'].to_s,
        layer.fetch('public_access', '').to_s
      )
    end
  end

  def search_layers(source, base_url, query)
    parse_layer_search(get_json("#{base_url}?search=#{URI.encode_www_form_component(query)}"),
                       source)
  end
end
