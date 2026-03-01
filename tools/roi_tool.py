# -*- coding: utf-8 -*-
"""Map tool for setting Region of Interest (ROI)."""

from qgis.gui import QgsMapToolEmitPoint
from qgis.PyQt.QtCore import pyqtSignal


class UAVSetROITool(QgsMapToolEmitPoint):
    """Tool for setting ROI point on the map."""

    roiSet = pyqtSignal(float, float)  # Emits map_x, map_y

    def __init__(self, canvas):
        super().__init__(canvas)

    def canvasReleaseEvent(self, event):
        """Handle click to set ROI."""
        point = self.toMapCoordinates(event.pos())
        self.roiSet.emit(point.x(), point.y())
