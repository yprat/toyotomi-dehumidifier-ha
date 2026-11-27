"""Reset the filter-clean alert."""
from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError

from . import DOMAIN
from .entity import ToyotomiEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ResetFilter(hass.data[DOMAIN][entry.entry_id])])


class ResetFilter(ToyotomiEntity, ButtonEntity):
    """Clears the "filter needs cleaning" alert, like the reset in the EWPE Smart app."""
    _attr_icon = "mdi:air-filter"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator):
        super().__init__(coordinator, "reset_filter", "Reset filter alert")

    async def async_press(self):
        await self.coordinator.async_command({"Dfltr": 0})
        if self.coordinator.data.get("Dfltr") == 1:
            raise HomeAssistantError("The dehumidifier did not clear the filter alert")
