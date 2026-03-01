# -*- coding: utf-8 -*-
"""Setup tab widget for drone and flight configuration."""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QTabWidget, QLabel, QComboBox,
    QDoubleSpinBox, QSpinBox, QCheckBox, QPushButton
)
from qgis.PyQt.QtCore import Qt


class SetupTabWidget(QWidget):
    """Widget containing drone, flight, and action settings."""

    # Terrain presets for different mission types
    TERRAIN_PRESETS = {
        "Flat": {"altitude": 80, "speed": 5.0, "front_overlap": 75, "side_overlap": 70},
        "Residential": {"altitude": 70, "speed": 4.0, "front_overlap": 80, "side_overlap": 75},
        "Forest": {"altitude": 90, "speed": 3.5, "front_overlap": 85, "side_overlap": 80},
        "Hilly": {"altitude": 80, "speed": 3.5, "front_overlap": 85, "side_overlap": 80},
        "Construction": {"altitude": 60, "speed": 2.5, "front_overlap": 85, "side_overlap": 80},
        "Water/Snow": {"altitude": 70, "speed": 3.0, "front_overlap": 85, "side_overlap": 80},
    }

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Title
        lbl_settings = QLabel("Settings")
        lbl_settings.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(lbl_settings)

        # Sub-tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        # Drone Tab
        self._init_drone_tab()

        # Flight Tab
        self._init_flight_tab()

        # Actions Tab
        self._init_actions_tab()

    def _init_drone_tab(self):
        """Initialize drone/camera settings tab."""
        tab_drone = QWidget()
        self.tabs.addTab(tab_drone, "Drone")
        drone_layout = QVBoxLayout(tab_drone)

        # Drone Model Group
        grp_drone = QGroupBox("Drone Model")
        form = QFormLayout()

        self.combo_drone = QComboBox()
        form.addRow("Model:", self.combo_drone)

        self.spin_battery_capacity = QSpinBox()
        self.spin_battery_capacity.setRange(0, 50000)
        self.spin_battery_capacity.setValue(5000)
        self.spin_battery_capacity.setSuffix(" mAh")
        form.addRow("Battery:", self.spin_battery_capacity)

        self.spin_flight_time = QSpinBox()
        self.spin_flight_time.setRange(0, 120)
        self.spin_flight_time.setValue(30)
        self.spin_flight_time.setSuffix(" min")
        form.addRow("Flight Time:", self.spin_flight_time)

        grp_drone.setLayout(form)
        drone_layout.addWidget(grp_drone)

        # Camera Group
        grp_camera = QGroupBox("Camera / Sensor")
        form_cam = QFormLayout()

        self.spin_sensor_w = QDoubleSpinBox()
        self.spin_sensor_w.setValue(13.2)
        self.spin_sensor_w.setDecimals(2)
        form_cam.addRow("Sensor W (mm):", self.spin_sensor_w)

        self.spin_sensor_h = QDoubleSpinBox()
        self.spin_sensor_h.setValue(8.8)
        self.spin_sensor_h.setDecimals(2)
        form_cam.addRow("Sensor H (mm):", self.spin_sensor_h)

        self.spin_focal = QDoubleSpinBox()
        self.spin_focal.setValue(8.8)
        self.spin_focal.setDecimals(2)
        form_cam.addRow("Focal (mm):", self.spin_focal)

        self.spin_img_w = QSpinBox()
        self.spin_img_w.setRange(0, 10000)
        self.spin_img_w.setValue(5472)
        form_cam.addRow("Image W (px):", self.spin_img_w)

        self.spin_img_h = QSpinBox()
        self.spin_img_h.setRange(0, 10000)
        self.spin_img_h.setValue(3648)
        form_cam.addRow("Image H (px):", self.spin_img_h)

        grp_camera.setLayout(form_cam)
        drone_layout.addWidget(grp_camera)
        drone_layout.addStretch()

    def _init_flight_tab(self):
        """Initialize flight parameters tab."""
        tab_flight = QWidget()
        self.tabs.addTab(tab_flight, "Flight")
        flight_layout = QVBoxLayout(tab_flight)

        grp_flight = QGroupBox("Flight Parameters")
        form_flight = QFormLayout()

        # Terrain preset
        self.combo_terrain = QComboBox()
        for terrain in self.TERRAIN_PRESETS.keys():
            self.combo_terrain.addItem(terrain)
        form_flight.addRow("Terrain:", self.combo_terrain)

        self.spin_alt = QDoubleSpinBox()
        self.spin_alt.setRange(10, 500)
        self.spin_alt.setValue(50)
        form_flight.addRow("Altitude (m):", self.spin_alt)

        self.spin_overlap_side = QSpinBox()
        self.spin_overlap_side.setRange(0, 99)
        self.spin_overlap_side.setValue(70)
        form_flight.addRow("Side Overlap (%):", self.spin_overlap_side)

        self.spin_overlap_front = QSpinBox()
        self.spin_overlap_front.setRange(0, 99)
        self.spin_overlap_front.setValue(70)
        form_flight.addRow("Front Overlap (%):", self.spin_overlap_front)

        self.spin_flight_speed = QDoubleSpinBox()
        self.spin_flight_speed.setRange(1, 20)
        self.spin_flight_speed.setValue(5)
        self.spin_flight_speed.setSingleStep(0.5)
        form_flight.addRow("Flight Speed (m/s):", self.spin_flight_speed)

        self.spin_angle = QSpinBox()
        self.spin_angle.setRange(0, 360)
        self.spin_angle.setValue(0)
        self.spin_angle.setEnabled(False)

        self.chk_auto_angle = QCheckBox("Auto-detect")
        self.chk_auto_angle.setChecked(True)

        angle_row = QHBoxLayout()
        angle_row.addWidget(self.spin_angle)
        angle_row.addWidget(self.chk_auto_angle)
        form_flight.addRow("Grid Angle (°):", angle_row)

        self.combo_dem = QComboBox()
        self.combo_dem.addItem("None (Flat)", None)
        form_flight.addRow("DEM Layer:", self.combo_dem)

        grp_flight.setLayout(form_flight)
        flight_layout.addWidget(grp_flight)
        flight_layout.addStretch()

    def _init_actions_tab(self):
        """Initialize camera actions tab."""
        tab_actions = QWidget()
        self.tabs.addTab(tab_actions, "Actions")
        actions_layout = QVBoxLayout(tab_actions)

        grp_actions = QGroupBox("Camera Actions")
        form = QFormLayout()

        # Stay For
        stay_row = QHBoxLayout()
        self.chk_stay = QCheckBox()
        self.spin_stay_time = QDoubleSpinBox()
        self.spin_stay_time.setRange(0, 60)
        self.spin_stay_time.setValue(0)
        self.spin_stay_time.setSuffix(" sec")
        self.spin_stay_time.setEnabled(False)
        self.chk_stay.toggled.connect(self.spin_stay_time.setEnabled)
        stay_row.addWidget(self.chk_stay)
        stay_row.addWidget(self.spin_stay_time)
        stay_row.addStretch()
        form.addRow("Stay For:", stay_row)

        # Auto-trigger
        self.chk_auto_trigger = QCheckBox("Auto-trigger by distance")
        self.chk_auto_trigger.setChecked(True)
        form.addRow("Take Photo:", self.chk_auto_trigger)

        # Recording
        rec_row = QHBoxLayout()
        self.chk_start_rec = QCheckBox("Start")
        self.chk_stop_rec = QCheckBox("Stop")
        rec_row.addWidget(self.chk_start_rec)
        rec_row.addWidget(self.chk_stop_rec)
        rec_row.addStretch()
        form.addRow("Recording:", rec_row)

        # Heading
        heading_row = QHBoxLayout()
        self.chk_heading = QCheckBox()
        self.spin_heading = QSpinBox()
        self.spin_heading.setRange(0, 360)
        self.spin_heading.setValue(0)
        self.spin_heading.setSuffix("°")
        self.spin_heading.setEnabled(False)
        self.chk_heading.toggled.connect(self.spin_heading.setEnabled)
        heading_row.addWidget(self.chk_heading)
        heading_row.addWidget(self.spin_heading)
        heading_row.addStretch()
        form.addRow("Heading:", heading_row)

        # Gimbal
        gimbal_row = QHBoxLayout()
        self.spin_gimbal_pitch = QSpinBox()
        self.spin_gimbal_pitch.setRange(-90, 0)
        self.spin_gimbal_pitch.setValue(-90)
        self.spin_gimbal_pitch.setSuffix("°")
        gimbal_row.addWidget(self.spin_gimbal_pitch)
        gimbal_row.addStretch()
        form.addRow("Gimbal Pitch:", gimbal_row)

        # ROI
        roi_row = QHBoxLayout()
        self.btn_set_roi = QPushButton("Set ROI")
        self.lbl_roi_status = QLabel("Not set")
        roi_row.addWidget(self.btn_set_roi)
        roi_row.addWidget(self.lbl_roi_status)
        roi_row.addStretch()
        form.addRow("ROI:", roi_row)

        grp_actions.setLayout(form)
        actions_layout.addWidget(grp_actions)
        actions_layout.addStretch()

    def apply_terrain_preset(self, terrain_name: str):
        """Apply preset values for selected terrain type."""
        preset = self.TERRAIN_PRESETS.get(terrain_name, self.TERRAIN_PRESETS["Flat"])

        self.spin_alt.blockSignals(True)
        self.spin_flight_speed.blockSignals(True)
        self.spin_overlap_side.blockSignals(True)
        self.spin_overlap_front.blockSignals(True)

        self.spin_alt.setValue(preset["altitude"])
        self.spin_flight_speed.setValue(preset["speed"])
        self.spin_overlap_side.setValue(preset["side_overlap"])
        self.spin_overlap_front.setValue(preset["front_overlap"])

        self.spin_alt.blockSignals(False)
        self.spin_flight_speed.blockSignals(False)
        self.spin_overlap_side.blockSignals(False)
        self.spin_overlap_front.blockSignals(False)

    def get_camera_specs(self) -> dict:
        """Get current camera specifications."""
        return {
            'sensor_width': self.spin_sensor_w.value(),
            'sensor_height': self.spin_sensor_h.value(),
            'focal_length': self.spin_focal.value(),
            'image_width': self.spin_img_w.value(),
            'image_height': self.spin_img_h.value()
        }

    def get_flight_params(self) -> dict:
        """Get current flight parameters."""
        return {
            'altitude': self.spin_alt.value(),
            'overlap_side': self.spin_overlap_side.value(),
            'overlap_front': self.spin_overlap_front.value(),
            'flight_speed': self.spin_flight_speed.value(),
            'grid_angle': self.spin_angle.value(),
            'auto_angle': self.chk_auto_angle.isChecked(),
            'dem_layer': self.combo_dem.currentData()
        }

    def get_action_params(self) -> dict:
        """Get current action parameters."""
        return {
            'gimbal_pitch': self.spin_gimbal_pitch.value(),
            'auto_trigger': self.chk_auto_trigger.isChecked(),
            'stay_enabled': self.chk_stay.isChecked(),
            'stay_time': self.spin_stay_time.value(),
            'start_recording': self.chk_start_rec.isChecked(),
            'stop_recording': self.chk_stop_rec.isChecked(),
            'heading_enabled': self.chk_heading.isChecked(),
            'heading_value': self.spin_heading.value()
        }