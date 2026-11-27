"""Actual water tank full signal."""
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from . import DOMAIN
from .entity import ToyotomiEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([TankFull(hass.data[DOMAIN][entry.entry_id])])


class TankFull(ToyotomiEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:water-alert"
    def __init__(self, coordinator):
        super().__init__(coordinator, "tank_full", "Tank full")
    @property
    def is_on(self):
        value = self.coordinator.data.get("DwatFul")
        return value == 1 if value in (0,1) else None
