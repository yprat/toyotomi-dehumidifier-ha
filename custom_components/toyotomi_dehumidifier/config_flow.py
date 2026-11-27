"""Configure a local Toyotomi dehumidifier."""
import re
import voluptuous as vol
from homeassistant import config_entries
from . import DOMAIN, ToyotomiClient


class ToyotomiFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_reconfigure(self, user_input=None):
        """Change the device IP (e.g. after moving it to another network)."""
        entry = self._get_reconfigure_entry()
        errors = {}
        if user_input is not None:
            try:
                await self.hass.async_add_executor_job(
                    ToyotomiClient(user_input["host"], entry.data["mac"]).read)
            except Exception:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={"host": user_input["host"]})
        return self.async_show_form(step_id="reconfigure", data_schema=vol.Schema({
            vol.Required("host", default=entry.data["host"]): str,
        }), errors=errors)

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            mac = re.sub(r"[:-]", "", user_input["mac"]).lower()
            if not re.fullmatch(r"[0-9a-f]{12}", mac):
                errors["mac"] = "invalid_mac"
            else:
                await self.async_set_unique_id(mac)
                self._abort_if_unique_id_configured()
                try:
                    await self.hass.async_add_executor_job(ToyotomiClient(user_input["host"], mac).read)
                except Exception:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(title="Toyotomi", data={"host": user_input["host"], "mac": mac})
        return self.async_show_form(step_id="user", data_schema=vol.Schema({
            vol.Required("host"): str,
            vol.Required("mac"): str,
        }), errors=errors)
