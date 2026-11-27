# Toyotomi Dehumidifier (local) for Home Assistant

A local, cloud-free Home Assistant integration for Toyotomi dehumidifiers that use the
**EWPE / Gree Wi-Fi module** (the ones controlled with the "EWPE Smart" app). It talks to the
device directly over your LAN (UDP port 7000, Gree GCM protocol). No account, no cloud.

**Features:** on/off and target humidity, modes and fan speed, current humidity, and a **"Tank full" problem sensor that tells you when the water tank (bin) is full**, so you can empty it, plus a **"Filter clean needed" sensor** that mirrors the filter alert of the EWPE Smart app. Use them to trigger automations or notifications.

> Tested on one unit only (Toyotomi dehumidifier, module reported as "EWPE Dehumidifier").
> Other models may use different fields. Reports and pull requests are welcome.

## Entities

| Entity | Description |
|---|---|
| `humidifier` (device class dehumidifier) | On/off, target humidity 30–80 % in steps of 5, modes: Dehu/UV × Low/High fan |
| `select` Mode | Dehu or UV |
| `select` Fan speed | Low or High |
| `sensor` Humidity | Current relative humidity |
| `sensor` Target humidity | Target as reported by the device (attributes show the raw values) |
| `binary_sensor` Tank full | **On (problem) when the water tank/bin is full**, Off when OK. Use it for a notification, e.g. "Empty the dehumidifier" |
| `binary_sensor` Filter clean needed | **On (problem) when the device asks for the filter to be cleaned** (field `Dfltr`), Off after you reset the alert in the EWPE Smart app. Shows *unknown* on models that do not report it |
| `button` Reset filter alert | Clears the "filter needs cleaning" alert after you have cleaned the filter (same as the reset in the EWPE Smart app). It only ever writes 0, it can never raise the alert |
| `sensor` Error code | Diagnostic, raw `AllErr` field |

## Installation

### HACS (custom repository)
1. HACS → ⋮ → *Custom repositories* → add `https://github.com/yprat/toyotomi-dehumidifier-ha`, type **Integration**.
2. Install **Toyotomi Dehumidifier (local)** and restart Home Assistant.

### Manual
Copy `custom_components/toyotomi_dehumidifier` into your Home Assistant `config/custom_components/` folder and restart.

## Setup
1. Connect the dehumidifier to your Wi-Fi with the manufacturer's app (once).
2. Give it a fixed IP (DHCP reservation in your router).
3. Settings → Devices & services → Add integration → *Toyotomi Dehumidifier (local)*.
   * The integration **scans the network automatically** (UDP broadcast on port 7000) and lists the dehumidifiers it finds. Pick yours. Other Gree/EWPE devices on the network (such as air conditioners) also answer the scan, so every device found is checked and only real dehumidifiers are listed: an air conditioner has no `Dwet`/`DwatSen`/`DwatFul` fields.
   * If nothing is found (for example the device is on another VLAN that Home Assistant has no interface in), choose *Enter IP address manually*. Only the IP is needed; the MAC address is read from the device.

If the IP changes later (for example you move the device to another network/VLAN):
Settings → Devices & services → the integration → ⋮ on the entry → **Reconfigure**.

## Network notes
* Home Assistant must be able to reach the device on **UDP 7000** (unicast). Only the optional auto-scan uses broadcast; once added, the integration works across VLANs with plain unicast.
* The device keeps working with the manufacturer's app as before.

## Limitations
* Discovery uses UDP broadcast, so it only finds devices on a network that Home Assistant has an interface in. Otherwise use manual IP entry. No passive (DHCP) discovery yet.
* Only the commands observed on the tested unit are sent (`Pow`, `Dwet`, `Dmod`, `WdSpd`); anything else is refused on purpose.
* Polling every 30 s.

## How it works
The Gree "GCM" local protocol: a bind request encrypted with the well-known generic key returns a device key, which is then used for status reads and commands. The generic key and IV are public knowledge in the Gree open-source community and are not secrets.

## Credits
Built with the help of [Claude](https://claude.com) (Anthropic's AI assistant), then tested on a real device by the author.

## Disclaimer
Unofficial; not affiliated with Toyotomi or Gree. Use at your own risk. Licensed under MIT.

## Example: notify when the tank is full
```yaml
automation:
  - alias: "Dehumidifier tank full"
    trigger:
      - platform: state
        entity_id: binary_sensor.toyotomi_tank_full
        to: "on"
    action:
      - service: notify.notify
        data:
          message: "The dehumidifier tank is full, please empty it."
```

## Example: notify when the filter needs cleaning
```yaml
automation:
  - alias: "Dehumidifier filter"
    trigger:
      - platform: state
        entity_id: binary_sensor.toyotomi_filter_clean_needed
        to: "on"
    action:
      - service: notify.notify
        data:
          message: "The dehumidifier filter needs cleaning. After you have cleaned it, press the Reset filter alert button."
```
Note: after cleaning the filter, press the **Reset filter alert** button (or reset it in the EWPE Smart app); the sensor turns off.
