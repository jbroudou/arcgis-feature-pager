import json
import math
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import click
import requests
from requests.adapters import HTTPAdapter
from tenacity import retry, stop_after_attempt, wait_exponential_jitter
from shapely.geometry import shape, Point, LineString, Polygon, mapping
from shapely.geometry.base import BaseGeometry


def build_session(timeout: int = 60) -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": "arcgis-feature-pager/0.1"})
    adapter = HTTPAdapter(pool_connections=10, pool_maxsize=20, max_retries=0)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    s.request_timeout = timeout  # type: ignore
    return s


def feature_count(fc: dict) -> int:
    try:
        feats = fc.get("features", [])
        return len(feats) if isinstance(feats, list) else 0
    except Exception:
        return 0


def is_valid_fc(fc: dict) -> bool:
    return isinstance(fc, dict) and fc.get("type") == "FeatureCollection" and isinstance(fc.get("features"), list)


def to_wkt(geom: Optional[dict]) -> Optional[str]:
    if geom is None:
        return None
    try:
        g = shape(geom)
        return g.wkt
    except Exception:
        return None


def bbox_param(bbox: Optional[str]) -> Optional[Tuple[str, Dict[str, str]]]:
    """
    bbox string: "minx,miny,maxx,maxy" in EPSG:4326 (lon/lat)
    """
    if not bbox:
        return None
    parts = [p.strip() for p in bbox.split(",")]
    if len(parts) != 4:
        raise click.BadParameter("BBOX must be four comma-separated numbers: minx,miny,maxx,maxy")
    return "geometry", {
        "geometry": ",".join(parts),
        "geometryType": "esriGeometryEnvelope",
        "inSR": "4326",
        "spatialRel": "esriSpatialRelIntersects",
    }


@retry(stop=stop_after_attempt(5), wait=wait_exponential_jitter(1, 5))
def post_page(
    session: requests.Session,
    url: str,
    form: Dict[str, str],
    timeout: int = 120,
) -> dict:
    resp = session.post(url, data=form, timeout=timeout)
    # ArcGIS error pages sometimes return 200 with HTML. If not JSON, raise to trigger retry.
    try:
        data = resp.json()
    except Exception:
        resp.raise_for_status()  # will raise HTTP error if not 200; else we force a retry
        raise RuntimeError("Non-JSON response")
    if "error" in data:
        # Raise to retry transient server-side issues. Many 400s are persistent, so we still raise.
        raise RuntimeError(f"ArcGIS error: {data['error']}")
    return data


def merge_features(feature_collections: List[dict]) -> dict:
    merged = {"type": "FeatureCollection", "features": []}
    for fc in feature_collections:
        if is_valid_fc(fc):
            merged["features"].extend(fc["features"])
    return merged


def write_geojson(fc: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False)


def write_csv_wkt(fc: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    feats = fc.get("features", [])
    # Collect union of keys for header
    prop_keys = set()
    for f in feats:
        props = f.get("properties") or {}
        for k in props.keys():
            prop_keys.add(k)
    prop_keys = list(sorted(prop_keys))
    header = ["wkt"] + prop_keys

    with path.open("w", encoding="utf-8") as f:
        f.write(",".join([csv_escape(h) for h in header]) + "\n")
        for ftr in feats:
            geom = ftr.get("geometry")
            wkt = to_wkt(geom) or ""
            props = ftr.get("properties") or {}
            row = [wkt] + [str(props.get(k, "")).replace("\n", " ").replace("\r", " ") for k in prop_keys]
            f.write(",".join([csv_escape(v) for v in row]) + "\n")


def write_csv_xy(fc: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    feats = fc.get("features", [])
    # Collect union of keys for header
    prop_keys = set()
    for f in feats:
        props = f.get("properties") or {}
        for k in props.keys():
            prop_keys.add(k)
    prop_keys = list(sorted(prop_keys))
    header = ["x", "y"] + prop_keys

    with path.open("w", encoding="utf-8") as f:
        f.write(",".join([csv_escape(h) for h in header]) + "\n")
        for ftr in feats:
            geom = ftr.get("geometry")
            x, y = "", ""
            if geom and geom.get("type") == "Point":
                coords = geom.get("coordinates")
                if isinstance(coords, (list, tuple)) and len(coords) >= 2:
                    x = coords[0]
                    y = coords[1]
            props = ftr.get("properties") or {}
            row = [x, y] + [str(props.get(k, "")).replace("\n", " ").replace("\r", " ") for k in prop_keys]
            f.write(",".join([csv_escape(str(v)) for v in row]) + "\n")


def csv_escape(value: str) -> str:
    needs_quote = ("," in value) or ('"' in value) or ("\n" in value)
    if '"' in value:
        value = value.replace('"', '""')
    return f'"{value}"' if needs_quote else value


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option(
    "--service",
    required=True,
    help="ArcGIS service root (FeatureServer or MapServer), e.g. https://.../FeatureServer",
)
@click.option("--layer-id", required=True, type=int, help="Layer ID (e.g. 10)")
@click.option("--token", default=None, help="ArcGIS token if required")
@click.option("--where", "where_clause", default="1=1", show_default=True, help='SQL where, e.g. "VOLTAGE >= 69"')
@click.option(
    "--bbox",
    default=None,
    help="Optional bbox (EPSG:4326) as minx,miny,maxx,maxy; reduces payload & avoids paging",
)
@click.option("--page-size", default=2000, show_default=True, type=int, help="resultRecordCount per page")
@click.option("--out-geojson", default="substations_all.geojson", show_default=True, help="Output GeoJSON path")
@click.option("--out-csv", default="substations_2022.csv", show_default=True, help="Output CSV path")
@click.option(
    "--csv-geom",
    type=click.Choice(["wkt", "xy"], case_sensitive=False),
    default="wkt",
    show_default=True,
    help="Geometry representation in CSV",
)
@click.option("--max-pages", default=None, type=int, help="Stop after N pages (debugging)")
@click.option("--sleep", "sleep_s", default=0.3, show_default=True, type=float, help="Sleep between page requests")
def main(
    service: str,
    layer_id: int,
    token: Optional[str],
    where_clause: str,
    bbox: Optional[str],
    page_size: int,
    out_geojson: str,
    out_csv: str,
    csv_geom: str,
    max_pages: Optional[int],
    sleep_s: float,
):
    """
    Download an ArcGIS FeatureServer/MapServer layer as paged GeoJSON and export CSV with geometry.
    Example:

      arcgis-pager \\
        --service "https://services1.arcgis.com/CD5mKowwN6nIaqd8/arcgis/rest/services/project_renewable_us_substations_2022/FeatureServer" \\
        --layer-id 10 \\
        --where "1=1" \\
        --out-geojson substations_all.geojson \\
        --out-csv substations_2022.csv \\
        --csv-geom wkt
    """
    service = service.rstrip("/")
    query_url = f"{service}/{layer_id}/query"
    session = build_session()

    common = {
        "where": where_clause,
        "outFields": "*",
        "returnGeometry": "true",
        "outSR": "4326",
        "f": "geojson",
    }
    # Prefer ordering by OBJECTID; if it fails, we still can page without order
    common["orderByFields"] = "OBJECTID"

    if token:
        common["token"] = token

    if bbox:
        # Add bbox-related params
        _, bbox_params = bbox_param(bbox)
        common.update(bbox_params)

    offset = 0
    pages: List[dict] = []
    page_num = 0
    while True:
        if max_pages is not None and page_num >= max_pages:
            break

        form = dict(common)
        form["resultRecordCount"] = str(page_size)
        form["resultOffset"] = str(offset)

        try:
            data = post_page(session, query_url, form)
        except Exception as e:
            click.echo(f"⚠️  Page offset {offset} failed: {e}", err=True)
            # Break on persistent errors; you can adjust to continue instead
            break

        if not is_valid_fc(data):
            # Some endpoints return non-GeoJSON unless f=geojson is honored.
            # If the server ignored f=geojson, try ESRI JSON to detect errors.
            if "error" in data:
                click.echo(f"❌ Server error at offset {offset}: {data['error']}", err=True)
                break
            # No features (or not a FeatureCollection)
            cnt = feature_count(data)
            if cnt == 0:
                click.echo("No more features (empty page).")
                break

        cnt = feature_count(data)
        click.echo(f"✅ Page {page_num}  offset={offset}  features={cnt}")
        if cnt == 0:
            break
        pages.append(data)

        # Prepare next page
        offset += page_size
        page_num += 1
        if sleep_s > 0:
            time.sleep(sleep_s)

    if not pages:
        click.echo("No features downloaded. Nothing to write.", err=True)
        sys.exit(2)

    merged = merge_features(pages)
    out_geojson_path = Path(out_geojson)
    write_geojson(merged, out_geojson_path)
    click.echo(f"🗺  Wrote GeoJSON: {out_geojson_path}  (features={feature_count(merged)})")

    out_csv_path = Path(out_csv)
    if csv_geom.lower() == "xy":
        write_csv_xy(merged, out_csv_path)
    else:
        write_csv_wkt(merged, out_csv_path)
    click.echo(f"📄  Wrote CSV: {out_csv_path}")
