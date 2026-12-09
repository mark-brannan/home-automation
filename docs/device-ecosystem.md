# Device ecosystem

The vendors, protocols and hubs in the house, and how each reaches Home
Assistant (HA). This is the high-level view. The per-device inventory is
private (see `CLAUDE.md`).

Many devices are only half connected: in a vendor app or Alexa, but not in HA.

| Vendor / ecosystem | Protocol | Device kinds | Reaches HA through |
|---|---|---|---|
| SmartThings | Hub V2: Z-Wave, Zigbee | Dimmers, plugs, repeaters, sensors | `smartthings` (cloud) |
| TP-Link Kasa | WiFi | HS100 plugs | `tplink` (local) |
| TP-Link Tapo | WiFi | Cameras | Not yet |
| Leviton | WiFi, HomeKit | Dimmers, bridge | `homekit_controller` |
| Enbrighten | WiFi, Tuya | Plugs (one runs the 3D printer vent fan) | `tuya` (cloud), see [workshop-vent-fan.md](workshop-vent-fan.md) |
| Tuya / Smart Life | WiFi | At least one ESP-based device | `tuya` (cloud) |
| eWeLink / Sonoff | Zigbee via SmartThings | Outlet, temperature and humidity sensor | `smartthings` |
| Aqara | Zigbee via the Aqara hub (M1S) | Sensors | Not yet |
| Sengled | Zigbee | Contact sensors | Not yet |
| Centralite | Zigbee | Leak sensor | Not yet |
| Blink | WiFi, cloud | Cameras, doorbells | Not yet |
| Schlage | Unknown | Door locks | Not yet |
| Amazon Echo | WiFi; some Echos are Zigbee hubs | Speakers, displays, air quality monitors | Alexa Media Player (cloud), see [alexa-media-player.md](alexa-media-player.md) |
| ecobee | WiFi | Thermostat | Not yet |
| ESPHome | WiFi | Our own boards (desk presence, workshop) | `esphome` |
| Creality K2 Plus | WiFi, Moonraker | 3D printer | `moonraker` (Marketplace) |
| Roku, Samsung, Xbox, Bosch | WiFi | TVs, console, dishwasher | `roku`, `xbox`; Samsung and Bosch not yet |
