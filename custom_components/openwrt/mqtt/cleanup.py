"""Retained-message and entity-registry cleanup for MQTT presence detection.

Extracted verbatim from the coordinator mixin so the cleanup rules have a single
home. Behaviour is unchanged: this pass only relocates the code.
"""

from __future__ import annotations

import logging
import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from ..const import CONF_MQTT_PRESENCE, DATA_COORDINATOR, DOMAIN
from .discovery import async_clear_topic, mqtt_available
from .topics import cleanup_topics, discovery_topic, legacy_discovery_topics

_LOGGER = logging.getLogger(__name__)


async def async_clear_device_discovery(
    hass: HomeAssistant,
    entry_id: str,
    router_id: str,
    mac: str,
    discovered: set[str],
) -> None:
    """Remove the discovery and status messages for one MAC.

    Status topics are kept when another config entry still tracks the device.
    """
    if not mqtt_available(hass):
        discovered.discard(mac)
        return

    for topic in [discovery_topic(mac), *legacy_discovery_topics(mac)]:
        _LOGGER.debug("Clearing MQTT discovery topic: %s", topic)
        await async_clear_topic(hass, topic)

    if not _other_entry_tracks(hass, entry_id, mac):
        for topic in cleanup_topics(mac):
            _LOGGER.debug("Clearing MQTT status topic: %s", topic)
            await async_clear_topic(hass, topic)

    discovered.discard(mac)


def _other_entry_tracks(hass: HomeAssistant, entry_id: str, mac: str) -> bool:
    """Return whether a different config entry still tracks this MAC."""
    for other_id, entry_data in hass.data.get(DOMAIN, {}).items():
        if other_id == entry_id or not isinstance(entry_data, dict):
            continue
        other_coord = entry_data.get(DATA_COORDINATOR)
        if not other_coord or not hasattr(other_coord, "config_entry"):
            continue
        if not other_coord.config_entry.options.get(CONF_MQTT_PRESENCE, False):
            continue
        other_whitelist = other_coord._async_get_tracked_devices_whitelist()
        if other_whitelist is None or mac in other_whitelist:
            return True
    return False


async def async_cleanup_registry(
    hass: HomeAssistant,
    entry_id: str,
    router_id: str,
    device_history: dict[str, dict[str, object]],
) -> None:
    """Scan the registry for MQTT entity zombies belonging to this router."""
    _LOGGER.debug("Starting global MQTT registry cleanup")
    ent_reg = er.async_get(hass)
    entries = er.async_entries_for_config_entry(ent_reg, entry_id)

    router_id_safe = re.sub(r"[^a-zA-Z0-9_-]", "_", str(router_id))
    mac_safe = router_id.replace(":", "_")
    mac_no_colons = router_id.replace(":", "").lower()
    mac_6chars = mac_no_colons[-6:].upper()

    router_prefixes = [
        f"openwrt_track_{router_id_safe}_",
        f"openwrt_track_{mac_safe}_",
        f"openwrt_track_{mac_6chars}_",
        f"{router_id_safe}_{mac_safe}_",
        f"openwrt_{mac_safe}_",
        f"openwrt_{mac_6chars}_",
    ]

    known_macs: set[str] = set()
    for mac in device_history:
        known_macs.add(mac.replace(":", "_").lower())
        known_macs.add(mac.replace(":", "").lower())

    for entry in entries:
        if entry.domain != "device_tracker" or entry.platform != "mqtt":
            continue

        unique_id = entry.unique_id.lower()
        entity_id = entry.entity_id.lower()

        is_match = any(unique_id.startswith(prefix) for prefix in router_prefixes)
        if not is_match:
            for known in known_macs:
                if len(known) < 8:
                    continue
                if known in unique_id or known in entity_id:
                    is_match = True
                    break

        if not is_match:
            continue

        _LOGGER.debug(
            "Removing zombie MQTT entity from registry: %s (unique_id=%s)",
            entry.entity_id,
            unique_id,
        )
        try:
            ent_reg.async_remove(entry.entity_id)
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Failed to remove entity %s: %s", entry.entity_id, err)


__all__ = [
    "async_cleanup_registry",
    "async_clear_device_discovery",
]
