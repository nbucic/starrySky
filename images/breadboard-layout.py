"""Draws where every part goes on a full-size breadboard (63 columns, A-E / F-J, two rail pairs).

Run: python images/breadboard-layout.py images/breadboard-layout.svg (needs only the standard library);
render to PNG with cairosvg. Module pictures come from images/parts (Fritzing parts).
"""
import base64, sys
from pathlib import Path

HERE = Path(__file__).parent / "parts"
OUT = Path(sys.argv[1])

P = 22                       # px per hole (2.54 mm)
NCOL = 63
OX, OY = 70, 330             # top-left of the breadboard drawing
INCH = 10 * P

# Row y positions in hole units, from the top edge of the breadboard.
ROW = {"T+": 0.8, "T-": 1.8}
ROW.update({r: 3.6 + i for i, r in enumerate("ABCDE")})
ROW.update({r: 10.6 + i for i, r in enumerate("FGHIJ")})   # E -> F is 3 holes, like a real board
ROW.update({"B-": 16.4, "B+": 17.4})                       # bottom rails: inner = GND, outer = 5 V
BOARD_H = 18.4

def X(c):
    return OX + (c - 0.5) * P

def Y(r):
    return OY + (ROW[r] if isinstance(r, str) else r) * P

def b64(path):
    return "data:image/svg+xml;base64," + base64.b64encode(Path(path).read_bytes()).decode()

ESP = b64(next((HERE / "esp1").glob("svg.breadboard*.svg")))
AMP = b64(next((HERE / "amp").glob("svg.breadboard*.svg")))

COL = {
    "5V": "#d64545", "GND": "#222222", "3V3": "#e8a317", "BCLK": "#2d7be0", "LRC": "#f07a2b",
    "DIN": "#1fa67a", "CS": "#1f3c7a", "CLK": "#e0508f", "MOSI": "#179c32", "MISO": "#6a45c9",
}

ESP_C = 39   # ESP32 header pin 1 (3V3) in A39 ... pin 22 (GND) in A60
AMP_C = 44   # MAX98357A pins in J44..J50: Vin GND SD GAIN DIN BCLK LRC
SD_C = 53    # microSD pins in J53..J58: 3V3 CS MOSI CLK MISO GND
ESP_LEFT = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10",
            "11", "12", "13", "14", "5Vin", "GND"]
AMP_PINS = ["Vin", "GND", "SD", "GAIN", "DIN", "BCLK", "LRC"]
SD_PINS = ["3V3", "CS", "MOSI", "CLK", "MISO", "GND"]

# Jumpers: (net, (col, row), (col, row), arc height in holes; 0 = straight)
JUMPERS = [
    # I2S: ESP IO16/17/18 (E47..E49) one column to the right into the amp's DIN/BCLK/LRC strips.
    ("DIN", (47, "E"), (48, "F"), 0), ("BCLK", (48, "E"), (49, "F"), 0), ("LRC", (49, "E"), (50, "F"), 0),
    # SD: straight across the channel.
    ("CS", (54, "E"), (54, "F"), 0), ("MOSI", (55, "E"), (55, "F"), 0),
    ("CLK", (56, "E"), (56, "F"), 0), ("MISO", (57, "E"), (57, "F"), 0),
    # Amp power: 5 V left of the amp, GND right of it into the rail hole 51 between amp and SD; never cross.
    ("5V", (44, "H"), (40, "B+"), [(42.2, "I"), (40.6, "J")]),
    ("GND", (45, "H"), (51, "B-"), [(45.6, 13.15), (50.75, 13.15), (51, "J")]),
    ("GND", (58, "H"), (59, "B-"), [(59.1, "I")]),                                # SD GND, right of the SD module
    # ESP 5Vin/GND: flat along rows B and C to the top rails, left of the ESP.
    ("5V", (59, "B"), (34, "T+"), [(34.5, "B"), (34, "A")]),
    ("GND", (60, "C"), (33, "T-"), [(33.5, "C"), (33, "B")]),
    # ESP 3V3 -> SD 3V3: flat along row D, then down between amp and SD (crosses nothing).
    ("3V3", (40, "D"), (53, "H"), [(51.3, "D"), (51.7, 9.1), (52.4, 11.6)]),
    # Power in and top rails fed from the bottom rails at the left end (rail holes start at column 3).
    ("5V", (5, "B+"), (5, "T+"), 0), ("GND", (6, "B-"), (6, "T-"), 0),
]
C1 = ((44, "F"), (45, "F"))   # + on Vin, - on GND
C2 = ((44, "G"), (45, "G"))

out = []
add = out.append

def breadboard():
    w = NCOL * P
    add(f'<rect x="{OX-P*0.6}" y="{OY}" width="{w+P*1.2}" height="{BOARD_H*P}" rx="10" fill="#f4f1ea" stroke="#cfc8b8" stroke-width="2"/>')
    add(f'<rect x="{OX}" y="{Y(8.6)-P*0.9:.1f}" width="{w}" height="{P*1.8}" fill="#e6e0d2"/>')   # centre channel
    for r, colr in (("T+", "#d64545"), ("T-", "#2d6bd6"), ("B-", "#2d6bd6"), ("B+", "#d64545")):
        off = -0.55 if r in ("T+", "B-") else 0.55
        add(f'<line x1="{OX}" y1="{Y(r)+off*P:.1f}" x2="{OX+w}" y2="{Y(r)+off*P:.1f}" stroke="{colr}" stroke-width="2"/>')
    for c in range(1, NCOL + 1):
        rails = ["T+", "T-", "B-", "B+"] if 3 <= c <= 61 and (c - 3) % 6 < 5 else []   # rails: 3-7, 9-13, ... 57-61
        for r in list("ABCDEFGHIJ") + rails:
            add(f'<rect x="{X(c)-3.5:.1f}" y="{Y(r)-3.5:.1f}" width="7" height="7" rx="1" fill="#57534a"/>')
        if c == 1 or c % 5 == 0:
            add(f'<text x="{X(c):.1f}" y="{Y(8.9):.1f}" class="num" text-anchor="middle">{c}</text>')
    for r in "ABCDEFGHIJ":
        add(f'<text x="{OX-P*0.9:.1f}" y="{Y(r)+4:.1f}" class="num" text-anchor="middle">{r}</text>')
        add(f'<text x="{OX+w+P*0.9:.1f}" y="{Y(r)+4:.1f}" class="num" text-anchor="middle">{r}</text>')
    add(f'<text x="{OX-P*0.3:.1f}" y="{Y("B-")+4:.1f}" class="rail" text-anchor="end">− GND</text>')
    add(f'<text x="{OX-P*0.3:.1f}" y="{Y("B+")+4:.1f}" class="rail" text-anchor="end" fill="#d64545">+ 5 V</text>')
    add(f'<text x="{OX+P*0.3:.1f}" y="{Y(-0.5):.1f}" class="note">gornje tračnice: 5 V i masa za ESP32 (spojene s donjima na lijevom kraju)</text>')

def modules():
    # ESP32-S3, rotated -90 deg: header in row A, board over the top rails, USB-C to the right.
    tx, ty = X(ESP_C) - 0.300 * INCH, Y("A") + 0.045 * INCH
    add(f'<g transform="translate({tx:.1f},{ty:.1f}) rotate(-90)"><image href="{ESP}" x="0" y="0" '
        f'width="{1.1*INCH:.1f}" height="{2.48949*INCH:.1f}"/></g>')
    # MAX98357A, rotated 180 deg: header in row J, board and speaker terminal below the bottom rails.
    tx, ty = X(AMP_C) + 0.65 * INCH, Y("J") + 0.651732 * INCH
    add(f'<g transform="translate({tx:.1f},{ty:.1f}) rotate(180)"><image href="{AMP}" x="0" y="0" '
        f'width="{0.7*INCH:.1f}" height="{0.751732*INCH:.1f}"/></g>')
    # microSD module (own drawing, ~16 x 18 mm assumed), header in row J, card slot at the far edge.
    x0, x1 = X(SD_C) - 0.7 * P, X(SD_C + 5) + 0.7 * P
    y0, y1 = Y("J") - 0.8 * P, Y("J") + 6.4 * P
    add(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1-x0:.1f}" height="{y1-y0:.1f}" rx="5" fill="#1f5fb0" stroke="#163f75" stroke-width="1.5"/>')
    add(f'<rect x="{x0+12:.1f}" y="{y1-3.2*P:.1f}" width="{x1-x0-24:.1f}" height="{3.2*P+6:.1f}" rx="3" fill="#c7ccd1" stroke="#7d858c"/>')
    add(f'<rect x="{x0+22:.1f}" y="{y1-1.0*P:.1f}" width="{x1-x0-44:.1f}" height="{1.6*P:.1f}" rx="2" fill="#2b2b2b"/>')
    add(f'<text x="{(x0+x1)/2:.1f}" y="{y1-1.6*P:.1f}" class="lbl" text-anchor="middle">microSD</text>')
    for i, n in enumerate(SD_PINS):
        add(f'<circle cx="{X(SD_C+i):.1f}" cy="{Y("J"):.1f}" r="5" fill="#e9c46a" stroke="#9c7a20"/>')
        add(f'<text x="{X(SD_C+i):.1f}" y="{Y("J")+16:.1f}" class="pinv" transform="rotate(90 {X(SD_C+i):.1f} {Y("J")+16:.1f})">{n}</text>')
    # C1 leans over the channel, C2 stands in row G.
    (c1a, r1), (c1b, _) = C1
    cx, cy, rr = (X(c1a) + X(c1b)) / 2, Y(r1) - 1.3 * P, 8 / 2.54 / 2 * P
    for c, r in C1:
        add(f'<line x1="{X(c):.1f}" y1="{Y(r):.1f}" x2="{cx + (X(c)-cx)*0.5:.1f}" y2="{cy:.1f}" stroke="#9aa0a6" stroke-width="2.5"/>')
    add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rr:.1f}" fill="#24407a" stroke="#132546" stroke-width="1.5"/>')
    add(f'<path d="M {cx+rr*0.3:.1f} {cy-rr*0.95:.1f} A {rr:.1f} {rr:.1f} 0 0 1 {cx+rr*0.95:.1f} {cy-rr*0.3:.1f} L {cx+rr*0.95:.1f} {cy+rr*0.3:.1f} A {rr:.1f} {rr:.1f} 0 0 1 {cx+rr*0.3:.1f} {cy+rr*0.95:.1f} Z" fill="#c9d3e6"/>')
    add(f'<text x="{cx+rr*0.62:.1f}" y="{cy+4:.1f}" class="pin" text-anchor="middle" fill="#24407a">−</text>')
    add(f'<text x="{cx-rr*0.45:.1f}" y="{cy+4:.1f}" class="pin" text-anchor="middle" fill="#fff">+</text>')
    add(f'<text x="{cx-rr-6:.1f}" y="{cy+4:.1f}" class="lbl" text-anchor="end">C1 470 µF</text>')
    (a, r2), (b, _) = C2
    add(f'<rect x="{X(a)-0.2*P:.1f}" y="{Y(r2)-0.45*P:.1f}" width="{X(b)-X(a)+0.4*P:.1f}" height="{0.9*P:.1f}" rx="8" fill="#e7a33e" stroke="#9c6a1c"/>')
    add(f'<text x="{(X(a)+X(b))/2:.1f}" y="{Y(r2)+3.5:.1f}" class="tiny" text-anchor="middle">104</text>')
    add(f'<text x="{X(a)-0.4*P:.1f}" y="{Y(r2)+4:.1f}" class="lbl" text-anchor="end">C2</text>')

def jumpers():
    for net, (c0, r0), (c1, r1), arc in JUMPERS:
        x0, y0, x1, y1 = X(c0), Y(r0), X(c1), Y(r1)
        if isinstance(arc, list):   # waypoints, drawn as a smooth curve through them
            pts = [(x0, y0)] + [(X(c), Y(r)) for c, r in arc] + [(x1, y1)]
            d = f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"
            for (ax, ay), (bx, by) in zip(pts[1:-1], pts[2:]):
                d += f" Q {ax:.1f} {ay:.1f} {(ax+bx)/2:.1f} {(ay+by)/2:.1f}"
            d += f" L {pts[-1][0]:.1f} {pts[-1][1]:.1f}"
        elif arc:
            mx, my = (x0 + x1) / 2, min(y0, y1) - arc * P
            d = f"M {x0:.1f} {y0:.1f} Q {mx:.1f} {my:.1f} {x1:.1f} {y1:.1f}"
        else:
            d = f"M {x0:.1f} {y0:.1f} L {x1:.1f} {y1:.1f}"
        add(f'<path d="{d}" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round"/>')
        add(f'<path d="{d}" stroke="{COL[net]}" stroke-width="4.5" fill="none" stroke-linecap="round"/>')
        for x, y in ((x0, y0), (x1, y1)):
            add(f'<rect x="{x-4.5:.1f}" y="{y-4.5:.1f}" width="9" height="9" rx="2" fill="#333" stroke="{COL[net]}" stroke-width="2"/>')

def labels():
    # ESP pin names under the header (row B..E side) for the used pins.
    used = {"3V3", "16", "17", "18", "10", "11", "12", "13", "5Vin", "GND"}
    for i, n in enumerate(ESP_LEFT):
        if n in used:
            t = n if n in ("3V3", "5Vin", "GND") else "IO" + n
            add(f'<text x="{X(ESP_C+i):.1f}" y="{Y("A")-0.65*P:.1f}" class="pinv" text-anchor="start" '
                f'transform="rotate(-90 {X(ESP_C+i):.1f} {Y("A")-0.65*P:.1f})" style="fill:#ffe9a8">{t}</text>')
    add(f'<text x="{X(ESP_C+10):.1f}" y="{Y("A")-11.6*P:.1f}" class="h2" text-anchor="middle">ESP32-S3 N16R8 (drugi red pinova visi u zraku)</text>')
    add(f'<text x="{X(ESP_C-5.5):.1f}" y="{Y("A")-4.0*P:.1f}" class="note" text-anchor="end">antena</text>')
    add(f'<text x="{X(NCOL)+0.9*P:.1f}" y="{Y("A")-2.0*P:.1f}" class="note">USB-C COM i USB →</text>')
    add(f'<text x="{X(AMP_C+3):.1f}" y="{Y("J")+8.3*P:.1f}" class="h2" text-anchor="middle">MAX98357A</text>')
    add(f'<text x="{X(AMP_C+3):.1f}" y="{Y("J")+9.3*P:.1f}" class="note" text-anchor="middle">zvučnik +/− u stezaljku</text>')
    add(f'<text x="{X(SD_C+2.5):.1f}" y="{Y("J")+8.3*P:.1f}" class="h2" text-anchor="middle">microSD</text>')
    add(f'<text x="{X(SD_C+2.5):.1f}" y="{Y("J")+9.3*P:.1f}" class="note" text-anchor="middle">kartica izvana</text>')
    # power input at the left end of the bottom rails
    for net, r, c, yy in (("5V", "B+", 3, 20.7), ("GND", "B-", 4, 20.1)):
        add(f'<path d="M {X(c):.1f} {Y(r):.1f} L {X(c):.1f} {Y(yy):.1f} L {X(6):.1f} {Y(yy):.1f}" stroke="{COL[net]}" stroke-width="4.5" fill="none"/>')
        add(f'<rect x="{X(c)-4.5:.1f}" y="{Y(r)-4.5:.1f}" width="9" height="9" rx="2" fill="#333" stroke="{COL[net]}" stroke-width="2"/>')
    add(f'<rect x="{X(6):.1f}" y="{Y(19.6):.1f}" width="{6*P}" height="{1.6*P}" rx="5" fill="#2a2a2a"/>')
    add(f'<text x="{X(6)+3*P:.1f}" y="{Y(20.4)+5:.1f}" class="lbl" style="fill:#fff" text-anchor="middle">USB-C 5 V</text>')

breadboard()
jumpers()
modules()
labels()

# connection table
rows = [
    ("ESP32-S3", "A39 … A60 (pin 3V3 u A39, GND u A60)", ""),
    ("MAX98357A", "J44 … J50: Vin, GND, SD, GAIN, DIN, BCLK, LRC", ""),
    ("microSD", "J53 … J58: 3V3, CS, MOSI, CLK, MISO, GND", ""),
    ("C1 470 µF", "+ u F44 (Vin), − u F45 (GND), nagnut preko kanala", ""),
    ("C2 100 nF", "G44 i G45", ""),
    ("DIN / BCLK / LRC", "E47–F48, E48–F49, E49–F50 (IO16, IO17, IO18)", "DIN"),
    ("CS / MOSI / CLK / MISO", "E54–F54, E55–F55, E56–F56, E57–F57 (IO10–IO13)", "CS"),
    ("3,3 V za SD", "D40 – H53 (po redu D pa dolje između pojačala i SD-a)", "3V3"),
    ("5 V", "napajanje – donja + (3); donja + – gornja + (5); H44 – donja + (40); B59 (5Vin) – gornja + (34)", "5V"),
    ("Masa", "napajanje – donja − (4); donja − – gornja − (6); H45 – donja − (51); H58 – donja − (59); C60 – gornja − (33)", "GND"),
]
ty = OY + (BOARD_H + 10) * P
add(f'<text x="{OX}" y="{ty}" class="h2">Što gdje ide</text>')
for i, (a, b, net) in enumerate(rows):
    y = ty + 26 + i * 21
    if net:
        add(f'<line x1="{OX}" y1="{y-4}" x2="{OX+20}" y2="{y-4}" stroke="{COL[net]}" stroke-width="4.5" stroke-linecap="round"/>')
    add(f'<text x="{OX+30}" y="{y}" class="lbl" font-weight="bold">{a}</text>')
    add(f'<text x="{OX+220}" y="{y}" class="lbl">{b}</text>')
notes = [
    "Pinovi I2S na IO16/17/18 (kao na pločici): firmware je još na IO5/6/7 i treba ga prebaciti; na IO5/6/7 bi se žica DIN križala.",
    "Pretpostavke: razmak redova ESP32 25,4 mm (drugi red ionako visi izvan ploče), redoslijed pinova SD modula kao na slici.",
    "Ako tvoj SD modul ima obrnut redoslijed pinova, stavi ga u J53…J58 tako da 3V3 bude desno, a žice CS…MISO prespoji obrnuto.",
    "Tračnice: rupe u stupcima 3–7, 9–13, … 57–61 (praznina na 8, 14, 20 …); svi spojevi su u postojećim rupama.",
    "Neki breadboardi imaju tračnice prekinute na sredini: provjeri (žica ili multimetar) da tračnica vodi cijelom dužinom.",
    "Slike modula: Fritzing dijelovi (ESP32-S3 dual USB: Peter Van Epp; MAX98357A: Adafruit, CC BY-SA). SD, C1, C2 nacrtani.",
]
for i, n in enumerate(notes):
    add(f'<text x="{OX+560}" y="{ty + 26 + i * 21}" class="note">{n}</text>')

TW = OX + NCOL * P + 200
TH = int(ty + 26 + len(rows) * 21 + 20)
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{TW}" height="{TH}" viewBox="0 0 {TW} {TH}">
<style>
text{{font-family:"DejaVu Sans",sans-serif}} .h{{font-size:24px;font-weight:bold;fill:#111}} .h2{{font-size:16px;font-weight:bold;fill:#222}}
.lbl{{font-size:13px;fill:#333}} .pin{{font-size:13px;font-weight:bold}} .pinv{{font-size:10px;font-weight:bold;fill:#222}}
.tiny{{font-size:9px;fill:#222}} .num{{font-size:10px;fill:#8a8478}} .rail{{font-size:12px;font-weight:bold;fill:#2d6bd6}}
.note{{font-size:12px;fill:#6b5a3e}}
</style>
<rect width="100%" height="100%" fill="#fbfaf7"/>
<text x="{OX}" y="40" class="h">Sleepy Master v5: spajanje na breadboardu (razvoj)</text>
<text x="{OX}" y="64" class="note">Pogled odozgo. Breadboard 63 stupca, polovice A–E i F–J, po dvije tračnice (rupe 3–61 u skupinama po 5); donje: unutarnja = masa, vanjska = 5 V.</text>
{chr(10).join(out)}
</svg>'''
OUT.write_text(svg, encoding="utf-8")
print(TW, TH)
