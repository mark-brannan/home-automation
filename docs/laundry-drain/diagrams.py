# -*- coding: utf-8 -*-
"""Generates the laundry drain drawings (SVG): bench, wiring, install.

Run from anywhere: python3 docs/laundry-drain/diagrams.py
The drawing helpers and the breadboard layout come from symphony's
research/dry-bilge/bench-pictures.py. Breadboard holes are named as printed
on the board: column 1-30, row a-j.
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
INK, MUTE = "#202124", "#5f6368"
RED, BLACK, BLUE, YELLOW, GREEN, ORANGE, WHITE = (
    "#d32f2f", "#2b2b2b", "#1e66d0", "#e0b000", "#2e8b57", "#ef7d1a", "#b9bec5")
VIOLET = "#7a3fa0"
FONT = "font-family='DejaVu Sans, Helvetica, Arial, sans-serif'"
P = 18  # px between breadboard holes

DEFS = """<defs>
<linearGradient id='steel' x1='0' x2='1'><stop offset='0' stop-color='#7d858e'/><stop offset='.45' stop-color='#eef1f4'/><stop offset='1' stop-color='#6f7780'/></linearGradient>
<linearGradient id='motor' x1='0' x2='0' y1='0' y2='1'><stop offset='0' stop-color='#6b7078'/><stop offset='.3' stop-color='#b9bfc7'/><stop offset='1' stop-color='#3f444b'/></linearGradient>
<linearGradient id='dark' x1='0' x2='0' y1='0' y2='1'><stop offset='0' stop-color='#4a4f57'/><stop offset='1' stop-color='#26292e'/></linearGradient>
<linearGradient id='water' x1='0' x2='0' y1='0' y2='1'><stop offset='0' stop-color='#a9d5f0'/><stop offset='1' stop-color='#6fb1dc'/></linearGradient>
<filter id='sh' x='-10%' y='-10%' width='125%' height='130%'><feDropShadow dx='3' dy='5' stdDeviation='4' flood-opacity='.3'/></filter>
</defs>"""


def rect(x, y, w, h, fill, stroke="none", sw=1.5, rx=0, extra=""):
    return ("<rect x='%.1f' y='%.1f' width='%.1f' height='%.1f' fill='%s' stroke='%s' "
            "stroke-width='%g' rx='%g' %s/>" % (x, y, w, h, fill, stroke, sw, rx, extra))


def circ(x, y, r, fill, stroke="none", sw=1.5):
    return ("<circle cx='%.1f' cy='%.1f' r='%g' fill='%s' stroke='%s' stroke-width='%g'/>"
            % (x, y, r, fill, stroke, sw))


def txt(x, y, s, size=14, anchor="start", fill=INK, weight="normal"):
    out = []
    for i, part in enumerate(s.split("\n")):
        part = part.replace("&", "&amp;").replace("<", "&lt;")
        out.append("<text x='%.1f' y='%.1f' font-size='%g' text-anchor='%s' fill='%s' "
                   "font-weight='%s' %s>%s</text>"
                   % (x, y + i * size * 1.3, size, anchor, fill, weight, FONT, part))
    return "".join(out)


def path(d, color, w, extra=""):
    return ("<path d='%s' fill='none' stroke='%s' stroke-width='%g' stroke-linecap='round' "
            "stroke-linejoin='round' %s/>" % (d, color, w, extra))


def wire(pts, color, w=5):
    """Insulated wire through the points, with rounded corners."""
    d = "M%.1f,%.1f" % pts[0]
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        a = max(((x1 - x0) ** 2 + (y1 - y0) ** 2) ** .5, 1)
        b = max(((x2 - x1) ** 2 + (y2 - y1) ** 2) ** .5, 1)
        r = min(16, a / 2, b / 2)
        d += " L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (
            x1 + (x0 - x1) * r / a, y1 + (y0 - y1) * r / a, x1, y1,
            x1 + (x2 - x1) * r / b, y1 + (y2 - y1) * r / b)
    d += " L%.1f,%.1f" % pts[-1]
    return (path(d, "#00000055", w + 2.5) + path(d, color, w)
            + path(d, "#ffffff", w * .22, "opacity='.45'"))


def label(x, y, n, title, sub="", size=15):
    """Numbered callout."""
    return (circ(x, y - 5, 13, "#1a56c4") + txt(x, y, str(n), 14, "middle", "#ffffff", "bold")
            + txt(x + 21, y, title, size, weight="bold") + (txt(x + 21, y + 19, sub, 13, fill=MUTE) if sub else ""))


def save(name, w, h, body):
    with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
        f.write("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 %d %d' width='%d' height='%d'>"
                "%s<rect width='100%%' height='100%%' fill='#f6f3ee'/>%s</svg>\n"
                % (w, h, w, h, DEFS, "".join(body)))


# ---- the breadboard and what is plugged into it ----------------------------

class Breadboard:
    """Half-size (400-point) breadboard, column 1 at the left, row j at the top."""

    def __init__(self, x, y):
        self.x, self.y = x, y

    def at(self, name):
        """'g9' is a hole; '-t9' and '-b9' are the top and bottom blue rails."""
        if name[0] in "+-":
            col = int(name[2:])
            dy = {"+t": 16, "-t": 34, "+b": 308, "-b": 326}[name[:2]]
        else:
            col, dy = int(name[1:]), {"j": 70, "i": 88, "h": 106, "g": 124, "f": 142,
                                      "e": 196, "d": 214, "c": 232, "b": 250, "a": 268}[name[0]]
        return self.x + 38 + (col - 1) * P, self.y + dy

    def draw(self):
        x, y, w = self.x, self.y, 38 * 2 + 29 * P
        o = [rect(x, y, w, 342, "#fbfaf6", "#c9c5ba", 1.5, 6, "filter='url(#sh)'"),
             rect(x + 8, y + 160, w - 16, 18, "#dedad0", rx=3)]
        for rail, col in (("+t", RED), ("-t", BLUE), ("+b", RED), ("-b", BLUE)):
            yy = self.at(rail + "1")[1] + (-8 if rail[0] == "+" else 8)
            o.append(path("M%g,%g H%g" % (x + 28, yy, x + w - 28), col, 1.5))
            o.append(txt(x + 14, self.at(rail + "1")[1] + 5, rail[0].replace("-", "–"), 15, "middle", col, "bold"))
        for c in range(1, 31):
            for r in ("+t", "-t", "+b", "-b", "j", "i", "h", "g", "f", "e", "d", "c", "b", "a"):
                hx, hy = self.at("%s%d" % (r, c))
                o.append(rect(hx - 3, hy - 3, 6, 6, "#4d4a44", rx=1))
            if c == 1 or c % 3 == 0:
                o.append(txt(self.at("j%d" % c)[0], y + 56, str(c), 10, "middle", MUTE))
                o.append(txt(self.at("a%d" % c)[0], y + 288, str(c), 10, "middle", MUTE))
        for r in "abcdefghij":
            o.append(txt(x + 18, self.at(r + "1")[1] + 4, r, 11, "middle", MUTE))
        return "".join(o)

    def resistor(self, a, b, bands, text, tx, ty, anchor="middle"):
        (x0, y0), (x1, y1) = self.at(a), self.at(b)
        halo = txt(tx, ty, text, 13, anchor, "#fbfaf6", "bold").replace(
            "<text ", "<text stroke='#fbfaf6' stroke-width='6' stroke-linejoin='round' ")
        return resistor(x0, y0, x1, y1, bands) + halo + txt(tx, ty, text, 13, anchor, weight="bold")

    def cap(self, a, b, text, fill="#d9a441", up=20):
        (x0, y0), (x1, y1) = self.at(a), self.at(b)
        cx, cy = (x0 + x1) / 2, y0 - up
        return (path("M%g,%g L%g,%g M%g,%g L%g,%g" % (x0, y0, cx - 6, cy, x1, y1, cx + 6, cy), "#8a9097", 2.5)
                + "<ellipse cx='%g' cy='%g' rx='15' ry='11' fill='%s' stroke='#8a6420' stroke-width='1.2'/>" % (cx, cy, fill)
                + txt(cx, cy + 4, text, 11, "middle", "#3b2a08", "bold"))

    def plug(self, name, color):
        x, y = self.at(name)
        return rect(x - 5, y - 5, 10, 10, color, "#00000066", 1, 2)


BANDS = {"10k": ("#6b3e1f", "#111111", "#ee7a1a"), "220k": ("#cc2b2b", "#cc2b2b", "#e8c41c"),
         "470k": ("#e8c41c", "#7a3fa0", "#e8c41c")}


def resistor(x0, y0, x1, y1, bands):
    dx, dy = x1 - x0, y1 - y0
    n = (dx * dx + dy * dy) ** .5
    ang = math.degrees(math.atan2(dy, dx))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    o = ["<g transform='translate(%.1f %.1f) rotate(%.1f)'>" % (cx, cy, ang),
         path("M%.1f,0 H%.1f" % (-n / 2, n / 2), "#8a9097", 2.5),
         rect(-25, -7, 50, 14, "#e3c99a", "#9a7f4c", 1.2, 6)]
    for bx, col in zip((-17, -8, 1, 14), BANDS[bands] + ("#c9a227",)):
        o.append(rect(bx - 2, -7, 4.5, 14, col))
    return "".join(o) + "</g>"


def probe_circuit(bb):
    """R1-R4 and C1-C3; the bilge probe's bench layout, hole for hole."""
    o = [bb.resistor("h3", "h9", "220k", "R1 220 kΩ", bb.at("h6")[0], bb.at("h6")[1] - 12),
         bb.resistor("g9", "g15", "10k", "R2 10 kΩ", bb.at("g12")[0], bb.at("g12")[1] + 22),
         bb.cap("h15", "h18", "C2"),
         bb.resistor("f9", "c9", "10k", "R4 10 kΩ", bb.at("f8")[0] - 4, bb.at("e8")[1] + 5, "end"),
         bb.cap("b9", "b12", "C1", "#e58f4d", 22),
         bb.cap("c18", "c21", "C3"),
         bb.resistor("d21", "d27", "10k", "R3 10 kΩ", bb.at("d24")[0], bb.at("d24")[1] - 12)]
    for a, b in (("a12", "-b12"), ("a27", "-b27")):
        o += [wire([bb.at(a), bb.at(b)], BLACK, 4), bb.plug(a, BLACK), bb.plug(b, BLACK)]
    return "".join(o)


# ---- things on the bench ---------------------------------------------------

def d1_mini(x, y, pins, w=150, step=34):
    """Wemos D1 mini; returns its drawing and where each named pin is."""
    h = 120 + step * len(pins)
    o = [rect(x, y, w, h, "#1f4e79", "#0f2a44", 1, 7, "filter='url(#sh)'"),
         rect(x + 22, y + 10, 92, 72, "#c4c9cf", "#8b9198", 1.2, 3),
         txt(x + 68, y + 44, "ESP8266", 15, "middle", "#30343a", "bold"),
         txt(x + 68, y + 62, "D1 mini", 12, "middle", "#30343a"),
         rect(x + w / 2 - 19, y + h - 20, 38, 28, "url(#steel)", "#666666", 1, 3)]
    where = {}
    for i, p in enumerate(pins):
        yy = y + 104 + i * step
        o += [rect(x + w - 17, yy - 6, 12, 12, "#d9b44a", "#7a6320", 1, 2),
              txt(x + w - 24, yy + 5, p, 13, "end", "#ffffff", "bold")]
        where[p] = (x + w - 11, yy)
    return "".join(o), where, (x + w / 2, y + h + 8)


def ads_board(x, y):
    """ADS1115 or ADS1015 breakout, header along the top edge."""
    names = ("VDD", "GND", "SCL", "SDA", "ADDR", "ALRT", "A0", "A1", "A2", "A3")
    o = [rect(x, y, 214, 92, "#5b2a86", "#34154f", 1.5, 6, "filter='url(#sh)'"),
         rect(x + 90, y + 44, 34, 24, "#17191c", rx=2),
         txt(x + 107, y + 84, "ADS1115 / ADS1015", 11, "middle", "#ffffff", "bold")]
    where = {}
    for i, n in enumerate(names):
        px = x + 17 + i * 20
        o += [circ(px, y + 12, 5, "#d9b44a", "#7a6320"),
              txt(px, y + 32, n, 6.5, "middle", "#ffffff", "bold")]
        where[n] = (px, y + 12)
    return "".join(o), where


def dht(x, y):
    """DHT22 module, three pins on the right."""
    o = [rect(x, y, 120, 92, "#26292e", "#111111", 1, 5, "filter='url(#sh)'"),
         rect(x + 8, y + 8, 66, 76, "#f7f8f9", "#a9b0b7", 1.2, 4)]
    for r in range(5):
        for c in range(4):
            o.append(rect(x + 15 + c * 14, y + 16 + r * 13, 9, 6, "#6b727a", rx=1))
    where = {}
    for i, n in enumerate(("+", "OUT", "–")):
        py = y + 20 + i * 26
        o += [circ(x + 110, py, 5, "#d9b44a", "#7a6320"),
              txt(x + 101, py + 4, n, 10, "end", "#ffffff", "bold")]
        where[n] = (x + 110, py)
    return "".join(o), where


def door_switch(x, y):
    """Reed switch and its magnet, two leads out of the switch's right end."""
    o = [rect(x, y, 110, 28, "#fafafa", "#9aa0a6", 1.5, 6, "filter='url(#sh)'"),
         txt(x + 50, y + 19, "switch", 12, "middle"),
         rect(x, y - 38, 110, 28, "#fafafa", "#9aa0a6", 1.5, 6, "filter='url(#sh)'"),
         txt(x + 55, y - 19, "magnet", 12, "middle")]
    return "".join(o), (x + 106, y + 8), (x + 106, y + 21)


def basin(x, y, w, h, level, rods_x, tip_up):
    """See-through tub with two rods, tips `tip_up` px off the floor. Returns back, front, rod grip points."""
    fl = y + h - 7
    back = rect(x, y, w, h, "#ffffff", "#9fb0bb", 2.5, 12, "opacity='.75'")
    rods, tops = "", []
    for rx in (rods_x, rods_x + 30):
        rods += rect(rx - 3, fl - 128, 6, 128 - tip_up, "url(#steel)", "#5f6770", .8, 1)
        rods += rect(rx - 5, fl - 100, 10, 100 - tip_up - 16, "#2f6fb5", "#1d4a7c", .8, 2)
        tops.append((rx, fl - 118))
    water = (rect(x + 5, fl - level, w - 10, level + 2, "url(#water)", rx=5, extra="opacity='.6'"))
    return back + rods, water, tops


def float_switch(x, top, stop, floor):
    """Stem-mounted float on a stand: `stop` is the float's resting height."""
    o = [rect(x - 34, top, 68, 10, "#8d949d", "#555b63", 1, 2),
         path("M%g,%g V%g h34" % (x - 30, top + 6, floor), "#8d949d", 6),
         rect(x - 4, top + 8, 8, stop - top + 16, "#e4e7ea", "#7c828a", 1, 2),
         rect(x - 20, stop - 26, 40, 26, "#f4f4f2", "#7c828a", 1.5, 7),
         rect(x - 9, stop + 16, 18, 6, "#7c828a", rx=2)]
    return "".join(o)


def clip(x, y, color, side):
    """Alligator clip gripping a rod at (x, y), lead leaving to side -1 or 1; returns drawing and lead end."""
    s = side
    return ("<path d='M%g,%g l%g,-6 l%g,-5 v22 l%g,-5 Z' fill='url(#steel)' stroke='#555b63'/>"
            % (x - s * 5, y, s * 22, s * 14, -s * 14) + rect(min(x + s * 30, x + s * 74), y - 8, 44, 16, color, "#00000066", 1, 5)), (x + s * 72, y)


def r5(ax, bx, y):
    return (path("M%g,%g V%g M%g,%g V%g" % (ax, y, y - 34, bx, y, y - 34), "#8a9097", 2.5)
            + resistor(ax - 20, y - 34, bx + 20, y - 34, "470k"))


# ---- the pictures ----------------------------------------------------------

def bench():
    b = [txt(40, 48, "Laundry drain: everything on the bench", 28, weight="bold"),
         txt(40, 76, "Runs from USB. Each probe gets its own breadboard, laid out hole for hole like the "
             "bilge probe's bench test.", 15, fill=MUTE)]
    es, pin, us = d1_mini(50, 420, ["D7", "D5", "D0", "3V3", "GND", "D2", "D1", "D6"])
    ad, ap = ads_board(378, 630)
    dh, dp = dht(50, 166)
    dr, d1, d2 = door_switch(50, 920)
    one, two = Breadboard(640, 180), Breadboard(640, 690)
    ob, of, otops = basin(1370, 210, 330, 230, 54, 1592, 5)
    ib, if_, itops = basin(1370, 740, 330, 210, 8, 1592, 5)
    fx, ffl = 1450, 433
    b += [ob, float_switch(fx, 250, 344, ffl), of, ib, if_, es, ad, dh, dr,
          one.draw(), probe_circuit(one), two.draw(), probe_circuit(two)]

    def run(bb, hole, pts, color, w=5):
        return wire(pts + [bb.at(hole)], color, w) + bb.plug(hole, color)

    # power: 3V3 and GND to the first board's lower rails, then to every other rail
    b += [run(one, "+b1", [pin["3V3"], (290, pin["3V3"][1]), (290, one.at("+b1")[1])], RED),
          run(one, "-b1", [pin["GND"], (308, pin["GND"][1]), (308, one.at("-b1")[1])], BLACK)]
    for c, n, x in ((RED, "+", 1252), (BLACK, "-", 1264)):
        t, u = one.at(n + "t30"), one.at(n + "b30")
        b += [wire([t, (x, t[1]), (x, u[1]), u], c, 4), one.plug(n + "t30", c), one.plug(n + "b30", c)]
    u, v = one.at("-b29"), two.at("-b30")
    b += [wire([u, (u[0], 540), (1276, 540), (1276, v[1]), v], BLACK, 4), one.plug("-b29", BLACK), two.plug("-b30", BLACK)]
    # ADS board
    v, g = one.at("+b3"), one.at("-b4")
    b += [wire([ap["VDD"], (ap["VDD"][0], 546), (v[0], 546), v], RED, 4), one.plug("+b3", RED),
          wire([ap["GND"], (ap["GND"][0], 558), (g[0], 558), g], BLACK, 4), one.plug("-b4", BLACK),
          wire([pin["D2"], (330, pin["D2"][1]), (330, 600), (ap["SDA"][0], 600), ap["SDA"]], BLUE, 4),
          wire([pin["D1"], (346, pin["D1"][1]), (346, 614), (ap["SCL"][0], 614), ap["SCL"]], WHITE, 4),
          run(one, "a9", [ap["A0"], (ap["A0"][0], 574), (one.at("a9")[0], 574)], GREEN),
          run(two, "a9", [ap["A1"], (ap["A1"][0], 592), (604, 592), (604, 1054), (two.at("a9")[0], 1054)], GREEN)]
    # pulse: D0 to the first board, carried on to the second
    j, k, m = one.at("j3"), one.at("f3"), two.at("j3")
    b += [run(one, "j3", [pin["D0"], (270, pin["D0"][1]), (270, 150), (j[0], 150)], YELLOW),
          wire([k, (622, k[1]), (622, 668), (m[0], 668), m], YELLOW), one.plug("f3", YELLOW), two.plug("j3", YELLOW)]
    # DHT and door
    b += [run(one, "+t1", [dp["+"], (200, dp["+"][1]), (200, one.at("+t1")[1])], RED, 4),
          wire([dp["OUT"], (232, dp["OUT"][1]), (232, pin["D7"][1]), pin["D7"]], WHITE, 4),
          run(one, "-t1", [dp["–"], (210, dp["–"][1]), (210, one.at("-t1")[1])], BLACK, 4),
          wire([pin["D6"], (232, pin["D6"][1]), (232, d1[1]), d1], ORANGE),
          run(two, "-b1", [d2, (250, d2[1]), (250, two.at("-b1")[1])], BLACK)]
    # float
    t = one.at("-t28")
    b += [wire([pin["D5"], (250, pin["D5"][1]), (250, 118), (fx + 6, 118), (fx + 6, 252)], VIOLET),
          wire([t, (t[0], 136), (fx - 8, 136), (fx - 8, 252)], BLACK, 4), one.plug("-t28", BLACK)]
    # probe leads
    for bb, tops, hi, lo in ((one, otops, 154, 548), (two, itops, 668, 1054)):
        (ax, ay), (bx, by) = tops
        ca, ea = clip(ax, ay, RED, -1)
        cb, eb = clip(bx, by + 24, BLACK, 1)
        j18, a18 = bb.at("j18"), bb.at("a18")
        b += [ca, cb, r5(ax, bx, ay - 8),
              wire([j18, (j18[0], hi), (1500, hi), (1500, ea[1]), ea], RED), bb.plug("j18", RED),
              wire([a18, (a18[0], lo), (1735, lo), (1735, eb[1]), eb], BLACK), bb.plug("a18", BLACK),
              txt(bx + 32, ay - 38, "R5", 13, weight="bold")]
    b += [wire([us, (us[0], us[1] + 20), (24, us[1] + 20)], "#3b3f46", 7), txt(24, us[1] + 48, "USB power", 13, fill=MUTE)]
    b += [label(1370, 474, 1, "Outside: probe low, float higher", "the float's height is the \"act now\" level"),
          label(1370, 986, 2, "Inside: a thin film is enough", ""),
          label(1330, 90, 3, "Float: D5 and ground", ""),
          label(745, 173, 4, "Outside probe's circuit", ""),
          label(1000, 636, 5, "Inside probe's circuit", ""),
          label(378, 756, 6, "ADS board", "reads both probes"),
          label(50, 150, 7, "DHT", ""),
          label(50, 990, 8, "Door switch", "")]
    save("bench.svg", 1770, 1090, b)


def schematic():
    """The same connections as a schematic, one probe circuit drawn per probe."""
    b = [txt(40, 46, "Wiring", 26, weight="bold"),
         txt(40, 72, "Both probe circuits are the same. Every ground is one shared ground.", 15, fill=MUTE)]

    def box(x, y, w, h, name, fill="#e8f0fe"):
        return rect(x, y, w, h, fill, INK, 2, 6) + txt(x + w / 2, y + 26, name, 16, "middle", weight="bold")

    def ln(pts, c=INK, w=2.5):
        return path("M" + " L".join("%g,%g" % p for p in pts), c, w)

    def res(x, y, n, vert=False):
        if vert:
            return rect(x - 11, y - 28, 22, 56, "#ffffff", INK, 2) + txt(x + 18, y + 5, n, 13, weight="bold")
        return rect(x - 30, y - 11, 60, 22, "#ffffff", INK, 2) + txt(x, y - 18, n, 13, "middle", weight="bold")

    def cap(x, y, n, vert=False):
        if vert:
            return (rect(x - 10, y - 4, 20, 8, "#f6f3ee") + ln([(x - 15, y - 4), (x + 15, y - 4)], INK, 3)
                    + ln([(x - 15, y + 4), (x + 15, y + 4)], INK, 3) + txt(x + 22, y + 5, n, 13, weight="bold"))
        return (rect(x - 4, y - 10, 8, 20, "#f6f3ee") + ln([(x - 4, y - 15), (x - 4, y + 15)], INK, 3)
                + ln([(x + 4, y - 15), (x + 4, y + 15)], INK, 3) + txt(x, y - 24, n, 13, "middle", weight="bold"))

    def gnd(x, y):
        return ln([(x, y), (x, y + 12)]) + "".join(
            ln([(x - d, y + 12 + i * 6), (x + d, y + 12 + i * 6)]) for i, d in enumerate((14, 9, 4)))

    b += [box(60, 110, 180, 560, "ESP8266"), box(400, 380, 130, 190, "ADS1115")]
    py = {"D0": 200, "D2": 440, "D1": 480, "3V3": 520, "GND": 560, "D5": 600, "D6": 625, "D7": 650}
    for n, y in py.items():
        b.append(txt(228, y + 5, n, 14, "end", weight="bold"))
    for n, y in (("SDA", 440), ("SCL", 480), ("VDD", 520), ("GND", 560)):
        b += [txt(410, y + 5, n, 13), ln([(240, y), (400, y)], BLUE if y < 500 else (RED if y == 520 else BLACK))]
    b += [gnd(320, 560), txt(520, 445, "A0", 13, "end"), txt(520, 525, "A1", 13, "end")]
    # two probe circuits; the pulse line feeds both
    for y, a_y, vx, where in ((200, 440, 580, "Outside"), (640, 520, 580, "Inside")):
        xn = 780
        b += [ln([(640, y), (xn, y)], YELLOW), res(700, y, "R1 220 kΩ"),
              ln([(xn, y), (1210, y)], RED), res(870, y, "R2 10 kΩ"), cap(1000, y, "C2 10 µF"),
              ln([(xn, y), (xn, y + 80), (vx, y + 80), (vx, a_y), (530, a_y)], GREEN), res(690, y + 80, "R4 10 kΩ"),
              circ(xn, y, 5, INK), circ(620, y + 80, 5, INK),
              ln([(620, y + 80), (620, y + 150)]), cap(620, y + 120, "C1 10 nF", True), gnd(620, y + 150),
              ln([(780, y + 150), (1130, y + 150), (1130, y + 130), (1210, y + 130)], BLACK),
              gnd(780, y + 150), res(870, y + 150, "R3 10 kΩ"), cap(1000, y + 150, "C3 10 µF"),
              circ(1155, y, 5, INK), circ(1155, y + 130, 5, INK), ln([(1155, y), (1155, y + 130)]),
              res(1155, y + 65, "R5 470 kΩ", True),
              rect(1210, y - 6, 60, 12, "url(#steel)", INK, 1), rect(1210, y + 124, 60, 12, "url(#steel)", INK, 1),
              rect(1252, y - 26, 46, 182, "url(#water)", rx=10, extra="opacity='.6'"),
              txt(1312, y + 60, where + " probe\nR5 is in\nthe probe", 14, weight="bold")]
    b += [ln([(240, 200), (640, 200)], YELLOW), ln([(560, 200), (560, 640), (640, 640)], YELLOW), circ(560, 200, 5, INK),
          txt(262, 190, "10 ms pulse", 13, fill=MUTE)]
    # switches and DHT
    for n, y, c, t, dx in (("D5", 600, VIOLET, "float", 292), ("D6", 625, ORANGE, "door switch", 276)):
        b.append(ln([(240, y), (dx, y), (dx, 730 if n == "D6" else 780)], c))
    for y, t in ((730, "door switch"), (780, "float switch")):
        x0 = 276 if y == 730 else 292
        b += [ln([(x0, y), (330, y)], ORANGE if y == 730 else VIOLET), circ(334, y, 4, "#ffffff", INK, 2),
              ln([(336, y - 3), (366, y - 16)], INK, 3), circ(370, y, 4, "#ffffff", INK, 2),
              ln([(374, y), (400, y)]), gnd(400, y), txt(425, y + 5, t, 14)]
    b += [ln([(240, 650), (260, 650), (260, 840), (330, 840)], "#7d858e"), rect(330, 815, 90, 50, "#ffffff", INK, 2, 4),
          txt(375, 845, "DHT", 14, "middle", weight="bold"), txt(436, 845, "also to 3V3 and ground", 14)]
    save("wiring.svg", 1440, 890, b)


def install():
    """Section through the low area, the wall and the laundry room."""
    g, f = 520, 560   # low area outside; laundry floor
    b = [txt(40, 46, "Where each part goes", 26, weight="bold"),
         txt(40, 72, "Not to scale.", 15, fill=MUTE),
         "<path d='M0,300 H190 L250,%d H330 V600 H410 V%d H640 V660 H0 Z' fill='#cbb58c' stroke='#8a7650' stroke-width='2'/>" % (g, g),
         "<path d='M640,150 H700 V660 H640 Z' fill='#b9bdc2' stroke='#7c828a' stroke-width='2'/>",
         rect(700, f, 660, 100, "#c9ccd0", "#7c828a", 2),
         "<path d='M239,480 H640 V%d H250 Z' fill='url(#water)' opacity='.75'/>" % g,
         rect(332, g, 76, 80, "url(#water)", extra="opacity='.75'")]
    b += [rect(326, g - 4, 88, 8, "#4a4f57", rx=2)]
    b += [rect(334 + i * 14, g - 4, 6, 8, "#cbd0d6") for i in range(6)]

    def probe(x, floor):
        return (rect(x - 10, floor - 150, 20, 118, "#2f6fb5", "#1d4a7c", 1.5, 3)
                + "".join(rect(x + d - 2, floor - 32, 4, 29, "url(#steel)", "#5f6770", .8) for d in (-5, 5)))
    b += [probe(470, g), path("M480,410 H640 M480,440 H640", "#7c828a", 5),
          rect(566, 380, 68, 9, "#8d949d", "#555b63", 1, 2), rect(586, 386, 8, 62, "#e4e7ea", "#7c828a", 1),
          rect(570, 416, 40, 24, "#f4f4f2", "#7c828a", 1.5, 7), rect(581, 444, 18, 5, "#7c828a"),
          probe(770, f)]
    # cables through the wall to the box
    b += [wire([(470, 370), (470, 250), (980, 250)], "#4a4d52"), wire([(590, 380), (590, 268), (980, 268)], VIOLET),
          wire([(770, 410), (770, 286), (980, 286)], "#4a4d52"),
          rect(980, 215, 180, 110, "#e9ecef", "#6d737b", 2, 8, "filter='url(#sh)'"),
          rect(1000, 240, 60, 44, "#1f4e79", rx=3), rect(1076, 240, 60, 44, "#5b2a86", rx=3),
          txt(1070, 308, "ESP8266 + ADS", 13, "middle", weight="bold"),
          rect(1200, 262, 46, 58, "#f7f8f9", "#a9b0b7", 1.5, 4), wire([(1160, 290), (1200, 290)], WHITE, 4),
          rect(1270, 330, 76, f - 330, "#a87c4f", "#6e4d2c", 2), circ(1282, 450, 5, "#e0c060"),
          rect(1256, 338, 12, 34, "#fafafa", "#6d737b", 1.5, 2), rect(1273, 338, 12, 34, "#fafafa", "#6d737b", 1.5, 2),
          wire([(1100, 325), (1100, 355), (1256, 355)], ORANGE, 4)]
    b += [label(60, 250, 1, "Low area with the drain", ""),
          path("M150,262 L300,470", MUTE, 1.5, "stroke-dasharray='5 5'"),
          label(300, 350, 2, "Outside probe", "tips 3.5 mm up"),
          label(440, 190, 3, "Float", "at the \"act now\" height"),
          path("M560,214 L586,376", MUTE, 1.5, "stroke-dasharray='5 5'"),
          label(800, 470, 4, "Inside probe", "at the floor's low point"),
          label(980, 200, 5, "Board, indoors", ""),
          label(1190, 250, 6, "DHT", ""),
          label(1130, 400, 7, "Door", "switch")]
    save("install.svg", 1380, 660, b)


if __name__ == "__main__":
    bench()
    schematic()
    install()
