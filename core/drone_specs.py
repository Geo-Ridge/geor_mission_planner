# -*- coding: utf-8 -*-
"""Drone and camera specification models."""

import xml.etree.ElementTree as ET
from typing import List, Tuple, Optional


class DroneSpecs:
    """Drone specifications including camera sensor and flight characteristics."""

    def __init__(
        self,
        name: str = "Custom",
        sensor_width_mm: float = 13.2,
        sensor_height_mm: float = 8.8,
        focal_length_mm: float = 8.8,
        image_width_px: int = 5472,
        image_height_px: int = 3648,
        battery_capacity_mah: int = 5000,
        flight_time_min: int = 30
    ):
        self.name = name
        self.sensor_width = sensor_width_mm
        self.sensor_height = sensor_height_mm
        self.focal_length = focal_length_mm
        self.image_width = image_width_px
        self.image_height = image_height_px
        self.battery_capacity_mah = battery_capacity_mah
        self.flight_time_min = flight_time_min

    def calculate_footprint(self, altitude_m: float) -> Tuple[float, float]:
        """Calculate ground footprint dimensions at given altitude."""
        if self.focal_length <= 0:
            return (0.0, 0.0)
        width = (self.sensor_width * altitude_m) / self.focal_length
        height = (self.sensor_height * altitude_m) / self.focal_length
        return (width, height)

    def calculate_gsd(self, altitude_m: float) -> float:
        """Calculate Ground Sampling Distance in cm/px."""
        if self.focal_length <= 0 or self.image_width <= 0:
            return 0.0
        gsd_m = (self.sensor_width / self.image_width) * (altitude_m / self.focal_length)
        return gsd_m * 100

    @staticmethod
    def load_drones(xml_path: str) -> List['DroneSpecs']:
        """Load drone specifications from XML configuration."""
        drones: List[DroneSpecs] = []
        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()
            for drone_elem in root.findall('Drone'):
                drone = DroneSpecs(
                    name=drone_elem.findtext('name', 'Custom'),
                    sensor_width_mm=float(drone_elem.findtext('senw') or 13.2),
                    sensor_height_mm=float(drone_elem.findtext('senh') or 8.8),
                    focal_length_mm=float(drone_elem.findtext('flen') or 8.8),
                    image_width_px=int(drone_elem.findtext('imgw') or 5472),
                    image_height_px=int(drone_elem.findtext('imgh') or 3648),
                    battery_capacity_mah=int(drone_elem.findtext('battery_capacity_mah') or 5000),
                    flight_time_min=int(drone_elem.findtext('flight_time_min') or 30)
                )
                drones.append(drone)
        except Exception as e:
            print(f"Error loading drones: {e}")
        return drones

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            'name': self.name,
            'sensor_width': self.sensor_width,
            'sensor_height': self.sensor_height,
            'focal_length': self.focal_length,
            'image_width': self.image_width,
            'image_height': self.image_height,
            'battery_capacity_mah': self.battery_capacity_mah,
            'flight_time_min': self.flight_time_min
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'DroneSpecs':
        """Deserialize from dictionary."""
        return cls(
            name=data.get('name', 'Custom'),
            sensor_width_mm=data.get('sensor_width', 13.2),
            sensor_height_mm=data.get('sensor_height', 8.8),
            focal_length_mm=data.get('focal_length', 8.8),
            image_width_px=data.get('image_width', 5472),
            image_height_px=data.get('image_height', 3648),
            battery_capacity_mah=data.get('battery_capacity_mah', 5000),
            flight_time_min=data.get('flight_time_min', 30)
        )


# Alias for backward compatibility
CameraSpecs = DroneSpecs
