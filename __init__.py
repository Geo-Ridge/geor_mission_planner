# -*- coding: utf-8 -*-
"""
UAV Mission Planner Plugin for QGIS

A refactored plugin for planning UAV/drone missions with support for
ArduPilot and Litchi export formats.
"""

__version__ = '0.2.0'
__author__ = 'OpenCode'


def classFactory(iface):
    """Load UAVMissionPlannerPlugin class from file uav_mission_planner."""
    from .uav_mission_planner_plugin import UAVMissionPlannerPlugin
    return UAVMissionPlannerPlugin(iface)
