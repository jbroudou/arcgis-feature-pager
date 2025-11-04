"""
arcgis-feature-pager - Paged downloader for ArcGIS FeatureServer to GeoJSON & CSV with geometry.

This package provides utilities to download large ArcGIS FeatureServer/MapServer layers
using pagination and export them to GeoJSON and CSV formats with geometry support.
"""

__version__ = "0.1.0"
__author__ = "You <you@example.com>"
__license__ = "MIT"

from .config import config
from .logger import logger

__all__ = ["config", "logger", "__version__"]
