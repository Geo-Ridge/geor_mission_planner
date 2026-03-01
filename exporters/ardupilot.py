# -*- coding: utf-8 -*-
"""ArduPilot mission plan exporter."""

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..core import Mission


class ArduPilotExporter:
    """Export missions to ArduPilot JSON format (.plan)."""

    FIRMWARE_TYPE_ARDUPILOT = 12
    VEHICLE_TYPE_COPTER = 2

    @staticmethod
    def export(mission: 'Mission', filepath: str) -> None:
        """Export mission to ArduPilot plan file."""
        mission_items = []
        seq = 0

        # Home position (Item 0)
        home_lat = (mission.home_location[0] if mission.home_location 
                    else (mission.waypoints[0].lat if mission.waypoints else 0))
        home_lon = (mission.home_location[1] if mission.home_location 
                    else (mission.waypoints[0].lon if mission.waypoints else 0))
        home_alt = mission.home_location[2] if mission.home_location else 0

        # Set ROI if defined
        if mission.roi_location:
            item = {
                "autoContinue": True,
                "command": 201,  # MAV_CMD_DO_SET_ROI
                "doJumpId": seq + 1,
                "frame": 0,  # MAV_FRAME_GLOBAL
                "params": [0, 0, 0, 0, mission.roi_location[0], mission.roi_location[1], mission.roi_location[2]],
                "type": "SimpleItem"
            }
            mission_items.append(item)
            seq += 1

        # Set Gimbal Pitch
        item = {
            "autoContinue": True,
            "command": 1000,  # MAV_CMD_DO_GIMBAL_MANAGER_PITCHYAW
            "doJumpId": seq + 1,
            "frame": 2,
            "params": [mission.gimbal_pitch, 0, 0, 0, 0, 0, 0],
            "type": "SimpleItem"
        }
        mission_items.append(item)
        seq += 1

        # Start Recording if enabled
        if mission.start_recording:
            item = {
                "autoContinue": True,
                "command": 2500,  # MAV_CMD_VIDEO_START_CAPTURE
                "doJumpId": seq + 1,
                "frame": 2,
                "params": [0, 0, 0, 0, 0, 0, 0],
                "type": "SimpleItem"
            }
            mission_items.append(item)
            seq += 1

        # Add Camera Trigger Command if interval is set
        if mission.photo_interval_dist > 0:
            item = {
                "autoContinue": True,
                "command": 206,  # MAV_CMD_DO_SET_CAM_TRIGG_DIST
                "doJumpId": seq + 1,
                "frame": 2,
                "params": [mission.photo_interval_dist, 0, 1, 0, 0, 0, 0],
                "type": "SimpleItem"
            }
            mission_items.append(item)
            seq += 1

        # Waypoints
        for wp in mission.waypoints:
            from ..core import AltitudeMode

            frame = 3  # MAV_FRAME_GLOBAL_RELATIVE_ALT
            if wp.alt_mode == AltitudeMode.ABSOLUTE:
                frame = 0  # MAV_FRAME_GLOBAL
            elif wp.alt_mode == AltitudeMode.TERRAIN:
                frame = 10  # MAV_FRAME_GLOBAL_TERRAIN_ALT

            loiter = mission.stay_time if mission.stay_time > 0 else 0

            item = {
                "autoContinue": True,
                "command": 16,  # MAV_CMD_NAV_WAYPOINT
                "doJumpId": seq + 1,
                "frame": frame,
                "params": [loiter, 0, 0, 0, wp.lat, wp.lon, wp.alt],
                "type": "SimpleItem"
            }
            mission_items.append(item)
            seq += 1

            # Fixed heading if set
            if mission.fixed_heading is not None:
                heading_item = {
                    "autoContinue": True,
                    "command": 115,  # MAV_CMD_CONDITION_YAW
                    "doJumpId": seq + 1,
                    "frame": 2,
                    "params": [mission.fixed_heading, 0, 1, 0, 0, 0, 0],
                    "type": "SimpleItem"
                }
                mission_items.append(heading_item)
                seq += 1

            # Per-waypoint commands
            for cmd in wp.commands:
                cmd_item = {
                    "autoContinue": True,
                    "command": cmd.get_mav_cmd(),
                    "doJumpId": seq + 1,
                    "frame": 2,
                    "params": cmd.get_params_list(),
                    "type": "SimpleItem"
                }
                mission_items.append(cmd_item)
                seq += 1

        # Stop Recording if enabled
        if mission.stop_recording:
            item = {
                "autoContinue": True,
                "command": 2501,  # MAV_CMD_VIDEO_STOP_CAPTURE
                "doJumpId": seq + 1,
                "frame": 2,
                "params": [0, 0, 0, 0, 0, 0, 0],
                "type": "SimpleItem"
            }
            mission_items.append(item)
            seq += 1

        plan = {
            "fileType": "Plan",
            "geoFence": {"circles": [], "polygons": [], "version": 2},
            "groundStation": "QGIS UAV Plugin",
            "mission": {
                "cruiseSpeed": 15,
                "firmwareType": ArduPilotExporter.FIRMWARE_TYPE_ARDUPILOT,
                "hoverSpeed": 5,
                "items": mission_items,
                "plannedHomePosition": [home_lat, home_lon, home_alt],
                "vehicleType": ArduPilotExporter.VEHICLE_TYPE_COPTER,
                "version": 2
            },
            "rallyPoints": {"points": [], "version": 2},
            "version": 1
        }

        with open(filepath, 'w') as f:
            json.dump(plan, f, indent=4)
