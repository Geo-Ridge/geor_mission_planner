# -*- coding: utf-8 -*-
"""Waypoint and command models."""

from typing import List, Dict, Any, Optional
from .enums import AltitudeMode


class WaypointCommand:
    """Command to be executed at a waypoint."""

    COMMAND_TYPES = {
        'photo': {'name': 'Take Photo', 'mav_cmd': 203, 'params': []},
        'start_video': {'name': 'Start Video', 'mav_cmd': 2500, 'params': []},
        'stop_video': {'name': 'Stop Video', 'mav_cmd': 2501, 'params': []},
        'delay': {'name': 'Delay', 'mav_cmd': 93, 'params': [('time', 'Time (s)', 0)]},
        'speed': {'name': 'Set Speed', 'mav_cmd': 178, 'params': [('speed', 'Speed (m/s)', 5)]},
        'gimbal_pitch': {'name': 'Gimbal Pitch', 'mav_cmd': 205, 'params': [('pitch', 'Pitch (°)', -90)]},
        'gimbal_yaw': {'name': 'Gimbal Yaw', 'mav_cmd': 1000, 'params': [('yaw', 'Yaw (°)', 0), ('flags', 'Frame (0=body, 16=earth)', 0)]},
        'gimbal_manager_pitchyaw': {
            'name': 'Gimbal Manager Pitch/Yaw',
            'mav_cmd': 1000,
            'params': [
                ('pitch', 'Pitch (deg)', 0),
                ('yaw', 'Yaw (deg)', 0),
                ('pitch_rate', 'Pitch Rate (deg/s)', 0),
                ('yaw_rate', 'Yaw Rate (deg/s)', 0),
                ('gimbal_flags', 'Gimbal Flags', 0)
            ]
        },
        'roi': {'name': 'Set ROI', 'mav_cmd': 201, 'params': [('lat', 'Lat', 0), ('lon', 'Lon', 0), ('alt', 'Alt', 0)]},
        'servo': {'name': 'Set Servo', 'mav_cmd': 183, 'params': [('channel', 'Channel', 1), ('pwm', 'PWM', 1500)]},
        'relay': {'name': 'Set Relay', 'mav_cmd': 181, 'params': [('relay', 'Relay #', 1), ('state', 'State (0/1)', 1)]},
    }

    def __init__(self, command_type: str, parameters: Optional[Dict[str, Any]] = None):
        self.command_type = command_type
        self.parameters = parameters or {}

    def get_mav_cmd(self) -> int:
        """Get MAVLink command ID."""
        return self.COMMAND_TYPES.get(self.command_type, {}).get('mav_cmd', 0)

    def get_params_list(self) -> List[float]:
        """Get parameters as list for MAVLink (7 params)."""
        params = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        cmd_info = self.COMMAND_TYPES.get(self.command_type, {})
        param_defs = cmd_info.get('params', [])
        for i, (key, _, _) in enumerate(param_defs):
            if i < 7 and key in self.parameters:
                params[i] = float(self.parameters[key])
        return params

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            'type': self.command_type,
            'params': self.parameters
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'WaypointCommand':
        """Deserialize from dictionary."""
        return cls(
            command_type=data.get('type', 'photo'),
            parameters=data.get('params', {})
        )

    @staticmethod
    def get_litchi_action_type(command_type: str) -> int:
        """Map command type to Litchi action ID."""
        LITCHI_ACTIONS = {
            'photo': 1,
            'start_video': 2,
            'stop_video': 3,
            'delay': 0,
            'speed': -1,
            'gimbal_pitch': 5,
            'gimbal_yaw': 4,
        }
        return LITCHI_ACTIONS.get(command_type, -1)


class MissionWaypoint:
    """A single waypoint in a mission."""

    def __init__(
        self,
        lat: float,
        lon: float,
        alt: float,
        alt_mode: AltitudeMode = AltitudeMode.RELATIVE
    ):
        self.lat = lat
        self.lon = lon
        self.alt = alt
        self.alt_mode = alt_mode
        self.speed: Optional[float] = None
        self.heading: float = 0.0
        self.gimbal_pitch: float = -90.0
        self.commands: List[WaypointCommand] = []
        self.curve_size: float = 0.0
        self.loiter_time: float = 0.0

    def add_command(self, command: WaypointCommand) -> None:
        """Add a command to this waypoint."""
        self.commands.append(command)

    def to_dict(self) -> dict:
        """Serialize to dictionary."""
        return {
            'lat': self.lat,
            'lon': self.lon,
            'alt': self.alt,
            'alt_mode': self.alt_mode.value,
            'speed': self.speed,
            'heading': self.heading,
            'gimbal_pitch': self.gimbal_pitch,
            'commands': [c.to_dict() for c in self.commands],
            'curve_size': self.curve_size,
            'loiter_time': self.loiter_time
        }

    @classmethod
    def from_dict(cls, data: dict) -> 'MissionWaypoint':
        """Deserialize from dictionary."""
        wp = cls(
            lat=data['lat'],
            lon=data['lon'],
            alt=data.get('alt', 0),
            alt_mode=AltitudeMode(data.get('alt_mode', 0))
        )
        wp.speed = data.get('speed')
        wp.heading = data.get('heading', 0.0)
        wp.gimbal_pitch = data.get('gimbal_pitch', -90.0)
        wp.curve_size = data.get('curve_size', 0.0)
        wp.loiter_time = data.get('loiter_time', 0.0)
        wp.commands = [WaypointCommand.from_dict(c) for c in data.get('commands', [])]
        return wp
