# -*- coding: utf-8 -*-
"""Coordinate transformation utilities for UAV mission planning."""

from qgis.core import (
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsProject,
    QgsPointXY,
    QgsGeometry
)


class CoordinateUtils:
    """Utilities for coordinate system transformations."""

    WGS84_AUTHID = "EPSG:4326"

    @staticmethod
    def get_wgs84_crs() -> QgsCoordinateReferenceSystem:
        """Get WGS84 CRS."""
        return QgsCoordinateReferenceSystem(CoordinateUtils.WGS84_AUTHID)

    @staticmethod
    def get_utm_crs(longitude: float, latitude: float) -> QgsCoordinateReferenceSystem:
        """Get appropriate UTM CRS for given coordinates."""
        zone = int((longitude + 180) / 6) + 1
        if latitude >= 0:
            epsg = 32600 + zone  # Northern hemisphere
        else:
            epsg = 32700 + zone  # Southern hemisphere
        return QgsCoordinateReferenceSystem(f"EPSG:{epsg}")

    @staticmethod
    def create_transform(
        source_crs: QgsCoordinateReferenceSystem,
        dest_crs: QgsCoordinateReferenceSystem
    ) -> QgsCoordinateTransform:
        """Create coordinate transform using project context."""
        return QgsCoordinateTransform(source_crs, dest_crs, QgsProject.instance())

    @staticmethod
    def transform_point(
        point: QgsPointXY,
        source_crs: QgsCoordinateReferenceSystem,
        dest_crs: QgsCoordinateReferenceSystem
    ) -> QgsPointXY:
        """Transform a single point between CRS."""
        if source_crs == dest_crs or source_crs.authid() == dest_crs.authid():
            return point
        transform = CoordinateUtils.create_transform(source_crs, dest_crs)
        return transform.transform(point)

    @staticmethod
    def transform_geometry(
        geometry: QgsGeometry,
        source_crs: QgsCoordinateReferenceSystem,
        dest_crs: QgsCoordinateReferenceSystem
    ) -> QgsGeometry:
        """Transform geometry between CRS."""
        if source_crs == dest_crs or source_crs.authid() == dest_crs.authid():
            return QgsGeometry(geometry)
        geom = QgsGeometry(geometry)
        transform = CoordinateUtils.create_transform(source_crs, dest_crs)
        geom.transform(transform)
        return geom

    @staticmethod
    def get_canvas_crs() -> QgsCoordinateReferenceSystem:
        """Get current map canvas CRS."""
        return QgsProject.instance().crs()
