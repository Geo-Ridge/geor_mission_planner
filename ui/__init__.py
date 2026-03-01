# -*- coding: utf-8 -*-
"""User interface components for UAV Mission Planner."""

from .dock_widget import UAVMissionPlannerDockWidget
from .setup_tab import SetupTabWidget
from .area_tab import AreaTabWidget
from .waypoints_tab import WaypointsTabWidget

__all__ = [
    'UAVMissionPlannerDockWidget',
    'SetupTabWidget',
    'AreaTabWidget',
    'WaypointsTabWidget'
]
