"""Configuration parsing for MQTT presence detection.

One place turns config-entry options into the values every other MQTT module
needs, so the whitelist/broker/zone semantics cannot diverge between the config
flow, the coordinator and discovery.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import voluptuous as vol
from homeassistant.helpers import selector

from ..const import (
    CONF_CONSIDER_HOME,
    CONF_MANUAL_TRACKED_DEVICES,
    CONF_MQTT_BROKER,
    CONF_MQTT_PASSWORD,
    CONF_MQTT_PORT,
    CONF_MQTT_PRESENCE,
    CONF_MQTT_USERNAME,
    CONF_MQTT_ZONE,
    CONF_REDEPLOY_MQTT,
    CONF_TRACKED_DEVICES,
    DEFAULT_CONSIDER_HOME,
)

MQTT_PRESENCE_REDEPLOY_KEYS = {
    CONF_MQTT_BROKER,
    CONF_MQTT_PORT,
    CONF_MQTT_USERNAME,
    CONF_MQTT_PASSWORD,
    CONF_MQTT_ZONE,
    CONF_CONSIDER_HOME,
    CONF_TRACKED_DEVICES,
    CONF_MANUAL_TRACKED_DEVICES,
}


def parse_tracked_devices(options: Mapping[str, Any]) -> set[str] | None:
    """Return the merged, lowercased whitelist, or None when unlimited."""
    tracked = options.get(CONF_TRACKED_DEVICES, [])
    manual = options.get(CONF_MANUAL_TRACKED_DEVICES, "")

    whitelist = {
        device.lower() for device in tracked if isinstance(device, str) and device.strip()
    }
    if isinstance(manual, str):
        for line in manual.splitlines():
            mac = line.strip().lower()
            if mac:
                whitelist.add(mac)
    return whitelist if whitelist else None


def is_mqtt_presence_enabled(options: Mapping[str, Any]) -> bool:
    """Return whether MQTT presence detection is turned on for this entry."""
    return bool(options.get(CONF_MQTT_PRESENCE, False))


@dataclass(frozen=True)
class MqttPresenceConfig:
    """Resolved MQTT presence settings for one config entry."""

    enabled: bool
    broker: str
    port: int
    username: str
    password: str
    zone: str
    consider_home: int
    tracked_devices: list[str] = field(default_factory=list)

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> MqttPresenceConfig:
        """Build a config from a config entry's options."""
        tracked: list[str] = [
            device
            for device in options.get(CONF_TRACKED_DEVICES, [])
            if isinstance(device, str) and device.strip()
        ]
        manual = options.get(CONF_MANUAL_TRACKED_DEVICES, "")
        if isinstance(manual, str) and manual.strip():
            tracked.extend(manual.splitlines())

        consider_home = options.get(CONF_CONSIDER_HOME)
        if not isinstance(consider_home, int) or consider_home < 0:
            consider_home = DEFAULT_CONSIDER_HOME

        return cls(
            enabled=is_mqtt_presence_enabled(options),
            broker=options.get(CONF_MQTT_BROKER, ""),
            port=options.get(CONF_MQTT_PORT, 1883),
            username=options.get(CONF_MQTT_USERNAME, ""),
            password=options.get(CONF_MQTT_PASSWORD, ""),
            zone=options.get(CONF_MQTT_ZONE, "zone.home"),
            consider_home=consider_home,
            tracked_devices=tracked,
        )

    @property
    def mqtt_config(self) -> dict[str, Any]:
        """Return the mapping the router deployer expects."""
        return {
            "broker": self.broker,
            "port": self.port,
            "username": self.username,
            "password": self.password,
            "zone": self.zone,
        }

    def whitelist(self) -> set[str] | None:
        """Return the normalized whitelist for this config."""
        return parse_tracked_devices(
            {
                CONF_TRACKED_DEVICES: self.tracked_devices,
                CONF_MANUAL_TRACKED_DEVICES: "",
            }
        )

    @property
    def zone_name(self) -> str:
        """Return the zone label the router should publish for "home"."""
        if self.zone == "zone.home":
            return "home"
        return self.zone.split(".")[-1]


def build_deploy_args(options: Mapping[str, Any]) -> tuple[dict[str, Any], list[str], int]:
    """Return (mqtt_config, tracked_devices, consider_home) for a deployment."""
    config = MqttPresenceConfig.from_options(options)
    return config.mqtt_config, config.tracked_devices, config.consider_home


def mqtt_presence_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    """Return the credentials schema shared by setup and options flows."""
    return vol.Schema(
        {
            vol.Required(
                CONF_MQTT_PRESENCE,
                default=bool(defaults.get(CONF_MQTT_PRESENCE, False)),
            ): bool,
            vol.Optional(
                CONF_MQTT_BROKER,
                default=defaults.get(CONF_MQTT_BROKER, ""),
            ): str,
            vol.Optional(
                CONF_MQTT_PORT,
                default=defaults.get(CONF_MQTT_PORT, 1883),
            ): int,
            vol.Optional(
                CONF_MQTT_USERNAME,
                default=defaults.get(CONF_MQTT_USERNAME, ""),
            ): str,
            vol.Optional(
                CONF_MQTT_PASSWORD,
                default=defaults.get(CONF_MQTT_PASSWORD, ""),
            ): str,
        }
    )


def mqtt_zone_schema(defaults: Mapping[str, Any]) -> vol.Schema:
    """Return the zone selection schema shared by setup and options flows."""
    return vol.Schema(
        {
            vol.Optional(
                CONF_MQTT_ZONE,
                default=defaults.get(CONF_MQTT_ZONE, "zone.home"),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="zone")
            ),
        }
    )


def should_redeploy_mqtt_presence(
    current_options: Mapping[str, Any],
    new_options: Mapping[str, Any],
) -> bool:
    """Check if MQTT presence configuration or any associated parameter changed."""
    if new_options.get(CONF_MQTT_PRESENCE) and not current_options.get(
        CONF_MQTT_PRESENCE
    ):
        return True

    if new_options.get(CONF_MQTT_PRESENCE):
        if new_options.get(CONF_REDEPLOY_MQTT):
            return True
        for key in MQTT_PRESENCE_REDEPLOY_KEYS:
            if key in new_options and new_options[key] != current_options.get(key):
                return True

    return False


def should_remove_mqtt_presence(
    current_options: Mapping[str, Any],
    new_options: Mapping[str, Any],
) -> bool:
    """Check if MQTT presence was previously enabled but is now disabled."""
    return bool(
        current_options.get(CONF_MQTT_PRESENCE, False)
        and not new_options.get(CONF_MQTT_PRESENCE, False)
    )


__all__ = [
    "MQTT_PRESENCE_REDEPLOY_KEYS",
    "MqttPresenceConfig",
    "build_deploy_args",
    "is_mqtt_presence_enabled",
    "mqtt_presence_schema",
    "mqtt_zone_schema",
    "parse_tracked_devices",
    "should_redeploy_mqtt_presence",
    "should_remove_mqtt_presence",
]
