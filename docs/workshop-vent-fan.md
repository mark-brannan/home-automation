# Workshop exhaust fan

The fan that pulls the K2 Plus chamber's air outside runs on an Enbrighten WiFi plug, a Tuya device
(192.168.0.195, MAC prefix 18:69:d8). It is paired in the Smart Life app and reaches Home Assistant
through the Tuya integration, so it is cloud-switched: its state reports back a second or two late.

| Piece | Where |
|---|---|
| Switch entity | `switch.workshop_exhaust_fan` (device "Workshop Exhaust Fan") |
| Purge script | `script.workshop_vent_purge`: on, wait `minutes`, off. Source: `homeassistant/packages/workshop_vent.yaml` |
| Who calls it | the workshop repo's `shop vent`, and `shop watch` at a job's start and end |
| When it runs | `projects/k2-plus-mods/rear-exhaust.md` in the workshop repo: off while the chamber holds heat, on to purge |

The live script was created through HA's script config API (it sits in `scripts.yaml`), since no package
from `packages/` shows as live in HA (2026-12-04). Deploying the package means deleting that copy first.

The purge's off step needs the script run alive through its delay; a HA restart or reload drops it. The
package's `workshop_vent_fan_cap` automation is the net: it turns the fan off after 60 minutes on, with no
run needed. It also caps a plain `shop vent on`. Like the script, it isn't live in HA until the package is deployed.
