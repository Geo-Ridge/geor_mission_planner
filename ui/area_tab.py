# -*- coding: utf-8 -*-
"""Mission Area tab widget for survey area definition."""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QGroupBox, QLabel, QPushButton, QComboBox
)


class AreaTabWidget(QWidget):
    """Widget for defining survey area and mission type."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Mission Type
        grp_type = QGroupBox("Mission Type")
        form_type = QFormLayout()
        self.combo_mission_type = QComboBox()
        self.combo_mission_type.addItem("Standard Grid", "standard")
        self.combo_mission_type.addItem("Bounding Box Grid", "bbox")
        self.combo_mission_type.addItem("Double Grid (Cross Hatch)", "double")
        form_type.addRow("Type:", self.combo_mission_type)
        grp_type.setLayout(form_type)
        layout.addWidget(grp_type)

        # Survey Area
        grp_area = QGroupBox("Survey Area")
        area_layout = QVBoxLayout()

        draw_row = QHBoxLayout()
        self.btn_draw_area = QPushButton("Draw Area")
        self.btn_draw_area.setToolTip("Draw survey area on map")
        draw_row.addWidget(self.btn_draw_area)

        self.btn_from_layer = QPushButton("From Layer")
        self.btn_from_layer.setToolTip("Use selected polygon from active layer")
        draw_row.addWidget(self.btn_from_layer)

        self.btn_clear_area = QPushButton("Clear")
        draw_row.addWidget(self.btn_clear_area)

        area_layout.addLayout(draw_row)
        self.lbl_area_status = QLabel("No area defined")
        area_layout.addWidget(self.lbl_area_status)
        grp_area.setLayout(area_layout)
        layout.addWidget(grp_area)

        # Home Position
        grp_home = QGroupBox("Home Position")
        home_layout = QHBoxLayout()
        self.lbl_home = QLabel("Not set")
        self.btn_set_home = QPushButton("Set Home")
        home_layout.addWidget(self.lbl_home)
        home_layout.addWidget(self.btn_set_home)
        grp_home.setLayout(home_layout)
        layout.addWidget(grp_home)

        # Info
        self.lbl_info = QLabel("GSD: N/A")
        layout.addWidget(self.lbl_info)

        layout.addStretch()

        # Generate Button
        self.btn_gen_grid = QPushButton("Generate Mission")
        layout.addWidget(self.btn_gen_grid)

    def update_info(self, gsd: float, footprint_w: float, footprint_h: float, trigger_dist: float):
        """Update the info label with camera calculations."""
        self.lbl_info.setText(
            f"GSD: {gsd:.2f} cm/px\n"
            f"Footprint: {footprint_w:.1f}x{footprint_h:.1f}m\n"
            f"Trigger Dist: {trigger_dist:.1f}m"
        )

    def set_area_status(self, status: str):
        """Update area status label."""
        self.lbl_area_status.setText(status)

    def set_home_status(self, status: str):
        """Update home position status label."""
        self.lbl_home.setText(status)

    def get_mission_type(self) -> str:
        """Get selected mission type key."""
        return self.combo_mission_type.currentData()
