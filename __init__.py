# -*- coding: utf-8 -*-
"""
GeoR Mission Planner Plugin for QGIS

A plugin for planning UAV/drone missions with support for
ArduPilot and Litchi export formats.
"""

__version__ = '0.2.0'
__author__ = 'OpenCode'


def classFactory(iface):
    """Load GeoRMissionPlannerPlugin class from file geor_mission_planner."""
    from .geor_mission_planner_plugin import GeoRMissionPlannerPlugin
    return GeoRMissionPlannerPlugin(iface)
