"""Real humidity and protocol diagnostics."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from . import DOMAIN
from .entity import ToyotomiEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([Humidity(coordinator), Target(coordinator), ErrorCode(coordinator)])


class Humidity(ToyotomiEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.HUMIDITY
    _attr_native_unit_of_measurement = "%"
    _attr_state_class = SensorStateClass.MEASUREMENT
    def __init__(self, coordinator):
        super().__init__(coordinator, "humidity", "Humidity")
    @property
    def native_value(self):
        return self.coordinator.data.get("DwatSen")


class Target(ToyotomiEntity, SensorEntity):
    _attr_native_unit_of_measurement = "%"
    _attr_icon = "mdi:water-percent"
    def __init__(self, coordinator):
        super().__init__(coordinator, "target_humidity", "Target humidity")
    @property
    def native_value(self):
        raw = self.coordinator.data.get("Dwet")
        return 15 + raw * 5 if raw in range(3,14) else None
    @property
    def extra_state_attributes(self):
        return {"raw_target": self.coordinator.data.get("Dwet"),
                "raw_mode": self.coordinator.data.get("Dmod"),
                "raw_fan_speed": self.coordinator.data.get("WdSpd")}


class ErrorCode(ToyotomiEntity, SensorEntity):
    _attr_entity_category = "diagnostic"
    def __init__(self, coordinator):
        super().__init__(coordinator, "error_code", "Error code")
    @property
    def native_value(self):
        return self.coordinator.data.get("AllErr")
