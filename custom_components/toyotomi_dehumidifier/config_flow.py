"""Configure a local Toyotomi dehumidifier."""
import re

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.components.network import async_get_ipv4_broadcast_addresses

from . import DOMAIN, ToyotomiClient
from .discovery import DEHUMIDIFIER, OTHER, probe, scan

MANUAL = "manual"


class ToyotomiFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._found = {}

    async def _try_connect(self, host, mac):
        try:
            await self.hass.async_add_executor_job(ToyotomiClient(host, mac).read)
        except Exception:
            return False
        return True

    async def async_step_reconfigure(self, user_input=None):
        """Change the device IP (e.g. after moving it to another network)."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            if await self._try_connect(user_input["host"], entry.data["mac"]):
                return self.async_update_reload_and_abort(
                    entry, data_updates={"host": user_input["host"]})
            errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="reconfigure", data_schema=vol.Schema({
            vol.Required("host", default=entry.data["host"]): str,
        }), errors=errors)

    async def async_step_user(self, user_input=None):
        """Scan the network first; fall back to manual entry if nothing is found."""
        broadcasts = [str(a) for a in await async_get_ipv4_broadcast_addresses(self.hass)]
        found = await self.hass.async_add_executor_job(scan, broadcasts)
        configured = self._async_current_ids()
        candidates = {mac: d for mac, d in found.items() if mac not in configured}
        # keep only real dehumidifiers: other Gree devices (air conditioners) answer the scan too
        self._found = {}
        for mac, device in candidates.items():
            kind = await self.hass.async_add_executor_job(probe, device["host"], mac)
            if kind == DEHUMIDIFIER:
                self._found[mac] = device
        if self._found:
            return await self.async_step_pick()
        return await self.async_step_manual()

    async def async_step_pick(self, user_input=None):
        errors = {}
        if user_input is not None:
            choice = user_input["device"]
            if choice == MANUAL:
                return await self.async_step_manual()
            host = self._found[choice]["host"]
            await self.async_set_unique_id(choice)
            self._abort_if_unique_id_configured()
            if await self._try_connect(host, choice):
                return self.async_create_entry(title="Toyotomi", data={"host": host, "mac": choice})
            errors["base"] = "cannot_connect"
        options = {mac: f"{d['host']} · {mac} {d['model']}".strip() for mac, d in self._found.items()}
        options[MANUAL] = "Enter IP address manually"
        return self.async_show_form(step_id="pick", data_schema=vol.Schema({
            vol.Required("device", default=next(iter(options))): vol.In(options),
        }), errors=errors)

    async def async_step_manual(self, user_input=None):
        errors = {}
        if user_input is not None:
            host = user_input["host"].strip()
            mac = re.sub(r"[:-]", "", user_input.get("mac", "") or "").lower()
            if not mac:  # learn the MAC from the device itself
                info = await self.hass.async_add_executor_job(scan, [host])
                mac = next((m for m, d in info.items() if d["host"] == host), "")
                if not mac:
                    errors["mac"] = "cannot_find_mac"
            if not errors and not re.fullmatch(r"[0-9a-f]{12}", mac):
                errors["mac"] = "invalid_mac"
            if not errors:
                await self.async_set_unique_id(mac)
                self._abort_if_unique_id_configured()
                kind = await self.hass.async_add_executor_job(probe, host, mac)
                if kind == OTHER:
                    errors["base"] = "not_dehumidifier"
                elif await self._try_connect(host, mac):
                    return self.async_create_entry(title="Toyotomi", data={"host": host, "mac": mac})
                else:
                    errors["base"] = "cannot_connect"
        return self.async_show_form(step_id="manual", data_schema=vol.Schema({
            vol.Required("host"): str,
            vol.Optional("mac", default=""): str,
        }), errors=errors)
