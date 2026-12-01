"""MQTT discovery payloads for presence device trackers.

Publishing and revoking discovery messages is the only thing this module does.
Topic names come from :mod:`.topics` so the payload and the cleanup path can
never disagree about where a message lives.
"""

from __future__ import annotations

import json
import logging
from typing import Any

from homeassistant.core import HomeAssistant

from .topics import attributes_topic, discovery_topic, state_topic

_LOGGER = logging.getLogger(__name__)

MQTT_DOMAIN = "mqtt"
MQTT_PUBLISH = "publish"


def build_discovery_payload(mac: str, hostname: str) -> dict[str, Any]:
    """Build the device_tracker discovery payload for one MAC."""
    return {
        "name": f"{hostname} MQTT",
        "state_topic": state_topic(mac),
        "json_attributes_topic": attributes_topic(mac),
        "unique_id": f"openwrt_track_{mac.replace(':', '_')}",
        "payload_home": "home",
        "payload_not_home": "not_home",
        "source_type": "router",
        "device": {
            "connections": [["mac", mac]],
            "identifiers": [f"openwrt_{mac}"],
            "name": hostname,
        },
    }


def mqtt_available(hass: HomeAssistant) -> bool:
    """Return whether the MQTT integration can publish right now."""
    return hass.services.has_service(MQTT_DOMAIN, MQTT_PUBLISH)


async def async_publish(hass: HomeAssistant, topic: str, payload: str) -> None:
    """Publish a retained message through the MQTT integration."""
    await hass.services.async_call(
        MQTT_DOMAIN,
        MQTT_PUBLISH,
        {"topic": topic, "payload": payload, "retain": True},
    )


async def async_publish_discovery(
    hass: HomeAssistant, mac: str, hostname: str
) -> bool:
    """Publish a retained discovery message. Returns False when MQTT is absent."""
    if not mqtt_available(hass):
        return False
    topic = discovery_topic(mac)
    try:
        await async_publish(
            hass, topic, json.dumps(build_discovery_payload(mac, hostname))
        )
    except Exception as err:  # noqa: BLE001
        _LOGGER.error("Failed to send MQTT discovery for %s: %s", mac, err)
        return False
    _LOGGER.info("Sent MQTT discovery for %s (%s) to %s", hostname, mac, topic)
    return True


async def async_clear_topic(hass: HomeAssistant, topic: str) -> None:
    """Clear a retained message by publishing an empty payload."""
    try:
        await async_publish(hass, topic, "")
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Failed to clear topic %s: %s", topic, err)


__all__ = [
    "MQTT_DOMAIN",
    "MQTT_PUBLISH",
    "async_clear_topic",
    "async_publish",
    "async_publish_discovery",
    "build_discovery_payload",
    "mqtt_available",
]
