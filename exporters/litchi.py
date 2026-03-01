# -*- coding: utf-8 -*-
"""Litchi mission CSV exporter."""

import csv
import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core import Mission, AltitudeMode


class LitchiExporter:
    """Export missions to Litchi CSV format."""

    HEADERS = [
        "latitude", "longitude", "altitude(m)", "heading(deg)", 
        "curvesize(m)", "rotationdir", "gimbalmode", "gimbalpitchangle", 
        "actiontype1", "actionparam1", "actiontype2", "actionparam2",
        "actiontype3", "actionparam3", "actiontype4", "actionparam4",
        "actiontype5", "actionparam5", "actiontype6", "actionparam6",
        "actiontype7", "actionparam7", "actiontype8", "actionparam8",
        "actiontype9", "actionparam9", "actiontype10", "actionparam10",
        "actiontype11", "actionparam11", "actiontype12", "actionparam12",
        "actiontype13", "actionparam13", "actiontype14", "actionparam14",
        "actiontype15", "actionparam15", "altitudemode", "speed(m/s)", 
        "poi_latitude", "poi_longitude", "poi_altitude(m)", "poi_altitudemode", 
        "photo_timeinterval", "photo_distinterval"
    ]

    @staticmethod
    def export(mission: 'Mission', filepath: str) -> None:
        """Export mission to Litchi CSV file."""
        from ..core import AltitudeMode

        rows = []
        total_wp = len(mission.waypoints)

        for idx, wp in enumerate(mission.waypoints):
            # Calculate heading
            heading = LitchiExporter._calculate_heading(mission, wp, idx, total_wp)
            gimbal_pitch = mission.gimbal_pitch if mission.gimbal_pitch is not None else wp.gimbal_pitch

            # ROI coordinates
            poi_lat = mission.roi_location[0] if mission.roi_location else 0
            poi_lon = mission.roi_location[1] if mission.roi_location else 0
            poi_alt = mission.roi_location[2] if mission.roi_location else 0

            row = {
                "latitude": wp.lat,
                "longitude": wp.lon,
                "altitude(m)": wp.alt,
                "heading(deg)": heading,
                "curvesize(m)": wp.curve_size,
                "rotationdir": 0,
                "gimbalmode": 1 if mission.roi_location else 0,
                "gimbalpitchangle": gimbal_pitch,
                "altitudemode": 1 if wp.alt_mode == AltitudeMode.TERRAIN else 0,
                "speed(m/s)": wp.speed if wp.speed else mission.flight_speed,
                "poi_latitude": poi_lat,
                "poi_longitude": poi_lon,
                "poi_altitude(m)": poi_alt,
                "poi_altitudemode": 0,
                "photo_timeinterval": -1,
                "photo_distinterval": -1
            }

            # Initialize all action slots to -1
            for i in range(1, 16):
                row[f"actiontype{i}"] = -1
                row[f"actionparam{i}"] = 0

            # Build action sequence
            action_idx = 1

            # Start recording at first waypoint
            if idx == 0 and mission.start_recording:
                row["actiontype1"] = 2
                row["actionparam1"] = 0
                action_idx = 2

            # Stay/loiter time
            if mission.stay_time and mission.stay_time > 0:
                row[f"actiontype{action_idx}"] = 0  # Stay for
                row[f"actionparam{action_idx}"] = float(mission.stay_time)
                action_idx += 1

            # Fixed heading action
            if mission.fixed_heading is not None:
                row[f"actiontype{action_idx}"] = 4  # Rotate aircraft
                row[f"actionparam{action_idx}"] = mission.fixed_heading
                action_idx += 1

            # Take photo action
            if mission.photo_interval_dist > 0:
                row[f"actiontype{action_idx}"] = 1  # Take photo
                row[f"actionparam{action_idx}"] = 0
                action_idx += 1

            # Stop recording at last waypoint
            if idx == total_wp - 1 and mission.stop_recording:
                row[f"actiontype{action_idx}"] = 3  # Stop recording
                row[f"actionparam{action_idx}"] = 0

            # Gimbal pitch control (if not default)
            if gimbal_pitch is not None and gimbal_pitch != -90.0:
                row[f"actiontype{action_idx}"] = 5  # Gimbal pitch
                row[f"actionparam{action_idx}"] = gimbal_pitch

            rows.append(row)

        with open(filepath, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=LitchiExporter.HEADERS)
            writer.writeheader()
            for row in rows:
                writer.writerow(row)

    @staticmethod
    def _calculate_heading(mission: 'Mission', wp, idx: int, total_wp: int) -> float:
        """Calculate heading for waypoint."""
        if mission.fixed_heading is not None:
            return float(mission.fixed_heading)

        if idx < total_wp - 1:
            # Calculate heading to next waypoint
            next_wp = mission.waypoints[idx + 1]
            dx = next_wp.lon - wp.lon
            dy = next_wp.lat - wp.lat
            heading = math.degrees(math.atan2(dx, dy))
            if heading < 0:
                heading += 360
            return heading

        # Last waypoint: use previous heading or 0
        return float(mission.fixed_heading) if mission.fixed_heading is not None else 0.0
