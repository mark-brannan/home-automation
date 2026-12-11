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

## Home Assistant changes
- Claude has its own HA account; its sops credentials live under `~/secrets/`.
- Bridge tools read decrypted copies in `~/.config/secrets/`.
- Check they exist before asking for a credential; the tools read the file, you never print it.
- When a settings change comes up, offer to do it.
- Installing an integration or add-on, or changing a setting, is toil when
  the user doesn't learn from it or care about the intermediate steps.
- The exception: when the user wants to learn *how* to do something and
  build expertise, walk them through it instead.

## Checks before a PR
- `yamllint --strict .`
- `python3 scripts/verify_encrypted.py`
- For a device YAML: `python3 scripts/stub_esphome_secrets.py && esphome config esphome/<device>.yaml`
  (CI does the same with placeholder secrets).
- Tool versions: `requirements-ci.txt`.

## Device inventory
- Any signal (a scan, a hub, a vendor app) puts a device on the private inventory.
- The inventory lives in the state repo: `state/home-automation/device-inventory.md`.
- Every scan updates it. Rows are never deleted, only given a status from
  the file's own list of status values.
- A device is marked `guest` only when the agent can positively identify it
  as a guest's. If there is ambiguity, treat it as the household's, or ask
  the user to disambiguate.
- It's private only because it names people.
- Vendors, protocols and device kinds, locks and cameras included, are fine to publish.
- `docs/device-ecosystem.md` holds that public view; keep it current.
- Never switch a device to find out what it is. Use read-only evidence and
  ask the user.
