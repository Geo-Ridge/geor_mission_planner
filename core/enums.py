# -*- coding: utf-8 -*-
"""Enumeration types for mission planning."""

from enum import Enum


class AltitudeMode(Enum):
    """Altitude reference modes for waypoints."""
    RELATIVE = 0   # Relative to home altitude
    ABSOLUTE = 1   # Absolute (AMSL) altitude
    TERRAIN = 2    # Terrain following (AGL)


class MissionType(Enum):
    """Survey mission pattern types."""
    STANDARD = "standard"
    BBOX = "bbox"
    DOUBLE_GRID = "double"
