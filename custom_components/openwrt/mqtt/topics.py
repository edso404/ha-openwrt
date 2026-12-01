"""Single source of truth for every MQTT topic presence detection touches.

Both sides of the feature read from here: the router script templates are
rendered from these names, and discovery/cleanup publish to (and clear) the
same names. Keeping them in one module stops the two sides from drifting apart,
which is how legacy topics previously survived cleanup.
"""

from __future__ import annotations

import re

DISCOVERY_PREFIX = "homeassistant/device_tracker"
PRESENCE_PREFIX = "presence"
LEGACY_PRESENCE_PREFIX = "openwrt/presence"
ATTRIBUTES_SUFFIX = "/attributes"
STATUS_SUFFIX = "/status"


def _safe_mac(mac: str) -> str:
    """Return the colon-free form used in topics and discovery node ids."""
    return mac.replace(":", "_")


def safe_router_id(router_id: str) -> str:
    """Return a router identifier that is legal inside a topic segment."""
    return re.sub(r"[^a-zA-Z0-9_-]", "_", str(router_id))


def discovery_topic(mac: str) -> str:
    """Return the discovery topic for a tracked device."""
    return f"{DISCOVERY_PREFIX}/openwrt_mqtt_{_safe_mac(mac)}/config"


def legacy_discovery_topics(mac: str) -> list[str]:
    """Return discovery topics older releases published for this MAC."""
    return [f"{DISCOVERY_PREFIX}/openwrt_{_safe_mac(mac)}/config"]


def state_topic(mac: str) -> str:
    """Return the topic the router publishes presence state to."""
    return f"{PRESENCE_PREFIX}/{_safe_mac(mac)}"


def attributes_topic(mac: str) -> str:
    """Return the topic the router publishes presence attributes to."""
    return f"{state_topic(mac)}{ATTRIBUTES_SUFFIX}"


def status_topic(mac: str) -> str:
    """Return the topic the router's last-will message is published to."""
    return f"{state_topic(mac)}{STATUS_SUFFIX}"


def cleanup_topics(mac: str) -> list[str]:
    """Return every state topic variant ever used, for retained cleanup."""
    safe = _safe_mac(mac)
    colons = mac.lower()
    topics: list[str] = []
    for prefix in (PRESENCE_PREFIX, LEGACY_PRESENCE_PREFIX):
        for name in (safe, colons):
            topics.append(f"{prefix}/{name}")
            topics.append(f"{prefix}/{name}{ATTRIBUTES_SUFFIX}")
    return topics


__all__ = [
    "ATTRIBUTES_SUFFIX",
    "DISCOVERY_PREFIX",
    "LEGACY_PRESENCE_PREFIX",
    "PRESENCE_PREFIX",
    "STATUS_SUFFIX",
    "attributes_topic",
    "cleanup_topics",
    "discovery_topic",
    "legacy_discovery_topics",
    "safe_router_id",
    "state_topic",
    "status_topic",
]
