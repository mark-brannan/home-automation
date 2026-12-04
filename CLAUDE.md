# Working conventions: home-automation

ESPHome device configs, Home Assistant config and the bridge scripts for the
home and the desk. Layout is in [README.md](README.md).

## Secrets
- Plaintext `secrets.yaml` is gitignored and never committed; only
  `esphome/secrets.sops.yaml` (sops, age) is. Decrypt locally to build.
- Never print a decrypted value, paste one into an issue, a PR or a commit
  message, or commit a device's API key or WiFi password.
- `scripts/verify_encrypted.py` (pre-commit and CI) fails on a tracked
  `secrets.yaml` or a `*.sops.*` file that is not really encrypted.

## Checks before a PR
- `yamllint --strict .`
- `python3 scripts/verify_encrypted.py`
- For a device YAML: `python3 scripts/stub_esphome_secrets.py && esphome config esphome/<device>.yaml`
  (CI does the same with placeholder secrets).
- Tool versions: `requirements-ci.txt`.

## Device inventory
- Every device seen through any signal (LAN sweep, MAC prefix, a protocol
  broadcast, a Bluetooth, Zigbee or Z-Wave scan, HA, SmartThings, Alexa, a
  vendor app) goes on the private inventory in the state repo:
  `state/home-automation/device-inventory.md`. Every scan updates it.
  Rows are never deleted, only given a status.
- It's private because it names people and shows which locks and cameras
  are down. Vendors, protocols and device kinds are fine to publish:
  `docs/device-ecosystem.md` holds that view; keep it current.
- Never switch a device to find out what it is. Use read-only evidence and
  ask Solace.
