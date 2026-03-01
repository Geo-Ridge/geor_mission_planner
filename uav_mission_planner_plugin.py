# -*- coding: utf-8 -*-
"""Main plugin class for UAV Mission Planner."""

import os
from qgis.PyQt.QtWidgets import QAction
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtCore import Qt

from .ui import UAVMissionPlannerDockWidget


class UAVMissionPlannerPlugin:
    """QGIS Plugin for UAV mission planning."""

    def __init__(self, iface):
        """Constructor.

        Args:
            iface: QGIS interface instance
        """
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.actions = []
        self.menu = '&UAV Mission Planner'
        self.dock_widget = None

    def initGui(self):
        """Initialize plugin GUI."""
        # Create Action
        icon_path = os.path.join(self.plugin_dir, 'icon.svg')
        self.action = QAction(QIcon(icon_path), 'UAV Mission Planner', self.iface.mainWindow())
        self.action.triggered.connect(self.run)

        # Add to Toolbar and Menu
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu(self.menu, self.action)
        self.actions.append(self.action)

    def unload(self):
        """Unload plugin and cleanup."""
        # Remove Dock Widget
        if self.dock_widget:
            self.iface.removeDockWidget(self.dock_widget)

        for action in self.actions:
            self.iface.removePluginMenu('&UAV Mission Planner', action)
            self.iface.removeToolBarIcon(action)

    def run(self):
        """Run the plugin - shows the dock widget."""
        if not self.dock_widget:
            self.dock_widget = UAVMissionPlannerDockWidget(self.iface)
            self.iface.addDockWidget(Qt.RightDockWidgetArea, self.dock_widget)

        self.dock_widget.show()
        self.dock_widget.raise_()
