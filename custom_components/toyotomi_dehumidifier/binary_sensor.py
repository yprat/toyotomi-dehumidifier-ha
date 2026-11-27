"""Actual water tank full signal."""
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from . import DOMAIN
from .entity import ToyotomiEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TankFull(coordinator), FilterClean(coordinator)])


class TankFull(ToyotomiEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:water-alert"
    def __init__(self, coordinator):
        super().__init__(coordinator, "tank_full", "Tank full")
    @property
    def is_on(self):
        value = self.coordinator.data.get("DwatFul")
        return value == 1 if value in (0,1) else None


class FilterClean(ToyotomiEntity, BinarySensorEntity):
    """On when the device reports that the filter needs cleaning."""
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:air-filter"

    def __init__(self, coordinator):
        super().__init__(coordinator, "filter_clean", "Filter clean needed")

    @property
    def is_on(self):
        value = self.coordinator.data.get("Dfltr")
        return value == 1 if value in (0, 1) else None
