"""Dehumidifier controls for verified Gree Dwet mapping."""
from homeassistant.components.humidifier import HumidifierEntity, HumidifierDeviceClass, HumidifierEntityFeature
from . import DOMAIN
from .entity import ToyotomiEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ToyotomiHumidifier(hass.data[DOMAIN][entry.entry_id])])


class ToyotomiHumidifier(ToyotomiEntity, HumidifierEntity):
    _attr_supported_features = HumidifierEntityFeature.MODES
    _profiles = {
        "Dehu · Low": (0, 1),
        "Dehu · High": (0, 3),
        "UV · Low": (9, 1),
        "UV · High": (9, 3),
    }
    _attr_available_modes = list(_profiles)
    _attr_device_class = HumidifierDeviceClass.DEHUMIDIFIER
    _attr_min_humidity = 30
    _attr_max_humidity = 80
    _attr_target_humidity_step = 5
    def __init__(self, coordinator):
        super().__init__(coordinator, "dehumidifier", "Dehumidifier")
    @property
    def is_on(self):
        return self.coordinator.data.get("Pow") == 1
    @property
    def current_humidity(self):
        return self.coordinator.data.get("DwatSen")
    @property
    def target_humidity(self):
        raw = self.coordinator.data.get("Dwet")
        return 15 + raw * 5 if raw in range(3,14) else None
    @property
    def mode(self):
        current = (self.coordinator.data.get("Dmod"), self.coordinator.data.get("WdSpd"))
        return next((name for name, values in self._profiles.items() if values == current), None)
    async def async_set_mode(self, mode):
        if mode not in self._profiles:
            raise ValueError("Unsupported Toyotomi mode")
        device_mode, fan_speed = self._profiles[mode]
        await self.coordinator.async_command({"Dmod": device_mode, "WdSpd": fan_speed})
    async def async_set_humidity(self, humidity):
        if not 30 <= humidity <= 80 or humidity % 5:
            raise ValueError("Target must be 30–80%, in steps of 5%")
        await self.coordinator.async_command({"Dwet": (int(humidity)-15)//5})
    async def async_turn_on(self, **kwargs):
        await self.coordinator.async_command({"Pow": 1})
    async def async_turn_off(self, **kwargs):
        await self.coordinator.async_command({"Pow": 0})
