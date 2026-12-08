"""Adapters that close the difference between the TypeScript and Python ports.

The parsers mirror the TypeScript adapters. Each adapter keeps a committed
fixture, and a live fetch never falls back to that fixture.
"""

from __future__ import annotations

import re
import urllib.parse
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx

from .errors import NzSourceApiError, NzSourceParseError
from .sources import (
    NzDataAdapter,
    NzSourceLicense,
    _get_json,
    _get_text,
    parse_digital_nz_records,
    read_fixture_json,
    read_fixture_text,
)

DEFAULT_TIMEOUT_MS = 30_000
USER_AGENT = "nz-open-data-connectors (Language=Python)"


def _require_dict(value: Any, source: str, message: str) -> Dict[str, Any]:
    if not isinstance(value, dict):
        raise NzSourceParseError(source, message)
    return value


def _require_list(value: Any, source: str, message: str) -> List[Any]:
    if not isinstance(value, list):
        raise NzSourceParseError(source, message)
    return value


def _require_str(value: Any, source: str, field_name: str) -> str:
    if isinstance(value, str):
        return value
    raise NzSourceParseError(source, f"invalid {field_name}")


def _optional_str(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _optional_str_or_none(value: Any) -> Optional[str]:
    return value if isinstance(value, str) else None


def _require_number(value: Any, source: str, field_name: str) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    raise NzSourceParseError(source, f"invalid {field_name}")


def _optional_number(value: Any) -> Optional[float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def _require_string_list(value: Any, source: str, field_name: str) -> List[str]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise NzSourceParseError(source, f"invalid {field_name}")
    return list(value)


# --- DCAT 1.1 catalogues ---------------------------------------------------


@dataclass
class DcatDistribution:
    title: str
    format: str
    media_type: str
    access_url: str


@dataclass
class DcatDataset:
    identifier: str
    title: str
    description: str
    landing_page: str
    keywords: List[str]
    issued: str
    modified: str
    publisher: str
    contact_name: str
    contact_email: str
    license: str
    themes: List[str]
    spatial: str
    distributions: List[DcatDistribution]


@dataclass
class DcatCatalogue:
    count: int
    datasets: List[DcatDataset]


def _normalize_dcat_themes(theme: Any) -> List[str]:
    if isinstance(theme, str):
        return [theme] if theme else []
    if isinstance(theme, list):
        return [name for name in theme if isinstance(name, str) and name]
    return []


def parse_dcat_catalogue(payload: Any, source: str) -> DcatCatalogue:
    root = _require_dict(payload, source, "invalid DCAT catalogue")
    if root.get("@type") != "dcat:Catalog":
        raise NzSourceParseError(source, "invalid DCAT catalogue")
    rows = _require_list(root.get("dataset"), source, "missing DCAT dataset list")
    datasets: List[DcatDataset] = []
    for row in rows:
        dataset = _require_dict(row, source, "invalid DCAT dataset")
        if dataset.get("@type") != "dcat:Dataset":
            raise NzSourceParseError(source, "invalid DCAT dataset")
        title = dataset.get("title")
        if isinstance(title, (int, float)) and not isinstance(title, bool):
            title = str(title)
        contact = dataset.get("contactPoint")
        contact = contact if isinstance(contact, dict) else {}
        publisher = dataset.get("publisher")
        publisher = publisher if isinstance(publisher, dict) else {}
        distributions: List[DcatDistribution] = []
        for item in _require_list(
            dataset.get("distribution", []), source, "invalid DCAT distribution"
        ):
            distribution = _require_dict(item, source, "invalid DCAT distribution")
            distribution_title = distribution.get("title")
            if isinstance(distribution_title, (int, float)) and not isinstance(
                distribution_title, bool
            ):
                distribution_title = str(distribution_title)
            distributions.append(
                DcatDistribution(
                    title=_require_str(distribution_title, source, "distribution title"),
                    format=_require_str(distribution.get("format"), source, "format"),
                    media_type=_require_str(distribution.get("mediaType"), source, "mediaType"),
                    access_url=_require_str(distribution.get("accessURL"), source, "accessURL"),
                )
            )
        datasets.append(
            DcatDataset(
                identifier=_require_str(dataset.get("identifier"), source, "identifier"),
                title=_require_str(title, source, "dataset title"),
                description=_optional_str(dataset.get("description")),
                landing_page=_optional_str(dataset.get("landingPage")),
                keywords=_require_string_list(dataset.get("keyword", []), source, "keyword"),
                issued=_optional_str(dataset.get("issued")),
                modified=_optional_str(dataset.get("modified")),
                publisher=_optional_str(publisher.get("name")),
                contact_name=_optional_str(contact.get("fn")),
                contact_email=_optional_str(contact.get("hasEmail")).replace("mailto:", "", 1),
                license=_optional_str(dataset.get("license")),
                themes=_normalize_dcat_themes(dataset.get("theme", "")),
                spatial=_optional_str(dataset.get("spatial")),
                distributions=distributions,
            )
        )
    return DcatCatalogue(count=len(datasets), datasets=datasets)


def fetch_dcat_catalogue(source: str, url: str) -> DcatCatalogue:
    return parse_dcat_catalogue(_get_json(url), source)


# --- ArcGIS Hub ------------------------------------------------------------


@dataclass
class ArcgisHubCollection:
    id: str
    title: str
    item_type: str = ""
    description: str = ""


@dataclass
class ArcgisHubDataset:
    id: str
    title: str
    snippet: str
    type: str
    url: str
    owner: str
    source: str
    tags: List[str]
    modified: float
    created: float
    num_views: float
    access: str
    license_info: str
    access_information: str
    license: str


@dataclass
class ArcgisHubResult:
    kind: str
    collections: List[ArcgisHubCollection] = field(default_factory=list)
    datasets: List[ArcgisHubDataset] = field(default_factory=list)


def normalize_arcgis_hub_host(host: str) -> str:
    trimmed = host.strip().rstrip("/")
    return trimmed if re.match(r"^https?://", trimmed, re.I) else f"https://{trimmed}"


def parse_arcgis_hub_collections(payload: Any) -> List[ArcgisHubCollection]:
    root = _require_dict(payload, "ArcGIS Hub", "invalid collections payload")
    rows = _require_list(root.get("collections"), "ArcGIS Hub", "invalid collections payload")
    collections: List[ArcgisHubCollection] = []
    for row in rows:
        collection = _require_dict(row, "ArcGIS Hub", "invalid collection")
        collections.append(
            ArcgisHubCollection(
                id=_require_str(collection.get("id"), "ArcGIS Hub", "collection id"),
                title=_require_str(collection.get("title"), "ArcGIS Hub", "collection title"),
                item_type=_optional_str(collection.get("itemType")),
                description=_optional_str(collection.get("description")),
            )
        )
    return collections


def parse_arcgis_hub_datasets(payload: Any) -> List[ArcgisHubDataset]:
    root = _require_dict(payload, "ArcGIS Hub", "invalid dataset payload")
    features = _require_list(root.get("features"), "ArcGIS Hub", "invalid dataset payload")
    datasets: List[ArcgisHubDataset] = []
    for feature in features:
        if not isinstance(feature, dict) or not isinstance(feature.get("properties"), dict):
            raise NzSourceParseError("ArcGIS Hub", "invalid dataset payload")
        props = feature["properties"]
        datasets.append(
            ArcgisHubDataset(
                id=_require_str(feature.get("id"), "ArcGIS Hub", "dataset id"),
                title=_require_str(props.get("title"), "ArcGIS Hub", "dataset title"),
                snippet=_optional_str(props.get("snippet")),
                type=_require_str(props.get("type"), "ArcGIS Hub", "dataset type"),
                url=_optional_str(props.get("url")),
                owner=_optional_str(props.get("owner")),
                source=_optional_str(props.get("source")),
                tags=_require_string_list(props.get("tags", []), "ArcGIS Hub", "tags"),
                modified=_optional_number(props.get("modified")) or 0,
                created=_optional_number(props.get("created")) or 0,
                num_views=_optional_number(props.get("numViews")) or 0,
                access=_optional_str(props.get("access")),
                license_info=_optional_str(props.get("licenseInfo")),
                access_information=_optional_str(props.get("accessInformation")),
                license=_optional_str(props.get("license")),
            )
        )
    return datasets


def parse_arcgis_hub_result(payload: Any) -> ArcgisHubResult:
    if isinstance(payload, dict) and "collections" in payload:
        return ArcgisHubResult(
            kind="collections", collections=parse_arcgis_hub_collections(payload)
        )
    return ArcgisHubResult(kind="datasets", datasets=parse_arcgis_hub_datasets(payload))


def fetch_arcgis_hub_collections(
    host: Optional[str] = None, query: Optional[str] = None
) -> ArcgisHubResult:
    base = normalize_arcgis_hub_host(host or "https://data-aucklandcouncil.opendata.arcgis.com")
    if query is not None:
        url = f"{base}/api/search/v1/collections/dataset/items?q={urllib.parse.quote(query)}"
        return ArcgisHubResult(kind="datasets", datasets=parse_arcgis_hub_datasets(_get_json(url)))
    return ArcgisHubResult(
        kind="collections",
        collections=parse_arcgis_hub_collections(_get_json(f"{base}/api/search/v1/collections")),
    )


# --- WMS capabilities ------------------------------------------------------


@dataclass
class WmsGeographicBounds:
    west: float
    east: float
    south: float
    north: float


@dataclass
class WmsLayer:
    name: str
    title: str
    abstract: str
    queryable: bool
    crs: List[str]
    geographic_bounds: Optional[WmsGeographicBounds]


@dataclass
class WmsCapabilities:
    version: str
    service_title: str
    service_abstract: str
    fees: str
    access_constraints: str
    contact_organization: str
    layers: List[WmsLayer]


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _children(element: Any, name: str) -> List[Any]:
    return [child for child in list(element) if _local_name(child.tag) == name]


def _child(element: Any, name: str) -> Optional[Any]:
    for child in list(element):
        if _local_name(child.tag) == name:
            return child
    return None


def _child_text(element: Any, name: str) -> str:
    child = _child(element, name) if element is not None else None
    return (child.text or "") if child is not None else ""


def _read_number_text(element: Any, field_name: str, source: str) -> float:
    try:
        return float((element.text or "").strip())
    except (AttributeError, TypeError, ValueError) as exc:
        raise NzSourceParseError(source, f"invalid {field_name} in WMS capabilities") from exc


def parse_wms_capabilities(payload: str, source: str) -> WmsCapabilities:
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise NzSourceParseError(source, "invalid WMS capabilities XML") from exc
    if _local_name(root.tag) != "WMS_Capabilities":
        raise NzSourceParseError(source, "missing WMS_Capabilities root element")
    version = root.attrib.get("version", "")
    if version != "1.3.0":
        raise NzSourceParseError(source, f'unsupported WMS version "{version}"')
    service = _child(root, "Service")
    if service is None:
        raise NzSourceParseError(source, "missing WMS Service element")
    capability = _child(root, "Capability")
    if capability is None:
        raise NzSourceParseError(source, "missing WMS Capability element")
    root_layer = _child(capability, "Layer")
    if root_layer is None:
        raise NzSourceParseError(source, "missing WMS Capability/Layer element")
    contact = _child(service, "ContactInformation")
    contact_primary = _child(contact, "ContactPersonPrimary") if contact is not None else None

    layers: List[WmsLayer] = []

    def visit(layer: Any) -> None:
        name = _child_text(layer, "Name")
        if name:
            bounds_element = _child(layer, "EX_GeographicBoundingBox")
            bounds = None
            if bounds_element is not None:
                bounds = WmsGeographicBounds(
                    west=_read_number_text(
                        _child(bounds_element, "westBoundLongitude"), "westBoundLongitude", source
                    ),
                    east=_read_number_text(
                        _child(bounds_element, "eastBoundLongitude"), "eastBoundLongitude", source
                    ),
                    south=_read_number_text(
                        _child(bounds_element, "southBoundLatitude"), "southBoundLatitude", source
                    ),
                    north=_read_number_text(
                        _child(bounds_element, "northBoundLatitude"), "northBoundLatitude", source
                    ),
                )
            layers.append(
                WmsLayer(
                    name=name,
                    title=_child_text(layer, "Title"),
                    abstract=_child_text(layer, "Abstract"),
                    queryable=layer.attrib.get("queryable") == "1",
                    crs=[
                        (item.text or "").strip()
                        for item in _children(layer, "CRS")
                        if (item.text or "").strip()
                    ],
                    geographic_bounds=bounds,
                )
            )
        for nested in _children(layer, "Layer"):
            visit(nested)

    visit(root_layer)
    return WmsCapabilities(
        version=version,
        service_title=_child_text(service, "Title"),
        service_abstract=_child_text(service, "Abstract"),
        fees=_child_text(service, "Fees"),
        access_constraints=_child_text(service, "AccessConstraints"),
        contact_organization=_child_text(contact_primary, "ContactOrganization"),
        layers=layers,
    )


# --- Simple layer searches -------------------------------------------------


@dataclass
class LayerRecord:
    id: int
    title: str
    url: str
    public_access: str


def parse_layer_search(payload: Any, source: str) -> List[LayerRecord]:
    rows = _require_list(payload, source, "invalid layer search response")
    layers: List[LayerRecord] = []
    for row in rows:
        layer = _require_dict(row, source, "invalid layer search response")
        layer_id = layer.get("id")
        if not isinstance(layer_id, int) or isinstance(layer_id, bool):
            raise NzSourceParseError(source, "invalid layer id")
        layers.append(
            LayerRecord(
                id=layer_id,
                title=_require_str(layer.get("title"), source, "layer title"),
                url=_require_str(layer.get("url"), source, "layer url"),
                public_access=_optional_str(layer.get("public_access")),
            )
        )
    return layers


def _search_layers(source: str, base_url: str, query: str) -> List[LayerRecord]:
    return parse_layer_search(
        _get_json(f"{base_url}?search={urllib.parse.quote(query)}"), source
    )


# --- Auckland Museum -------------------------------------------------------


@dataclass
class AucklandMuseumRecord:
    id: str
    title: str
    description: str
    type: str
    departments: List[str]
    identifiers: List[str]
    copyright: str
    copyright_statements: List[str]
    contributors: List[str]
    primary_representation: Optional[str]
    last_modified: Optional[str]


@dataclass
class AucklandMuseumSearchResult:
    total: int
    records: List[AucklandMuseumRecord]


def _string_items(value: Any) -> List[str]:
    return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []


def parse_auckland_museum_records(payload: Any) -> AucklandMuseumSearchResult:
    root = _require_dict(payload, "Auckland Museum", "invalid search response")
    hits = _require_dict(root.get("hits"), "Auckland Museum", "invalid search response")
    total_value = hits.get("total")
    if isinstance(total_value, dict):
        total_value = total_value.get("value")
    if not isinstance(total_value, int) or isinstance(total_value, bool):
        raise NzSourceParseError("Auckland Museum", "invalid total")
    rows = _require_list(hits.get("hits"), "Auckland Museum", "invalid search response")
    records: List[AucklandMuseumRecord] = []
    for row in rows:
        hit = _require_dict(row, "Auckland Museum", "invalid search hit")
        item = _require_dict(hit.get("_source"), "Auckland Museum", "invalid search hit")
        appellation = item.get("appellation")
        titles = appellation.get("Primary Title") if isinstance(appellation, dict) else None
        dc_title = _string_items(item.get("dc_title"))
        dc_description = _string_items(item.get("dc_description"))
        copyrights = _string_items(item.get("copyright"))
        last_modified = _string_items(item.get("lastModifiedOn"))
        contributor_value = item.get("dc_contributor")
        if isinstance(contributor_value, str):
            contributors = [contributor_value]
        else:
            contributors = _string_items(contributor_value)
        title = (titles[0] if isinstance(titles, list) and titles else None) or (
            dc_title[0] if dc_title else ""
        )
        records.append(
            AucklandMuseumRecord(
                id=_require_str(hit.get("_id"), "Auckland Museum", "record id"),
                title=title,
                description=dc_description[0] if dc_description else "",
                type=_optional_str(item.get("type")),
                departments=_string_items(item.get("department")),
                identifiers=_string_items(item.get("dc_identifier")),
                copyright=copyrights[0] if copyrights else "",
                copyright_statements=copyrights,
                contributors=contributors,
                primary_representation=_optional_str_or_none(item.get("primaryRepresentation")),
                last_modified=last_modified[0] if last_modified else None,
            )
        )
    return AucklandMuseumSearchResult(total=total_value, records=records)


def fetch_auckland_museum_records(query: str, size: int = 20) -> AucklandMuseumSearchResult:
    url = (
        "https://api.aucklandmuseum.com/search/collectionsonline/_search"
        f"?q={urllib.parse.quote(query)}&size={size}"
    )
    return parse_auckland_museum_records(_get_json(url, {"Accept": "application/json"}))


# --- Charities Register ----------------------------------------------------


@dataclass
class CharityOrganisation:
    organisation_id: int
    name: str
    registration_number: str
    status: str
    registration_date: Optional[str]
    deregistration_date: Optional[str]
    website: Optional[str]
    email: Optional[str]
    phone: Optional[str]
    city: Optional[str]
    nzbn: Optional[str]
    charitable_purpose: Optional[str]
    last_modified: Optional[str]


@dataclass
class CharitiesSearchResult:
    count: int
    organisations: List[CharityOrganisation]


def parse_charities_register(payload: Any) -> CharitiesSearchResult:
    root = _require_dict(payload, "Charities Register", "invalid OData response")
    data = root.get("d")
    if isinstance(data, list):
        rows = data
        count = len(data)
    elif isinstance(data, dict):
        rows = _require_list(data.get("results"), "Charities Register", "invalid OData response")
        raw_count = data.get("__count")
        if isinstance(raw_count, int) and not isinstance(raw_count, bool):
            count = raw_count
        elif isinstance(raw_count, str) and raw_count.isdigit():
            count = int(raw_count)
        else:
            count = len(rows)
    else:
        raise NzSourceParseError("Charities Register", "invalid OData response")
    organisations: List[CharityOrganisation] = []
    for row in rows:
        item = _require_dict(row, "Charities Register", "invalid organisation")
        organisation_id = item.get("OrganisationId")
        if not isinstance(organisation_id, int) or isinstance(organisation_id, bool):
            raise NzSourceParseError("Charities Register", "invalid OrganisationId")
        organisations.append(
            CharityOrganisation(
                organisation_id=organisation_id,
                name=_require_str(item.get("Name"), "Charities Register", "Name"),
                registration_number=_optional_str(item.get("CharityRegistrationNumber")),
                status=_optional_str(item.get("RegistrationStatus")),
                registration_date=_optional_str_or_none(item.get("DateRegistered")),
                deregistration_date=_optional_str_or_none(item.get("DeregistrationDate")),
                website=_optional_str_or_none(item.get("WebSiteURL")),
                email=_optional_str_or_none(item.get("EMailAddress1")),
                phone=_optional_str_or_none(item.get("Telephone1")),
                city=_optional_str_or_none(item.get("PostalAddressCity")),
                nzbn=_optional_str_or_none(item.get("NZBNNumber")),
                charitable_purpose=_optional_str_or_none(item.get("CharitablePurpose")),
                last_modified=_optional_str_or_none(item.get("ModifiedOn")),
            )
        )
    return CharitiesSearchResult(count=count, organisations=organisations)


def search_charities_register(query: str) -> CharitiesSearchResult:
    escaped = query.replace("'", "''")
    filter_value = urllib.parse.quote(f"substringof('{escaped}',Name)")
    url = (
        "https://www.odata.charities.govt.nz/Organisations"
        f"?$filter={filter_value}&$top=20&$inlinecount=allpages"
    )
    return parse_charities_register(_get_json(url, {"Accept": "application/json"}))


# --- Electricity Authority ------------------------------------------------


@dataclass
class ElectricityAuthorityDatasetObject:
    name: str
    url: str
    last_modified: str
    etag: str
    content_length: int
    content_type: str


@dataclass
class ElectricityAuthorityDatasetListing:
    container: str
    objects: List[ElectricityAuthorityDatasetObject]
    next_marker: str


def parse_electricity_authority_datasets(payload: str) -> ElectricityAuthorityDatasetListing:
    source = "Electricity Authority datasets"
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise NzSourceParseError(source, "invalid container listing XML") from exc
    if _local_name(root.tag) != "EnumerationResults":
        raise NzSourceParseError(source, "invalid container listing XML")
    container = root.attrib.get("ContainerName", "")
    blobs_node = _child(root, "Blobs")
    blob_nodes = _children(blobs_node, "Blob") if blobs_node is not None else []
    objects: List[ElectricityAuthorityDatasetObject] = []
    for blob in blob_nodes:
        properties = _child(blob, "Properties")
        if properties is None:
            raise NzSourceParseError(source, "invalid Properties in container listing")
        raw_length = _child_text(properties, "Content-Length")
        try:
            content_length = int(raw_length)
        except ValueError as exc:
            raise NzSourceParseError(source, "invalid Content-Length in container listing") from exc
        if content_length < 0:
            raise NzSourceParseError(source, "invalid Content-Length in container listing")
        objects.append(
            ElectricityAuthorityDatasetObject(
                name=_child_text(blob, "Name"),
                url=_child_text(blob, "Url"),
                last_modified=_child_text(properties, "Last-Modified"),
                etag=_child_text(properties, "Etag"),
                content_length=content_length,
                content_type=_child_text(properties, "Content-Type"),
            )
        )
    return ElectricityAuthorityDatasetListing(
        container=container, objects=objects, next_marker=_child_text(root, "NextMarker")
    )


def fetch_electricity_authority_datasets() -> ElectricityAuthorityDatasetListing:
    return parse_electricity_authority_datasets(
        _get_text(
            "https://emidatasets.blob.core.windows.net/publicdata"
            "?restype=container&comp=list"
        )
    )


# --- Environment Canterbury open data -------------------------------------


@dataclass
class EcanDataset:
    method_id: int
    title: str
    description: str
    keywords: List[str]
    formats: List[str]
    url: str


@dataclass
class EcanCataloguePage:
    page: int
    page_size: int
    total: int
    last_page: int
    license_url: str
    license_text: str
    copyright_notice: str
    datasets: List[EcanDataset]


ECAN_CATALOGUE_URL = "https://data.ecan.govt.nz/Catalogue/Search"
ECAN_DATA_URL = "https://data.ecan.govt.nz/data"
_ECAN_TOTAL_PATTERN = re.compile(r"Showing\s+(\d+)\s*-\s*(\d+)\s+of\s+(\d+)")
_ECAN_ROLLUP_PATTERN = re.compile(
    r'<div class="rollup"><div class="rollup-inner(?:-alt)?">([\s\S]*?)</div></div>'
)
_ECAN_METHOD_LINK_PATTERN = re.compile(
    r'href="/Catalogue/Method\?MethodId=(\d+)">([^<]+)</a>'
)
_ECAN_FORMAT_PATTERN = re.compile(r'class="format [^"]*">([^<]+)</div>')
_ECAN_DESCRIPTION_PATTERN = re.compile(r'class="description">([\s\S]*?)</div>')
_ECAN_KEYWORDS_PATTERN = re.compile(r'class="keywords">([\s\S]*?)</div>')
_ECAN_COPYRIGHT_PATTERN = re.compile(
    r'<li\b[^>]*\bclass\s*=\s*["\'][^"\']*\bcopyright\b[^"\']*["\'][^>]*>([\s\S]*?)</li>',
    re.I,
)


def _clean_html_text(value: str) -> str:
    text = re.sub(r"<[^>]*>", " ", value)
    replacements = {
        "&amp;": "&",
        "&lt;": "<",
        "&gt;": ">",
        "&quot;": '"',
        "&#0?39;": "'",
        "&apos;": "'",
        "&nbsp;": " ",
    }
    for entity, replacement in replacements.items():
        text = re.sub(entity, replacement, text)
    return re.sub(r"\s+", " ", text).strip()


def _split_keywords(value: str) -> List[str]:
    return [keyword.strip() for keyword in value.split(",") if keyword.strip()]


def _read_absolute_url(value: str) -> str:
    trimmed = value.strip()
    return f"https:{trimmed}" if trimmed.startswith("//") else trimmed


def _read_license_text(block: str) -> str:
    return re.sub(r"\s+([.,])", r"\1", _clean_html_text(block))


def _read_div_inner_html(html: str, element_id: str) -> str:
    open_pattern = re.compile(
        rf'<div\b[^>]*\bid\s*=\s*["\']{element_id}["\'][^>]*>', re.I
    )
    match = open_pattern.search(html)
    if match is None:
        return ""
    start = match.end()
    depth = 1
    tag_pattern = re.compile(r"<div\b[^>]*>|</div>", re.I)
    for tag in tag_pattern.finditer(html, start):
        if tag.group(0).lower().startswith("</div"):
            depth -= 1
            if depth == 0:
                return html[start : tag.start()]
        else:
            depth += 1
    return ""


def _read_attributes(tag: str) -> Dict[str, str]:
    attributes: Dict[str, str] = {}
    pattern = re.compile(r"([^\s=/>]+)(?:\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s\"'=<>`]+)))?")
    for match in pattern.finditer(tag):
        name = (match.group(1) or "").lower()
        if name in ("", "a"):
            continue
        attributes[name] = match.group(2) or match.group(3) or match.group(4) or ""
    return attributes


def _read_license_url(block: str) -> str:
    for match in re.finditer(r"<a\b[^>]*>", block, re.I):
        attributes = _read_attributes(match.group(0))
        if "license" in (attributes.get("rel", "") or "").split() and attributes.get("href"):
            return attributes["href"]
    return ""


def parse_ecan_catalogue_page(payload: Any) -> EcanCataloguePage:
    if not isinstance(payload, str):
        raise NzSourceParseError("Environment Canterbury open data", "expected an HTML string")
    total_match = _ECAN_TOTAL_PATTERN.search(payload)
    if total_match is None:
        raise NzSourceParseError(
            "Environment Canterbury open data", "payload is not a catalogue results page"
        )
    first, last, total = (int(value) for value in total_match.groups())
    page_size = 0 if total == 0 else last - first + 1
    page = 1 if page_size == 0 else (first - 1) // page_size + 1
    last_page = 0 if page_size == 0 else (total + page_size - 1) // page_size
    creative_commons = _read_div_inner_html(payload, "CreativeCommons")
    copyright_match = _ECAN_COPYRIGHT_PATTERN.search(payload)
    datasets: List[EcanDataset] = []
    for match in _ECAN_ROLLUP_PATTERN.finditer(payload):
        block = match.group(1)
        link = _ECAN_METHOD_LINK_PATTERN.search(block)
        if link is None:
            continue
        description = _ECAN_DESCRIPTION_PATTERN.search(block)
        keywords = _ECAN_KEYWORDS_PATTERN.search(block)
        datasets.append(
            EcanDataset(
                method_id=int(link.group(1)),
                title=_clean_html_text(link.group(2)),
                description=_clean_html_text(description.group(1) if description else ""),
                keywords=_split_keywords(_clean_html_text(keywords.group(1) if keywords else "")),
                formats=[
                    _clean_html_text(item.group(1))
                    for item in _ECAN_FORMAT_PATTERN.finditer(block)
                ],
                url=f"https://data.ecan.govt.nz/Catalogue/Method?MethodId={int(link.group(1))}",
            )
        )
    if total > 0 and not datasets:
        raise NzSourceParseError(
            "Environment Canterbury open data",
            "result count was positive but no datasets were found",
        )
    return EcanCataloguePage(
        page=page,
        page_size=page_size,
        total=total,
        last_page=last_page,
        license_url=_read_absolute_url(_read_license_url(creative_commons)),
        license_text=_read_license_text(creative_commons),
        copyright_notice=_clean_html_text(copyright_match.group(1)) if copyright_match else "",
        datasets=datasets,
    )


def fetch_ecan_catalogue_page(page: int) -> EcanCataloguePage:
    return parse_ecan_catalogue_page(f"{ECAN_CATALOGUE_URL}?page={page}")


def fetch_ecan_dataset_catalogue() -> DcatCatalogue:
    first_page = fetch_ecan_catalogue_page(1)
    datasets: Dict[int, EcanDataset] = {item.method_id: item for item in first_page.datasets}
    for page in range(2, first_page.last_page + 1):
        for item in fetch_ecan_catalogue_page(page).datasets:
            datasets[item.method_id] = item
    rows = list(datasets.values())
    return DcatCatalogue(
        count=first_page.total,
        datasets=[
            DcatDataset(
                identifier=str(item.method_id),
                title=item.title,
                description=item.description,
                landing_page=item.url,
                keywords=item.keywords,
                issued="",
                modified="",
                publisher="Environment Canterbury",
                contact_name="",
                contact_email="",
                license=first_page.license_url,
                themes=[],
                spatial="",
                distributions=[],
            )
            for item in rows
        ],
    )


def parse_ecan_dataset_rows(payload: Any) -> List[Dict[str, Any]]:
    message = "payload is not a dataset row list"
    root = _require_dict(payload, "Environment Canterbury open data", message)
    data = _require_dict(root.get("data"), "Environment Canterbury open data", message)
    rows = _require_list(data.get("item"), "Environment Canterbury open data", message)
    for row in rows:
        if not isinstance(row, dict) or not all(
            value is None or isinstance(value, (str, int, float)) for value in row.values()
        ):
            raise NzSourceParseError(
                "Environment Canterbury open data",
                "payload is not a dataset row list; the dataset may need parameters or be retired",
            )
    return rows


def fetch_ecan_dataset_rows(method_id: int) -> List[Dict[str, Any]]:
    return parse_ecan_dataset_rows(_get_json(f"{ECAN_DATA_URL}/{method_id}/JSON"))


# --- EV Roam ---------------------------------------------------------------


@dataclass
class EvRoamChargingStation:
    object_id: int
    name: str
    operator: str
    owner: str
    address: str
    is_24_hours: bool
    car_park_count: Optional[int]
    has_car_park_cost: bool
    max_time_limit: str
    has_tourist_attraction: bool
    latitude: float
    longitude: float
    current_type: str
    date_first_operational: Optional[str]
    number_of_connectors: Optional[int]
    connectors_list: str
    has_charging_cost: bool


@dataclass
class EvRoamResult:
    count: int
    stations: List[EvRoamChargingStation]


def _is_true(value: str) -> bool:
    return value.lower() == "true"


def _epoch_millis_to_iso(value: Any) -> Optional[str]:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    moment = datetime.fromtimestamp(value / 1000, tz=timezone.utc)
    millis = int(value) % 1000
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{millis:03d}Z"


def parse_ev_roam_charging_stations(payload: Any) -> EvRoamResult:
    root = _require_dict(payload, "EV Roam", "invalid feature service response")
    features = _require_list(root.get("features"), "EV Roam", "invalid feature service response")
    stations: List[EvRoamChargingStation] = []
    for feature in features:
        item = _require_dict(feature, "EV Roam", "invalid feature")
        attributes = _require_dict(item.get("attributes"), "EV Roam", "invalid feature attributes")
        object_id = attributes.get("OBJECTID")
        if not isinstance(object_id, int) or isinstance(object_id, bool):
            raise NzSourceParseError("EV Roam", "invalid OBJECTID")
        geometry_value = item.get("geometry")
        geometry: Dict[str, Any] = geometry_value if isinstance(geometry_value, dict) else {}
        latitude = geometry.get("y")
        if not isinstance(latitude, (int, float)):
            latitude = attributes.get("latitude")
        longitude = geometry.get("x")
        if not isinstance(longitude, (int, float)):
            longitude = attributes.get("longitude")
        stations.append(
            EvRoamChargingStation(
                object_id=object_id,
                name=_optional_str(attributes.get("name")),
                operator=_optional_str(attributes.get("operator")),
                owner=_optional_str(attributes.get("owner")),
                address=_optional_str(attributes.get("address")),
                is_24_hours=_is_true(_optional_str(attributes.get("is24Hours"))),
                car_park_count=attributes.get("carParkCount")
                if isinstance(attributes.get("carParkCount"), int)
                else None,
                has_car_park_cost=_is_true(_optional_str(attributes.get("hasCarparkCost"))),
                max_time_limit=_optional_str(attributes.get("maxTimeLimit")),
                has_tourist_attraction=_is_true(
                    _optional_str(attributes.get("hasTouristAttraction"))
                ),
                latitude=float(latitude) if isinstance(latitude, (int, float)) else 0.0,
                longitude=float(longitude) if isinstance(longitude, (int, float)) else 0.0,
                current_type=_optional_str(attributes.get("currentType")),
                date_first_operational=_epoch_millis_to_iso(attributes.get("dateFirstOperational")),
                number_of_connectors=attributes.get("numberOfConnectors")
                if isinstance(attributes.get("numberOfConnectors"), int)
                else None,
                connectors_list=_optional_str(attributes.get("connectorsList")),
                has_charging_cost=_is_true(_optional_str(attributes.get("hasChargingCost"))),
            )
        )
    return EvRoamResult(count=len(stations), stations=stations)


def fetch_ev_roam_charging_stations() -> EvRoamResult:
    url = (
        "https://services.arcgis.com/CXBb7LAjgIIdcsPt/arcgis/rest/services/"
        "EV_Roam_charging_stations/FeatureServer/0/query"
        "?where=1%3D1&outFields=*&returnGeometry=true&outSR=4326&f=json"
    )
    return parse_ev_roam_charging_stations(_get_json(url))


# --- GeoNet felt rapid -----------------------------------------------------


@dataclass
class GeoNetFeltRapidPoint:
    mmi: int
    count: int
    latitude: float
    longitude: float


@dataclass
class GeoNetFeltRapidResult:
    count: int
    by_mmi: Dict[str, int]
    points: List[GeoNetFeltRapidPoint]


def parse_geonet_felt_rapid(payload: Any) -> GeoNetFeltRapidResult:
    root = _require_dict(payload, "GeoNet felt rapid", "invalid GeoJSON payload")
    if root.get("type") != "FeatureCollection":
        raise NzSourceParseError("GeoNet felt rapid", "invalid GeoJSON payload")
    features = _require_list(root.get("features"), "GeoNet felt rapid", "invalid GeoJSON payload")
    points: List[GeoNetFeltRapidPoint] = []
    for feature in features:
        item = _require_dict(feature, "GeoNet felt rapid", "invalid feature")
        geometry = _require_dict(item.get("geometry"), "GeoNet felt rapid", "invalid geometry")
        coordinates = _require_list(
            geometry.get("coordinates"), "GeoNet felt rapid", "invalid coordinates"
        )
        properties = _require_dict(
            item.get("properties"), "GeoNet felt rapid", "invalid properties"
        )
        points.append(
            GeoNetFeltRapidPoint(
                mmi=int(_require_number(properties.get("mmi"), "GeoNet felt rapid", "mmi")),
                count=int(_require_number(properties.get("count"), "GeoNet felt rapid", "count")),
                longitude=_require_number(coordinates[0], "GeoNet felt rapid", "longitude"),
                latitude=_require_number(coordinates[1], "GeoNet felt rapid", "latitude"),
            )
        )
    raw_by_mmi = root.get("count_mmi")
    if isinstance(raw_by_mmi, dict):
        by_mmi = {str(key): int(value) for key, value in raw_by_mmi.items()}
    else:
        by_mmi = {}
        for point in points:
            by_mmi[str(point.mmi)] = by_mmi.get(str(point.mmi), 0) + point.count
    raw_count = root.get("count")
    count = (
        int(raw_count)
        if isinstance(raw_count, (int, float))
        else sum(point.count for point in points)
    )
    return GeoNetFeltRapidResult(count=count, by_mmi=by_mmi, points=points)


def fetch_geonet_felt_rapid() -> GeoNetFeltRapidResult:
    return parse_geonet_felt_rapid(
        _get_json("https://api.geonet.org.nz/intensity?type=reported")
    )


# --- Infoshare -------------------------------------------------------------


@dataclass
class InfoshareTable:
    title: str
    table_path: str
    last_updated: str


@dataclass
class InfoshareSearchResult:
    query: str
    total_results: int
    tables: List[InfoshareTable]


INFOSHARE_SEARCH_PAGE_URL = "https://infoshare.stats.govt.nz/SearchPage.aspx"
INFOSHARE_RESULTS_PAGE_URL = "https://infoshare.stats.govt.nz/SearchResults.aspx"
_INFOSHARE_RESULT_PATTERN = re.compile(
    r'<a id="ctl00_MainContent_rptSearchResults_ctl\d+_lbSelectTable"[^>]*>([\s\S]*?)</a>'
    r"\s*<br\s*/?>\s*<i>Last updated:\s*([\s\S]*?)</i>"
    r"(?:\s*<br\s*/?>\s*<i>Table path:\s*([\s\S]*?)</i>)?"
)
_INFOSHARE_TOTAL_PATTERN = re.compile(r"Your search returned (\d+) results?")
_INFOSHARE_QUERY_PATTERN = re.compile(r'id="ctl00_MainContent_hfSearchText"[^>]*value="([^"]*)"')


def _clean_infoshare_text(value: str) -> str:
    text = re.sub(r"<[^>]*>", "", value)
    replacements = {
        "&amp;": "&",
        "&lt;": "<",
        "&gt;": ">",
        "&quot;": '"',
        "&#0?39;": "'",
        "&apos;": "'",
        "&nbsp;": " ",
    }
    for entity, replacement in replacements.items():
        text = re.sub(entity, replacement, text)
    return re.sub(r"\s+", " ", text).strip()


def parse_infoshare_search_results(payload: Any) -> InfoshareSearchResult:
    if not isinstance(payload, str):
        raise NzSourceParseError("Infoshare", "expected an HTML string")
    total_match = _INFOSHARE_TOTAL_PATTERN.search(payload)
    query_match = _INFOSHARE_QUERY_PATTERN.search(payload)
    if total_match is None or query_match is None:
        raise NzSourceParseError("Infoshare", "payload is not a search results page")
    total_results = int(total_match.group(1))
    tables: List[InfoshareTable] = []
    for match in _INFOSHARE_RESULT_PATTERN.finditer(payload):
        title = _clean_infoshare_text(match.group(1))
        table_path = re.sub(r"\\+$", "", _clean_infoshare_text(match.group(3) or ""))
        if title:
            tables.append(
                InfoshareTable(
                    title=title,
                    table_path=table_path,
                    last_updated=_clean_infoshare_text(match.group(2)),
                )
            )
    expected = min(total_results, 20)
    if len(tables) < expected:
        raise NzSourceParseError(
            "Infoshare", f"expected {expected} table rows but parsed {len(tables)}"
        )
    return InfoshareSearchResult(
        query=_clean_infoshare_text(query_match.group(1)),
        total_results=total_results,
        tables=tables,
    )


def _read_hidden_field(html: str, name: str) -> Optional[str]:
    match = re.search(rf'name="{name}"[^>]*value="([^"]*)"', html)
    return match.group(1) if match else None


def build_infoshare_search_form(html: str, query: str) -> Dict[str, str]:
    view_state = _read_hidden_field(html, "__VIEWSTATE")
    event_validation = _read_hidden_field(html, "__EVENTVALIDATION")
    if view_state is None or event_validation is None:
        raise NzSourceParseError("Infoshare", "search page is missing its view state")
    form = {
        "__EVENTTARGET": "",
        "__EVENTARGUMENT": "",
        "__VIEWSTATE": view_state,
        "__EVENTVALIDATION": event_validation,
        "ctl00$MainContent$ctlSearch$tbSearchText": query,
        "ctl00$MainContent$ctlSearch$rblSearchOptions": "rbSearchOptionsOr",
        "ctl00$MainContent$ctlSearch$btnSearch.x": "10",
        "ctl00$MainContent$ctlSearch$btnSearch.y": "10",
    }
    generator = _read_hidden_field(html, "__VIEWSTATEGENERATOR")
    if generator is not None:
        form["__VIEWSTATEGENERATOR"] = generator
    return form


def search_infoshare_tables(query: str) -> InfoshareSearchResult:
    timeout = DEFAULT_TIMEOUT_MS / 1000
    headers = {"user-agent": USER_AGENT}
    try:
        with httpx.Client(timeout=timeout, follow_redirects=False) as client:
            search_page = client.get(INFOSHARE_SEARCH_PAGE_URL, headers=headers)
            if not 200 <= search_page.status_code < 300:
                raise NzSourceApiError("Infoshare", f"HTTP {search_page.status_code}")
            form = build_infoshare_search_form(search_page.text, query)
            post_headers = dict(headers)
            post_headers["content-type"] = "application/x-www-form-urlencoded"
            post = client.post(INFOSHARE_SEARCH_PAGE_URL, data=form, headers=post_headers)
            if 200 <= post.status_code < 300:
                return parse_infoshare_search_results(post.text)
            results = client.get(INFOSHARE_RESULTS_PAGE_URL, headers=headers)
            if not 200 <= results.status_code < 300:
                raise NzSourceApiError("Infoshare", f"HTTP {results.status_code}")
            return parse_infoshare_search_results(results.text)
    except httpx.HTTPError as exc:
        raise NzSourceApiError("Infoshare", str(exc)) from exc


# --- LAWA ------------------------------------------------------------------


@dataclass
class LawaRiverQualitySite:
    id: int
    name: str
    latitude: float
    longitude: float
    url: str
    code: str
    is_active: bool
    has_scientific_data: bool
    has_ecology_data: bool


def parse_lawa_river_quality_sites(payload: Any) -> List[LawaRiverQualitySite]:
    rows = _require_list(payload, "LAWA", "invalid site list")
    sites: List[LawaRiverQualitySite] = []
    for row in rows:
        site = _require_dict(row, "LAWA", "invalid site")
        if site.get("IsBackground") is True:
            continue
        site_id = site.get("Id")
        if not isinstance(site_id, int) or isinstance(site_id, bool):
            raise NzSourceParseError("LAWA", "invalid site id")
        sites.append(
            LawaRiverQualitySite(
                id=site_id,
                name=_require_str(site.get("Name"), "LAWA", "site name").strip(),
                latitude=_require_number(site.get("Latitude"), "LAWA", "latitude"),
                longitude=_require_number(site.get("Longitude"), "LAWA", "longitude"),
                url=_require_str(site.get("Url"), "LAWA", "site url"),
                code=_require_str(site.get("Code"), "LAWA", "site code"),
                is_active=site.get("IsActive") is True,
                has_scientific_data=site.get("HasScientificData") is True,
                has_ecology_data=site.get("HasEcologyData") is True,
            )
        )
    return sites


def fetch_lawa_river_quality_sites() -> List[LawaRiverQualitySite]:
    return parse_lawa_river_quality_sites(
        _get_json("https://www.lawa.org.nz/umbraco/api/mapservice/RiverQualitySites")
    )


# --- MBIE open data --------------------------------------------------------


@dataclass
class MbieOpenDataResource:
    name: str
    format: str
    url: str
    size: Optional[int]


@dataclass
class MbieOpenDataDataset:
    name: str
    title: str
    notes: str
    metadata_modified: str
    url: str
    author: str
    organization: Optional[str]
    license_id: str
    license_title: str
    license_url: str
    rights: str
    resources: List[MbieOpenDataResource]


@dataclass
class MbieOpenDataSearchResult:
    count: int
    datasets: List[MbieOpenDataDataset]


def parse_mbie_open_data_datasets(payload: Any) -> MbieOpenDataSearchResult:
    source = "MBIE open data"
    root = _require_dict(payload, source, "invalid CKAN response")
    if root.get("success") is not True:
        raise NzSourceParseError(source, "invalid CKAN response")
    result = _require_dict(root.get("result"), source, "invalid CKAN response")
    rows = _require_list(result.get("results"), source, "invalid CKAN response")
    count = result.get("count")
    if not isinstance(count, int) or isinstance(count, bool):
        raise NzSourceParseError(source, "invalid count")
    datasets: List[MbieOpenDataDataset] = []
    for row in rows:
        dataset = _require_dict(row, source, "invalid dataset")
        organization = dataset.get("organization")
        resources: List[MbieOpenDataResource] = []
        for item in _require_list(dataset.get("resources", []), source, "invalid resources"):
            resource = _require_dict(item, source, "invalid resource")
            size = resource.get("size")
            resources.append(
                MbieOpenDataResource(
                    name=_optional_str(resource.get("name")),
                    format=_optional_str(resource.get("format")),
                    url=_optional_str(resource.get("url")),
                    size=size if isinstance(size, int) and not isinstance(size, bool) else None,
                )
            )
        datasets.append(
            MbieOpenDataDataset(
                name=_require_str(dataset.get("name"), source, "name"),
                title=_require_str(dataset.get("title"), source, "title"),
                notes=_optional_str(dataset.get("notes")),
                metadata_modified=_require_str(
                    dataset.get("metadata_modified"), source, "metadata_modified"
                ),
                url=_optional_str(dataset.get("url")),
                author=_optional_str(dataset.get("author")),
                organization=organization.get("title")
                if isinstance(organization, dict) and isinstance(organization.get("title"), str)
                else None,
                license_id=_optional_str(dataset.get("license_id")),
                license_title=_optional_str(dataset.get("license_title")),
                license_url=_optional_str(dataset.get("license_url")),
                rights=_optional_str(dataset.get("rights")),
                resources=resources,
            )
        )
    return MbieOpenDataSearchResult(count=count, datasets=datasets)


MBIE_OPEN_DATA_ORGANIZATION = "ministry-of-business-innovation-and-employment"


def fetch_mbie_open_data_datasets() -> MbieOpenDataSearchResult:
    url = (
        "https://catalogue.data.govt.nz/api/3/action/package_search"
        f"?fq=organization%3A{MBIE_OPEN_DATA_ORGANIZATION}&rows=1000"
    )
    return parse_mbie_open_data_datasets(_get_json(url))


# --- New Zealand Gazette ---------------------------------------------------


def fetch_nz_gazette_notices(api_key: Optional[str] = None) -> Any:
    params = [
        ("per_page", "20"),
        ("and[primary_collection][]", "New Zealand Gazette"),
        ("sort", "date"),
    ]
    if api_key:
        params.append(("api_key", api_key))
    url = "https://api.digitalnz.org/v3/records.json?" + urllib.parse.urlencode(params)
    return parse_digital_nz_records(_get_json(url))


# --- NZPAM Geodata Catalogue ----------------------------------------------


@dataclass
class NzpamGeodataService:
    name: str
    type: str


@dataclass
class NzpamGeodataCatalogue:
    current_version: str
    folders: List[str]
    services: List[NzpamGeodataService]


def parse_nzpam_geodata_services(payload: Any) -> NzpamGeodataCatalogue:
    source = "NZPAM Geodata Catalogue"
    root = _require_dict(payload, source, "invalid services payload")
    version = root.get("currentVersion")
    if not isinstance(version, (str, int, float)) or isinstance(version, bool):
        raise NzSourceParseError(source, "invalid currentVersion")
    folders = _require_string_list(root.get("folders", []), source, "folders")
    services: List[NzpamGeodataService] = []
    for item in _require_list(root.get("services"), source, "invalid services payload"):
        service = _require_dict(item, source, "invalid service")
        services.append(
            NzpamGeodataService(
                name=_require_str(service.get("name"), source, "service name"),
                type=_require_str(service.get("type"), source, "service type"),
            )
        )
    return NzpamGeodataCatalogue(
        current_version=str(version), folders=folders, services=services
    )


def fetch_nzpam_geodata_services() -> NzpamGeodataCatalogue:
    return parse_nzpam_geodata_services(
        _get_json("https://gis.nzpam.govt.nz/server/rest/services/Public?f=pjson")
    )


# --- Waka Kotahi holiday hotspots -----------------------------------------


@dataclass
class NztaHolidayHotspot:
    holiday_name: str
    region_title: str
    title: str
    latitude: float
    longitude: float


def parse_nzta_holiday_hotspots(payload: Any) -> List[NztaHolidayHotspot]:
    source = "Waka Kotahi"
    root = _require_dict(payload, source, "invalid hotspot map")
    hotspots: List[NztaHolidayHotspot] = []
    for holiday in root.values():
        collection = _require_dict(holiday, source, "invalid holiday collection")
        if collection.get("type") != "FeatureCollection":
            raise NzSourceParseError(source, "invalid holiday collection")
        for feature in _require_list(collection.get("features"), source, "invalid features"):
            item = _require_dict(feature, source, "invalid hotspot")
            properties = _require_dict(item.get("properties"), source, "invalid properties")
            geometry = _require_dict(item.get("geometry"), source, "invalid geometry")
            coordinates = _require_list(geometry.get("coordinates"), source, "invalid coordinates")
            hotspots.append(
                NztaHolidayHotspot(
                    holiday_name=_require_str(
                        properties.get("holidayName"), source, "holidayName"
                    ),
                    region_title=_require_str(
                        properties.get("RegionTitle"), source, "RegionTitle"
                    ),
                    title=_require_str(properties.get("Title"), source, "Title"),
                    longitude=_require_number(coordinates[0], source, "longitude"),
                    latitude=_require_number(coordinates[1], source, "latitude"),
                )
            )
    return hotspots


def fetch_nzta_holiday_hotspots() -> List[NztaHolidayHotspot]:
    return parse_nzta_holiday_hotspots(
        _get_json(
            "https://www.journeys.nzta.govt.nz/api/hotspots",
            {"Accept": "application/json"},
        )
    )


# --- Stats NZ Geographic Data Service -------------------------------------


@dataclass
class StatsNzGeographicLayer:
    id: int
    title: str
    url: str
    type: str
    first_published_at: str
    published_at: str
    featured_at: Optional[str]
    services_url: str
    public_access: str
    capabilities: List[str]
    permissions: List[str]


def parse_stats_nz_geographic_layers(payload: Any) -> List[StatsNzGeographicLayer]:
    source = "Stats NZ Geographic Data Service"
    rows = _require_list(payload, source, "invalid layer search response")
    layers: List[StatsNzGeographicLayer] = []
    for row in rows:
        layer = _require_dict(row, source, "invalid layer")
        layer_id = layer.get("id")
        if not isinstance(layer_id, int) or isinstance(layer_id, bool):
            raise NzSourceParseError(source, "invalid layer id")
        layers.append(
            StatsNzGeographicLayer(
                id=layer_id,
                title=_require_str(layer.get("title"), source, "title"),
                url=_require_str(layer.get("url"), source, "url"),
                type=_require_str(layer.get("type"), source, "type"),
                first_published_at=_require_str(
                    layer.get("first_published_at"), source, "first_published_at"
                ),
                published_at=_require_str(layer.get("published_at"), source, "published_at"),
                featured_at=_optional_str_or_none(layer.get("featured_at")),
                services_url=_require_str(layer.get("services"), source, "services"),
                public_access=_require_str(layer.get("public_access"), source, "public_access"),
                capabilities=_require_string_list(
                    layer.get("user_capabilities", []), source, "user_capabilities"
                ),
                permissions=_require_string_list(
                    layer.get("user_permissions", []), source, "user_permissions"
                ),
            )
        )
    return layers


def fetch_stats_nz_geographic_layers() -> List[StatsNzGeographicLayer]:
    return parse_stats_nz_geographic_layers(
        _get_json("https://datafinder.stats.govt.nz/services/api/v1/layers?search=meshblock")
    )


# --- Whanganui GeoNode -----------------------------------------------------


@dataclass
class WhanganuiGeoNodeExtent:
    coords: List[float]
    srid: str


@dataclass
class WhanganuiGeoNodeDataset:
    key: str
    name: str
    title: str
    abstract: str
    subtype: str
    date: str
    last_updated: str
    detail_url: str
    download_url: str
    workspace: str
    license_identifier: str
    extent: WhanganuiGeoNodeExtent
    owner_username: str
    owner_email: str


@dataclass
class WhanganuiGeoNodeResult:
    total: int
    page: int
    page_size: int
    datasets: List[WhanganuiGeoNodeDataset]


def parse_whanganui_geonode_datasets(payload: Any) -> WhanganuiGeoNodeResult:
    source = "Whanganui GeoNode"
    root = _require_dict(payload, source, "invalid dataset list")
    datasets: List[WhanganuiGeoNodeDataset] = []
    for row in _require_list(root.get("datasets"), source, "invalid dataset list"):
        dataset = _require_dict(row, source, "invalid dataset")
        license_value = dataset.get("license")
        license_identifier = ""
        if isinstance(license_value, dict):
            identifier = license_value.get("identifier")
            if isinstance(identifier, str):
                license_identifier = identifier
        extent = _require_dict(dataset.get("extent"), source, "invalid extent")
        coords = _require_list(extent.get("coords"), source, "invalid extent")
        owner = _require_dict(dataset.get("owner"), source, "invalid owner")
        datasets.append(
            WhanganuiGeoNodeDataset(
                key=_require_str(dataset.get("pk"), source, "pk"),
                name=_require_str(dataset.get("name"), source, "name"),
                title=_require_str(dataset.get("title"), source, "title"),
                abstract=_require_str(dataset.get("abstract"), source, "abstract"),
                subtype=_require_str(dataset.get("subtype"), source, "subtype"),
                date=_require_str(dataset.get("date"), source, "date"),
                last_updated=_require_str(dataset.get("last_updated"), source, "last_updated"),
                detail_url=_require_str(dataset.get("detail_url"), source, "detail_url"),
                download_url=_require_str(dataset.get("download_url"), source, "download_url"),
                workspace=_require_str(dataset.get("workspace"), source, "workspace"),
                license_identifier=license_identifier,
                extent=WhanganuiGeoNodeExtent(
                    coords=[
                        _require_number(value, source, "coord") for value in coords
                    ],
                    srid=_require_str(extent.get("srid"), source, "srid"),
                ),
                owner_username=_require_str(owner.get("username"), source, "username"),
                owner_email=_require_str(owner.get("email"), source, "email"),
            )
        )
    total = root.get("total")
    page = root.get("page")
    page_size = root.get("page_size")
    if (
        not isinstance(total, int)
        or isinstance(total, bool)
        or not isinstance(page, int)
        or isinstance(page, bool)
        or not isinstance(page_size, int)
        or isinstance(page_size, bool)
    ):
        raise NzSourceParseError(source, "invalid paging fields")
    return WhanganuiGeoNodeResult(
        total=total, page=page, page_size=page_size, datasets=datasets
    )


def fetch_whanganui_geonode_datasets() -> WhanganuiGeoNodeResult:
    return parse_whanganui_geonode_datasets(
        _get_json("https://geonode.whanganui.govt.nz/api/v2/datasets/?page_size=100")
    )


# --- Adapters --------------------------------------------------------------


def parse_mfe_layers(payload: Any) -> List[LayerRecord]:
    return parse_layer_search(payload, "MfE")


def fetch_mfe_layers() -> List[LayerRecord]:
    return _search_layers("MfE", "https://data.mfe.govt.nz/services/api/v1/layers", "water")


def parse_lris_layers(payload: Any) -> List[LayerRecord]:
    return parse_layer_search(payload, "LRIS")


def fetch_lris_layers() -> List[LayerRecord]:
    return _search_layers("LRIS", "https://lris.scinfo.org.nz/services/api/v1/layers", "soil")


def parse_lris_basemaps(payload: Any) -> WmsCapabilities:
    return parse_wms_capabilities(str(payload), "LRIS basemaps")


def fetch_lris_basemaps() -> WmsCapabilities:
    return parse_lris_basemaps(
        _get_text("https://maps.scinfo.org.nz/basemaps/wms?service=WMS&request=GetCapabilities")
    )


def parse_niwa_rec_capabilities(payload: Any) -> WmsCapabilities:
    return parse_wms_capabilities(str(payload), "NIWA REC")


def fetch_niwa_rec_capabilities() -> WmsCapabilities:
    return parse_niwa_rec_capabilities(
        _get_text("https://geoserver.niwa.co.nz/rec/wms?service=WMS&request=GetCapabilities")
    )


def parse_auckland_transport_open_data_catalogue(payload: Any) -> DcatCatalogue:
    return parse_dcat_catalogue(payload, "Auckland Transport open data")


def fetch_auckland_transport_open_data_catalogue() -> DcatCatalogue:
    return fetch_dcat_catalogue(
        "Auckland Transport open data",
        "https://data-atgis.opendata.arcgis.com/api/feed/dcat-us/1.1.json",
    )


def parse_canterbury_maps_catalogue(payload: Any) -> DcatCatalogue:
    return parse_dcat_catalogue(payload, "Canterbury Maps")


def fetch_canterbury_maps_catalogue() -> DcatCatalogue:
    return fetch_dcat_catalogue(
        "Canterbury Maps", "https://opendata.canterburymaps.govt.nz/api/feed/dcat-us/1.1.json"
    )


def parse_christchurch_open_data_catalogue(payload: Any) -> DcatCatalogue:
    return parse_dcat_catalogue(payload, "Christchurch open data")


def fetch_christchurch_open_data_catalogue() -> DcatCatalogue:
    return fetch_dcat_catalogue(
        "Christchurch open data",
        "https://opendata-christchurchcity.hub.arcgis.com/api/feed/dcat-us/1.1.json",
    )


def parse_nzta_open_data_catalogue(payload: Any) -> DcatCatalogue:
    return parse_dcat_catalogue(payload, "NZTA open data")


def fetch_nzta_open_data_catalogue() -> DcatCatalogue:
    return fetch_dcat_catalogue(
        "NZTA open data", "https://opendata-nzta.opendata.arcgis.com/api/feed/dcat-us/1.1.json"
    )


def parse_wellington_city_open_data_catalogue(payload: Any) -> DcatCatalogue:
    return parse_dcat_catalogue(payload, "Wellington City open data")


def fetch_wellington_city_open_data_catalogue() -> DcatCatalogue:
    return fetch_dcat_catalogue(
        "Wellington City open data",
        "https://data-wcc.opendata.arcgis.com/api/feed/dcat-us/1.1.json",
    )


geonet_felt_rapid_adapter = NzDataAdapter(
    id="geonet-felt-rapid",
    name="GeoNet felt rapid reports",
    auth="none",
    description="Reported shaking locations and Modified Mercalli intensity totals.",
    fetch_live=lambda _api_key: fetch_geonet_felt_rapid(),
    parse=parse_geonet_felt_rapid,
    load_fixture=lambda: parse_geonet_felt_rapid(
        read_fixture_json("geonet-felt-rapid-2026-11-16.json")
    ),
    license=NzSourceLicense(
        title="Creative Commons Attribution 3.0 New Zealand",
        url="https://creativecommons.org/licenses/by/3.0/nz/",
        attribution=(
            "GeoNet, a collaboration between NHC Toka Tū Ake and Earth Sciences New Zealand"
        ),
    ),
)

infoshare_adapter = NzDataAdapter(
    id="infoshare",
    name="Stats NZ Infoshare table catalogue",
    auth="none",
    description="Searches Infoshare tables by keyword, with folder and last-updated details.",
    fetch_live=lambda _api_key: search_infoshare_tables("employment"),
    parse=parse_infoshare_search_results,
    load_fixture=lambda: parse_infoshare_search_results(
        read_fixture_text("infoshare-search-employment-2026-11-06.html")
    ),
)

nz_gazette_adapter = NzDataAdapter(
    id="nz-gazette",
    name="New Zealand Gazette",
    auth="none",
    description="Latest New Zealand Gazette notices, newest first, through the DigitalNZ API.",
    fetch_live=lambda api_key: fetch_nz_gazette_notices(api_key),
    parse=parse_digital_nz_records,
    load_fixture=lambda: parse_digital_nz_records(read_fixture_json("nz-gazette-2026-11-16.json")),
)

arcgis_hub_adapter = NzDataAdapter(
    id="arcgis",
    name="ArcGIS Hub open data",
    auth="none",
    description=(
        "Searches NZ open data published on ArcGIS Hub "
        "(Auckland Council, WCC, Canterbury, NZTA)."
    ),
    fetch_live=lambda _api_key: fetch_arcgis_hub_collections(),
    parse=parse_arcgis_hub_result,
    load_fixture=lambda: ArcgisHubResult(
        kind="datasets",
        datasets=parse_arcgis_hub_datasets(
            read_fixture_json(
                "arcgis-hub-data-aucklandcouncil.opendata.arcgis.com-"
                "datasets-parks-2026-08-25.json"
            )
        ),
    ),
)

auckland_museum_adapter = NzDataAdapter(
    id="auckland-museum",
    name="Auckland Museum",
    auth="none",
    description="Search Auckland Museum collections online records and linked media.",
    fetch_live=lambda _api_key: fetch_auckland_museum_records(
        "ice axe edmund hillary", 20
    ),
    parse=parse_auckland_museum_records,
    load_fixture=lambda: parse_auckland_museum_records(
        read_fixture_json("auckland-museum-ice-axe-2026-11-16.json")
    ),
)

lawa_adapter = NzDataAdapter(
    id="lawa",
    name="LAWA river quality sites",
    auth="none",
    description="River quality monitoring sites from Land, Air, Water Aotearoa (LAWA).",
    fetch_live=lambda _api_key: fetch_lawa_river_quality_sites(),
    parse=parse_lawa_river_quality_sites,
    load_fixture=lambda: parse_lawa_river_quality_sites(
        read_fixture_json("lawa-river-quality-sites-2026-08-25.json")
    ),
)

charities_register_adapter = NzDataAdapter(
    id="charities-register",
    name="Charities Register (DIA)",
    auth="none",
    description="Search New Zealand registered charities by name through the open OData API.",
    fetch_live=lambda _api_key: search_charities_register("red cross"),
    parse=parse_charities_register,
    load_fixture=lambda: parse_charities_register(
        read_fixture_json("charities-register-red-cross-2026-11-16.json")
    ),
    license=NzSourceLicense(
        title="Creative Commons Attribution 3.0 New Zealand",
        url="https://creativecommons.org/licenses/by/3.0/nz/",
        attribution="Charities Register Open Data (DIA)",
    ),
)

mbie_open_data_adapter = NzDataAdapter(
    id="mbie-open-data",
    name="MBIE open data",
    auth="none",
    description="MBIE datasets and downloadable resources from the national open data catalogue.",
    fetch_live=lambda _api_key: fetch_mbie_open_data_datasets(),
    parse=parse_mbie_open_data_datasets,
    load_fixture=lambda: parse_mbie_open_data_datasets(
        read_fixture_json("mbie-open-data-2026-11-07.json")
    ),
)

mfe_adapter = NzDataAdapter(
    id="mfe",
    name="MfE Data Service catalogue",
    auth="none",
    description="Searches Ministry for the Environment layers (water, land, climate).",
    fetch_live=lambda _api_key: fetch_mfe_layers(),
    parse=parse_mfe_layers,
    load_fixture=lambda: parse_mfe_layers(
        read_fixture_json("mfe-layer-search-water-2026-08-25.json")
    ),
)

lris_adapter = NzDataAdapter(
    id="lris",
    name="LRIS (Landcare Research) catalogue",
    auth="none",
    description="Searches Landcare Research layers (soil, land cover, ecosystems).",
    fetch_live=lambda _api_key: fetch_lris_layers(),
    parse=parse_lris_layers,
    load_fixture=lambda: parse_lris_layers(
        read_fixture_json("lris-layer-search-soil-2026-08-25.json")
    ),
)

lris_basemaps_adapter = NzDataAdapter(
    id="lris-basemaps",
    name="LRIS topographic basemaps",
    auth="none",
    description="Landcare Research topographic basemap layers and their WMS metadata.",
    fetch_live=lambda _api_key: fetch_lris_basemaps(),
    parse=parse_lris_basemaps,
    load_fixture=lambda: parse_lris_basemaps(
        read_fixture_text("lris-basemaps-wms-2026-11-08.xml")
    ),
)

niwa_rec_adapter = NzDataAdapter(
    id="niwa-rec",
    name="NIWA River Environment Classification",
    auth="none",
    description="River Environment Classification (REC) layers and their WMS metadata.",
    fetch_live=lambda _api_key: fetch_niwa_rec_capabilities(),
    parse=parse_niwa_rec_capabilities,
    load_fixture=lambda: parse_niwa_rec_capabilities(
        read_fixture_text("niwa-rec-wms-2026-11-08.xml")
    ),
)

stats_nz_geographic_adapter = NzDataAdapter(
    id="stats-nz-geographic",
    name="Stats NZ Geographic Data Service",
    auth="none",
    description="Searches Stats NZ geographic layers published on datafinder.",
    fetch_live=lambda _api_key: fetch_stats_nz_geographic_layers(),
    parse=parse_stats_nz_geographic_layers,
    load_fixture=lambda: parse_stats_nz_geographic_layers(
        read_fixture_json("stats-nz-geographic-meshblock-2026-11-08.json")
    ),
)

whanganui_geospatial_adapter = NzDataAdapter(
    id="whanganui-geospatial",
    name="Whanganui District Council GeoNode",
    auth="none",
    description="Whanganui District Council geospatial datasets and their licence metadata.",
    fetch_live=lambda _api_key: fetch_whanganui_geonode_datasets(),
    parse=parse_whanganui_geonode_datasets,
    load_fixture=lambda: parse_whanganui_geonode_datasets(
        read_fixture_json("whanganui-geonode-datasets-2026-11-08.json")
    ),
)

christchurch_open_data_adapter = NzDataAdapter(
    id="christchurch-open-data",
    name="Christchurch City open data",
    auth="none",
    description="DCAT 1.1 catalogue of Christchurch City Council open datasets.",
    fetch_live=lambda _api_key: fetch_christchurch_open_data_catalogue(),
    parse=parse_christchurch_open_data_catalogue,
    load_fixture=lambda: parse_christchurch_open_data_catalogue(
        read_fixture_json("christchurch-open-data-2026-11-08.json")
    ),
)

auckland_transport_open_data_adapter = NzDataAdapter(
    id="auckland-transport-open-data",
    name="Auckland Transport open data",
    auth="none",
    description="DCAT 1.1 catalogue of Auckland Transport open GIS datasets.",
    fetch_live=lambda _api_key: fetch_auckland_transport_open_data_catalogue(),
    parse=parse_auckland_transport_open_data_catalogue,
    load_fixture=lambda: parse_auckland_transport_open_data_catalogue(
        read_fixture_json("auckland-transport-open-data-2026-11-08.json")
    ),
)

nzta_adapter = NzDataAdapter(
    id="nzta",
    name="Waka Kotahi holiday hotspots",
    auth="none",
    description="Predicted busy holiday journey hotspots from the NZTA journeys API.",
    fetch_live=lambda _api_key: fetch_nzta_holiday_hotspots(),
    parse=parse_nzta_holiday_hotspots,
    load_fixture=lambda: parse_nzta_holiday_hotspots(
        read_fixture_json("nzta-holiday-hotspots-2026-08-25.json")
    ),
)

nzta_open_data_adapter = NzDataAdapter(
    id="nzta-open-data",
    name="Waka Kotahi open data hub",
    auth="none",
    description="DCAT 1.1 catalogue of Waka Kotahi (NZTA) transport and road datasets.",
    fetch_live=lambda _api_key: fetch_nzta_open_data_catalogue(),
    parse=parse_nzta_open_data_catalogue,
    load_fixture=lambda: parse_nzta_open_data_catalogue(
        read_fixture_json("nzta-open-data-2026-10-05.json")
    ),
)

canterbury_maps_adapter = NzDataAdapter(
    id="canterbury-maps",
    name="Canterbury Maps open data",
    auth="none",
    description="DCAT 1.1 catalogue of Environment Canterbury and partner geospatial datasets.",
    fetch_live=lambda _api_key: fetch_canterbury_maps_catalogue(),
    parse=parse_canterbury_maps_catalogue,
    load_fixture=lambda: parse_canterbury_maps_catalogue(
        read_fixture_json("canterbury-maps-2026-11-08.json")
    ),
)

wellington_city_open_data_adapter = NzDataAdapter(
    id="wellington-city-open-data",
    name="Wellington City open data",
    auth="none",
    description="DCAT 1.1 catalogue of Wellington City Council geospatial datasets.",
    fetch_live=lambda _api_key: fetch_wellington_city_open_data_catalogue(),
    parse=parse_wellington_city_open_data_catalogue,
    load_fixture=lambda: parse_wellington_city_open_data_catalogue(
        read_fixture_json("wellington-city-open-data-2026-11-08.json")
    ),
)

environment_canterbury_open_data_adapter = NzDataAdapter(
    id="environment-canterbury-open-data",
    name="Environment Canterbury open data",
    auth="none",
    description=(
        "Catalogue of Environment Canterbury environmental monitoring datasets for Canterbury."
    ),
    fetch_live=lambda _api_key: fetch_ecan_catalogue_page(1),
    parse=parse_ecan_catalogue_page,
    load_fixture=lambda: parse_ecan_catalogue_page(
        read_fixture_text("environment-canterbury-open-data-catalogue-2026-11-18.html")
    ),
)

electricity_authority_adapter = NzDataAdapter(
    id="electricity-authority",
    name="Electricity Authority downloadable datasets",
    auth="none",
    description="First page of the public Electricity Authority dataset container listing.",
    fetch_live=lambda _api_key: fetch_electricity_authority_datasets(),
    parse=lambda payload: parse_electricity_authority_datasets(str(payload)),
    load_fixture=lambda: parse_electricity_authority_datasets(
        read_fixture_text("electricity-authority-datasets-2026-11-08.xml")
    ),
)

ev_roam_adapter = NzDataAdapter(
    id="ev-roam",
    name="EV Roam charging stations (NZTA)",
    auth="none",
    description="Public electric vehicle charging station locations and connector details.",
    fetch_live=lambda _api_key: fetch_ev_roam_charging_stations(),
    parse=parse_ev_roam_charging_stations,
    load_fixture=lambda: parse_ev_roam_charging_stations(
        read_fixture_json("ev-roam-charging-stations-2026-11-16.json")
    ),
    license=NzSourceLicense(
        title="Creative Commons Attribution 4.0 International",
        url="https://creativecommons.org/licenses/by/4.0/",
        attribution="Waka Kotahi NZ Transport Agency",
    ),
)

nzpam_geodata_adapter = NzDataAdapter(
    id="nzpam-geodata",
    name="NZPAM Geodata Catalogue",
    auth="none",
    description="Public petroleum and minerals geospatial services from the NZPAM ArcGIS server.",
    fetch_live=lambda _api_key: fetch_nzpam_geodata_services(),
    parse=parse_nzpam_geodata_services,
    load_fixture=lambda: parse_nzpam_geodata_services(
        read_fixture_json("nzpam-geodata-services-2026-11-08.json")
    ),
)


PORT_ADAPTERS: List[NzDataAdapter] = [
    geonet_felt_rapid_adapter,
    infoshare_adapter,
    nz_gazette_adapter,
    arcgis_hub_adapter,
    auckland_museum_adapter,
    lawa_adapter,
    charities_register_adapter,
    mbie_open_data_adapter,
    mfe_adapter,
    lris_adapter,
    lris_basemaps_adapter,
    niwa_rec_adapter,
    stats_nz_geographic_adapter,
    whanganui_geospatial_adapter,
    christchurch_open_data_adapter,
    auckland_transport_open_data_adapter,
    nzta_adapter,
    nzta_open_data_adapter,
    canterbury_maps_adapter,
    wellington_city_open_data_adapter,
    environment_canterbury_open_data_adapter,
    electricity_authority_adapter,
    ev_roam_adapter,
    nzpam_geodata_adapter,
]
