# -*- coding: utf-8 -*-
"""Main dock widget orchestrating the UAV Mission Planner UI."""

import os
import json
from typing import Optional, Tuple

from qgis.PyQt.QtWidgets import (
    QDockWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QMessageBox, QFileDialog, QTabBar,
    QStackedWidget, QToolButton, QMenu, QAction
)
from qgis.PyQt.QtCore import Qt, pyqtSignal
from qgis.PyQt.QtGui import QColor
from qgis.gui import QgsRubberBand
from qgis.core import (
    QgsProject, QgsCoordinateReferenceSystem,
    QgsCoordinateTransform, QgsPointXY, QgsRasterLayer,
    QgsGeometry, QgsWkbTypes, QgsMapLayer, QgsVectorLayer,
    QgsFeature, QgsField
)
from qgis.PyQt.QtCore import QVariant

from ..core import Mission, MissionWaypoint, AltitudeMode, DroneSpecs, WaypointCommand
from ..exporters import ArduPilotExporter, LitchiExporter
from ..tools import UAVPolygonTool, UAVAddWaypointTool, UAVSetROITool
from ..utils import SurveyMath
from .setup_tab import SetupTabWidget
from .area_tab import AreaTabWidget
from .waypoints_tab import WaypointsTabWidget


class UAVMissionPlannerDockWidget(QDockWidget):
    """Main dock widget for UAV mission planning."""

    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.mission = Mission()
        self.survey_geom: Optional[QgsGeometry] = None
        self.drones: list = []
        self.home_location: Optional[Tuple[float, float, float]] = None
        self.roi_location: Optional[Tuple[float, float, float]] = None

        self.setWindowTitle("UAV Mission Planner")
        self.setMinimumWidth(350)

        self._init_rubberbands()
        self._init_ui()
        self._init_tools()
        self._connect_signals()
        self._load_config()

    def _init_rubberbands(self):
        """Initialize map canvas rubberbands."""
        self.area_rubberband = QgsRubberBand(
            self.iface.mapCanvas(), QgsWkbTypes.PolygonGeometry
        )
        self.area_rubberband.setColor(QColor(0, 0, 255, 60))
        self.area_rubberband.setStrokeColor(QColor(0, 0, 255, 200))
        self.area_rubberband.setWidth(2)

        self.home_rubberband = QgsRubberBand(
            self.iface.mapCanvas(), QgsWkbTypes.PointGeometry
        )
        self.home_rubberband.setColor(QColor(255, 0, 0))
        self.home_rubberband.setWidth(2)

        self.roi_rubberband = QgsRubberBand(
            self.iface.mapCanvas(), QgsWkbTypes.PointGeometry
        )
        self.roi_rubberband.setColor(QColor(255, 255, 0))
        self.roi_rubberband.setWidth(2)

    def _init_ui(self):
        """Initialize the user interface."""
        self.main_widget = QWidget()
        self.setWidget(self.main_widget)
        self.main_layout = QVBoxLayout(self.main_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)

        # Header with tab bar and menu
        self._init_header()

        # Stacked widget for pages
        self.stack = QStackedWidget()
        self.main_layout.addWidget(self.stack)

        # Page 1: Setup
        self.tab_setup = SetupTabWidget()
        self.stack.addWidget(self.tab_setup)

        # Page 2: Mission Area
        self.tab_area = AreaTabWidget()
        self.stack.addWidget(self.tab_area)

        # Page 3: Waypoints
        self.tab_waypoints = WaypointsTabWidget()
        self.stack.addWidget(self.tab_waypoints)

    def _init_header(self):
        """Initialize header with tab bar and menu."""
        header_widget = QWidget()
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(5, 5, 5, 5)

        # Tab bar for navigation
        self.tab_bar = QTabBar()
        self.tab_bar.addTab("Setup")
        self.tab_bar.addTab("Mission")
        self.tab_bar.addTab("Waypoints")
        self.tab_bar.setCurrentIndex(0)
        header_layout.addWidget(self.tab_bar)

        header_layout.addStretch()

        # Menu button
        self.btn_menu = QToolButton()
        self.btn_menu.setText("☰")
        self.btn_menu.setToolTip("Menu")
        self.btn_menu.setPopupMode(QToolButton.InstantPopup)

        self.menu_project = QMenu(self.btn_menu)

        action_load = QAction("Load Project", self.menu_project)
        action_load.triggered.connect(self.load_project)
        self.menu_project.addAction(action_load)

        action_save = QAction("Save Project", self.menu_project)
        action_save.triggered.connect(self.save_project)
        self.menu_project.addAction(action_save)

        self.menu_project.addSeparator()

        menu_export = QMenu("Export", self.menu_project)

        action_ardu = QAction("ArduPilot (.plan)", menu_export)
        action_ardu.triggered.connect(self.export_ardupilot)
        menu_export.addAction(action_ardu)

        action_litchi = QAction("Litchi (.csv)", menu_export)
        action_litchi.triggered.connect(self.export_litchi)
        menu_export.addAction(action_litchi)

        self.menu_project.addMenu(menu_export)

        self.btn_menu.setMenu(self.menu_project)
        header_layout.addWidget(self.btn_menu)

        self.main_layout.addWidget(header_widget)

    def _init_tools(self):
        """Initialize map tools."""
        self.tool_poly = UAVPolygonTool(self.iface.mapCanvas())
        self.tool_poly.polygonCreated.connect(self.on_polygon_created)
        self.tool_home: Optional[UAVAddWaypointTool] = None
        self.tool_roi: Optional[UAVSetROITool] = None

    def _connect_signals(self):
        """Connect UI signals to slots."""
        # Tab navigation
        self.tab_bar.currentChanged.connect(self.stack.setCurrentIndex)

        # Setup tab signals
        self.tab_setup.combo_drone.currentIndexChanged.connect(self.on_drone_changed)
        self.tab_setup.combo_terrain.currentIndexChanged.connect(
            lambda idx: self.tab_setup.apply_terrain_preset(self.tab_setup.combo_terrain.currentText())
        )
        self.tab_setup.chk_auto_angle.toggled.connect(self.on_auto_angle_toggled)
        self.tab_setup.btn_set_roi.clicked.connect(self.start_setting_roi)

        # Area tab signals
        self.tab_area.btn_draw_area.clicked.connect(self.start_drawing_area)
        self.tab_area.btn_from_layer.clicked.connect(self.set_area_from_layer)
        self.tab_area.btn_clear_area.clicked.connect(self.clear_survey_area)
        self.tab_area.btn_set_home.clicked.connect(self.start_setting_home)
        self.tab_area.btn_gen_grid.clicked.connect(self.generate_grid)

    def _load_config(self):
        """Load initial configuration."""
        self.load_drones()
        self.populate_dem_layers()
        self.update_info()

    def load_drones(self):
        """Load drone specifications from XML."""
        xml_path = os.path.join(os.path.dirname(__file__), '..', 'drones.xml')
        if not os.path.exists(xml_path):
            return
        try:
            self.drones = DroneSpecs.load_drones(xml_path)
            self.tab_setup.combo_drone.clear()
            for drone in self.drones:
                self.tab_setup.combo_drone.addItem(drone.name, drone)
            # Select Mavic 3 by default if available
            for i, drone in enumerate(self.drones):
                if "Mavic 3" in drone.name:
                    self.tab_setup.combo_drone.setCurrentIndex(i)
                    break
        except Exception as e:
            print(f"Error loading drones: {e}")

    def populate_dem_layers(self):
        """Populate DEM layer dropdown."""
        project = QgsProject.instance()
        if not project:
            return
        layers = project.mapLayers().values()
        for layer in layers:
            if isinstance(layer, QgsRasterLayer):
                self.tab_setup.combo_dem.addItem(layer.name(), layer)

    def on_drone_changed(self, index: int):
        """Handle drone selection change."""
        if index < 0 or index >= len(self.drones):
            return
        drone = self.tab_setup.combo_drone.currentData()
        if not drone:
            return

        # Block signals to prevent cascading updates
        widgets = [
            self.tab_setup.spin_sensor_w, self.tab_setup.spin_sensor_h,
            self.tab_setup.spin_focal, self.tab_setup.spin_img_w,
            self.tab_setup.spin_img_h, self.tab_setup.spin_battery_capacity,
            self.tab_setup.spin_flight_time
        ]
        for w in widgets:
            w.blockSignals(True)

        self.tab_setup.spin_sensor_w.setValue(drone.sensor_width)
        self.tab_setup.spin_sensor_h.setValue(drone.sensor_height)
        self.tab_setup.spin_focal.setValue(drone.focal_length)
        self.tab_setup.spin_img_w.setValue(drone.image_width)
        self.tab_setup.spin_img_h.setValue(drone.image_height)
        self.tab_setup.spin_battery_capacity.setValue(drone.battery_capacity_mah)
        self.tab_setup.spin_flight_time.setValue(drone.flight_time_min)

        for w in widgets:
            w.blockSignals(False)

        self.update_info()
        self.update_mission_battery()

    def update_info(self):
        """Update camera info display."""
        cam = self._get_camera_specs()
        alt = self.tab_setup.spin_alt.value()
        gsd = cam.calculate_gsd(alt)
        fp_w, fp_h = cam.calculate_footprint(alt)
        overlap_f = self.tab_setup.spin_overlap_front.value()
        spacing_front = fp_h * (1 - (overlap_f / 100.0))

        self.tab_area.update_info(gsd, fp_w, fp_h, spacing_front)

    def _get_camera_specs(self):
        """Get camera specs from UI."""
        return DroneSpecs(
            sensor_width_mm=self.tab_setup.spin_sensor_w.value(),
            sensor_height_mm=self.tab_setup.spin_sensor_h.value(),
            focal_length_mm=self.tab_setup.spin_focal.value(),
            image_width_px=self.tab_setup.spin_img_w.value(),
            image_height_px=self.tab_setup.spin_img_h.value()
        )

    def update_mission_battery(self):
        """Update mission battery parameters."""
        self.mission.flight_time_per_battery = self.tab_setup.spin_flight_time.value()
        self.mission.battery_capacity_mah = self.tab_setup.spin_battery_capacity.value()

    def on_auto_angle_toggled(self, checked: bool):
        """Handle auto angle checkbox toggle."""
        self.tab_setup.spin_angle.setEnabled(not checked)
        if checked and self.survey_geom:
            self.update_auto_angle()

    def update_auto_angle(self):
        """Calculate optimal angle from polygon."""
        if self.survey_geom and self.tab_setup.chk_auto_angle.isChecked():
            canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
            angle = SurveyMath.calculate_angle_from_polygon(self.survey_geom, canvas_crs)
            self.tab_setup.spin_angle.setValue(int(round(angle)))

    def start_drawing_area(self):
        """Activate polygon drawing tool."""
        self.tool_poly.reset()
        self.iface.mapCanvas().setMapTool(self.tool_poly)

    def set_area_from_layer(self):
        """Load survey area from selected layer feature."""
        layer = self.iface.activeLayer()
        if not layer:
            QMessageBox.warning(self, "Error", "No active layer selected.")
            return

        if layer.type() != QgsMapLayer.VectorLayer or layer.geometryType() != QgsWkbTypes.PolygonGeometry:
            QMessageBox.warning(self, "Error", "Active layer must be a Polygon vector layer.")
            return

        selection = layer.selectedFeatures()
        if len(selection) != 1:
            QMessageBox.warning(self, "Error", "Please select exactly one polygon feature.")
            return

        feat = selection[0]
        geom = feat.geometry()

        # Transform to canvas CRS if needed
        target_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
        if layer.crs() != target_crs:
            ct = QgsCoordinateTransform(layer.crs(), target_crs, QgsProject.instance())
            geom.transform(ct)

        self.on_polygon_created(geom)

    def clear_survey_area(self):
        """Clear all survey data."""
        self.survey_geom = None
        self.home_location = None
        self.roi_location = None

        # Clear rubberbands
        self.area_rubberband.reset(QgsWkbTypes.PolygonGeometry)
        self.area_rubberband.hide()
        self.home_rubberband.reset(QgsWkbTypes.PointGeometry)
        self.home_rubberband.hide()
        self.roi_rubberband.reset(QgsWkbTypes.PointGeometry)
        self.roi_rubberband.hide()

        # Reset UI
        self.tab_area.set_home_status("Not set")
        self.tab_setup.lbl_roi_status.setText("Not set")
        self.tool_poly.reset()
        self.iface.mapCanvas().unsetMapTool(self.tool_poly)

        # Clear layers
        project = QgsProject.instance()
        for layer_name in ["UAV Survey Area", "UAV Waypoints"]:
            layers = project.mapLayersByName(layer_name)
            if layers:
                layer = layers[0]
                layer.startEditing()
                layer.deleteFeatures([f.id() for f in layer.getFeatures()])
                layer.commitChanges()
                layer.triggerRepaint()

        self.mission.waypoints = []
        self.tab_waypoints.clear()
        self.iface.mapCanvas().refresh()

        QMessageBox.information(self, "Cleared", "Survey area cleared.")

    def on_polygon_created(self, geom: QgsGeometry):
        """Handle polygon creation from map tool."""
        self.survey_geom = QgsGeometry(geom)

        # Update/create layer
        project = QgsProject.instance()
        layer_name = "UAV Survey Area"
        layers = project.mapLayersByName(layer_name)
        layer = None

        if layers:
            layer = layers[0]
        else:
            crs = self.iface.mapCanvas().mapSettings().destinationCrs().authid()
            layer = QgsVectorLayer(f"Polygon?crs={crs}", layer_name, "memory")
            project.addMapLayer(layer)

        layer.startEditing()
        layer.deleteFeatures([f.id() for f in layer.getFeatures()])
        f = QgsFeature()
        f.setGeometry(self.survey_geom)
        layer.addFeature(f)
        layer.commitChanges()
        layer.updateExtents()
        layer.triggerRepaint()

        # Update UI
        self.area_rubberband.reset()
        self.iface.mapCanvas().unsetMapTool(self.tool_poly)
        self.tool_poly.reset()
        self.iface.setActiveLayer(layer)
        self.tab_area.set_area_status("Area defined")

        self.update_auto_angle()

    def start_setting_home(self):
        """Activate home position tool."""
        self.tab_area.btn_set_home.setText("Click Map...")
        self.tool_home = UAVAddWaypointTool(self.iface.mapCanvas())
        self.tool_home.waypointCreated.connect(self.on_home_set)
        self.iface.mapCanvas().setMapTool(self.tool_home)

    def on_home_set(self, map_x: float, map_y: float):
        """Handle home position setting."""
        canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
        wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")

        if canvas_crs.authid() != wgs84.authid():
            transform = QgsCoordinateTransform(canvas_crs, wgs84, QgsProject.instance())
            pt = transform.transform(QgsPointXY(map_x, map_y))
            lon, lat = pt.x(), pt.y()
        else:
            lon, lat = map_x, map_y

        alt = self.tab_setup.spin_alt.value()
        self.home_location = (lat, lon, alt)
        self.mission.home_location = self.home_location

        self.tab_area.set_home_status(f"{lat:.6f}, {lon:.6f}")
        self.tab_area.btn_set_home.setText("Set Home")

        self.home_rubberband.reset(QgsWkbTypes.PointGeometry)
        self.home_rubberband.addPoint(QgsPointXY(map_x, map_y), True)
        self.home_rubberband.show()

        self.iface.mapCanvas().unsetMapTool(self.tool_home)
        self.tool_home = None

    def start_setting_roi(self):
        """Activate ROI setting tool."""
        self.tab_setup.btn_set_roi.setText("Click Map...")
        self.tool_roi = UAVSetROITool(self.iface.mapCanvas())
        self.tool_roi.roiSet.connect(self.on_roi_set)
        self.iface.mapCanvas().setMapTool(self.tool_roi)

    def on_roi_set(self, map_x: float, map_y: float):
        """Handle ROI setting."""
        canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
        wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")

        if canvas_crs.authid() != wgs84.authid():
            transform = QgsCoordinateTransform(canvas_crs, wgs84, QgsProject.instance())
            pt = transform.transform(QgsPointXY(map_x, map_y))
            lon, lat = pt.x(), pt.y()
        else:
            lon, lat = map_x, map_y

        self.roi_location = (lat, lon, 0)  # Assume ground level
        self.mission.roi_location = self.roi_location

        self.tab_setup.lbl_roi_status.setText(f"{lat:.6f}, {lon:.6f}")
        self.tab_setup.btn_set_roi.setText("Set ROI")

        self.roi_rubberband.reset(QgsWkbTypes.PointGeometry)
        self.roi_rubberband.addPoint(QgsPointXY(map_x, map_y), True)
        self.roi_rubberband.show()

        self.iface.mapCanvas().unsetMapTool(self.tool_roi)
        self.tool_roi = None

    def generate_grid(self):
        """Generate survey grid waypoints."""
        if not self.survey_geom:
            QMessageBox.warning(self, "Error", "Draw or Select survey area first.")
            return

        # Handle multipart geometries
        if self.survey_geom.isMultipart():
            parts = self.survey_geom.asGeometryCollection()
            if parts:
                self.survey_geom = parts[0]
            else:
                QMessageBox.warning(self, "Error", "Survey area has no valid parts.")
                return

        # Validate geometry
        if not self.survey_geom.isGeosValid():
            QMessageBox.warning(self, "Error", "Invalid geometry. Please redraw.")
            return

        # Check CRS
        canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
        if canvas_crs.isGeographic():
            QMessageBox.warning(self, "Warning",
                "Using Geographic CRS. Consider projecting to UTM for accurate calculations.")

        cam = self._get_camera_specs()
        alt = self.tab_setup.spin_alt.value()
        angle = self.tab_setup.spin_angle.value()
        ov_side = self.tab_setup.spin_overlap_side.value()
        ov_front = self.tab_setup.spin_overlap_front.value()
        dem_layer = self.tab_setup.combo_dem.currentData()

        m_type = self.tab_area.get_mission_type()
        double_grid = (m_type == "double")
        use_bbox = (m_type == "bbox")

        try:
            waypoints = SurveyMath.generate_grid(
                self.survey_geom, angle, alt, ov_side, ov_front, cam,
                source_crs=canvas_crs, dem_provider=dem_layer.dataProvider() if dem_layer else None,
                project=QgsProject, double_grid=double_grid, use_bbox=use_bbox
            )

            if not waypoints:
                QMessageBox.warning(self, "Error", "No waypoints generated.")
                return
        except Exception as e:
            import traceback
            traceback.print_exc()
            QMessageBox.critical(self, "Error", f"Failed to generate grid: {str(e)}")
            return

        # Update mission
        self.mission.waypoints = waypoints
        self.mission.flight_time_per_battery = self.tab_setup.spin_flight_time.value()
        self.mission.battery_capacity_mah = self.tab_setup.spin_battery_capacity.value()
        self.mission.flight_speed = self.tab_setup.spin_flight_speed.value()

        # Apply action settings
        actions = self.tab_setup.get_action_params()
        self.mission.gimbal_pitch = actions['gimbal_pitch']
        self.mission.stay_time = actions['stay_time'] if actions['stay_enabled'] else 0
        self.mission.start_recording = actions['start_recording']
        self.mission.stop_recording = actions['stop_recording']
        self.mission.fixed_heading = actions['heading_value'] if actions['heading_enabled'] else None

        if actions['auto_trigger']:
            fp_w, fp_h = cam.calculate_footprint(alt)
            self.mission.photo_interval_dist = fp_h * (1 - (ov_front / 100.0))
        else:
            self.mission.photo_interval_dist = 0

        # Create waypoints layer
        self._create_waypoints_layer(waypoints)

        # Update UI
        self.tab_waypoints.refresh_table(waypoints)
        self.update_mission_stats()
        self.stack.setCurrentIndex(2)
        self.tab_bar.setCurrentIndex(2)

        QMessageBox.information(self, "Generated",
            f"Mission generated with {len(waypoints)} waypoints.")

    def _create_waypoints_layer(self, waypoints: list):
        """Create/update vector layer with waypoints."""
        project = QgsProject.instance()
        canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs().authid()
        layer_name = "UAV Waypoints"
        layers = project.mapLayersByName(layer_name)
        layer = None

        if layers:
            layer = layers[0]
        else:
            layer = QgsVectorLayer(f"Point?crs={canvas_crs}", layer_name, "memory")

        layer.startEditing()
        layer.deleteFeatures([f.id() for f in layer.getFeatures()])

        # Ensure altitude field exists
        if layer.fields().indexFromName("altitude") == -1:
            layer.addAttribute(QgsField("altitude", QVariant.Double))
            layer.commitChanges()
            layer.startEditing()

        # Transform from WGS84 to canvas CRS
        wgs84_crs = QgsCoordinateReferenceSystem("EPSG:4326")
        transform = QgsCoordinateTransform(wgs84_crs, QgsCoordinateReferenceSystem(canvas_crs), QgsProject.instance())

        for wp in waypoints:
            point_wgs = QgsPointXY(wp.lon, wp.lat)
            point_canvas = transform.transform(point_wgs)
            f = QgsFeature(layer.fields())
            f.setGeometry(QgsGeometry.fromPointXY(point_canvas))
            f.setAttribute("altitude", wp.alt)
            layer.addFeature(f)

        layer.commitChanges()
        layer.updateExtents()
        layer.triggerRepaint()

        if not layers:
            project.addMapLayer(layer)
            self.iface.setActiveLayer(layer)

    def update_mission_stats(self):
        """Update mission statistics display."""
        if not self.mission.waypoints:
            self.tab_waypoints.update_stats("No mission generated.")
            return

        stats = self.mission.calculate_stats()
        battery = self.mission.calculate_battery_requirements()

        dist_km = stats['distance_m'] / 1000
        time_min = stats['flight_time_s'] / 60
        batteries_needed = battery['batteries_needed']

        stats_text = (
            f"Waypoints: {len(self.mission.waypoints)}\n"
            f"Distance: {dist_km:.2f} km\n"
            f"Flight Time: {time_min:.1f} min\n"
            f"Photos: ~{stats['photo_count']}\n"
            f"─────────────────\n"
            f"Battery: {self.tab_setup.spin_battery_capacity.value()} mAh\n"
            f"Flight time/battery: {self.tab_setup.spin_flight_time.value()} min\n"
            f"Batteries needed: {batteries_needed}"
        )

        if batteries_needed > 1:
            swap_info = ", ".join([f"WP{idx}" for idx in battery['swap_points']])
            stats_text += f"\nSwap points: {swap_info}"

        if not self.home_location:
            stats_text += "\n⚠️ Home position not set"

        self.tab_waypoints.update_stats(stats_text)

    def save_project(self):
        """Save project to JSON file."""
        filename, _ = QFileDialog.getSaveFileName(self, "Save Project", "", "JSON Files (*.json)")
        if not filename:
            return

        data = {
            "drone": {
                "sensor_w": self.tab_setup.spin_sensor_w.value(),
                "sensor_h": self.tab_setup.spin_sensor_h.value(),
                "focal": self.tab_setup.spin_focal.value(),
                "img_w": self.tab_setup.spin_img_w.value(),
                "img_h": self.tab_setup.spin_img_h.value(),
                "battery_mah": self.tab_setup.spin_battery_capacity.value(),
                "flight_time_min": self.tab_setup.spin_flight_time.value(),
                "index": self.tab_setup.combo_drone.currentIndex()
            },
            "flight": {
                "altitude": self.tab_setup.spin_alt.value(),
                "overlap_side": self.tab_setup.spin_overlap_side.value(),
                "overlap_front": self.tab_setup.spin_overlap_front.value(),
                "angle": self.tab_setup.spin_angle.value(),
                "dem_index": self.tab_setup.combo_dem.currentIndex(),
                "mission_type_idx": self.tab_area.combo_mission_type.currentIndex(),
                "flight_speed": self.tab_setup.spin_flight_speed.value()
            },
            "actions": {
                "gimbal_pitch": self.tab_setup.spin_gimbal_pitch.value(),
                "auto_trigger": self.tab_setup.chk_auto_trigger.isChecked(),
                "roi_location": self.roi_location,
                "stay_enabled": self.tab_setup.chk_stay.isChecked(),
                "stay_time": self.tab_setup.spin_stay_time.value(),
                "start_recording": self.tab_setup.chk_start_rec.isChecked(),
                "stop_recording": self.tab_setup.chk_stop_rec.isChecked(),
                "heading_enabled": self.tab_setup.chk_heading.isChecked(),
                "heading_value": self.tab_setup.spin_heading.value()
            },
            "waypoints": [wp.to_dict() for wp in self.mission.waypoints],
            "survey_geom_wkt": self.survey_geom.asWkt() if self.survey_geom else None,
            "home_location": list(self.home_location) if self.home_location else None
        }

        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=4)
            QMessageBox.information(self, "Saved", "Project saved successfully.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not save project: {str(e)}")

    def load_project(self):
        """Load project from JSON file."""
        filename, _ = QFileDialog.getOpenFileName(self, "Load Project", "", "JSON Files (*.json)")
        if not filename:
            return

        try:
            with open(filename, 'r') as f:
                data = json.load(f)

            # Restore drone settings
            drone = data.get("drone", data.get("camera", {}))
            self.tab_setup.spin_sensor_w.setValue(drone.get("sensor_w", 13.2))
            self.tab_setup.spin_sensor_h.setValue(drone.get("sensor_h", 8.8))
            self.tab_setup.spin_focal.setValue(drone.get("focal", 8.8))
            self.tab_setup.spin_img_w.setValue(drone.get("img_w", 5472))
            self.tab_setup.spin_img_h.setValue(drone.get("img_h", 3648))
            self.tab_setup.spin_battery_capacity.setValue(drone.get("battery_mah", 5000))
            self.tab_setup.spin_flight_time.setValue(drone.get("flight_time_min", 30))

            if "index" in drone and drone["index"] < self.tab_setup.combo_drone.count():
                self.tab_setup.combo_drone.setCurrentIndex(drone["index"])

            # Restore flight settings
            flight = data.get("flight", {})
            self.tab_setup.spin_alt.setValue(flight.get("altitude", 50))
            self.tab_setup.spin_overlap_side.setValue(flight.get("overlap_side", 70))
            self.tab_setup.spin_overlap_front.setValue(flight.get("overlap_front", 70))
            self.tab_setup.spin_angle.setValue(flight.get("angle", 0))
            self.tab_setup.spin_flight_speed.setValue(flight.get("flight_speed", 5))

            if "dem_index" in flight and flight["dem_index"] < self.tab_setup.combo_dem.count():
                self.tab_setup.combo_dem.setCurrentIndex(flight["dem_index"])

            if "mission_type_idx" in flight and flight["mission_type_idx"] < self.tab_area.combo_mission_type.count():
                self.tab_area.combo_mission_type.setCurrentIndex(flight["mission_type_idx"])

            # Restore actions
            actions = data.get("actions", {})
            self.tab_setup.spin_gimbal_pitch.setValue(actions.get("gimbal_pitch", -90))
            self.tab_setup.chk_auto_trigger.setChecked(actions.get("auto_trigger", True))
            self.tab_setup.chk_stay.setChecked(actions.get("stay_enabled", False))
            self.tab_setup.spin_stay_time.setValue(actions.get("stay_time", 0))
            self.tab_setup.chk_start_rec.setChecked(actions.get("start_recording", False))
            self.tab_setup.chk_stop_rec.setChecked(actions.get("stop_recording", False))
            self.tab_setup.chk_heading.setChecked(actions.get("heading_enabled", False))
            self.tab_setup.spin_heading.setValue(actions.get("heading_value", 0))

            # Restore ROI
            self.roi_location = actions.get("roi_location")
            if self.roi_location:
                self.tab_setup.lbl_roi_status.setText(
                    f"{self.roi_location[0]:.6f}, {self.roi_location[1]:.6f}"
                )
                # Show ROI marker
                self._show_point_on_map(self.roi_location, self.roi_rubberband, QColor(255, 255, 0))

            # Restore geometry
            wkt = data.get("survey_geom_wkt")
            if wkt:
                geom = QgsGeometry.fromWkt(wkt)
                self.on_polygon_created(geom)

            # Restore home
            home = data.get("home_location")
            if home and len(home) >= 3:
                self.home_location = tuple(home)
                self.mission.home_location = self.home_location
                self.tab_area.set_home_status(f"{home[0]:.6f}, {home[1]:.6f}")
                self._show_point_on_map(self.home_location, self.home_rubberband, QColor(255, 0, 0))

            # Restore waypoints
            waypoints_data = data.get("waypoints", [])
            if waypoints_data:
                self.mission.waypoints = [MissionWaypoint.from_dict(wp) for wp in waypoints_data]
                self.tab_waypoints.refresh_table(self.mission.waypoints)
                self.update_mission_stats()

            QMessageBox.information(self, "Loaded", "Project loaded successfully.")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not load project: {str(e)}")

    def _show_point_on_map(self, location: tuple, rubberband, color: QColor):
        """Show a point marker on the map."""
        canvas_crs = self.iface.mapCanvas().mapSettings().destinationCrs()
        wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")

        if canvas_crs.authid() != wgs84.authid():
            transform = QgsCoordinateTransform(wgs84, canvas_crs, QgsProject.instance())
            pt = transform.transform(QgsPointXY(location[1], location[0]))
        else:
            pt = QgsPointXY(location[1], location[0])

        rubberband.reset(QgsWkbTypes.PointGeometry)
        rubberband.addPoint(pt, True)
        rubberband.show()

    def export_ardupilot(self):
        """Export mission to ArduPilot format."""
        if not self.mission.waypoints:
            QMessageBox.warning(self, "Error", "No mission generated to export.")
            return

        filename, _ = QFileDialog.getSaveFileName(self, "Export ArduPilot", "", "Plan Files (*.plan)")
        if filename:
            try:
                ArduPilotExporter.export(self.mission, filename)
                QMessageBox.information(self, "Success", "Exported to ArduPilot.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export: {str(e)}")

    def export_litchi(self):
        """Export mission to Litchi format."""
        if not self.mission.waypoints:
            QMessageBox.warning(self, "Error", "No mission generated to export.")
            return

        filename, _ = QFileDialog.getSaveFileName(self, "Export Litchi", "", "CSV Files (*.csv)")
        if filename:
            try:
                LitchiExporter.export(self.mission, filename)
                QMessageBox.information(self, "Success", "Exported to Litchi.")
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to export: {str(e)}")
