"""Discovery loop for MQTT presence detection.

Behaviour is unchanged from the original coordinator implementation: the loop
walks the device history, publishes or clears a discovery message per MAC and,
when asked to clean, also sweeps the entity registry. It takes what it needs as
arguments so it does not import the coordinator.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from homeassistant.core import HomeAssistant

from .cleanup import async_cleanup_registry, async_clear_device_discovery
from .discovery import async_publish_discovery, mqtt_available
from .state import MqttPresenceState

_LOGGER = logging.getLogger(__name__)

MQTT_READY_TIMEOUT = 60
MQTT_READY_POLL = 5
DISCOVERY_SPACING = 0.05


async def async_wait_for_mqtt(hass: HomeAssistant) -> bool:
    """Wait up to MQTT_READY_TIMEOUT seconds for the MQTT service."""
    for _ in range(MQTT_READY_TIMEOUT // MQTT_READY_POLL):
        if mqtt_available(hass):
            return True
        await asyncio.sleep(MQTT_READY_POLL)
    return False


async def async_discovery_loop(
    hass: HomeAssistant,
    *,
    entry_id: str,
    router_id: str,
    device_history: dict[str, dict[str, Any]],
    whitelist: set[str] | None,
    state: MqttPresenceState,
    on_cleanup_finished: Callable[[], Any] | None = None,
    clean: bool = False,
) -> None:
    """Publish or clear discovery messages for every device in the history."""
    _LOGGER.debug("Starting MQTT discovery loop (clean=%s)", clean)

    if "mqtt" not in hass.config.components:
        if not clean:
            _LOGGER.error(
                "MQTT Presence Detection enabled but MQTT integration not found"
            )
        return

    mqtt_ready = mqtt_available(hass)
    if not mqtt_ready and not clean:
        _LOGGER.debug("Waiting for MQTT service...")
        mqtt_ready = await async_wait_for_mqtt(hass)
        if not mqtt_ready:
            _LOGGER.warning("MQTT service not available after 60s, operation aborted")
            return

    if mqtt_ready:
        _LOGGER.debug(
            "%s MQTT discovery for %d devices",
            "Cleaning up" if clean else "Starting",
            len(device_history),
        )
        for mac, hist_data in list(device_history.items()):
            if clean:
                await async_clear_device_discovery(
                    hass, entry_id, router_id, mac, state.discovered
                )
            else:
                if whitelist and mac not in whitelist:
                    await async_clear_device_discovery(
                        hass, entry_id, router_id, mac, state.discovered
                    )
                    continue
                if mac in state.discovered:
                    continue
                published = await async_publish_discovery(
                    hass, mac, hist_data.get("hostname") or mac
                )
                if published:
                    state.discovered.add(mac)
            await asyncio.sleep(DISCOVERY_SPACING)

    if clean:
        if mqtt_ready:
            await async_cleanup_registry(hass, entry_id, router_id, device_history)
        state.cleanup_done = True
        state.presence_configured = False
        if on_cleanup_finished is not None:
            await on_cleanup_finished()

    _LOGGER.debug("MQTT discovery loop finished")


__all__ = [
    "DISCOVERY_SPACING",
    "MQTT_READY_POLL",
    "MQTT_READY_TIMEOUT",
    "async_discovery_loop",
    "async_wait_for_mqtt",
]
