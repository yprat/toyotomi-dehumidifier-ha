"""Shared entity identity."""
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from . import DOMAIN


class ToyotomiEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, key, name):
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.client.mac}_{key}"
        self._attr_name = name
        self._attr_device_info = {
            "identifiers": {(DOMAIN, coordinator.client.mac)},
            "connections": {("mac", ":".join(coordinator.client.mac[i:i+2] for i in range(0,12,2)))},
            "name": "Toyotomi", "manufacturer": "Toyotomi", "model": "EWPE Dehumidifier",
        }
