# Toyotomi Dehumidifier (local) for Home Assistant

A local, cloud-free Home Assistant integration for Toyotomi dehumidifiers that use the
**EWPE / Gree Wi-Fi module** (the ones controlled with the "EWPE Smart" app). It talks to the
device directly over your LAN (UDP port 7000, Gree GCM protocol). No account, no cloud.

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
| `binary_sensor` Tank full | Problem when the water tank is full |
| `sensor` Error code | Diagnostic, raw `AllErr` field |

## Installation

### HACS (custom repository)
1. HACS → ⋮ → *Custom repositories* → add `https://github.com/yprat/toyotomi-dehumidifier-ha`, type **Integration**.
2. Install **Toyotomi Dehumidifier (local)** and restart Home Assistant.

### Manual
Copy `custom_components/toyotomi_dehumidifier` into your Home Assistant `config/custom_components/` folder and restart.

## Setup
1. Connect the dehumidifier to your Wi-Fi with the manufacturer's app (once).
2. Give it a fixed IP (DHCP reservation in your router) and note its **MAC address**.
3. Settings → Devices & services → Add integration → *Toyotomi Dehumidifier (local)* → enter IP and MAC.

If the IP changes later (for example you move the device to another network/VLAN):
Settings → Devices & services → the integration → ⋮ on the entry → **Reconfigure**.

## Network notes
* Home Assistant must be able to reach the device on **UDP 7000** (unicast, no broadcast needed), so it also works across VLANs.
* The device keeps working with the manufacturer's app as before.

## Limitations
* The MAC address is entered by hand (no auto-discovery yet).
* Only the commands observed on the tested unit are sent (`Pow`, `Dwet`, `Dmod`, `WdSpd`); anything else is refused on purpose.
* Polling every 30 s.

## How it works
The Gree "GCM" local protocol: a bind request encrypted with the well-known generic key returns a device key, which is then used for status reads and commands. The generic key and IV are public knowledge in the Gree open-source community and are not secrets.

## Disclaimer
Unofficial; not affiliated with Toyotomi or Gree. Use at your own risk. Licensed under MIT.
