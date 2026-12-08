"""Unit tests for the NZ data source adapters. Fixtures only, no network."""

import json
from dataclasses import FrozenInstanceError
from importlib.resources import files

import pytest

import nzdata.port_sources as port
import nzdata.sources as sources
from nzdata import (
    NZ_DATA_SOURCES,
    get_nz_data_source,
    probe_nz_data_source,
)
from nzdata.errors import NzSourceParseError
from nzdata.sources import (
    DIGITAL_NZ_CATEGORY_FILTERS,
    DataGovtNzDataset,
    DataGovtNzSearchResult,
    NzDataAdapter,
    NzSourceLicense,
    parse_ade_search_results,
    parse_data_govt_datastore_rows,
    parse_data_govt_nz_datasets,
    parse_digital_nz_records,
    parse_geonet_quakes,
    parse_linz_layers,
    parse_nzor_names,
    parse_trademe_categories,
    search_ade_tables,
    search_all_data_govt_nz_datasets,
    search_data_govt_nz_datasets,
    search_digital_nz_media,
    summarize_geonet_quakes,
)


def read_fixture_json(filename):
    return json.loads(files("nzdata").joinpath("fixtures", filename).read_text())


def read_fixture_text(filename):
    return files("nzdata").joinpath("fixtures", filename).read_text()


TYPESCRIPT_ADAPTER_IDS = [
    "geonet",
    "geonet-felt-rapid",
    "data-govt-nz",
    "data-govt-datastore",
    "ade-search",
    "infoshare",
    "digitalnz",
    "nz-gazette",
    "trademe",
    "nzor",
    "linz",
    "arcgis",
    "auckland-museum",
    "lawa",
    "charities-register",
    "mbie-open-data",
    "mfe",
    "lris",
    "lris-basemaps",
    "niwa-rec",
    "stats-nz-geographic",
    "whanganui-geospatial",
    "christchurch-open-data",
    "auckland-transport-open-data",
    "nzta",
    "nzta-open-data",
    "canterbury-maps",
    "wellington-city-open-data",
    "environment-canterbury-open-data",
    "electricity-authority",
    "ev-roam",
    "nzpam-geodata",
]


def test_registry_matches_typescript_registry():
    ids = [source.id for source in NZ_DATA_SOURCES]
    assert ids == TYPESCRIPT_ADAPTER_IDS
    assert len(NZ_DATA_SOURCES) == len(TYPESCRIPT_ADAPTER_IDS)
    for source in NZ_DATA_SOURCES:
        assert source.name
        assert source.auth in ("none", "key", "account")
        assert source.description


def test_every_port_adapter_has_a_parser_and_loads_its_fixture():
    for source in NZ_DATA_SOURCES:
        fixture = source.load_fixture()
        assert fixture is not None, source.id
        assert callable(source.parse), source.id
        assert callable(source.fetch_live), source.id


def test_geonet_felt_rapid_fixture_parses():
    result = port.parse_geonet_felt_rapid(
        read_fixture_json("geonet-felt-rapid-2026-11-16.json")
    )
    assert result.count == 4
    assert result.by_mmi == {"4": 1, "3": 3}
    assert len(result.points) == 4
    assert result.points[0].latitude == pytest.approx(-43.525085)
    assert result.points[0].longitude == pytest.approx(172.578735)


def test_infoshare_fixture_parses():
    result = port.parse_infoshare_search_results(
        read_fixture_text("infoshare-search-employment-2026-11-06.html")
    )
    assert result.query == "employment"
    assert result.total_results == 180
    assert len(result.tables) == 20
    assert "Filled Jobs" in result.tables[0].title
    assert result.tables[0].table_path == (
        "Work income and spending\\Quarterly Employment Survey - QEM"
    )


def test_nz_gazette_fixture_parses_through_digitalnz():
    notices = port.parse_digital_nz_records(read_fixture_json("nz-gazette-2026-11-16.json"))
    assert len(notices) == 20
    assert "SEASONS SHIPPING LIMITED" in notices[0].title
    assert notices[0].display_date == "13 Nov 2026"


def test_arcgis_hub_fixtures_parse():
    datasets = port.parse_arcgis_hub_datasets(
        read_fixture_json(
            "arcgis-hub-data-aucklandcouncil.opendata.arcgis.com-"
            "datasets-parks-2026-08-25.json"
        )
    )
    park_extents = next(item for item in datasets if item.title == "Park Extents")
    assert park_extents.source == "Auckland Council"
    assert park_extents.access_information == "Auckland Council"
    assert park_extents.license == "CC-BY-4.0"
    collections = port.parse_arcgis_hub_collections(
        read_fixture_json(
            "arcgis-hub-data-aucklandcouncil.opendata.arcgis.com-"
            "collections-2026-08-25.json"
        )
    )
    assert collections
    assert collections[0].id and collections[0].title


def test_auckland_museum_fixture_parses():
    result = port.parse_auckland_museum_records(
        read_fixture_json("auckland-museum-ice-axe-2026-11-16.json")
    )
    first = result.records[0]
    assert result.total == 10000
    assert len(result.records) == 20
    assert first.title == "axe, ice"
    assert first.copyright == "© Auckland Museum CC BY"
    assert first.primary_representation == "http://api.aucklandmuseum.com/id/media/v/232518"
    assert first.contributors == ["Simond, Claudius", "Simond Chamonix"]


def test_lawa_fixture_parses():
    sites = port.parse_lawa_river_quality_sites(
        read_fixture_json("lawa-river-quality-sites-2026-08-25.json")
    )
    assert len(sites) > 1000
    assert sites[0].id == 7787
    assert sites[0].name == "Awanui at FNDC"
    assert sites[0].code == "NRC-00016"
    assert not [site for site in sites if site.code == "NORTHLAND"]


def test_charities_register_fixture_parses():
    result = port.parse_charities_register(
        read_fixture_json("charities-register-red-cross-2026-11-16.json")
    )
    assert result.count == 3
    assert result.organisations[0].organisation_id == 39075
    assert result.organisations[0].name == "New Zealand Red Cross Foundation"
    assert result.organisations[0].city == "Wellington"
    stratford = next(item for item in result.organisations if item.name == "Stratford Red Cross")
    assert stratford.status == "Deregistered"
    assert stratford.registration_date == "2008-06-30T00:00:00Z"


def test_mbie_open_data_fixture_parses():
    result = port.parse_mbie_open_data_datasets(read_fixture_json("mbie-open-data-2026-11-07.json"))
    assert result.count == 34
    first = result.datasets[0]
    assert first.title == "Weekly fuel stock updates"
    assert first.license_id == "CC-BY-4.0"
    assert first.organization == "Ministry of Business, Innovation and Employment"
    assert len(first.resources) == 3
    assert first.resources[0].format == "CSV"


def test_layer_search_fixtures_parse():
    lris = port.parse_lris_layers(
        read_fixture_json("lris-layer-search-soil-2026-08-25.json")
    )
    mfe = port.parse_mfe_layers(
        read_fixture_json("mfe-layer-search-water-2026-08-25.json")
    )
    assert lris[0].id == 123148
    assert "LCDB" in lris[0].title
    assert lris[0].public_access == "download"
    assert mfe[0].id == 117733
    assert "LUCAS" in mfe[0].title
    assert mfe[0].public_access == "download"


def test_wms_fixtures_parse():
    lris = port.parse_lris_basemaps(read_fixture_text("lris-basemaps-wms-2026-11-08.xml"))
    niwa = port.parse_niwa_rec_capabilities(read_fixture_text("niwa-rec-wms-2026-11-08.xml"))
    assert lris.version == "1.3.0"
    assert lris.service_title == "Landcare Research NZ Topographic Baselayer"
    assert lris.contact_organization == "Landcare Research New Zealand Limited"
    assert len(lris.layers) == 12
    assert lris.layers[0].name == "ext_basemap"
    assert lris.layers[0].geographic_bounds is not None
    assert lris.layers[0].geographic_bounds.west == pytest.approx(164.843)
    assert niwa.layers[0].name == "rivers"
    assert niwa.layers[0].queryable is True
    assert niwa.layers[0].crs == ["EPSG:3857", "CRS:84"]


def test_stats_nz_geographic_fixture_parses():
    layers = port.parse_stats_nz_geographic_layers(
        read_fixture_json("stats-nz-geographic-meshblock-2026-11-08.json")
    )
    assert len(layers) == 100
    assert layers[0].id == 122741
    assert layers[0].title == "General Electorates 2025"
    assert layers[0].public_access == "download"
    assert layers[0].featured_at is None
    assert layers[0].published_at.endswith("Z")


def test_whanganui_fixture_parses():
    result = port.parse_whanganui_geonode_datasets(
        read_fixture_json("whanganui-geonode-datasets-2026-11-08.json")
    )
    assert result.total == 257
    assert result.page_size == 100
    assert len(result.datasets) == 100
    first = result.datasets[0]
    assert first.key == "686"
    assert first.name == "address"
    assert first.license_identifier == "not_specified"
    assert first.extent.srid == "EPSG:4326"
    missing_licence = next(
        item for item in result.datasets if item.name == "catchment_managment_areas"
    )
    assert missing_licence.license_identifier == ""


def test_dcat_catalogues_parse():
    auckland = port.parse_auckland_transport_open_data_catalogue(
        read_fixture_json("auckland-transport-open-data-2026-11-08.json")
    )
    canterbury = port.parse_canterbury_maps_catalogue(
        read_fixture_json("canterbury-maps-2026-11-08.json")
    )
    christchurch = port.parse_christchurch_open_data_catalogue(
        read_fixture_json("christchurch-open-data-2026-11-08.json")
    )
    nzta = port.parse_nzta_open_data_catalogue(
        read_fixture_json("nzta-open-data-2026-10-05.json")
    )
    wellington = port.parse_wellington_city_open_data_catalogue(
        read_fixture_json("wellington-city-open-data-2026-11-08.json")
    )
    assert auckland.count == 45
    assert next(item for item in auckland.datasets if item.title == "ParkingService").publisher == (
        "Auckland Transport"
    )
    assert canterbury.count == 480
    assert canterbury.datasets[0].publisher == "Canterbury Regional Council"
    assert canterbury.datasets[0].contact_email == "info@canterburymaps.govt.nz"
    assert canterbury.datasets[0].distributions[1].format == "ArcGIS GeoServices REST API"
    assert christchurch.count == 478
    assert nzta.count == 36
    assert nzta.datasets[0].title == "EV Roam charging stations"
    assert nzta.datasets[0].keywords == ["EV"]
    assert wellington.count == 481
    assert wellington.datasets[0].title == "Heritage Trees"
    assert wellington.datasets[0].themes == ["geospatial"]


def test_nzta_hotspots_fixture_parses():
    hotspots = port.parse_nzta_holiday_hotspots(
        read_fixture_json("nzta-holiday-hotspots-2026-08-25.json")
    )
    assert len(hotspots) > 50
    assert "Waitangi" in hotspots[0].holiday_name
    assert hotspots[0].region_title == "Auckland"
    assert hotspots[0].latitude < 0
    assert hotspots[0].longitude > 0


def test_ecan_fixtures_parse():
    page = port.parse_ecan_catalogue_page(
        read_fixture_text("environment-canterbury-open-data-catalogue-2026-11-18.html")
    )
    assert (page.page, page.page_size, page.total, page.last_page) == (1, 10, 60, 6)
    assert len(page.datasets) == 10
    assert page.datasets[0].method_id == 171
    assert page.datasets[0].formats == ["CSV", "XML", "JSON", "JSONP"]
    assert page.datasets[0].keywords == ["Air", "Air Quality", "Data Pipeline"]
    assert page.license_url == "https://creativecommons.org/licenses/by/4.0/"
    assert page.copyright_notice == "Environment Canterbury © 2026"
    rows = port.parse_ecan_dataset_rows(
        read_fixture_json("environment-canterbury-open-data-air-quality-sites-2026-11-18.json")
    )
    assert len(rows) == 18
    assert rows[0]["SiteName"] == "Ashburton"


def test_electricity_authority_fixture_parses():
    result = port.parse_electricity_authority_datasets(
        read_fixture_text("electricity-authority-datasets-2026-11-08.xml")
    )
    assert result.container == "https://emidatasets.blob.core.windows.net/publicdata"
    assert len(result.objects) == 3941
    assert result.next_marker.startswith("2!256!")
    assert result.objects[0].name == "Datasets"
    assert result.objects[0].content_length == 0
    csv = next(item for item in result.objects if item.name.endswith(".csv"))
    assert csv.content_length == 72963


def test_ev_roam_fixture_parses():
    result = port.parse_ev_roam_charging_stations(
        read_fixture_json("ev-roam-charging-stations-2026-11-16.json")
    )
    assert result.count == 639
    first = result.stations[0]
    assert first.object_id == 745524
    assert first.name == "Ormiston Town Centre"
    assert first.is_24_hours is True
    assert first.car_park_count == 14
    assert first.date_first_operational == "2021-03-25T00:00:00.000Z"
    assert first.latitude == pytest.approx(-36.964886, abs=0.00001)


def test_nzpam_geodata_fixture_parses():
    result = port.parse_nzpam_geodata_services(
        read_fixture_json("nzpam-geodata-services-2026-11-08.json")
    )
    assert result.current_version == "11.5"
    assert len(result.services) == 13
    assert result.services[0].name == "Public/CMA_Minerals_Excluded_Land"
    assert result.services[0].type == "MapServer"


def test_port_parsers_reject_wrong_shapes():
    with pytest.raises(NzSourceParseError):
        port.parse_geonet_felt_rapid({"features": []})
    with pytest.raises(NzSourceParseError):
        port.parse_ecan_catalogue_page("<html>not found</html>")
    with pytest.raises(NzSourceParseError):
        port.parse_charities_register({"results": []})
    with pytest.raises(NzSourceParseError):
        port.parse_arcgis_hub_datasets({"type": "FeatureCollection"})


def test_get_nz_data_source_finds_and_misses():
    assert get_nz_data_source("linz") is not None
    assert get_nz_data_source("lawa") is not None
    assert get_nz_data_source("nzpam-geodata") is not None
    assert get_nz_data_source("not-a-source") is None


def test_registry_exposes_source_wide_licence_for_geonet_and_nzor():
    geonet = get_nz_data_source("geonet")
    nzor = get_nz_data_source("nzor")

    assert geonet is not None
    assert nzor is not None
    assert geonet.license.title == "Creative Commons Attribution 3.0 New Zealand"
    assert geonet.license.url == "https://creativecommons.org/licenses/by/3.0/nz/"
    assert (
        geonet.license.attribution
        == "GeoNet, a collaboration between NHC Toka Tū Ake and Earth Sciences New Zealand"
    )
    assert nzor.license.title == (
        "Creative Commons Attribution-NonCommercial-ShareAlike 3.0 New Zealand"
    )
    assert nzor.license.url == "https://creativecommons.org/licenses/by-nc-sa/3.0/nz/"
    assert nzor.license.attribution == "NZOR, the New Zealand Organisms Register"


def test_nz_source_license_rejects_blank_fields():
    values = {
        "title": "Creative Commons Attribution 3.0 New Zealand",
        "url": "https://creativecommons.org/licenses/by/3.0/nz/",
        "attribution": "GeoNet",
    }

    for field in ("title", "url", "attribution"):
        invalid = dict(values)
        invalid[field] = "  "
        with pytest.raises(ValueError, match=f"Source license {field} must be a non-empty string"):
            NzSourceLicense(**invalid)


@pytest.mark.parametrize(
    "url",
    [
        "not-a-url",
        "/relative",
        "ftp://example.com/licence",
        "http://",
        "http://?x",
        "http://:80",
        "http://@",
        "https://example.com:bad",
        "https://example.com:99999",
    ],
)
def test_nz_source_license_rejects_non_http_urls(url):
    with pytest.raises(ValueError, match=r"Source license url must be an absolute HTTP\(S\) URL"):
        NzSourceLicense("Title", url, "Attribution")


def test_nz_source_license_trims_padded_fields():
    license = NzSourceLicense(
        "  Creative Commons Attribution 3.0 New Zealand  ",
        "  https://creativecommons.org/licenses/by/3.0/nz/  ",
        "  GeoNet  ",
    )

    assert license == NzSourceLicense(
        "Creative Commons Attribution 3.0 New Zealand",
        "https://creativecommons.org/licenses/by/3.0/nz/",
        "GeoNet",
    )


def test_nz_source_license_is_immutable():
    license = NzSourceLicense(
        "Creative Commons Attribution 3.0 New Zealand",
        "https://creativecommons.org/licenses/by/3.0/nz/",
        "GeoNet",
    )

    with pytest.raises(FrozenInstanceError):
        license.title = "changed"


def test_every_adapter_loads_its_fixture():
    for source in NZ_DATA_SOURCES:
        data = source.load_fixture()
        assert data is not None, source.id


def test_ade_search_fixture_parses():
    result = parse_ade_search_results(read_fixture_json("ade-search-earnings.json"))
    assert result.num_found == 12
    assert result.dataflows[0].dataflow_id == "LEED_AP1_002"
    assert "Region" in result.dataflows[0].dimensions


def test_ade_search_rejects_bad_payload():
    with pytest.raises(NzSourceParseError):
        parse_ade_search_results("not json")


def test_data_govt_nz_fixture_parses():
    result = parse_data_govt_nz_datasets(read_fixture_json("data-govt-nz-search-sheep.json"))
    assert result.count == 31
    assert len(result.datasets) == 5
    assert result.datasets[0].name
    assert result.datasets[0].license_id == "CC-BY-4.0"
    assert result.datasets[0].license_title == "Creative Commons Attribution 4.0 International"
    assert result.datasets[2].license_id == "CC-BY-NZ-3.0"
    assert result.datasets[1].author == "Ministry for the Environment"
    assert result.datasets[1].organization == "Ministry for the Environment"


def test_data_govt_nz_rejects_bad_payload():
    with pytest.raises(NzSourceParseError):
        parse_data_govt_nz_datasets({"result": "nope"})


def test_data_govt_nz_search_rejects_bad_paging():
    with pytest.raises(ValueError):
        search_data_govt_nz_datasets("housing", rows=0)
    with pytest.raises(ValueError):
        search_data_govt_nz_datasets("housing", rows=1001)
    with pytest.raises(ValueError):
        search_data_govt_nz_datasets("housing", start=-1)


def test_search_all_data_govt_nz_paginates(monkeypatch):
    calls = []

    def fake_search(query, rows=20, start=0):
        calls.append((query, rows, start))
        if start == 0:
            return DataGovtNzSearchResult(
                count=3,
                datasets=[
                    DataGovtNzDataset("a", "A", "", "", "", None),
                    DataGovtNzDataset("b", "B", "", "", "", None),
                ],
            )
        return DataGovtNzSearchResult(
            count=3,
            datasets=[DataGovtNzDataset("c", "C", "", "", "", None)],
        )

    monkeypatch.setattr(sources, "search_data_govt_nz_datasets", fake_search)

    result = search_all_data_govt_nz_datasets("housing", page_size=2)

    assert result.count == 3
    assert [dataset.name for dataset in result.datasets] == ["a", "b", "c"]
    assert calls == [("housing", 2, 0), ("housing", 2, 2)]


def test_search_all_data_govt_nz_stops_on_empty_page(monkeypatch):
    def fake_search(query, rows=20, start=0):
        return DataGovtNzSearchResult(count=10, datasets=[])

    monkeypatch.setattr(sources, "search_data_govt_nz_datasets", fake_search)

    result = search_all_data_govt_nz_datasets("housing")

    assert result.count == 10
    assert result.datasets == []


def test_datastore_fixture_parses():
    result = parse_data_govt_datastore_rows(
        read_fixture_json("data-govt-datastore-msd-benefits.json")
    )
    assert result.total == 16250
    assert len(result.records) == 60
    assert "Benefit_Group" in result.records[0]


def test_digital_nz_fixture_parses():
    records = parse_digital_nz_records(read_fixture_json("digitalnz-search-sheep.json"))
    assert len(records) == 2
    assert records[0].title
    assert records[0].rights == ""
    assert records[0].copyright == ["All rights reserved"]
    assert records[0].creator == []
    assert records[0].contributor == ["Sheep Heaven"]
    assert records[0].usage == ["All rights reserved"]
    assert records[1].creator == ["sheep123"]
    assert records[1].contributor == []


def test_data_govt_nz_rejects_non_string_license_fields():
    payload = {
        "success": True,
        "result": {
            "count": 1,
            "results": [
                {
                    "name": "dataset",
                    "title": "Dataset",
                    "metadata_modified": "2026-11-07",
                    "license_id": 123,
                }
            ],
        },
    }
    with pytest.raises(NzSourceParseError):
        parse_data_govt_nz_datasets(payload)


def test_digital_nz_rejects_non_string_rights_metadata():
    payload = {
        "search": {
            "results": [
                {
                    "id": 1,
                    "title": "Record",
                    "rights_url": "https://example.com/rights",
                }
            ]
        }
    }
    with pytest.raises(NzSourceParseError):
        parse_digital_nz_records(payload)


def test_digital_nz_rejects_non_string_copyright_entries():
    payload = {
        "search": {
            "results": [
                {
                    "id": 1,
                    "title": "Record",
                    "copyright": [1],
                }
            ]
        }
    }
    with pytest.raises(NzSourceParseError):
        parse_digital_nz_records(payload)


def test_digital_nz_falls_back_to_publisher_for_attribution():
    payload = {
        "search": {
            "results": [
                {
                    "id": 1,
                    "title": "Record",
                    "display_content_partner": "",
                    "content_partner": [],
                    "publisher": ["Publisher X"],
                }
            ]
        }
    }
    records = parse_digital_nz_records(payload)
    assert records[0].content_partner == "Publisher X"
    assert records[0].publisher == ["Publisher X"]


def test_digital_nz_media_fixture_parses():
    records = parse_digital_nz_records(
        read_fixture_json("digitalnz-media-images-kiwi-20260827.json")
    )
    assert records[0].categories == ["Images"]
    assert records[0].thumbnail_url
    assert records[0].rights == "CC BY 4.0"
    assert records[0].rights_url == ["https://creativecommons.org/licenses/by/4.0/"]
    assert records[0].copyright == ["Some rights reserved"]
    assert records[0].creator == []
    assert records[0].contributor == []
    assert records[0].usage == ["Share", "Modify", "Use commercially"]


def test_digital_nz_media_type_filters():
    assert DIGITAL_NZ_CATEGORY_FILTERS["images"] == "Images"
    assert DIGITAL_NZ_CATEGORY_FILTERS["newspapers"] == "Newspapers"
    assert DIGITAL_NZ_CATEGORY_FILTERS["literature"] == "Books"
    assert DIGITAL_NZ_CATEGORY_FILTERS["artwork"] == "Images"


def test_digital_nz_media_rejects_unknown_type():
    with pytest.raises(ValueError):
        search_digital_nz_media("kiwi", "paintings")


def test_digital_nz_media_builds_category_filter(monkeypatch):
    captured = {}

    def fake_get_json(url):
        captured["url"] = url
        return read_fixture_json("digitalnz-media-newspapers-kiwi-20260827.json")

    monkeypatch.setattr("nzdata.sources._get_json", fake_get_json)
    records = search_digital_nz_media("kiwi", "newspapers")
    assert "and%5Bcategory%5D%5B%5D=Newspapers" in captured["url"]
    assert records[0].categories == ["Newspapers"]


def test_geonet_fixture_parses_and_summarizes():
    quakes = parse_geonet_quakes(read_fixture_json("geonet-quakes-mmi3.json"))
    assert len(quakes) == 100
    assert quakes[0].public_id
    summary = summarize_geonet_quakes(quakes)
    assert summary.total == 100
    assert summary.strongest is not None
    assert summary.shallowest is not None
    assert sum(summary.by_magnitude_band.values()) == 100


def test_geonet_rejects_bad_payload():
    with pytest.raises(NzSourceParseError):
        parse_geonet_quakes({"type": "FeatureCollection", "features": "nope"})


def test_linz_fixture_parses():
    layers = parse_linz_layers(read_fixture_json("linz-layer-search.json"))
    assert len(layers) == 15
    assert layers[0].id == 50804
    assert layers[0].title == "NZ Property Titles"


def test_linz_rejects_bad_payload():
    with pytest.raises(NzSourceParseError):
        parse_linz_layers({"id": 1})


def test_nzor_fixture_parses():
    result = parse_nzor_names(read_fixture_text("nzor-names-kiwi.xml"))
    assert result.total == 170151
    assert len(result.names) > 0
    assert result.names[0].full_name


def test_nzor_rejects_bad_payload():
    with pytest.raises(NzSourceParseError):
        parse_nzor_names("<Response></Response>")


def test_trademe_fixture_parses():
    tree = parse_trademe_categories(read_fixture_json("trademe-categories.json"))
    assert tree.name == "Root"
    assert len(tree.subcategories) == 3


def test_trademe_rejects_bad_payload():
    with pytest.raises(NzSourceParseError):
        parse_trademe_categories("nope")


def test_probe_reports_success_and_failure():
    ok_adapter = NzDataAdapter(
        id="ok",
        name="OK",
        auth="none",
        description="",
        fetch_live=lambda _api_key: {"value": 1},
        parse=lambda payload: payload,
        load_fixture=lambda: {"value": 1},
    )
    ok_probe = probe_nz_data_source(ok_adapter)
    assert ok_probe.ok is True
    assert ok_probe.status == "ok"

    def boom(_api_key):
        raise RuntimeError("down")

    bad_adapter = NzDataAdapter(
        id="bad",
        name="Bad",
        auth="none",
        description="",
        fetch_live=boom,
        parse=lambda payload: payload,
        load_fixture=lambda: {},
    )
    bad_probe = probe_nz_data_source(bad_adapter)
    assert bad_probe.ok is False
    assert "down" in bad_probe.status


def test_probe_all_uses_per_source_keys():
    seen = {}

    def capture(adapter_id):
        def fetch_live(api_key):
            seen[adapter_id] = api_key
            return {}

        return fetch_live

    adapters = [
        NzDataAdapter(
            id="a",
            name="A",
            auth="none",
            description="",
            fetch_live=capture("a"),
            parse=lambda payload: payload,
            load_fixture=lambda: {},
        ),
        NzDataAdapter(
            id="b",
            name="B",
            auth="none",
            description="",
            fetch_live=capture("b"),
            parse=lambda payload: payload,
            load_fixture=lambda: {},
        ),
    ]
    probes = [
        probe_nz_data_source(adapter, {"a": "k1", "b": "k2"}.get(adapter.id))
        for adapter in adapters
    ]
    assert [probe.ok for probe in probes] == [True, True]
    assert seen == {"a": "k1", "b": "k2"}


def test_http_get_sends_the_default_user_agent(monkeypatch):
    captured = {}

    class StubResponse:
        status_code = 200
        text = "{}"
        headers = {}

    def fake_get(url, headers=None, **kwargs):
        captured["headers"] = headers
        return StubResponse()

    monkeypatch.setattr("nzdata.http.httpx.get", fake_get)
    from nzdata.sources import _get_text

    _get_text("https://example.test/data")
    assert captured["headers"] == {"user-agent": "nz-open-data-connectors (Language=Python)"}


def test_http_get_lets_caller_headers_override_the_user_agent(monkeypatch):
    captured = {}

    class StubResponse:
        status_code = 200
        text = "{}"
        headers = {}

    def fake_get(url, headers=None, **kwargs):
        captured["headers"] = headers
        return StubResponse()

    monkeypatch.setattr("nzdata.http.httpx.get", fake_get)
    from nzdata.sources import _get_text

    _get_text("https://example.test/data", {"User-Agent": "other-agent", "Accept": "text/plain"})
    assert captured["headers"] == {"user-agent": "other-agent", "Accept": "text/plain"}


def test_json_fetch_rejects_invalid_json(monkeypatch):
    monkeypatch.setattr("nzdata.sources._get_text", lambda url, headers=None: "not json")
    with pytest.raises(NzSourceParseError):
        search_ade_tables("earnings")
