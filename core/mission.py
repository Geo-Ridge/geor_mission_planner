# -*- coding: utf-8 -*-
"""Mission container and calculation logic."""

import math
from typing import List, Tuple, Optional, Dict, Any
from .waypoint import MissionWaypoint
from .enums import AltitudeMode


class Mission:
    """Complete UAV mission containing waypoints and flight parameters."""

    def __init__(self):
        self.waypoints: List[MissionWaypoint] = []
        self.home_location: Optional[Tuple[float, float, float]] = None
        self.roi_location: Optional[Tuple[float, float, float]] = None
        self.gimbal_pitch: int = -90
        self.photo_interval_dist: float = 0.0
        self.flight_speed: float = 5.0
        self.flight_time_per_battery: int = 30
        self.battery_capacity_mah: int = 5000
        self.stay_time: float = 0.0
        self.start_recording: bool = False
        self.stop_recording: bool = False
        self.fixed_heading: Optional[int] = None

    def add_waypoint(self, wp: MissionWaypoint) -> None:
        """Add a waypoint to the mission."""
        self.waypoints.append(wp)

    def clear(self) -> None:
        """Clear all waypoints and photo settings."""
        self.waypoints = []
        self.photo_interval_dist = 0.0

    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate great circle distance between two coordinates in meters."""
        lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
        lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        return 6371000 * c

    def calculate_stats(self) -> Dict[str, float]:
        """Calculate mission statistics."""
        total_distance = 0.0
        for i in range(1, len(self.waypoints)):
            wp1, wp2 = self.waypoints[i-1], self.waypoints[i]
            total_distance += self._haversine_distance(wp1.lat, wp1.lon, wp2.lat, wp2.lon)

        flight_time_s = total_distance / self.flight_speed if self.flight_speed > 0 else 0
        photo_count = 0
        if self.photo_interval_dist > 0:
            photo_count = int(total_distance / self.photo_interval_dist) + 1

        return {
            'distance_m': total_distance,
            'flight_time_s': flight_time_s,
            'photo_count': photo_count
        }

    def calculate_battery_requirements(self) -> Dict[str, Any]:
        """Calculate battery swaps needed for mission."""
        if not self.waypoints:
            return {
                'total_flight_time_min': 0,
                'batteries_needed': 1,
                'swap_points': [],
                'rth_waypoints': []
            }

        # Determine home position
        if self.home_location:
            home_lat, home_lon = self.home_location[0], self.home_location[1]
        else:
            home_lat = self.waypoints[0].lat
            home_lon = self.waypoints[0].lon

        max_time_per_battery = self.flight_time_per_battery * 60
        cumulative_time = 0.0
        swap_points = []
        rth_waypoints = []
        current_segment_time = 0.0

        for i in range(1, len(self.waypoints)):
            wp1, wp2 = self.waypoints[i-1], self.waypoints[i]
            dist = self._haversine_distance(wp1.lat, wp1.lon, wp2.lat, wp2.lon)
            segment_time = dist / self.flight_speed if self.flight_speed > 0 else 0

            # Calculate return to home time from next waypoint
            rth_dist = self._haversine_distance(wp2.lat, wp2.lon, home_lat, home_lon)
            rth_time = rth_dist / self.flight_speed if self.flight_speed > 0 else 0

            # Check if we need battery swap before this segment
            if current_segment_time + segment_time + rth_time > max_time_per_battery:
                swap_points.append(i - 1)
                rth_waypoints.append(i - 1)
                current_segment_time = rth_time + segment_time
            else:
                current_segment_time += segment_time

            cumulative_time += segment_time

        total_flight_time_min = cumulative_time / 60.0
        batteries_needed = len(swap_points) + 1

        return {
            'total_flight_time_min': total_flight_time_min,
            'batteries_needed': batteries_needed,
            'swap_points': swap_points,
            'rth_waypoints': rth_waypoints,
            'flight_time_per_battery_min': self.flight_time_per_battery
        }

    def to_dict(self) -> dict:
        """Serialize mission to dictionary."""
        return {
            'waypoints': [wp.to_dict() for wp in self.waypoints],
            'home_location': self.home_location,
            'roi_location': self.roi_location,
            'gimbal_pitch': self.gimbal_pitch,
            'photo_interval_dist': self.photo_interval_dist,
            'flight_speed': self.flight_speed,
            'flight_time_per_battery': self.flight_time_per_battery,
            'battery_capacity_mah': self.battery_capacity_mah,
            'stay_time': self.stay_time,
            'start_recording': self.start_recording,
            'stop_recording': self.stop_recording,
            'fixed_heading': self.fixed_heading
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'Mission':
        """Deserialize mission from dictionary."""
        mission = cls()
        mission.waypoints = [MissionWaypoint.from_dict(wp) for wp in data.get('waypoints', [])]
        mission.home_location = tuple(data['home_location']) if data.get('home_location') else None
        mission.roi_location = tuple(data['roi_location']) if data.get('roi_location') else None
        mission.gimbal_pitch = data.get('gimbal_pitch', -90)
        mission.photo_interval_dist = data.get('photo_interval_dist', 0.0)
        mission.flight_speed = data.get('flight_speed', 5.0)
        mission.flight_time_per_battery = data.get('flight_time_per_battery', 30)
        mission.battery_capacity_mah = data.get('battery_capacity_mah', 5000)
        mission.stay_time = data.get('stay_time', 0.0)
        mission.start_recording = data.get('start_recording', False)
        mission.stop_recording = data.get('stop_recording', False)
        mission.fixed_heading = data.get('fixed_heading')
        return mission
