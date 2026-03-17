---
title: "Setup Guide"
---

<!-- SETUP.md -->

# Setup / Installation

This document explains how to install and enable the QGIS GeoR Mission Planner plugin.

## Requirements

1. **QGIS 3.x or later**  
   Make sure you have QGIS installed. QGIS is a free, open source GIS application. :contentReference[oaicite:1]{index=1}

2. **Python environment**  
   The plugin is written in Python and uses the QGIS Python API (PyQGIS). Ensure your QGIS installation includes Python 3.

## Installation Steps

### A. Install via QGIS Plugin Manager (recommended)

1. **Download the plugin code**  
   Clone or download the `geor_mission_planner` repository as a `.zip` or via `git clone`.

2. **Open QGIS**  
   Launch QGIS and go to **Plugins → Manage and Install Plugins…**

3. **Install from ZIP**  
   - Select the **Install from ZIP** tab.
   - Browse and select the downloaded `.zip` file for the plugin.
   - Click **Install Plugin**.

4. **Enable the Plugin**  
   Once installed, find **GeoR Mission Planner** in the list of installed plugins and enable it.

### B. Manual Installation (alternative)

1. Unzip the repository into your QGIS plugin directory:
   - **Windows:** `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins`
   - **Linux:** `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins`
   - **macOS:** `~/Library/Application Support/QGIS/QGIS3/profiles/default/python/plugins`

2. Restart QGIS.

3. Enable the plugin in **Plugins → Manage and Install Plugins…**

## Troubleshooting

- If the plugin does not appear after installation, check that:
  - The plugin folder name is correct (no extra suffix like `-main`).
  - Your QGIS Python environment is not missing dependencies.