# arcgis-feature-pager

Paged downloader for ArcGIS FeatureServer to GeoJSON & CSV with geometry support.

This tool enables efficient downloading of large ArcGIS FeatureServer/MapServer layers by handling pagination automatically and exporting data to both GeoJSON and CSV formats with proper geometry representation.

## Features

- Automatic pagination handling for large datasets
- Export to GeoJSON and CSV formats
- Multiple geometry representation options (WKT or XY coordinates)
- Configurable page size and retry logic
- Comprehensive logging to both console and file
- Environment-based configuration
- Token authentication support for secured services

## Installation

### For Development

```bash
# Clone or navigate to the project directory
cd arcgis-feature-pager

# Install with Poetry
poetry install

# Verify installation
poetry run arcgis-pager --help
```

### For Use in Other Projects

You can install this package from the local directory or add it as a dependency:

```bash
# Install directly using pip in another environment
pip install /path/to/arcgis-feature-pager

# Or add to another Poetry project
poetry add /path/to/arcgis-feature-pager

# Or install in editable mode for development
pip install -e /path/to/arcgis-feature-pager
```

## Configuration

Copy `.env.example` to `.env` and customize as needed:

```bash
cp .env.example .env
```

Available configuration options:

- `PROJECT_NAME`: Project identifier (default: arcgis-feature-pager)
- `ENVIRONMENT`: Environment mode (default: development)
- `DEBUG`: Enable debug mode (default: False)
- `LOG_LEVEL`: Logging level (default: INFO)
- `DEFAULT_PAGE_SIZE`: Default page size for pagination (default: 2000)
- `DEFAULT_SLEEP`: Sleep time between requests in seconds (default: 0.3)
- `MAX_RETRIES`: Maximum number of retry attempts (default: 3)
- `ARCGIS_TOKEN`: Optional authentication token for secured services


## Usage

### Basic Usage

```bash
poetry run arcgis-pager \
  --service "https://services1.arcgis.com/CD5mKowwN6nIaqd8/arcgis/rest/services/project_renewable_us_substations_2022/FeatureServer" \
  --layer-id 10 \
  --where "1=1" \
  --out-geojson substations_all.geojson \
  --out-csv substations_2022.csv \
  --csv-geom wkt
```

### Command-Line Options

- `--service TEXT`: ArcGIS service root URL (FeatureServer or MapServer) [required]
- `--layer-id INTEGER`: Layer ID to download [required]
- `--token TEXT`: ArcGIS authentication token (if required)
- `--where TEXT`: SQL where clause (default: "1=1")
- `--bbox TEXT`: Optional bounding box (EPSG:4326) as minx,miny,maxx,maxy
- `--page-size INTEGER`: Records per page (default: 2000)
- `--out-geojson TEXT`: Output GeoJSON file path (default: substations_all.geojson)
- `--out-csv TEXT`: Output CSV file path (default: substations_2022.csv)
- `--csv-geom [wkt|xy]`: Geometry format in CSV (default: wkt)
- `--max-pages INTEGER`: Limit number of pages for debugging
- `--sleep FLOAT`: Sleep time between requests in seconds (default: 0.3)
- `-h, --help`: Show help message

### Examples

**Download with spatial filter:**

```bash
poetry run arcgis-pager \
  --service "https://example.com/arcgis/rest/services/MyService/FeatureServer" \
  --layer-id 0 \
  --bbox "-122.5,37.7,-122.3,37.8" \
  --out-geojson filtered.geojson \
  --out-csv filtered.csv
```

**Download with attribute filter:**

```bash
poetry run arcgis-pager \
  --service "https://example.com/arcgis/rest/services/MyService/FeatureServer" \
  --layer-id 0 \
  --where "VOLTAGE >= 69" \
  --out-geojson high_voltage.geojson \
  --out-csv high_voltage.csv
```

**Download with authentication:**

```bash
poetry run arcgis-pager \
  --service "https://example.com/arcgis/rest/services/MyService/FeatureServer" \
  --layer-id 0 \
  --token "your_token_here" \
  --out-geojson secured.geojson \
  --out-csv secured.csv
```

**Use XY coordinates instead of WKT:**

```bash
poetry run arcgis-pager \
  --service "https://example.com/arcgis/rest/services/MyService/FeatureServer" \
  --layer-id 0 \
  --csv-geom xy \
  --out-geojson data.geojson \
  --out-csv data.csv
```

### Using from Another Project

Once installed, you can use it from any directory:

```bash
# If installed globally or in the active environment
arcgis-pager --service "..." --layer-id 0

# Or with full path to the Poetry environment
/path/to/arcgis-feature-pager/.venv/bin/arcgis-pager --service "..." --layer-id 0
```

You can also import the package in Python:

```python
from arcgis_pager import config, logger
from arcgis_pager.cli import main

# Use the logger
logger.info("Starting download")

# Access configuration
print(config.DEFAULT_PAGE_SIZE)
```

## Logging

Logs are written to both:
- **Console (stdout)**: INFO level and above with simple formatting
- **Log files**: `log/arcgis-feature-pager_YYYYMMDD.log` with DEBUG level and detailed formatting

Log files are automatically created in the `log/` directory and are organized by date.

