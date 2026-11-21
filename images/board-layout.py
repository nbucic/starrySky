"""Draws the phase 7 perfboard layout (top and bottom view) as one SVG.

Grid: col 0..W-1, row 0..H-1, hole pitch 2.54 mm. Coordinates below are TOP-view holes.
The bottom view mirrors columns (x -> W-1-x).
"""
import base64, sys
from pathlib import Path

HERE = Path(__file__).parent / "parts"
OUT = Path(sys.argv[1])

W, H = 20, 22          # holes
P = 28                 # px per hole
MX, MY = 130, 185       # margin of the first board
GAP = 190              # gap between the boards
BW, BH = W * P, H * P  # board drawing size (hole centres at (i+0.5)*P)

def b64(path):
    return "data:image/svg+xml;base64," + base64.b64encode(Path(path).read_bytes()).decode()

ESP = b64(next((HERE / "esp1").glob("svg.breadboard*.svg")))
AMP = b64(next((HERE / "amp").glob("svg.breadboard*.svg")))

COL = {
    "5V": "#d64545", "GND": "#222222", "3V3": "#e8a317", "BCLK": "#2d7be0", "LRC": "#f07a2b",
    "DIN": "#1fa67a", "CS": "#1f3c7a", "CLK": "#e0508f", "MOSI": "#179c32", "MISO": "#6a45c9",
}

ESP_C0 = 9  # left header column of the ESP32 (right header = col 19)
AMP_C, AMP_VIN_R = 6, 4   # amp header column and Vin row (rows Vin..LRC = 4..10)
SD_C, SD_R0 = 6, 14       # SD header column and first pin row (3V3), rows 14..19

ESP_LEFT = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10",
            "11", "12", "13", "14", "5Vin", "GND"]
AMP_PINS = ["Vin", "GND", "SD", "GAIN", "DIN", "BCLK", "LRC"]
SD_PINS = ["3V3", "CS", "MOSI", "CLK", "MISO", "GND"]

# Bare solder bridges (tinned wire along adjacent holes), top-view holes.
BRIDGES = [
    ("5V", [(6, 0), (6, 1), (6, 2), (6, 3), (6, 4)]),   # 5V in, C1+, Vin
    ("5V", [(6, 4), (7, 4), (8, 4)]),                  # Vin -> C2
    ("GND", [(6, 5), (7, 5), (8, 5)]),                 # GND -> C2
    ("GND", [(5, 5), (6, 5)]),                         # GND bus -> amp GND
    ("GND", [(5, 19), (6, 19)]),                       # GND bus -> SD GND
    ("GND", [(6, 19), (7, 19), (8, 19)]),              # SD GND -> top jumper
    ("GND", [(8, 21), (9, 21)]),                       # top jumper -> ESP GND
    ("3V3", [(9, 1), (8, 1)]),                         # ESP 3V3 -> top jumper
    ("3V3", [(8, 14), (7, 14), (6, 14)]),              # top jumper -> SD 3V3
]
# Insulated jumpers on the TOP side (hop over bottom wires, so nothing crosses).
TOP_JUMPERS = [
    ("3V3", [(8, 1), (8, 3.2), (8.62, 3.7), (8.62, 5.8), (8, 6.3), (8, 14)]),  # passes beside C2
    ("GND", [(8, 19), (8, 21)]),                                              # hops over the 5V wire
]
# Insulated wires on the bottom, top-view holes (polyline).
WIRES = [
    ("5V", [(4, 13), (4, 0), (6, 0)]),                      # USB 5V -> C1+/Vin
    ("5V", [(4, 13), (4, 20), (9, 20)]),                    # USB 5V -> ESP 5Vin
    ("GND", [(5, 1), (5, 19)]),                             # C1- .. USB GND .. SD GND (bus)
    # I2S on IO16/17/18: same rows as the amp pins, so the wires are straight and parallel.
    ("DIN", [(6, 8), (9, 8)]), ("BCLK", [(6, 9), (9, 9)]), ("LRC", [(6, 10), (9, 10)]),
    ("CS", [(6, 15), (9, 15)]), ("MOSI", [(6, 16), (9, 16)]),
    ("CLK", [(6, 17), (9, 17)]), ("MISO", [(6, 18), (9, 18)]),
]
C1 = {"plus": (6, 1), "minus": (5, 1)}
C2 = [(8, 4), (8, 5)]
USB_PINS = {"5V": (4, 13), "GND": (5, 13)}

def hx(c, ox, mirror):
    c = (W - 1 - c) if mirror else c
    return ox + (c + 0.5) * P

def hy(r, oy):
    return oy + (r + 0.5) * P

out = []
add = out.append

def board(ox, oy, title, bottom):
    add(f'<text x="{ox}" y="{oy - 110}" class="h">{title}</text>')
    # board
    fill = "#c9a56a" if bottom else "#d9bd85"
    add(f'<rect x="{ox}" y="{oy}" width="{BW}" height="{BH}" rx="6" fill="{fill}" stroke="#8a6b3a" stroke-width="2"/>')
    for c in range(W):
        for r in range(H):
            x, y = hx(c, ox, False), hy(r, oy)
            if bottom:
                add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{P*0.34:.1f}" fill="#c98f4a" stroke="#9a6a30" stroke-width="0.8"/>')
            add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{P*0.13:.1f}" fill="#4a3a22"/>')
    # rulers
    for c in range(W):
        if c % 5 == 0 or c == W - 1:
            add(f'<text x="{hx(c, ox, bottom):.1f}" y="{oy - 8}" class="ruler" text-anchor="middle">{c + 1}</text>')
    for r in range(H):
        if r % 5 == 0 or r == H - 1:
            add(f'<text x="{ox - 8}" y="{hy(r, oy) + 4:.1f}" class="ruler" text-anchor="end">{r + 1}</text>')

def solder(x, y):
    add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{P*0.30:.1f}" fill="#d8dde2" stroke="#8d969e" stroke-width="1.2"/>')

def top_view(ox, oy):
    board(ox, oy, "Gornja strana (pogled odozgo)", False)
    X = lambda c: hx(c, ox, False)
    Y = lambda r: hy(r, oy)
    inch = 10 * P  # px per inch
    # ESP32-S3 (Fritzing part, pin1 at 0.045 in, 0.300 in)
    ex, ey = X(ESP_C0) - 0.045 * inch, Y(0) - 0.300 * inch
    add(f'<image href="{ESP}" x="{ex:.1f}" y="{ey:.1f}" width="{1.1*inch:.1f}" height="{2.48949*inch:.1f}"/>')
    # MAX98357A rotated -90 deg: terminal to the left edge, Vin on top
    tx, ty = X(AMP_C) - 0.651732 * inch, Y(AMP_VIN_R) + 0.65 * inch
    add(f'<g transform="translate({tx:.1f},{ty:.1f}) rotate(-90)">'
        f'<image href="{AMP}" x="0" y="0" width="{0.7*inch:.1f}" height="{0.751732*inch:.1f}"/></g>')
    # microSD module (own drawing, ~18 x 18 mm assumed)
    sx0, sx1 = X(-0.5) - 4, X(SD_C) + 0.5 * P
    sy0, sy1 = Y(SD_R0) - 0.5 * P, Y(SD_R0 + 5) + 0.5 * P + 2
    add(f'<rect x="{sx0:.1f}" y="{sy0:.1f}" width="{sx1-sx0:.1f}" height="{sy1-sy0:.1f}" rx="5" fill="#1f5fb0" stroke="#163f75" stroke-width="1.5"/>')
    add(f'<rect x="{X(-0.5)-14:.1f}" y="{sy0+18:.1f}" width="{3.6*P:.1f}" height="{sy1-sy0-36:.1f}" rx="2" fill="#2b2b2b"/>')  # card
    add(f'<rect x="{X(-0.5)-2:.1f}" y="{sy0+10:.1f}" width="{4.4*P:.1f}" height="{sy1-sy0-20:.1f}" rx="3" fill="#c7ccd1" stroke="#7d858c"/>')  # slot
    add(f'<text x="{X(1.7):.1f}" y="{Y(SD_R0+2.6):.1f}" class="lbl" text-anchor="middle" fill="#333">microSD</text>')
    for i in range(4):
        add(f'<rect x="{X(3.4):.1f}" y="{Y(SD_R0+0.7+i*1.1):.1f}" width="{0.5*P:.1f}" height="{0.25*P:.1f}" fill="#222"/>')
    for i, n in enumerate(SD_PINS):
        y = Y(SD_R0 + i)
        add(f'<circle cx="{X(SD_C):.1f}" cy="{y:.1f}" r="{P*0.28:.1f}" fill="#e9c46a" stroke="#9c7a20"/>')
        add(f'<text x="{X(SD_C)-0.45*P:.1f}" y="{y+4:.1f}" class="pin" text-anchor="end">{n}</text>')
    # USB-C power breakout (own drawing, generic 2-pin board)
    ux0, ux1, uy0, uy1 = X(-0.5) - 4, X(5.5), Y(10.85), Y(13) + 0.42 * P
    add(f'<rect x="{ux0:.1f}" y="{uy0:.1f}" width="{ux1-ux0:.1f}" height="{uy1-uy0:.1f}" rx="4" fill="#2a2a2a" stroke="#111"/>')
    add(f'<rect x="{ux0-6:.1f}" y="{uy0+8:.1f}" width="{3.2*P:.1f}" height="{uy1-uy0-16:.1f}" rx="7" fill="#c7ccd1" stroke="#7d858c"/>')
    add(f'<rect x="{ux0+2:.1f}" y="{(uy0+uy1)/2-3:.1f}" width="{2.2*P:.1f}" height="6" rx="3" fill="#555"/>')
    for n, (c, r) in USB_PINS.items():
        add(f'<circle cx="{X(c):.1f}" cy="{Y(r):.1f}" r="{P*0.28:.1f}" fill="#e9c46a" stroke="#9c7a20"/>')
        add(f'<text x="{X(c):.1f}" y="{Y(r)-0.45*P:.1f}" class="pin" fill="#fff" text-anchor="middle">{n}</text>')
    # C1 (radial electrolytic, 8 mm, seen from above)
    cx, cy = (X(C1["plus"][0]) + X(C1["minus"][0])) / 2, Y(C1["plus"][1])
    r = 8 / 2.54 / 2 * P
    add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="#24407a" stroke="#132546" stroke-width="1.5"/>')
    add(f'<path d="M {cx-r*0.95:.1f} {cy-r*0.3:.1f} A {r:.1f} {r:.1f} 0 0 1 {cx-r*0.95:.1f} {cy+r*0.3:.1f} Z" fill="#c9d3e6"/>')
    add(f'<path d="M {cx-r*0.5:.1f} {cy} h {r:.1f} M {cx} {cy-r*0.5:.1f} v {r:.1f}" stroke="#8fa1c8" stroke-width="1.5"/>')
    add(f'<text x="{cx-r*0.75:.1f}" y="{cy+4:.1f}" class="pin" fill="#24407a" text-anchor="middle">−</text>')
    add(f'<rect x="{cx-r-80:.1f}" y="{cy-10:.1f}" width="74" height="20" rx="4" fill="#fbfaf7" opacity=".9"/>')
    add(f'<text x="{cx-r-10:.1f}" y="{cy+5:.1f}" class="lbl" text-anchor="end">C1 470 µF</text>')
    # C2 (ceramic, "104")
    add(f'<rect x="{X(8)-0.42*P:.1f}" y="{Y(4)-0.2*P:.1f}" width="{0.84*P:.1f}" height="{1.4*P:.1f}" rx="9" fill="#e7a33e" stroke="#9c6a1c"/>')
    add(f'<text x="{X(8):.1f}" y="{Y(4.65):.1f}" class="tiny" text-anchor="middle">104</text>')
    add(f'<rect x="{X(8)-38:.1f}" y="{Y(3)-9:.1f}" width="28" height="17" rx="4" fill="#fbfaf7" opacity=".9"/>')
    add(f'<text x="{X(8)-24:.1f}" y="{Y(3)+4:.1f}" class="pin" text-anchor="middle">C2</text>')
    # top-side jumpers
    for net, pts in TOP_JUMPERS:
        d = " ".join(f"{'M' if i == 0 else 'L'} {X(c):.1f} {Y(r):.1f}" for i, (c, r) in enumerate(pts))
        add(f'<path d="{d}" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        add(f'<path d="{d}" stroke="{COL[net]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        for c, r in (pts[0], pts[-1]):
            add(f'<circle cx="{X(c):.1f}" cy="{Y(r):.1f}" r="{P*0.2:.1f}" fill="{COL[net]}" stroke="#fff"/>')
    # edge labels
    add(f'<text x="{ox-12}" y="{Y(AMP_VIN_R+3)+4:.1f}" class="edge" text-anchor="end">zvučnik +/−</text>')
    add(f'<text x="{ox-12}" y="{Y(12)+4:.1f}" class="edge" text-anchor="end">USB-C 5 V</text>')
    add(f'<text x="{ox-12}" y="{Y(SD_R0+2.5)+4:.1f}" class="edge" text-anchor="end">microSD</text>')
    add(f'<text x="{X(ESP_C0+5):.1f}" y="{oy-80}" class="edge" text-anchor="middle">antena izlazi preko ruba (~6 mm)</text>')
    add(f'<text x="{X(ESP_C0+5):.1f}" y="{oy+BH+30}" class="edge" text-anchor="middle">USB-C COM i USB (flashanje)</text>')
    add(f'<text x="{X(0.3):.1f}" y="{oy+BH+30}" class="edge">amp: GAIN i SD slobodni</text>')

def bottom_view(ox, oy):
    board(ox, oy, "Donja strana (odozdo, zrcaljeno)", True)
    X = lambda c: hx(c, ox, True)
    Y = lambda r: hy(r, oy)
    # module outlines (dashed) for orientation
    def outline(c0, r0, c1, r1, label):
        xa, xb = sorted((X(c0), X(c1)))
        add(f'<rect x="{xa:.1f}" y="{Y(r0):.1f}" width="{xb-xa:.1f}" height="{Y(r1)-Y(r0):.1f}" fill="none" stroke="#5b4a2e" stroke-dasharray="6 4" stroke-width="1.3"/>')
        add(f'<text x="{(xa+xb)/2:.1f}" y="{(Y(r0)+Y(r1))/2:.1f}" class="ghost" text-anchor="middle">{label}</text>')
    outline(ESP_C0 - 0.55, -0.5, ESP_C0 + 10.55, H - 0.5, "ESP32-S3")
    outline(-0.5, AMP_VIN_R - 0.5, AMP_C + 1, AMP_VIN_R + 6.5, "MAX98357A")
    outline(-0.5, SD_R0 - 0.5, SD_C + 0.5, SD_R0 + 5.5, "microSD")
    outline(-0.5, 10.85, 5.5, 13.4, "USB-C")
    # bridges
    for net, pts in BRIDGES:
        d = " ".join(f"{'M' if i == 0 else 'L'} {X(c):.1f} {Y(r):.1f}" for i, (c, r) in enumerate(pts))
        add(f'<path d="{d}" stroke="#aeb6bd" stroke-width="{P*0.42:.1f}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        add(f'<path d="{d}" stroke="{COL[net]}" stroke-width="2" stroke-dasharray="3 5" fill="none"/>')
    # solder joints: module pins and component legs
    pins = [(ESP_C0, r) for r in range(H)] + [(ESP_C0 + 10, r) for r in range(H)]
    pins += [(AMP_C, AMP_VIN_R + i) for i in range(7)] + [(SD_C, SD_R0 + i) for i in range(6)]
    pins += list(USB_PINS.values()) + [C1["plus"], C1["minus"]] + C2
    pins += [pt for _, pts in TOP_JUMPERS for pt in (pts[0], pts[-1])]
    for c, r in pins:
        solder(X(c), Y(r))
    # top-side jumpers seen through the board (dashed)
    for net, pts in TOP_JUMPERS:
        d = " ".join(f"{'M' if i == 0 else 'L'} {X(c):.1f} {Y(r):.1f}" for i, (c, r) in enumerate(pts))
        add(f'<path d="{d}" stroke="{COL[net]}" stroke-width="2.5" stroke-dasharray="5 5" fill="none" opacity=".8"/>')
    # wires (white halo makes crossings readable)
    for net, pts in WIRES:
        d = " ".join(f"{'M' if i == 0 else 'L'} {X(c):.1f} {Y(r):.1f}" for i, (c, r) in enumerate(pts))
        add(f'<path d="{d}" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        add(f'<path d="{d}" stroke="{COL[net]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
        for c, r in (pts[0], pts[-1]):
            add(f'<circle cx="{X(c):.1f}" cy="{Y(r):.1f}" r="3" fill="{COL[net]}"/>')
    # pin labels
    for r, n in enumerate(ESP_LEFT):
        if n in ("RST", "4", "5", "6", "7", "15", "8", "3", "46", "9", "14"):
            continue
        add(f'<text x="{X(ESP_C0)-0.5*P:.1f}" y="{Y(r)+4:.1f}" class="pin" text-anchor="end">{n if n in ("3V3","5Vin","GND") else "IO"+n}</text>')
    for i, n in enumerate(AMP_PINS):
        add(f'<text x="{X(AMP_C)+0.5*P:.1f}" y="{Y(AMP_VIN_R+i)+4:.1f}" class="pin">{n}</text>')
    for i, n in enumerate(SD_PINS):
        add(f'<text x="{X(SD_C)+0.5*P:.1f}" y="{Y(SD_R0+i)+4:.1f}" class="pin">{n}</text>')
    add(f'<text x="{X(6):.1f}" y="{Y(-0.05):.1f}" class="tiny" text-anchor="middle"> </text>')
    add(f'<text x="{X(5)+0.45*P:.1f}" y="{Y(1)+4:.1f}" class="pin">C1−</text>')
    add(f'<text x="{X(6)-0.45*P:.1f}" y="{Y(1)+4:.1f}" class="pin" text-anchor="end">C1+</text>')
    add(f'<text x="{X(8):.1f}" y="{Y(3.45):.1f}" class="pin" text-anchor="middle">C2</text>')

ox2 = MX + BW + GAP
top_view(MX, MY)
bottom_view(ox2, MY)

# legend
ly = MY + BH + 70
leg = [("5V", "5 V"), ("GND", "masa"), ("3V3", "3,3 V"), ("DIN", "DIN → IO16"), ("BCLK", "BCLK → IO17"),
       ("LRC", "LRC → IO18"), ("CS", "CS → IO10"), ("MOSI", "MOSI → IO11"), ("CLK", "CLK → IO12"), ("MISO", "MISO → IO13")]
x = MX
for net, txt in leg:
    add(f'<line x1="{x}" y1="{ly}" x2="{x+26}" y2="{ly}" stroke="{COL[net]}" stroke-width="4" stroke-linecap="round"/>')
    add(f'<text x="{x+32}" y="{ly+5}" class="lbl">{txt}</text>')
    x += 132
ly += 28
add(f'<path d="M {MX} {ly} h 26" stroke="#aeb6bd" stroke-width="10" stroke-linecap="round"/>')
notes = [
    "Sivo = goli kositreni most; puna linija u boji = izolirana žica; isprekidano dolje = žica s gornje strane. Nijedna se žica ne križa.",
    f"Minimalno {W} × {H} rupa (stupci × redovi), oko {W*2.54:.0f} × {H*2.54:.0f} mm; s antenom ESP32 na pločici {W} × {H+3} rupa.",
    "Pretpostavke: razmak redova pinova ESP32 25,4 mm (10 rupa; službeni DevKitC-1 ima 22,86 mm), SD modul ~18 × 18 mm, USB-C modul s 2 pina.",
    "Moduli na ženskim letvicama (zamjenjivi). C1 i C2 (100 nF, natpis „104“) na samim pinovima Vin/GND pojačala; „−“ (traka) C1 prema masi.",
    "Slike modula: Fritzing dijelovi — ESP32-S3 dual USB (Peter Van Epp, forum.fritzing.org), MAX98357A (Adafruit, CC BY-SA). SD, USB-C, C1, C2 nacrtani.",
]
add(f'<text x="{MX+34}" y="{ly+5}" class="lbl">{notes[0]}</text>')
for i, n in enumerate(notes[1:]):
    add(f'<text x="{MX}" y="{ly+30+i*22}" class="lbl">{n}</text>')

TW = ox2 + BW + 40
TH = ly + 30 + len(notes) * 22
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{TW}" height="{TH}" viewBox="0 0 {TW} {TH}">
<style>
text{{font-family:"DejaVu Sans",sans-serif}} .h{{font-size:20px;font-weight:bold;fill:#222}}
.lbl{{font-size:13px;fill:#333}} .pin{{font-size:11px;font-weight:bold;fill:#222}} .tiny{{font-size:10px;fill:#222}}
.ruler{{font-size:10px;fill:#777}} .edge{{font-size:13px;fill:#7a3e00;font-weight:bold}} .ghost{{font-size:14px;fill:#5b4a2e;opacity:.7}}
</style>
<rect width="100%" height="100%" fill="#fbfaf7"/>
<text x="{MX}" y="42" style="font-size:24px;font-weight:bold;fill:#111">Sleepy Master v5: raspored na pločici (faza 7, nacrt)</text>
{chr(10).join(out)}
</svg>'''
OUT.write_text(svg, encoding="utf-8")
print(TW, TH)
