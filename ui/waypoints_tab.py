# -*- coding: utf-8 -*-
"""Waypoints review tab widget."""

from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView
)


class WaypointsTabWidget(QWidget):
    """Widget for reviewing generated waypoints and statistics."""

    MAX_DISPLAY_ROWS = 1000

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Waypoints table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Lat", "Lon", "Alt"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # Statistics label
        self.lbl_stats = QLabel("No mission generated.")
        layout.addWidget(self.lbl_stats)

    def refresh_table(self, waypoints: list):
        """Refresh the waypoints table with new data."""
        self.table.setRowCount(0)
        self.table.setUpdatesEnabled(False)

        for i, wp in enumerate(waypoints):
            if i >= self.MAX_DISPLAY_ROWS:
                break
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(f"{wp.lat:.6f}"))
            self.table.setItem(row, 1, QTableWidgetItem(f"{wp.lon:.6f}"))
            self.table.setItem(row, 2, QTableWidgetItem(f"{wp.alt:.1f}"))

        self.table.setUpdatesEnabled(True)

        # Add overflow indicator if needed
        if len(waypoints) > self.MAX_DISPLAY_ROWS:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(
                f"... and {len(waypoints) - self.MAX_DISPLAY_ROWS} more"
            ))

    def update_stats(self, stats_text: str):
        """Update the statistics label."""
        self.lbl_stats.setText(stats_text)

    def clear(self):
        """Clear the table and stats."""
        self.table.setRowCount(0)
        self.lbl_stats.setText("No mission generated.")
