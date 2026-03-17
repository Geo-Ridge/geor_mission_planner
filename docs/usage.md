---
title: "Usage Guide"
---


# Usage Guide – GeoR Mission Planner Plugin

The **GeoR Mission Planner** plugin adds tools to QGIS for planning autonomous drone missions.

> This assumes the plugin is installed and enabled. See `SETUP.md`.

## Opening the Plugin

1. In QGIS, go to the menu: **Plugins → GeoR Mission Planner** (or similar docking panel).
2. The plugin will appear as a dockable panel or toolbar within the QGIS interface.

## Core Workflow

### 1. Define Area of Interest (AOI)

- Use QGIS drawing tools to create a polygon or ROI that marks where you want the drone to survey.
- This will be the mission boundary.

### 2. Set UAV Parameters

- Select a predefined drone model or enter custom aircraft data.
- Define camera parameters (focal length, sensor size) for correct ground sampling and overlap calculations.

### 3. Plan Flight Lines

- Generate flight lines across the AOI based on the UAV and camera configuration.
- Adjust parameters such as:
  - **Altitude / Height Above Ground**
  - **Forward and Side Overlap**
  - **Flight Orientation (direction of passes)**

### 4. Preview and Adjust

- The plugin will display projected waypoints and routes inside QGIS.
- Edit waypoints as needed by dragging or modifying attributes.

### 5. Export Mission

- Once satisfied with the plan, export the mission to a usable format:
  - CSV, GPX, or any supported UAV mission format compatible with ground control software.
- Save exported files to be loaded into the UAV’s ground station application (e.g., Mission Planner, QGroundControl).

## Example Use Case

1. Load a **digital elevation model (DEM)** or orthophoto as a base map.
2. Draw a polygon over the area you want to map.
3. Open the **GeoR Mission Planner UI**.
4. Choose your UAV type and camera.
5. Generate flight paths with desired overlap.
6. Export to a mission file for upload to your drone’s controller.

## Tips

- Ensure correct **coordinate reference system (CRS)** — e.g., UTM or WGS84 — before planning missions.
- Test exported mission files in your ground control software before flying.

## Troubleshooting

- If flight paths are not generated, check that the polygon AOI is valid and closed.
- If options seem missing, ensure the plugin version matches your QGIS version.