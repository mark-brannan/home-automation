# K2 Plus in Home Assistant

Home Assistant reads and controls the Creality K2 Plus through Moonraker,
the API that runs beside Klipper on the printer.

| | |
|---|---|
| Integration | [Moonraker](https://github.com/marcolivierarsenault/moonraker-home-assistant), from HA's Marketplace |
| Printer | `192.168.0.190:7125`, no TLS; entities start `k2_plus_` |
| Auth | None: stock firmware trusts the LAN. The API key in `~/secrets/` also works. |

Port 7125, not the web UI's 4408: Moonraker listens there on stock and
upstream firmware alike, so the address should survive a firmware change.

## Second visit

- **After a move to upstream Moonraker,** the LAN trust may go. If the entities
  go unavailable: Settings > Devices & services > Moonraker > Reconfigure, add
  the new API key.
- **Camera:** `camera.k2_plus_default` shows nothing. The printer's snapshot URL
  is an HTML page; the real stream is WebRTC on port 8000 behind Creality's own
  signalling. `camera.k2_plus_thumbnail` has an image only while a job is loaded.
- **Controls are live.** Heater targets, output pins (including `power`),
  pause, resume, cancel, homing and emergency stop are HA entities; anything
  with HA access, automations included, can press them.
