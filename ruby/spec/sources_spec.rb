# frozen_string_literal: true

require_relative 'spec_helper'
require 'socket'

describe Nzdata do
  describe 'registry' do
    it 'matches the TypeScript registry id list in order' do
      ids = Nzdata::NZ_DATA_SOURCES.map(&:id)
      _(ids).must_equal %w[
        geonet geonet-felt-rapid data-govt-nz data-govt-datastore ade-search infoshare
        digitalnz nz-gazette trademe nzor linz arcgis auckland-museum lawa
        charities-register mbie-open-data mfe lris lris-basemaps niwa-rec
        stats-nz-geographic whanganui-geospatial christchurch-open-data
        auckland-transport-open-data nzta nzta-open-data canterbury-maps
        wellington-city-open-data environment-canterbury-open-data
        electricity-authority ev-roam nzpam-geodata
      ]
    end

    it 'gives every source a name, auth, and description' do
      Nzdata::NZ_DATA_SOURCES.each do |source|
        _(source.name).wont_be_empty
        _(%w[none key account]).must_include source.auth
        _(source.description).wont_be_empty
      end
    end

    it 'finds a source by id and misses unknown ids' do
      _(Nzdata.get_nz_data_source('linz')).wont_be_nil
      _(Nzdata.get_nz_data_source('lawa')).wont_be_nil
      _(Nzdata.get_nz_data_source('nzpam-geodata')).wont_be_nil
      _(Nzdata.get_nz_data_source('not-a-source')).must_be_nil
    end

    it 'exposes source-wide licences for GeoNet and NZOR' do
      geonet = Nzdata.get_nz_data_source('geonet')
      nzor = Nzdata.get_nz_data_source('nzor')

      _(geonet.license.title).must_equal 'Creative Commons Attribution 3.0 New Zealand'
      _(geonet.license.url).must_equal 'https://creativecommons.org/licenses/by/3.0/nz/'
      _(geonet.license.attribution).must_equal 'GeoNet, a collaboration between NHC Toka Tū Ake and Earth Sciences New Zealand'
      _(nzor.license.title).must_equal 'Creative Commons Attribution-NonCommercial-ShareAlike 3.0 New Zealand'
      _(nzor.license.url).must_equal 'https://creativecommons.org/licenses/by-nc-sa/3.0/nz/'
      _(nzor.license.attribution).must_equal 'NZOR, the New Zealand Organisms Register'
    end

    it 'freezes source-wide licences' do
      license = Nzdata.get_nz_data_source('geonet').license

      _(license.frozen?).must_equal true
      _(-> { license.title = 'changed' }).must_raise FrozenError
      _(license.title.frozen?).must_equal true
      _(license.url.frozen?).must_equal true
      _(license.attribution.frozen?).must_equal true
      _(-> { license.title << ' changed' }).must_raise FrozenError
    end

    it 'rejects blank licence fields' do
      cases = [
        ['  ', 'https://example.com', 'Attribution'],
        ['Title', '  ', 'Attribution'],
        ['Title', 'https://example.com', '  ']
      ]

      cases.each do |title, url, attribution|
        _(-> { Nzdata::SourceLicense.new(title, url, attribution) }).must_raise ArgumentError
      end
    end

    it 'rejects a licence URL that is not absolute HTTP(S)' do
      [
        'not-a-url',
        '/relative',
        'ftp://example.com/licence',
        'http://',
        'http://?x',
        'http://:80',
        'http://@',
        'https://example.com:bad',
        'https://example.com:99999'
      ].each do |url|
        _(-> { Nzdata::SourceLicense.new('Title', url, 'Attribution') }).must_raise ArgumentError
      end
    end

    it 'trims padded licence fields' do
      license = Nzdata::SourceLicense.new(
        '  Creative Commons Attribution 3.0 New Zealand  ',
        '  https://creativecommons.org/licenses/by/3.0/nz/  ',
        '  GeoNet  '
      )

      _(license.title).must_equal 'Creative Commons Attribution 3.0 New Zealand'
      _(license.url).must_equal 'https://creativecommons.org/licenses/by/3.0/nz/'
      _(license.attribution).must_equal 'GeoNet'
      _(license.frozen?).must_equal true
    end

    it 'loads a fixture for every adapter' do
      Nzdata::NZ_DATA_SOURCES.each do |source|
        _(source.load_fixture.call).wont_be_nil
        _(source.parse.respond_to?(:call)).must_equal true
        _(source.fetch_live.respond_to?(:call)).must_equal true
      end
    end
  end

  describe 'parsers' do
    it 'parses the ADE search fixture' do
      result = Nzdata.parse_ade_search_results(Nzdata.read_fixture_json('ade-search-earnings.json'))
      _(result.num_found).must_equal 12
      _(result.dataflows.first.dataflow_id).must_equal 'LEED_AP1_002'
      _(result.dataflows.first.dimensions).must_include 'Region'
    end

    it 'rejects a bad ADE search payload' do
      _(-> { Nzdata.parse_ade_search_results('nope') }).must_raise Nzdata::NzSourceParseError
    end

    it 'parses the data.govt.nz fixture' do
      result = Nzdata.parse_data_govt_nz_datasets(Nzdata.read_fixture_json('data-govt-nz-search-sheep.json'))
      _(result.count).must_equal 31
      _(result.datasets.length).must_equal 5
      _(result.datasets.first.license_id).must_equal 'CC-BY-4.0'
      _(result.datasets.first.license_title).must_equal 'Creative Commons Attribution 4.0 International'
      _(result.datasets[2].license_id).must_equal 'CC-BY-NZ-3.0'
      _(result.datasets[1].author).must_equal 'Ministry for the Environment'
      _(result.datasets[1].organization).must_equal 'Ministry for the Environment'
    end

    it 'rejects a bad data.govt.nz payload' do
      _(-> { Nzdata.parse_data_govt_nz_datasets('result' => 'nope') }).must_raise Nzdata::NzSourceParseError
    end

    it 'parses the datastore fixture' do
      result = Nzdata.parse_data_govt_datastore_rows(Nzdata.read_fixture_json('data-govt-datastore-msd-benefits.json'))
      _(result.total).must_equal 16_250
      _(result.records.length).must_equal 60
    end

    it 'parses the DigitalNZ fixture' do
      records = Nzdata.parse_digital_nz_records(Nzdata.read_fixture_json('digitalnz-search-sheep.json'))
      _(records.length).must_equal 2
      _(records.first.title).wont_be_empty
      _(records.first.rights).must_equal ''
      _(records.first.copyright).must_equal ['All rights reserved']
      _(records.first.publisher).must_equal []
      _(records.first.creator).must_equal []
      _(records.first.contributor).must_equal ['Sheep Heaven']
      _(records.first.usage).must_equal ['All rights reserved']
      _(records[1].creator).must_equal ['sheep123']
      _(records[1].contributor).must_equal []
    end

    it 'rejects non-string CKAN licence fields' do
      payload = {
        'success' => true,
        'result' => {
          'count' => 1,
          'results' => [
            {
              'name' => 'dataset',
              'title' => 'Dataset',
              'metadata_modified' => '2026-11-07',
              'license_id' => 123
            }
          ]
        }
      }
      _(-> { Nzdata.parse_data_govt_nz_datasets(payload) }).must_raise Nzdata::NzSourceParseError
    end

    it 'rejects non-string DigitalNZ rights metadata' do
      payload = {
        'search' => {
          'results' => [
            {
              'id' => 1,
              'title' => 'Record',
              'rights_url' => 'https://example.com/rights'
            }
          ]
        }
      }
      _(-> { Nzdata.parse_digital_nz_records(payload) }).must_raise Nzdata::NzSourceParseError
    end

    it 'rejects non-string DigitalNZ copyright entries' do
      payload = {
        'search' => {
          'results' => [
            {
              'id' => 1,
              'title' => 'Record',
              'copyright' => [1]
            }
          ]
        }
      }
      _(-> { Nzdata.parse_digital_nz_records(payload) }).must_raise Nzdata::NzSourceParseError
    end

    it 'falls back to publisher for DigitalNZ attribution' do
      payload = {
        'search' => {
          'results' => [
            {
              'id' => 1,
              'title' => 'Record',
              'display_content_partner' => '',
              'content_partner' => [],
              'publisher' => ['Publisher X']
            }
          ]
        }
      }
      records = Nzdata.parse_digital_nz_records(payload)
      _(records.first.content_partner).must_equal 'Publisher X'
      _(records.first.publisher).must_equal ['Publisher X']
    end

    it 'parses the DigitalNZ media fixture with preview URLs' do
      records = Nzdata.parse_digital_nz_records(
        Nzdata.read_fixture_json('digitalnz-media-images-kiwi-20260827.json')
      )
      _(records.first.categories).must_equal ['Images']
      _(records.first.thumbnail_url).wont_be_empty
      _(records.first.rights).must_equal 'CC BY 4.0'
      _(records.first.rights_url).must_equal ['https://creativecommons.org/licenses/by/4.0/']
      _(records.first.copyright).must_equal ['Some rights reserved']
      _(records.first.creator).must_equal []
      _(records.first.contributor).must_equal []
      _(records.first.usage).must_equal ['Share', 'Modify', 'Use commercially']
    end

    it 'maps every media type to a DigitalNZ category' do
      _(Nzdata::DIGITAL_NZ_CATEGORY_FILTERS['images']).must_equal 'Images'
      _(Nzdata::DIGITAL_NZ_CATEGORY_FILTERS['newspapers']).must_equal 'Newspapers'
      _(Nzdata::DIGITAL_NZ_CATEGORY_FILTERS['literature']).must_equal 'Books'
      _(Nzdata::DIGITAL_NZ_CATEGORY_FILTERS['artwork']).must_equal 'Images'
    end

    it 'rejects an unknown media type' do
      error = -> { Nzdata.search_digital_nz_media('kiwi', 'paintings') }
      _(error).must_raise ArgumentError
    end

    it 'builds the category filter for a media search' do
      captured = []
      fixture = Nzdata.read_fixture_json('digitalnz-media-newspapers-kiwi-20260827.json')
      Nzdata.stub(:get_json, ->(url) { captured << url; fixture }) do
        records = Nzdata.search_digital_nz_media('kiwi', 'newspapers')
        _(records.first.categories).must_equal ['Newspapers']
      end
      _(captured.first).must_include 'and%5Bcategory%5D%5B%5D=Newspapers'
    end

    it 'parses and summarizes the GeoNet fixture' do
      quakes = Nzdata.parse_geonet_quakes(Nzdata.read_fixture_json('geonet-quakes-mmi3.json'))
      _(quakes.length).must_equal 100
      summary = Nzdata.summarize_geonet_quakes(quakes)
      _(summary.total).must_equal 100
      _(summary.strongest).wont_be_nil
      _(summary.shallowest).wont_be_nil
      _(summary.by_magnitude_band.values.sum).must_equal 100
    end

    it 'rejects a bad GeoNet payload' do
      _(-> { Nzdata.parse_geonet_quakes('type' => 'FeatureCollection', 'features' => 'nope') })
        .must_raise Nzdata::NzSourceParseError
    end

    it 'parses the LINZ fixture' do
      layers = Nzdata.parse_linz_layers(Nzdata.read_fixture_json('linz-layer-search.json'))
      _(layers.length).must_equal 15
      _(layers.first.id).must_equal 50_804
      _(layers.first.title).must_equal 'NZ Property Titles'
    end

    it 'rejects a bad LINZ payload' do
      _(-> { Nzdata.parse_linz_layers('id' => 1) }).must_raise Nzdata::NzSourceParseError
    end

    it 'parses the NZOR fixture' do
      result = Nzdata.parse_nzor_names(Nzdata.read_fixture_text('nzor-names-kiwi.xml'))
      _(result.total).must_equal 170_151
      _(result.names.length).must_be :>, 0
    end

    it 'rejects a bad NZOR payload' do
      _(-> { Nzdata.parse_nzor_names('<Response></Response>') }).must_raise Nzdata::NzSourceParseError
    end

    it 'parses the Trade Me fixture' do
      tree = Nzdata.parse_trademe_categories(Nzdata.read_fixture_json('trademe-categories.json'))
      _(tree.name).must_equal 'Root'
      _(tree.subcategories.length).must_equal 3
    end

    it 'rejects a bad Trade Me payload' do
      _(-> { Nzdata.parse_trademe_categories('nope') }).must_raise Nzdata::NzSourceParseError
    end
  end

  describe 'get_json' do
    it 'rejects invalid JSON with a source parse error' do
      Nzdata.stub(:get_text, 'not json') do
        _(-> { Nzdata.search_ade_tables('earnings') }).must_raise Nzdata::NzSourceParseError
      end
    end
  end

  describe 'probes' do
    it 'reports success and failure' do
      ok_adapter = Nzdata::Adapter.new('ok', 'OK', 'none', '', ->(_k) { { 'value' => 1 } }, ->(p) { p }, -> { {} })
      ok_probe = Nzdata.probe_nz_data_source(ok_adapter)
      _(ok_probe.ok).must_equal true
      _(ok_probe.status).must_equal 'ok'

      bad_adapter = Nzdata::Adapter.new('bad', 'Bad', 'none', '', ->(_k) { raise 'down' }, ->(p) { p }, -> { {} })
      bad_probe = Nzdata.probe_nz_data_source(bad_adapter)
      _(bad_probe.ok).must_equal false
      _(bad_probe.status).must_include 'down'
    end

    it 'passes per-source keys to fetch_live' do
      seen = {}
      adapters = %w[a b].map do |id|
        Nzdata::Adapter.new(
          id, id, 'none', '',
          ->(api_key) { seen[id] = api_key; {} },
          ->(p) { p }, -> { {} }
        )
      end
      adapters.each { |adapter| Nzdata.probe_nz_data_source(adapter, { 'a' => 'k1', 'b' => 'k2' }[adapter.id]) }
      _(seen).must_equal('a' => 'k1', 'b' => 'k2')
    end
  end

  describe 'http_get' do
    def with_http_server(handler)
      server = TCPServer.new('127.0.0.1', 0)
      port = server.addr[1]
      requests = []
      thread = Thread.new do
        loop do
          socket = server.accept
          request = +''
          while (line = socket.gets)
            request << line
            break if line == "\r\n"
          end
          requests << request
          status, headers, body = handler.call(request)
          socket.write("HTTP/1.1 #{status}\r\n")
          headers.each { |name, value| socket.write("#{name}: #{value}\r\n") }
          socket.write("content-length: #{body.bytesize}\r\nconnection: close\r\n\r\n#{body}")
          socket.close
        end
      rescue IOError, Errno::EBADF
        nil
      end
      yield "http://127.0.0.1:#{port}", requests
    ensure
      server&.close
      thread&.kill
    end

    it 'sends the default user agent' do
      with_http_server(->(_request) { [200, {}, '{}'] }) do |base_url, requests|
        status, body = Nzdata.http_get("#{base_url}/data")
        _(status).must_equal 200
        _(body).must_equal '{}'
        _(requests.first.downcase).must_include 'user-agent: nz-open-data-connectors (language=ruby)'
      end
    end

    it 'follows a redirect to the final response' do
      handler = lambda do |request|
        if request.start_with?('GET /start')
          [302, { 'location' => '/final' }, '']
        else
          [200, {}, 'done']
        end
      end
      with_http_server(handler) do |base_url, requests|
        _(Nzdata.get_text("#{base_url}/start")).must_equal 'done'
        _(requests.length).must_equal 2
        _(requests.last).must_include 'GET /final'
      end
    end

    it 'wraps a network failure in NzSourceApiError' do
      server = TCPServer.new('127.0.0.1', 0)
      port = server.addr[1]
      server.close
      _(-> { Nzdata.http_get("http://127.0.0.1:#{port}/data") })
        .must_raise Nzdata::NzSourceApiError
    end

    it 'drops credentials when a redirect changes origin' do
      headers = Nzdata.redirect_headers(
        {
          'user-agent' => 'nz-open-data-connectors',
          'Ocp-Apim-Subscription-Key' => 'secret',
          'X-Api-Key' => 'key',
          'X-Auth-Key' => 'auth-key'
        },
        'https://api.example/start',
        'https://other.example/final'
      )
      _(headers).must_equal('user-agent' => 'nz-open-data-connectors')
    end

    it 'keeps credentials when a redirect stays on the same origin' do
      headers = Nzdata.redirect_headers(
        { 'Ocp-Apim-Subscription-Key' => 'secret' },
        'https://api.example/start',
        'https://api.example/final'
      )
      _(headers).must_equal('Ocp-Apim-Subscription-Key' => 'secret')
    end
  end
end

describe 'port gap adapters' do
  def json(name)
    Nzdata.read_fixture_json(name)
  end

  def text(name)
    Nzdata.read_fixture_text(name)
  end

  it 'parses the GeoNet felt rapid fixture' do
    result = Nzdata.parse_geonet_felt_rapid(json('geonet-felt-rapid-2026-11-16.json'))
    _(result.count).must_equal 4
    _(result.by_mmi).must_equal('4' => 1, '3' => 3)
    _(result.points.first.latitude).must_be_close_to(-43.525085, 0.000001)
    _(result.points.first.longitude).must_be_close_to(172.578735, 0.000001)
  end

  it 'parses the Infoshare fixture' do
    result = Nzdata.parse_infoshare_search_results(text('infoshare-search-employment-2026-11-06.html'))
    _(result.query).must_equal 'employment'
    _(result.total_results).must_equal 180
    _(result.tables.length).must_equal 20
    _(result.tables.first.title).must_include 'Filled Jobs'
    _(result.tables.first.table_path).must_equal 'Work income and spending\\Quarterly Employment Survey - QEM'
  end

  it 'parses the Gazette fixture through DigitalNZ' do
    notices = Nzdata.parse_digital_nz_records(json('nz-gazette-2026-11-16.json'))
    _(notices.length).must_equal 20
    _(notices.first.title).must_include 'SEASONS SHIPPING LIMITED'
  end

  it 'parses the ArcGIS Hub fixtures' do
    datasets = Nzdata.parse_arcgis_hub_datasets(
      json('arcgis-hub-data-aucklandcouncil.opendata.arcgis.com-datasets-parks-2026-08-25.json')
    )
    park = datasets.find { |item| item.title == 'Park Extents' }
    _(park.source).must_equal 'Auckland Council'
    _(park.license).must_equal 'CC-BY-4.0'
    collections = Nzdata.parse_arcgis_hub_collections(
      json('arcgis-hub-data-aucklandcouncil.opendata.arcgis.com-collections-2026-08-25.json')
    )
    _(collections.length).must_be :>, 0
  end

  it 'parses the Auckland Museum fixture' do
    result = Nzdata.parse_auckland_museum_records(json('auckland-museum-ice-axe-2026-11-16.json'))
    _(result.total).must_equal 10_000
    _(result.records.length).must_equal 20
    _(result.records.first.title).must_equal 'axe, ice'
    _(result.records.first.contributors).must_equal ['Simond, Claudius', 'Simond Chamonix']
    _(result.records.first.primary_representation).must_equal 'http://api.aucklandmuseum.com/id/media/v/232518'
  end

  it 'parses the LAWA fixture' do
    sites = Nzdata.parse_lawa_river_quality_sites(json('lawa-river-quality-sites-2026-08-25.json'))
    _(sites.length).must_be :>, 1000
    _(sites.first.id).must_equal 7787
    _(sites.first.name).must_equal 'Awanui at FNDC'
    _(sites.none? { |site| site.code == 'NORTHLAND' }).must_equal true
  end

  it 'parses the Charities Register fixture' do
    result = Nzdata.parse_charities_register(json('charities-register-red-cross-2026-11-16.json'))
    _(result.count).must_equal 3
    _(result.organisations.first.organisation_id).must_equal 39_075
    _(result.organisations.first.city).must_equal 'Wellington'
    stratford = result.organisations.find { |item| item.name == 'Stratford Red Cross' }
    _(stratford.registration_date).must_equal '2008-06-30T00:00:00Z'
  end

  it 'parses the MBIE fixture' do
    result = Nzdata.parse_mbie_open_data_datasets(json('mbie-open-data-2026-11-07.json'))
    _(result.count).must_equal 34
    _(result.datasets.first.license_id).must_equal 'CC-BY-4.0'
    _(result.datasets.first.resources.length).must_equal 3
    _(result.datasets.first.resources.first.format).must_equal 'CSV'
  end

  it 'parses the LRIS and MfE layer fixtures' do
    lris = Nzdata.parse_lris_layers(json('lris-layer-search-soil-2026-08-25.json'))
    mfe = Nzdata.parse_mfe_layers(json('mfe-layer-search-water-2026-08-25.json'))
    _(lris.first.id).must_equal 123_148
    _(lris.first.public_access).must_equal 'download'
    _(mfe.first.id).must_equal 117_733
    _(mfe.first.public_access).must_equal 'download'
  end

  it 'parses the WMS fixtures' do
    lris = Nzdata.parse_lris_basemaps(text('lris-basemaps-wms-2026-11-08.xml'))
    niwa = Nzdata.parse_niwa_rec_capabilities(text('niwa-rec-wms-2026-11-08.xml'))
    _(lris.version).must_equal '1.3.0'
    _(lris.layers.length).must_equal 12
    _(lris.layers.first.name).must_equal 'ext_basemap'
    _(lris.layers.first.geographic_bounds.west).must_be_close_to 164.843, 0.001
    _(niwa.layers.first.name).must_equal 'rivers'
    _(niwa.layers.first.crs).must_equal ['EPSG:3857', 'CRS:84']
  end

  it 'parses the Stats NZ Geographic fixture' do
    layers = Nzdata.parse_stats_nz_geographic_layers(
      json('stats-nz-geographic-meshblock-2026-11-08.json')
    )
    _(layers.length).must_equal 100
    _(layers.first.id).must_equal 122_741
    _(layers.first.title).must_equal 'General Electorates 2025'
    _(layers.first.featured_at).must_be_nil
  end

  it 'parses the Whanganui fixture' do
    result = Nzdata.parse_whanganui_geonode_datasets(json('whanganui-geonode-datasets-2026-11-08.json'))
    _(result.total).must_equal 257
    _(result.datasets.length).must_equal 100
    _(result.datasets.first.key).must_equal '686'
    _(result.datasets.first.extent.srid).must_equal 'EPSG:4326'
    missing = result.datasets.find { |item| item.name == 'catchment_managment_areas' }
    _(missing.license_identifier).must_equal ''
  end

  it 'parses the DCAT catalogue fixtures' do
    auckland = Nzdata.parse_auckland_transport_open_data_catalogue(
      json('auckland-transport-open-data-2026-11-08.json')
    )
    canterbury = Nzdata.parse_canterbury_maps_catalogue(json('canterbury-maps-2026-11-08.json'))
    christchurch = Nzdata.parse_christchurch_open_data_catalogue(
      json('christchurch-open-data-2026-11-08.json')
    )
    nzta = Nzdata.parse_nzta_open_data_catalogue(json('nzta-open-data-2026-10-05.json'))
    wellington = Nzdata.parse_wellington_city_open_data_catalogue(
      json('wellington-city-open-data-2026-11-08.json')
    )
    _(auckland.count).must_equal 45
    _(canterbury.count).must_equal 480
    _(canterbury.datasets.first.contact_email).must_equal 'info@canterburymaps.govt.nz'
    _(christchurch.count).must_equal 478
    _(nzta.count).must_equal 36
    _(nzta.datasets.first.title).must_equal 'EV Roam charging stations'
    _(wellington.count).must_equal 481
    _(wellington.datasets.first.themes).must_equal ['geospatial']
  end

  it 'parses the Waka Kotahi hotspot fixture' do
    hotspots = Nzdata.parse_nzta_holiday_hotspots(json('nzta-holiday-hotspots-2026-08-25.json'))
    _(hotspots.length).must_be :>, 50
    _(hotspots.first.holiday_name).must_include 'Waitangi'
    _(hotspots.first.region_title).must_equal 'Auckland'
  end

  it 'parses the Environment Canterbury fixtures' do
    page = Nzdata.parse_ecan_catalogue_page(
      text('environment-canterbury-open-data-catalogue-2026-11-18.html')
    )
    _(page.total).must_equal 60
    _(page.datasets.length).must_equal 10
    _(page.datasets.first.method_id).must_equal 171
    _(page.datasets.first.formats).must_equal %w[CSV XML JSON JSONP]
    _(page.license_url).must_equal 'https://creativecommons.org/licenses/by/4.0/'
    rows = Nzdata.parse_ecan_dataset_rows(
      json('environment-canterbury-open-data-air-quality-sites-2026-11-18.json')
    )
    _(rows.length).must_equal 18
    _(rows.first['SiteName']).must_equal 'Ashburton'
  end

  it 'parses the Electricity Authority fixture' do
    result = Nzdata.parse_electricity_authority_datasets(
      text('electricity-authority-datasets-2026-11-08.xml')
    )
    _(result.container).must_equal 'https://emidatasets.blob.core.windows.net/publicdata'
    _(result.objects.length).must_equal 3941
    _(result.objects.first.name).must_equal 'Datasets'
    _(result.objects.find { |item| item.name.end_with?('.csv') }.content_length).must_equal 72_963
  end

  it 'parses the EV Roam fixture' do
    result = Nzdata.parse_ev_roam_charging_stations(json('ev-roam-charging-stations-2026-11-16.json'))
    _(result.count).must_equal 639
    _(result.stations.first.object_id_value).must_equal 745_524
    _(result.stations.first.date_first_operational).must_equal '2021-03-25T00:00:00.000Z'
    _(result.stations.first.latitude).must_be_close_to(-36.964886, 0.00001)
  end

  it 'parses the NZPAM fixture' do
    result = Nzdata.parse_nzpam_geodata_services(json('nzpam-geodata-services-2026-11-08.json'))
    _(result.current_version).must_equal '11.5'
    _(result.services.length).must_equal 13
    _(result.services.first.type).must_equal 'MapServer'
  end

  it 'rejects wrong payload shapes' do
    _(-> { Nzdata.parse_geonet_felt_rapid('features' => []) }).must_raise Nzdata::NzSourceParseError
    _(-> { Nzdata.parse_ecan_catalogue_page('<html>not found</html>') }).must_raise Nzdata::NzSourceParseError
    _(-> { Nzdata.parse_charities_register('results' => []) }).must_raise Nzdata::NzSourceParseError
    _(-> { Nzdata.parse_ecan_dataset_rows('data' => { 'item' => [{ 'Msg' => {} }] }) }).must_raise Nzdata::NzSourceParseError
  end
end
