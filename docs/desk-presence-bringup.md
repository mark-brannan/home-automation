# Desk presence: bring-up

An ESP32 or ESP8266 and an HLK-LD2410C mmWave radar under the desk report whether someone is in the chair. Config: `esphome/desk-presence.yaml` (ESP32) or `esphome/desk-presence-esp8266.yaml` (ESP8266, Wemos D1 mini); both share the radar entities in `esphome/common/ld2410.yaml`. Flash one of them; they use the same device name. The device works alone (ESPHome native API plus a web page) and Home Assistant can adopt it later without a reflash.

## Parts (prices are guesses)

| Part | Guess |
|---|---|
| ESP32 dev board (ESP32-WROOM, 30 or 38 pin), or an ESP8266 D1 mini | $8 |
| HLK-LD2410C module | $5 |
| LD2410 breakout board, or a 1.27 mm to 2.54 mm cable | $3 |
| Dupont jumper wires, micro-USB or USB-C cable, 5 V supply | $5 |
| Mounting tape or a small box | $2 |

The LD2410C's header is 1.27 mm pitch, not the 2.54 mm of a breadboard. Buy the breakout or a 1.27 to 2.54 mm cable, or you cannot plug it into jumper wires.

## Wiring

Soldering guides for the D1 mini build (colours, cut lengths, pads as the boards lie in the box)
live with the hardware in the workshop repo: [power](https://github.com/mark-brannan/workshop/blob/main/projects/desk-presence-sensor/wiring/power.svg),
[signals](https://github.com/mark-brannan/workshop/blob/main/projects/desk-presence-sensor/wiring/signals.svg), and the wire table in its [README](https://github.com/mark-brannan/workshop/blob/main/projects/desk-presence-sensor/README.md).

| LD2410C | ESP32 |
|---|---|
| 5V | 5V (VIN) |
| GND | GND |
| TX | GPIO16 (UART2 RX) |
| RX | GPIO17 (UART2 TX) |

On an ESP8266 (D1 mini):

| LD2410C | D1 mini |
|---|---|
| 5V | 5V |
| GND | GND |
| TX | D7 / GPIO13 (UART0 RX, swapped) |
| RX | D8 / GPIO15 (UART0 TX, swapped) |

The ESP8266 config also drives two displays:

| Display | D1 mini |
|---|---|
| TM1637 CLK | D5 / GPIO14 |
| TM1637 DIO | D6 / GPIO12 |
| OLED SDA | D2 / GPIO4 |
| OLED SCL | D1 / GPIO5 |

USB serial carries no logs on this board (the radar has UART0); read them over the API with `esphome logs`. With the radar on D8, USB flashing fails ("No serial data received"): unplug the D8 wire to flash over USB, or flash over the air. GPIO15 must be low at boot; if the board will not boot with the radar attached, suspect that pin. The page shows **Free Heap**; watch it to judge whether the web page is worth its RAM.

TX and RX cross. The module takes 5 V power and its serial lines are 3.3 V. Mount it under the desk aimed at the seat, about 1 m away, with nothing moving in its view (a fan, a curtain).

## Secrets and flashing

Secrets live encrypted in `esphome/secrets.sops.yaml` (placeholders for wifi and OTA; a real random API key). Edit with `sops esphome/secrets.sops.yaml` (needs your age key where sops finds it) and fill in the real wifi values.

```bash
sops -d esphome/secrets.sops.yaml > esphome/secrets.yaml   # gitignored
pipx install esphome
esphome run esphome/desk-presence.yaml     # first flash over USB (or desk-presence-esp8266.yaml)
rm esphome/secrets.yaml                    # when done
```

Later flashes go over the air, so the D8 wire stays put: `esphome upload esphome/desk-presence-esp8266.yaml --device <its IP>`. Use the IP; WSL2 does not resolve `.local`, so reserve one in the router's DHCP. Over the air needs the board on Wi-Fi, so the USB flash must carry the real Wi-Fi secrets. Quick look: http://desk-presence.local/ (plain HTTP on the LAN; log in as `admin` with `web_password` from the decrypted secrets).

## Tuning (no reflash)

Every setting is an entity on the web page, and later in Home Assistant.

1. Set **Distance Resolution** to `0.2m`. Gates are then 0.2 m wide (gate 5 ends at 1.2 m); at the default 0.75 m, gates are too coarse for a 1 m range.
2. Set **Max Move Distance Gate** and **Max Still Distance Gate** to `5` (the minimum allowed is 2). Anything beyond the seat is ignored.
3. Watch **Moving Energy**, **Still Energy** and **Detection Distance** while seated, then while away. Switch on **Engineering Mode** for per-gate energies.
4. Set each gate's **Move Threshold** and **Still Threshold** (0 to 100) just under the seated energy and above the empty-chair noise. Raise thresholds to cut false presence; lower them if a still sitter drops out.
5. **Timeout** is how many seconds presence stays on after the radar loses the target. Keep it short (the default is 5 s), since the stay-on time you measure below includes it.

The HLKRadarTool phone app (iOS and Android) can tune the same parameters over Bluetooth and shows live gate energies. The app and ESPHome write the same settings, so change one at a time. Bluetooth on the module is on by default.

## Test protocol

Write down the numbers.

1. **Sit still, 10 min.** Read, type little, do not move. Presence must stay on the whole time. Any drop means the still thresholds are too high or the range too short.
2. **Leave and time it.** Stand up and walk out of view; start a stopwatch. Record seconds until **Presence** goes off. Repeat 5 times.
3. **Stand next to the desk, not sitting,** for 2 min. Presence should stay off. If it goes on, lower the max gate or raise thresholds.

The measured "stays present after leaving" time decides whether a seat pressure sensor is added. If presence lingers too long after leaving (and tuning cannot fix it), the sitting-end time will be wrong by that much, and a pressure sensor is the fix. If it clears within a few seconds, skip the extra hardware.
