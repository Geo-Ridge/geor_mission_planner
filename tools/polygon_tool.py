# -*- coding: utf-8 -*-
"""Map tool for drawing survey polygons."""

import math
from qgis.gui import QgsMapTool, QgsRubberBand
from qgis.core import QgsWkbTypes, QgsPointXY, QgsGeometry
from qgis.PyQt.QtCore import pyqtSignal, Qt
from qgis.PyQt.QtGui import QColor


class UAVPolygonTool(QgsMapTool):
    """Interactive tool for drawing polygon survey areas on the map canvas."""

    polygonCreated = pyqtSignal(object)  # Emits QgsGeometry

    def __init__(self, canvas):
        super().__init__(canvas)
        self.canvas = canvas
        self.points = []

        # Main polygon rubberband (filled)
        self.rubberBand = QgsRubberBand(self.canvas, QgsWkbTypes.PolygonGeometry)
        self.rubberBand.setColor(QColor(0, 0, 255, 60))
        self.rubberBand.setStrokeColor(QColor(0, 0, 255, 200))
        self.rubberBand.setWidth(2)

        # Temp line for mouse move feedback
        self.tempRubberBand = QgsRubberBand(self.canvas, QgsWkbTypes.LineGeometry)
        self.tempRubberBand.setColor(QColor(0, 0, 255, 200))
        self.tempRubberBand.setWidth(1)
        self.tempRubberBand.setLineStyle(Qt.DashLine)

    def canvasReleaseEvent(self, event):
        """Handle mouse click events."""
        # Right Click = Finish
        if event.button() == Qt.RightButton:
            self.finishPolygon()
            return

        # Left Click = Add Point
        if event.button() == Qt.LeftButton:
            point = event.mapPoint()

            # Check for snapping to start point to close polygon
            if len(self.points) >= 3:
                try:
                    start_pt = self.points[0]
                    m2p = self.canvas.getCoordinateTransform()
                    screen_start = m2p.transform(start_pt)
                    screen_curr = m2p.transform(point)

                    dx = screen_start.x() - screen_curr.x()
                    dy = screen_start.y() - screen_curr.y()
                    dist = math.sqrt(dx*dx + dy*dy)

                    if dist < 10:  # 10 pixels snapping tolerance
                        self.finishPolygon()
                        return
                except Exception:
                    pass

            self.points.append(point)
            self.rubberBand.addPoint(point, True)
            self.tempRubberBand.reset()

    def canvasMoveEvent(self, event):
        """Handle mouse movement for visual feedback."""
        if not self.points:
            return

        last_point = self.points[-1]
        current_point = event.mapPoint()

        # Visual snapping to close polygon
        if len(self.points) >= 3:
            try:
                start_pt = self.points[0]
                m2p = self.canvas.getCoordinateTransform()
                screen_start = m2p.transform(start_pt)
                screen_curr = m2p.transform(current_point)

                dx = screen_start.x() - screen_curr.x()
                dy = screen_start.y() - screen_curr.y()
                dist = math.sqrt(dx*dx + dy*dy)

                if dist < 10:
                    current_point = start_pt
            except Exception:
                pass

        self.tempRubberBand.reset()
        self.tempRubberBand.addPoint(last_point, False)
        self.tempRubberBand.addPoint(current_point, True)

    def keyPressEvent(self, event):
        """Handle keyboard shortcuts."""
        if event.key() == Qt.Key_Escape:
            self.reset()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.finishPolygon()

    def finishPolygon(self):
        """Complete polygon creation and emit geometry."""
        if len(self.points) >= 3:
            closed_points = self.points[:]
            if closed_points[0] != closed_points[-1]:
                closed_points.append(closed_points[0])

            geom = QgsGeometry.fromPolygonXY([closed_points])

            if geom and not geom.isEmpty():
                self.polygonCreated.emit(geom)
                self.tempRubberBand.reset()
                self.rubberBand.setToGeometry(geom, None)
        else:
            self.reset()

    def reset(self):
        """Clear all points and reset tool state."""
        self.points = []
        self.rubberBand.reset()
        self.tempRubberBand.reset()
