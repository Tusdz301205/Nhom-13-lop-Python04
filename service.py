"""Compatibility entry point for the composed application services."""
from services.base import text, number
from services.catalog import CatalogService
from services.departures import DotKhoiHanhService
from services.bookings import DatTourService
from services.reports import BaoCaoService
from services.catalog_import import CatalogImportService


class TourService(CatalogService, DotKhoiHanhService, DatTourService, BaoCaoService, CatalogImportService):
    """Single public API retained for existing GUI, demos and V1 callers."""
