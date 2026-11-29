# Agent decisions

Append-only. Each entry is a call an agent made in pencil: a default it took
under the one-way-door test, with its undo. Written by `agent-decision`; the
heading is the UTC stamp, so `agent_decisions.md#<stamp>` links one entry.

### 20261118t053539z
- Both desk-presence configs use device name desk-presence Undo: a distinct name in desk-presence-esp8266.yaml ([#11](https://github.com/mark-brannan/home-automation/pull/11))

### 20261129t111427z
- Repaired the fixer's misapplied [easy] suggestion in 902174f: restored id(up_s)++ and removed the leftover WiFi.status() line, so uptime counts again Undo: revert the first hunk of the interval lambda in esphome/common/sitting.yaml from 5b6cbfa ([#13](https://github.com/mark-brannan/home-automation/pull/13))
