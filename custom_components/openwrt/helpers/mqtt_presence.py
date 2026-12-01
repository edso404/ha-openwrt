"""Backward-compatible import location for the MQTT presence deployer.

The implementation moved to :mod:`custom_components.openwrt.mqtt.router`.
This shim keeps existing imports working; new code should import from
``custom_components.openwrt.mqtt``.
"""

from __future__ import annotations

from ..mqtt.router import (
    FILE_TEMPLATE_MAP,
    TEMPLATES_DIR,
    async_deploy_mqtt_presence,
    async_remove_mqtt_presence,
    escape_shell_value,
)

__all__ = [
    "FILE_TEMPLATE_MAP",
    "TEMPLATES_DIR",
    "async_deploy_mqtt_presence",
    "async_remove_mqtt_presence",
    "escape_shell_value",
]
