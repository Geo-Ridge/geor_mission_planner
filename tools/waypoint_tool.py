# -*- coding: utf-8 -*-
"""Map tool for adding single waypoints."""

from qgis.gui import QgsMapTool, QgsRubberBand
from qgis.core import QgsWkbTypes, QgsPointXY
from qgis.PyQt.QtCore import pyqtSignal, Qt
from qgis.PyQt.QtGui import QColor


class UAVAddWaypointTool(QgsMapTool):
    """Simple tool for adding waypoints by clicking on the map."""

    waypointCreated = pyqtSignal(float, float)  # Emits map_x, map_y

    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas
        self.rubberBand = QgsRubberBand(self.canvas, QgsWkbTypes.LineGeometry)
        self.rubberBand.setColor(QColor(255, 0, 0))
        self.rubberBand.setWidth(2)
        self.points = []

    def canvasReleaseEvent(self, event):
        """Handle click to create waypoint."""
        point = event.mapPoint()

        # Emit map coordinates; conversion to Lat/Lon happens in caller
        self.waypointCreated.emit(point.x(), point.y())

        self.points.append(point)
        self.rubberBand.addPoint(point, True)
        self.rubberBand.show()

    def reset(self):
        """Clear the rubberband and points."""
        self.points = []
        self.rubberBand.reset()
