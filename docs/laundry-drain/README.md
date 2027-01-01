# Laundry drain: standing-water sensor

The low area outside the basement laundry room has a drain that sometimes
clogs, and water rises there. One ESP8266 watches for standing water outside and
on the laundry floor, and reports to Home Assistant.

Nothing here has been built or tested. Voltages are calculated. Parts may change.

![Everything on the bench](bench.svg)

## What it tells you

| In Home Assistant | On means | Do |
|---|---|---|
| Outside water | water is standing at the drain | clear the drain |
| Outside high water | it has risen to the float | act now |
| Inside water | water is on the laundry floor | act now |
| Outside / inside probe fault | cable broken, or no reading for a minute | check the wiring |
| Door | the door is open | |
| Temperature, humidity | | |

If Home Assistant shows the whole device as unavailable, it is not watching.

## Where each part goes

![Section through the low area and the laundry room](install.svg)

- **Outside probe:** at the lowest point, tips 3.5 mm off the ground. Stand it on
  two stacked quarters (the coins), tie it in place, take the quarters away. One
  quarter gives 1.75 mm.
- **Float:** in the same low area, at the "act now" height, below the point where
  water would come inside.
- **Inside probe:** at the floor's lowest point, set the same way.
- **Board:** indoors. Only the probe cable and the float cable go out.

## Parts

| Part | Amount | Notes |
|---|---|---|
| ESP8266, D1 mini or NodeMCU | 1 | on hand; pin names below are the printed ones |
| ADS1115 or ADS1015 board, inputs A0 to A3 | 1 | on hand, exact chip to be checked |
| Bilge probe | 2 | [build guide](https://github.com/mark-brannan/symphony/blob/main/research/dry-bilge/README.md#the-probe), unchanged |
| 10 kΩ resistor | 6 | 7 with a bare 4-pin DHT |
| 220 kΩ resistor | 2 | |
| 10 nF capacitor | 2 | |
| 10 µF 50 V ceramic capacitor | 4 | |
| Float switch, stem-mounted | 1 | |
| DHT22 or DHT11 | 1 | on hand; a bare 4-pin one also needs 10 kΩ from data to 3V3 |
| Magnetic door switch, closed when the magnet is near | 1 | |
| USB supply, cable, box | 1 | |

The probe already holds its 470 kΩ resistor (R5). For the bench, two rods with a
470 kΩ resistor across them stand in for it.

## Wiring

![Wiring](wiring.svg)

| Pin | GPIO | Goes to |
|---|---|---|
| D0 | 16 | pulse, both probe circuits |
| D1 | 5 | ADS SCL |
| D2 | 4 | ADS SDA |
| D5 | 14 | float; its other wire to ground |
| D6 | 12 | door switch; its other wire to ground |
| D7 | 13 | DHT data |
| 3V3 | | ADS VDD, DHT + |
| GND | | everything |

**Power the ADS from 3V3, not 5 V.** Most ADS boards pull SDA and SCL up to their
own supply, and the ESP8266's pins are 3.3 V.

Why the ADS board: each probe needs an analog input, and the ESP8266 has one.

### Breadboard

Each probe has its own half-size breadboard, with identical parts:

| Part | From | To |
|---|---|---|
| R1, 220 kΩ | h3 | h9 |
| R2, 10 kΩ | g9 | g15 |
| R3, 10 kΩ | d21 | d27 |
| R4, 10 kΩ, across the middle gap | f9 | c9 |
| C1, 10 nF | b9 | b12 |
| C2, 10 µF | h15 | h18 |
| C3, 10 µF | c18 | c21 |
| Black jumpers | a12 and a27 | bottom – rail |
| Probe wire A | j18 | |
| Probe wire B | a18 | |

These wires differ between the two:

| Wire | Outside board | Inside board |
|---|---|---|
| Pulse | D0 to j3 | outside board's f3 to j3 |
| Reading | a9 to ADS A0 | a9 to ADS A1 |

## How it reads

Every 10 seconds D0 goes high for about 15 ms, the board reads both probes, and
D0 goes low again. Three wet readings in a row turn the sensor on.

| Across the tips | Reads | Means |
|---|---|---|
| cable broken | 3.3 V | fault, above 2.9 V |
| nothing | 2.3 V | dry |
| 127 kΩ | 1.2 V | the "wet" line |
| 20 kΩ | 0.5 V | wet |
| tips touched together | 0.3 V | wet |

Once wet, it reads dry again above 1.5 V. The lines are settings at the top of
[laundry-drain.yaml](../../esphome/laundry-drain.yaml); set them from the bench.

## Bench test

1. Build it as pictured and flash `esphome/laundry-drain.yaml`. For an ADS1015,
   set `ads_resolution` to `12_BITS` first; for a DHT11, set `dht_model`.
2. Rods in air: about 2.3 V. One clip off: over 2.9 V, and the fault turns on
   after a minute. Rods touched together: about 0.3 V.
3. Pour water into the outside tub. "Outside water" should turn on when it
   reaches the tips, and "Outside high water" when it lifts the float. If the
   float reads backwards, flip it over on its stem.
4. Put a thin film of water in the inside tub, just over 3.5 mm. "Inside water"
   should turn on.
5. Write down the wet and dry voltages, and set the lines between them.

## Drawings

`python3 docs/laundry-drain/diagrams.py` regenerates all three.
