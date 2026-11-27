"""Local GCM support for the verified Toyotomi EWPE dehumidifier."""
import asyncio
import base64
import json
import logging
import socket
from datetime import timedelta

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

DOMAIN = "toyotomi_dehumidifier"
PLATFORMS = ["sensor", "binary_sensor", "humidifier", "select", "button"]
LOGGER = logging.getLogger(__name__)
COLS = ["Pow", "Dmod", "Dwet", "WdSpd", "DwatFul", "DwatSen", "AllErr"]
IV = bytes.fromhex("5440784449675a516c5e6313")
AAD = b"qualcomm-test"
GENERIC_KEY = b"{yxAHAY_Lm6pbC/<"


class ToyotomiClient:
    def __init__(self, host, mac):
        self.host = host
        self.mac = mac.replace(":", "").replace("-", "").lower()
        self.key = None
        self.timeout = 5

    def _exchange(self, body, key, index=0):
        encrypted = AESGCM(key).encrypt(IV, json.dumps(body).encode(), AAD)
        request = {"cid": "app", "i": index, "t": "pack", "uid": 0,
                   "tcid": self.mac,
                   "pack": base64.b64encode(encrypted[:-16]).decode(),
                   "tag": base64.b64encode(encrypted[-16:]).decode()}
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(self.timeout)
            sock.connect((self.host, 7000))
            sock.send(json.dumps(request).encode())
            raw = sock.recv(8192)
        response = json.loads(raw[:raw.rfind(b"}") + 1])
        payload = base64.b64decode(response["pack"]) + base64.b64decode(response["tag"])
        decoded = AESGCM(key).decrypt(IV, payload, AAD)
        return json.loads(decoded[:decoded.rfind(b"}") + 1])

    def bind(self):
        response = self._exchange({"mac": self.mac, "t": "bind", "uid": 0}, GENERIC_KEY, 1)
        self.key = response["key"].encode()

    def read(self):
        try:
            if self.key is None:
                self.bind()
            response = self._exchange({"cols": COLS, "mac": self.mac, "t": "status"}, self.key)
            data = dict(zip(response["cols"], response["dat"], strict=True))
            for key in ("Pow", "Dwet", "DwatFul", "DwatSen"):
                if type(data.get(key)) is not int:
                    raise ValueError(f"Missing or invalid {key}")
            if data["DwatFul"] not in (0, 1) or not 0 <= data["DwatSen"] <= 100:
                raise ValueError("Invalid water tank or humidity reading")
            data["Dfltr"] = self._read_filter()
            return data
        except Exception:
            self.key = None
            raise

    def _read_filter(self):
        """Filter-clean flag (1 = needs cleaning). Optional: other models may not report it."""
        try:
            response = self._exchange({"cols": ["Dfltr"], "mac": self.mac, "t": "status"}, self.key)
            value = response["dat"][0]
            return value if value in (0, 1) else None
        except Exception:
            return None

    def command(self, values):
        # Allow only fields and values observed on this device.
        if not values or set(values) - {"Pow", "Dwet", "Dmod", "WdSpd", "Dfltr"}:
            raise ValueError("Unsupported command")
        if any(type(value) is not int for value in values.values()):
            raise ValueError("Commands require integer values")
        if "Dfltr" in values and values["Dfltr"] != 0:
            raise ValueError("The filter alert can only be reset (0)")
        if "Pow" in values and values["Pow"] not in (0, 1):
            raise ValueError("Invalid power")
        if "Dwet" in values and values["Dwet"] not in range(3, 14):
            raise ValueError("Invalid target humidity")
        if "Dmod" in values and values["Dmod"] not in (0, 9):
            raise ValueError("Invalid mode")
        if "WdSpd" in values and values["WdSpd"] not in (1, 3):
            raise ValueError("Invalid fan speed")
        if self.key is None:
            self.bind()
        result = self._exchange({"opt": list(values), "p": list(values.values()), "t": "cmd"}, self.key)
        if result.get("r", 200) != 200:
            raise ValueError("Device rejected command")


class ToyotomiCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, LOGGER, name=entry.title,
                         config_entry=entry, update_interval=timedelta(seconds=30))
        self.client = ToyotomiClient(entry.data["host"], entry.data["mac"])
        self.lock = asyncio.Lock()

    async def _async_update_data(self):
        async with self.lock:
            try:
                return await self.hass.async_add_executor_job(self.client.read)
            except Exception as err:
                raise UpdateFailed(f"Toyotomi status unavailable: {type(err).__name__}") from err

    async def async_command(self, values):
        async with self.lock:
            await self.hass.async_add_executor_job(self.client.command, values)
        await self.async_refresh()


async def async_setup_entry(hass, entry):
    coordinator = ToyotomiCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)
        return True
    return False

