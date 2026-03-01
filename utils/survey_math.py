# -*- coding: utf-8 -*-
"""Survey pattern calculation utilities."""

import math
from typing import List, Tuple, Optional, Callable

from qgis.core import (
    QgsGeometry,
    QgsPointXY,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsProject
)

from ..core import MissionWaypoint, AltitudeMode, CameraSpecs
from .coordinate_utils import CoordinateUtils


# Constants
MAX_TRANSECTS = 500
MAX_POINTS_PER_TRANSECT = 1000
DEBUG = True


def debug_print(msg: str) -> None:
    """Print debug message if DEBUG enabled."""
    if DEBUG:
        print(f"[UAV SurveyMath] {msg}")


class SurveyMath:
    """Mathematical calculations for survey grid generation."""

    @staticmethod
    def calculate_angle_from_polygon(
        polygon_geom: QgsGeometry,
        source_crs: Optional[QgsCoordinateReferenceSystem] = None
    ) -> float:
        """Calculate optimal grid angle from polygon's longest edge."""
        if not polygon_geom or polygon_geom.isEmpty():
            return 0

        try:
            wgs84 = CoordinateUtils.get_wgs84_crs()

            if source_crs is None or not source_crs.isValid():
                source_crs = QgsProject.instance().crs()
            if source_crs is None:
                source_crs = wgs84

            centroid = polygon_geom.centroid()
            if centroid.isEmpty():
                return 0
            pt = centroid.asPoint()

            # Convert to WGS84 for UTM zone calculation
            if source_crs.isGeographic():
                lon, lat = pt.x(), pt.y()
            else:
                wgs_pt = CoordinateUtils.transform_point(pt, source_crs, wgs84)
                lon, lat = wgs_pt.x(), wgs_pt.y()

            # Transform to UTM for accurate distance calculations
            utm_crs = CoordinateUtils.get_utm_crs(lon, lat)
            polygon_utm = CoordinateUtils.transform_geometry(polygon_geom, source_crs, utm_crs)

            # Extract vertices
            vertices = []
            if polygon_utm.isMultipart():
                parts = polygon_utm.asMultiPolygon()
                if parts and parts[0]:
                    vertices = parts[0][0]
            else:
                vertices = polygon_utm.asPolygon()
                if vertices:
                    vertices = vertices[0]

            if len(vertices) < 2:
                return 0

            # Find longest edge
            max_length = 0
            best_angle = 0

            for i in range(len(vertices) - 1):
                p1 = vertices[i]
                p2 = vertices[i + 1]
                dx = p2.x() - p1.x()
                dy = p2.y() - p1.y()
                length = math.sqrt(dx*dx + dy*dy)

                if length > max_length:
                    max_length = length
                    angle_rad = math.atan2(dy, dx)
                    best_angle = math.degrees(angle_rad)

            # Normalize to 0-180
            while best_angle < 0:
                best_angle += 180
            while best_angle >= 180:
                best_angle -= 180

            debug_print(f"Auto-detected angle: {best_angle:.1f}° (from edge length {max_length:.1f}m)")
            return best_angle

        except Exception as e:
            debug_print(f"Error calculating angle: {e}")
            return 0

    @staticmethod
    def calculate_spacings(
        camera: CameraSpecs,
        altitude: float,
        overlap_side: float,
        overlap_front: float
    ) -> Tuple[float, float]:
        """Calculate spacing between transects and photo points."""
        fp_w, fp_h = camera.calculate_footprint(altitude)
        debug_print(f"Footprint: {fp_w:.2f} x {fp_h:.2f} m")

        spacing_side = fp_w * (1 - (overlap_side / 100.0))
        spacing_front = fp_h * (1 - (overlap_front / 100.0))

        debug_print(f"Spacings: side={spacing_side:.2f}m, front={spacing_front:.2f}m")
        return spacing_side, spacing_front

    @staticmethod
    def _get_transect_segments(polygon_geom: QgsGeometry, line: QgsGeometry) -> List[List[QgsPointXY]]:
        """Get line segments where transect line intersects polygon."""
        segments = []
        try:
            if not polygon_geom.intersects(line):
                return segments
            intersection = polygon_geom.intersection(line)
            if intersection.isEmpty():
                return segments
            if intersection.isMultipart():
                parts = intersection.asMultiPolyline()
                for part in parts:
                    if len(part) >= 2:
                        segments.append(part)
            else:
                points = intersection.asPolyline()
                if len(points) >= 2:
                    segments.append(points)
        except Exception as e:
            debug_print(f"Error in _get_transect_segments: {e}")
        return segments

    @staticmethod
    def _generate_waypoints_along_segment(
        segment: List[QgsPointXY],
        spacing_front: float,
        flight_altitude: float,
        to_wgs84_transform: Optional[QgsCoordinateTransform],
        reverse_direction: bool = False
    ) -> List[MissionWaypoint]:
        """Generate waypoints along a transect segment."""
        waypoints = []
        if len(segment) < 2 or spacing_front <= 0:
            return waypoints

        try:
            transect_geom = QgsGeometry.fromPolylineXY(segment)
            total_length = transect_geom.length()
            if total_length <= 0:
                return waypoints

            n_points = min(int(total_length / spacing_front) + 1, MAX_POINTS_PER_TRANSECT)
            points_data = []

            for j in range(n_points):
                dist = j * spacing_front
                if dist > total_length:
                    break
                pt_geom = transect_geom.interpolate(dist)
                if pt_geom.isEmpty():
                    continue
                pt = pt_geom.asPoint()

                try:
                    if to_wgs84_transform:
                        transformed = to_wgs84_transform.transform(QgsPointXY(pt.x(), pt.y()))
                        lon, lat = transformed.x(), transformed.y()
                    else:
                        lon, lat = pt.x(), pt.y()

                    if math.isfinite(lon) and math.isfinite(lat):
                        points_data.append((lat, lon))
                except Exception:
                    continue

            if reverse_direction:
                points_data = list(reversed(points_data))

            for lat, lon in points_data:
                wp = MissionWaypoint(lat, lon, flight_altitude, AltitudeMode.RELATIVE)
                waypoints.append(wp)

        except Exception as e:
            debug_print(f"Error in _generate_waypoints_along_segment: {e}")

        return waypoints

    @staticmethod
    def _calculate_single_grid(
        polygon_geom: QgsGeometry,
        angle_deg: float,
        flight_altitude: float,
        spacing_side: float,
        spacing_front: float,
        to_wgs84_transform: Optional[QgsCoordinateTransform]
    ) -> List[MissionWaypoint]:
        """Calculate waypoints for a single grid pattern."""
        debug_print(f"_calculate_single_grid: angle={angle_deg}, alt={flight_altitude}, "
                   f"spacing_side={spacing_side:.2f}, spacing_front={spacing_front:.2f}")

        if polygon_geom.isEmpty():
            debug_print("  polygon_geom is empty!")
            return []
        if spacing_side <= 0 or spacing_front <= 0:
            debug_print(f"  Invalid spacing")
            return []

        # Calculate bounding box diagonal
        bbox = polygon_geom.boundingBox()
        x_min, x_max = bbox.xMinimum(), bbox.xMaximum()
        y_min, y_max = bbox.yMinimum(), bbox.yMaximum()
        diag = math.sqrt((x_max - x_min)**2 + (y_max - y_min)**2)
        debug_print(f"  BBox diagonal: {diag:.1f}m")

        if diag <= 0:
            debug_print("  Diagonal is zero!")
            return []

        # Calculate transect lines
        angle_rad = math.radians(angle_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        perp_cos_a = -sin_a
        perp_sin_a = cos_a

        n_transects = min(int(diag / spacing_side) + 2, MAX_TRANSECTS)
        debug_print(f"  n_transects={n_transects} (limited to {MAX_TRANSECTS})")

        center_x = (x_min + x_max) / 2
        center_y = (y_min + y_max) / 2
        transects_data = []

        for i in range(n_transects):
            offset = (i - n_transects / 2.0 + 0.5) * spacing_side
            offset_x = offset * perp_cos_a
            offset_y = offset * perp_sin_a

            half_diag = diag * 1.2
            p1_x = center_x - half_diag * cos_a + offset_x
            p1_y = center_y - half_diag * sin_a + offset_y
            p2_x = center_x + half_diag * cos_a + offset_x
            p2_y = center_y + half_diag * sin_a + offset_y

            line = QgsGeometry.fromPolylineXY([
                QgsPointXY(p1_x, p1_y),
                QgsPointXY(p2_x, p2_y)
            ])

            segments = SurveyMath._get_transect_segments(polygon_geom, line)
            if segments:
                transects_data.append((offset, segments))

        debug_print(f"  Found {len(transects_data)} transects with intersections")
        transects_data.sort(key=lambda x: x[0])

        # Generate waypoints along transects
        waypoints = []
        for idx, (_, segments) in enumerate(transects_data):
            reverse_dir = (idx % 2 == 1)  # Alternate direction
            for segment in segments:
                wps = SurveyMath._generate_waypoints_along_segment(
                    segment, spacing_front, flight_altitude, to_wgs84_transform, reverse_dir
                )
                waypoints.extend(wps)

        debug_print(f"  Generated {len(waypoints)} waypoints")
        return waypoints

    @staticmethod
    def _calculate_transects(
        polygon_geom: QgsGeometry,
        angle_deg: float,
        flight_altitude: float,
        overlap_side: float,
        overlap_front: float,
        camera: CameraSpecs,
        source_crs: Optional[QgsCoordinateReferenceSystem] = None,
        dem_provider=None,
        project=None,
        use_bbox: bool = False
    ) -> Tuple[List[MissionWaypoint], Optional[str]]:
        """Internal method to calculate transect waypoints."""
        try:
            debug_print("=== _calculate_transects START ===")

            if not polygon_geom or polygon_geom.isEmpty():
                return [], "Polygon geometry is empty"

            debug_print(f"Input geometry valid: {polygon_geom.isGeosValid()}")

            # Get source CRS
            if source_crs is None or not source_crs.isValid():
                source_crs = QgsProject.instance().crs()
            if source_crs is None or not source_crs.isValid():
                source_crs = CoordinateUtils.get_wgs84_crs()

            debug_print(f"Source CRS: {source_crs.authid()}")

            # Get centroid for UTM zone calculation
            centroid = polygon_geom.centroid()
            if centroid.isEmpty():
                return [], "Cannot get centroid"
            centroid_pt = centroid.asPoint()

            wgs84 = CoordinateUtils.get_wgs84_crs()

            if source_crs.isGeographic():
                lon, lat = centroid_pt.x(), centroid_pt.y()
            else:
                try:
                    wgs_pt = CoordinateUtils.transform_point(centroid_pt, source_crs, wgs84)
                    lon, lat = wgs_pt.x(), wgs_pt.y()
                    debug_print(f"Centroid converted to WGS84: lon={lon:.6f}, lat={lat:.6f}")
                except Exception as e:
                    return [], f"Cannot convert to WGS84: {e}"

            if abs(lat) > 90 or abs(lon) > 180:
                return [], f"Invalid coordinates: lat={lat}, lon={lon}"

            # Transform to UTM for calculations
            utm_crs = CoordinateUtils.get_utm_crs(lon, lat)
            if not utm_crs.isValid():
                return [], "Could not create UTM CRS"

            debug_print(f"UTM CRS: {utm_crs.authid()}")

            polygon_utm = CoordinateUtils.transform_geometry(polygon_geom, source_crs, utm_crs)

            if not polygon_utm.isGeosValid():
                polygon_utm = polygon_utm.makeValid()
            if polygon_utm.isEmpty():
                return [], "Geometry empty after validation"

            # Calculate spacings
            spacing_side, spacing_front = SurveyMath.calculate_spacings(
                camera, flight_altitude, overlap_side, overlap_front
            )

            if spacing_side <= 0.1 or spacing_front <= 0.1:
                return [], f"Invalid spacing: side={spacing_side:.2f}m, front={spacing_front:.2f}m"

            if use_bbox:
                bbox = polygon_utm.boundingBox()
                polygon_utm = QgsGeometry.fromRect(bbox)
                debug_print("Using bounding box mode")

            to_wgs84_transform = CoordinateUtils.create_transform(utm_crs, wgs84)

            # Handle multipart geometries
            all_waypoints = []
            if polygon_utm.isMultipart():
                parts = polygon_utm.asMultiPolygon()
                debug_print(f"MultiPolygon with {len(parts) if parts else 0} parts")
                if not parts:
                    return [], "MultiPolygon has no parts"
                for part in parts:
                    part_geom = QgsGeometry.fromPolygonXY(part)
                    if not part_geom.isEmpty():
                        wps = SurveyMath._calculate_single_grid(
                            part_geom, angle_deg, flight_altitude, spacing_side, spacing_front, to_wgs84_transform
                        )
                        all_waypoints.extend(wps)
            else:
                debug_print("Single polygon")
                all_waypoints = SurveyMath._calculate_single_grid(
                    polygon_utm, angle_deg, flight_altitude, spacing_side, spacing_front, to_wgs84_transform
                )

            debug_print(f"=== _calculate_transects END: {len(all_waypoints)} waypoints ===")
            return all_waypoints, None

        except Exception as e:
            debug_print(f"EXCEPTION: {e}")
            import traceback
            traceback.print_exc()
            return [], str(e)

    @staticmethod
    def generate_grid(
        polygon_geom: QgsGeometry,
        angle_deg: float,
        flight_altitude: float,
        overlap_side: float,
        overlap_front: float,
        camera: CameraSpecs,
        source_crs: Optional[QgsCoordinateReferenceSystem] = None,
        dem_provider=None,
        project=None,
        double_grid: bool = False,
        use_bbox: bool = False,
        add_perimeter: bool = False,
        max_waypoints: int = 10000
    ) -> List[MissionWaypoint]:
        """Generate survey grid waypoints for a polygon area."""
        debug_print(f"generate_grid: double={double_grid}, use_bbox={use_bbox}")

        wps1, error = SurveyMath._calculate_transects(
            polygon_geom, angle_deg, flight_altitude, overlap_side, overlap_front,
            camera, source_crs, dem_provider, project, use_bbox
        )

        if error:
            debug_print(f"ERROR: {error}")
            return []

        wps1 = wps1 or []
        debug_print(f"First grid: {len(wps1)} waypoints")

        # Generate second grid for double grid pattern
        if double_grid and len(wps1) < max_waypoints:
            angle_2 = angle_deg + 90
            wps2, error2 = SurveyMath._calculate_transects(
                polygon_geom, angle_2, flight_altitude, overlap_side, overlap_front,
                camera, source_crs, dem_provider, project, use_bbox
            )
            wps2 = wps2 or []
            debug_print(f"Second grid: {len(wps2)} waypoints")
            wps1.extend(wps2)

        result = wps1[:max_waypoints]
        debug_print(f"Total waypoints: {len(result)}")
        return result
