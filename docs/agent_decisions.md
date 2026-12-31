# Agent decisions

Append-only. Each entry is a call an agent made in pencil: a default it took
under the one-way-door test, with its undo. Written by `agent-decision`; the
heading is the UTC stamp, so `agent_decisions.md#<stamp>` links one entry.

### 20261118t053539z
- Both desk-presence configs use device name desk-presence Undo: a distinct name in desk-presence-esp8266.yaml ([#11](https://github.com/mark-brannan/home-automation/pull/11))

### 20261129t111427z
- Repaired the fixer's misapplied [easy] suggestion in 902174f: restored id(up_s)++ and removed the leftover WiFi.status() line, so uptime counts again Undo: revert the first hunk of the interval lambda in esphome/common/sitting.yaml from 5b6cbfa ([#13](https://github.com/mark-brannan/home-automation/pull/13))

### 20261129t111436z
- Display pins went into a second table under the D1 mini radar table, not as rows of it, since that table's first column is LD2410C pins Undo: merge the four rows into the LD2410C table in docs/desk-presence-bringup.md ([#13](https://github.com/mark-brannan/home-automation/pull/13))

### 20261201t110103z
- Workshop climate sensor goes over Wi-Fi on an ESP32, where a Zigbee sensor was also on the table Dew point is computed on the device, not in Home Assistant The device joins the network in the shared Wi-Fi secret; a differently named workshop access point needs a second entry Undo: delete esphome/workshop-climate.yaml ([#14](https://github.com/mark-brannan/home-automation/pull/14))

### 20261203t022412z
- Workshop device named workshop (friendly name Workshop) Undo: rename back; nothing flashed Said: https://github.com/mark-brannan/home-automation/pull/14#discussion_r4779019752 ([#14](https://github.com/mark-brannan/home-automation/pull/14))

### 20261230t132257z
- laundry-drain: wet after three readings 10 s apart, dry again above 1.5 V Undo: edit the settings in esphome/laundry-drain.yaml ([#31](https://github.com/mark-brannan/home-automation/pull/31))

### 20261231t091604z
- The `announce` job now sets up Python 3.12 to install `coverage`. ([#32](https://github.com/mark-brannan/home-automation/pull/32))

### 20261231t091608z
- All Python outside tests counts, run or not. ([#32](https://github.com/mark-brannan/home-automation/pull/32))

### 20261231t092229z
- Runs on main are no longer cancelled by a newer push, so each keeps its coverage report. ([#32](https://github.com/mark-brannan/home-automation/pull/32))
