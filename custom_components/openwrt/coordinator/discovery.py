"""MQTT Device Discovery mixin for OpenWrt coordinator.

The implementation lives in :mod:`custom_components.openwrt.mqtt`. This mixin
only exposes the historical method names on the coordinator so existing call
sites and tests keep working; it holds no MQTT logic of its own.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from homeassistant.core import callback

from ..mqtt.cleanup import async_cleanup_registry, async_clear_device_discovery
from ..mqtt.config import parse_tracked_devices
from ..mqtt.discovery import async_publish_discovery
from ..mqtt.manager import async_discovery_loop

if TYPE_CHECKING:
    from .base import CoordinatorBase

    _Base = CoordinatorBase
else:
    _Base = object

_LOGGER = logging.getLogger(__name__)


class DiscoveryMixin(_Base):
    """Mixin for MQTT device tracker discovery and cleanup."""

    async def _async_discovery_loop(self, clean: bool = False) -> None:
        """Loop through history and discover or cleanup devices for MQTT."""
        await async_discovery_loop(
            self.hass,
            entry_id=self.config_entry.entry_id,
            router_id=self.router_id,
            device_history=self._device_history,
            whitelist=self._async_get_tracked_devices_whitelist(),
            state=self._mqtt_state,
            on_cleanup_finished=self._async_mqtt_cleanup_finished,
            clean=clean,
        )

    @callback
    def _async_get_tracked_devices_whitelist(self) -> set[str] | None:
        """Get the merged whitelist of tracked devices."""
        return parse_tracked_devices(self.config_entry.options)

    async def _async_discovery_mqtt_device_cleanup(self, mac: str) -> None:
        """Remove active MQTT discovery message for a device tracker."""
        await async_clear_device_discovery(
            self.hass,
            self.config_entry.entry_id,
            self.router_id,
            mac,
            self._mqtt_state.discovered,
        )

    async def _async_global_registry_cleanup(self) -> None:
        """Scan ALL entities for MQTT zombies and remove them."""
        await async_cleanup_registry(
            self.hass,
            self.config_entry.entry_id,
            self.router_id,
            self._device_history,
        )

    async def _async_discovery_mqtt_device(self, mac: str, hostname: str) -> None:
        """Send MQTT discovery message for a device tracker."""
        if mac in self._mqtt_state.discovered:
            return
        if await async_publish_discovery(self.hass, mac, hostname):
            self._mqtt_state.discovered.add(mac)

    async def _async_mqtt_cleanup_finished(self) -> None:
        """Persist the MQTT bookkeeping flags once a cleanup pass completes."""
        try:
            await self._store.async_save(self._async_history_payload())
        except Exception as err:  # noqa: BLE001
            _LOGGER.warning("Could not persist MQTT cleanup state: %s", err)

    def _async_history_payload(self) -> dict[str, object]:
        """Return the persisted history envelope, including MQTT flags."""
        return {
            "devices": self._device_history,
            "last_version": self._last_version,
            **self._mqtt_state.store_fields(),
        }


__all__ = ["DiscoveryMixin"]
