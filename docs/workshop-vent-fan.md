# Workshop exhaust fan

The fan that pulls the K2 Plus chamber's air outside runs on an Enbrighten WiFi plug,
re-linked to the workshop WiFi in the Enbrighten app on 2026-12-04.

| Piece | Where |
|---|---|
| Switch entity | `switch.workshop_exhaust_fan` (to confirm once added) |
| Purge script | `script.workshop_vent_purge`, in `homeassistant/packages/workshop_vent.yaml`: on, wait `minutes`, off |
| Who calls it | the workshop repo's `shop vent`, and `shop watch` at a job's start and end |
| When it runs | `projects/k2-plus-mods/rear-exhaust.md` in the workshop repo: off while the chamber is held hot, on for the purge |

## Still to do

- Find how the plug talks (its platform is unknown), add it to Home Assistant and confirm the entity id.
