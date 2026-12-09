# Echo devices in Home Assistant

Home Assistant reaches the Echo devices, and everything else on the Amazon
account that Alexa can play to, through Alexa Media Player.

| | |
|---|---|
| Integration | [Alexa Media Player](https://github.com/alandtse/alexa_media_player), from HA's Marketplace |
| Account | The household Amazon account, region `amazon.com` |
| Entities | One `media_player` per Echo, speaker group and Alexa-connected device, plus sensors (alarms, timers, reminders) and switches (do not disturb, shuffle, repeat) |

It is a cloud integration that works the way the Alexa app does, not an
official Amazon API. Amazon can break it without warning; the fix usually
arrives as an update in the Marketplace.

## Second visit

- **Signed out.** Amazon ends the session from time to time. HA shows a
  repair or a re-authentication card under Settings > Devices & services >
  Alexa Media Player. With the built-in 2FA app key saved, a reconfigure
  signs back in without a code.
- **Unavailable entities are often not Echos.** The account also lists the
  car, headphones, TVs and the thermostat; they are unavailable whenever the
  device is off or away. That is not a fault.
- **Speaking from HA:** `notify.alexa_media_<device>` with
  `data: {type: announce}` or `type: tts`. An announcement plays out loud in
  the room, so test with care. `bridge/announce` wraps this for alerts; its
  targets are in `bridge/announce.json`.
