"""MQTT presence detection: configuration, topics, discovery, cleanup, deployment."""

from __future__ import annotations

from .config import (
    MQTT_PRESENCE_REDEPLOY_KEYS,
    MqttPresenceConfig,
    build_deploy_args,
    mqtt_presence_schema,
    mqtt_zone_schema,
    parse_tracked_devices,
    should_redeploy_mqtt_presence,
    should_remove_mqtt_presence,
)
from .state import MqttPresenceState

__all__ = [
    "MQTT_PRESENCE_REDEPLOY_KEYS",
    "MqttPresenceConfig",
    "MqttPresenceState",
    "build_deploy_args",
    "mqtt_presence_schema",
    "mqtt_zone_schema",
    "parse_tracked_devices",
    "should_redeploy_mqtt_presence",
    "should_remove_mqtt_presence",
]
