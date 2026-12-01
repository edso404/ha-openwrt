"""Persisted bookkeeping for MQTT presence detection.

The coordinator used to own these four attributes directly. They live in one
object now so the persisted schema is defined in a single place instead of
being spelled out at every ``Store.async_save`` call site.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

STORE_KEY_CLEANUP_DONE = "mqtt_cleanup_done"
STORE_KEY_PRESENCE_CONFIGURED = "mqtt_presence_configured"


class MqttPresenceState:
    """Runtime state for MQTT presence discovery and cleanup."""

    def __init__(self) -> None:
        """Initialize empty state."""
        self.discovered: set[str] = set()
        self.discovery_started: bool = False
        self.cleanup_done: bool = False
        self.presence_configured: bool = False

    def load(self, stored: Mapping[str, Any]) -> None:
        """Restore the persisted subset of the state."""
        self.cleanup_done = bool(stored.get(STORE_KEY_CLEANUP_DONE, False))
        self.presence_configured = bool(
            stored.get(STORE_KEY_PRESENCE_CONFIGURED, False)
        )

    def store_fields(self) -> dict[str, bool]:
        """Return the persisted subset, for merging into a Store payload."""
        return {
            STORE_KEY_CLEANUP_DONE: self.cleanup_done,
            STORE_KEY_PRESENCE_CONFIGURED: self.presence_configured,
        }

    def mark_discarded(self, mac: str) -> None:
        """Forget a MAC that no longer has a discovery message."""
        self.discovered.discard(mac)


__all__ = [
    "STORE_KEY_CLEANUP_DONE",
    "STORE_KEY_PRESENCE_CONFIGURED",
    "MqttPresenceState",
]
