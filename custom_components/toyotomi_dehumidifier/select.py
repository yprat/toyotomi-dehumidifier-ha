"""Verified device mode and fan-speed controls."""
from homeassistant.components.select import SelectEntity
from homeassistant.exceptions import HomeAssistantError

from . import DOMAIN
from .entity import ToyotomiEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        ToyotomiSelect(coordinator, "mode", "Mode", "Dmod",
                       {"Dehu": 0, "UV": 9}, "mdi:air-humidifier"),
        ToyotomiSelect(coordinator, "fan_speed", "Fan speed", "WdSpd",
                       {"Low": 1, "High": 3}, "mdi:fan"),
    ])


class ToyotomiSelect(ToyotomiEntity, SelectEntity):
    def __init__(self, coordinator, key, name, wire_key, options, icon):
        super().__init__(coordinator, key, name)
        self.wire_key = wire_key
        self.option_values = options
        self._attr_options = list(options)
        self._attr_icon = icon

    @property
    def current_option(self):
        value = self.coordinator.data.get(self.wire_key)
        return next((label for label, wire in self.option_values.items() if wire == value), None)

    async def async_select_option(self, option):
        if option not in self.option_values:
            raise HomeAssistantError("Unsupported Toyotomi option")
        value = self.option_values[option]
        await self.coordinator.async_command({self.wire_key: value})
        if self.coordinator.data.get(self.wire_key) != value:
            raise HomeAssistantError("Toyotomi did not confirm the requested option")
