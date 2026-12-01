"""Draws docs/display-step-protoboard.svg: the display step on an 830-hole protoboard,
in the same layout and orientation as the real breadboard (column 1 on the right).
Run: python3 docs/protoboard_layout.py
"""
import os

P = 16                      # hole pitch in px (2.54 mm)
W, H = 1160, 1130
ROW = {"j": 375, "i": 391, "h": 407, "g": 423, "f": 439,
       "e": 487, "d": 503, "c": 519, "b": 535, "a": 551}
TOP_P, TOP_M = 320, 336     # rails under the display (not used)
BOT_M, BOT_P = 590, 606     # rails next to row a: - (GND) inner, + (3V3) outer


def x(c):                   # column 1 is on the right, as on the real board
    return 80 + (63 - c) * P


def hole(c, r):
    return x(c), ROW[r]


out = []
add = out.append
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Helvetica, Arial, sans-serif">')
add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
add('<text x="40" y="46" font-size="28" font-weight="bold" fill="#222">StrobeTuner: display step, your protoboard layout</text>')
add('<text x="40" y="72" font-size="15" fill="#555">Seen as in your photo: column 1 on the right, display at the top. '
    'Each column of 5 holes (f–j or a–e) is connected.</text>')

# ---- protoboard ----
add(f'<rect x="56" y="296" width="{x(1) - 56 + 30}" height="334" rx="10" fill="#f2f0ea" stroke="#c9c4b5"/>')
add(f'<rect x="56" y="457" width="{x(1) - 56 + 30}" height="14" fill="#e3dfd3"/>')
for y, col, dy in ((TOP_P, "#d62828", -9), (TOP_M, "#1d4ed8", 9), (BOT_M, "#1d4ed8", -9), (BOT_P, "#d62828", 9)):
    add(f'<line x1="66" y1="{y + dy}" x2="{x(1) + 20}" y2="{y + dy}" stroke="{col}" stroke-width="2"/>')
for c in range(1, 64):
    for y in (TOP_P, TOP_M, BOT_M, BOT_P):
        if c % 6 != 0:
            add(f'<rect x="{x(c) - 3}" y="{y - 3}" width="6" height="6" fill="#55534c"/>')
    for y in ROW.values():
        add(f'<rect x="{x(c) - 3}" y="{y - 3}" width="6" height="6" fill="#55534c"/>')
    if c % 5 == 0 or c == 1:
        add(f'<text x="{x(c)}" y="{ROW["e"] - 12}" font-size="10" fill="#888" text-anchor="middle">{c}</text>')
for r, y in ROW.items():
    add(f'<text x="66" y="{y + 4}" font-size="11" fill="#888" text-anchor="middle">{r}</text>')
add(f'<text x="44" y="{BOT_M + 6}" font-size="18" font-weight="bold" fill="#1d4ed8" text-anchor="middle">−</text>')
add(f'<text x="44" y="{BOT_P + 6}" font-size="16" font-weight="bold" fill="#d62828" text-anchor="middle">+</text>')

# ---- ESP32-S3: J3 in row j, J1 in row b, antenna toward the display, USB on the right ----
J1 = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18",
      "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "GND"]
J3 = ["GND", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37",
      "36", "35", "0", "45", "48", "47", "21", "20", "19", "GND", "GND"]
col_of = {}
for i, n in enumerate(J1):
    col_of.setdefault(n, 22 - i)
used = {"3V3", "GND", "6", "7", "8", "9", "10", "11", "12", "14"}
bx0, bx1 = x(22) - 32, x(1) + 30
add(f'<rect x="{bx0}" y="364" width="{bx1 - bx0}" height="180" rx="8" fill="#14213d" opacity="0.93"/>')
add(f'<rect x="{bx0 + 6}" y="400" width="26" height="110" rx="3" fill="#2b3a55"/>')
add(f'<text x="{bx0 + 19}" y="455" font-size="10" fill="#9fb0d0" text-anchor="middle" transform="rotate(-90 {bx0 + 19} 455)">antenna</text>')
add(f'<rect x="{bx1 - 6}" y="395" width="36" height="40" rx="5" fill="#b9bec7" stroke="#666"/>')
add(f'<rect x="{bx1 - 6}" y="470" width="36" height="40" rx="5" fill="#b9bec7" stroke="#666"/>')
add(f'<text x="{bx1 + 12}" y="458" font-size="11" fill="#444" text-anchor="middle">USB</text>')
for i, n in enumerate(J3):
    cx, cy = hole(22 - i, "j")
    add(f'<rect x="{cx - 4}" y="{cy - 4}" width="8" height="8" fill="#c2a35a" stroke="#7a5c00"/>')
    add(f'<text x="{cx}" y="{cy + 18}" font-size="9" fill="#8ea0c0" text-anchor="middle">{n}</text>')
for i, n in enumerate(J1):
    cx, cy = hole(22 - i, "b")
    on = n in used
    add(f'<rect x="{cx - 4}" y="{cy - 4}" width="8" height="8" fill="{"#ffd166" if on else "#c2a35a"}" stroke="#7a5c00"/>')
    add(f'<text x="{cx + 4}" y="{cy - 9}" font-size="11" font-weight="bold" fill="{"#ffd166" if on else "#8ea0c0"}" '
        f'transform="rotate(-90 {cx + 4} {cy - 9})">{n}</text>')
add(f'<text x="{(bx0 + bx1) / 2}" y="440" font-size="20" font-weight="bold" fill="#fff" text-anchor="middle">ESP32-S3</text>')
add(f'<text x="{(bx0 + bx1) / 2}" y="458" font-size="11" fill="#cfe0ff" text-anchor="middle">J3 (not used) in row j · J1 in row b</text>')

# ---- display: header in row j, columns 32..26, round part over the top rails ----
DISP = ["RST", "CS", "DC", "SDA", "SCL", "GND", "VCC"]
dcol = {n: 32 - i for i, n in enumerate(DISP)}
cxm = (x(32) + x(26)) / 2
add(f'<circle cx="{cxm}" cy="205" r="112" fill="#1e3a8a"/>')
add(f'<rect x="{cxm - 74}" y="270" width="148" height="122" rx="10" fill="#1e3a8a"/>')
add(f'<circle cx="{cxm}" cy="205" r="98" fill="#0b0b0b" stroke="#555" stroke-width="3"/>')
add(f'<text x="{cxm}" y="200" font-size="16" font-weight="bold" fill="#fff" text-anchor="middle">GC9A01</text>')
add(f'<text x="{cxm}" y="220" font-size="11" fill="#aaa" text-anchor="middle">7 pins, no BL</text>')
for n, c in dcol.items():
    hx, hy = hole(c, "j")
    add(f'<rect x="{hx - 4}" y="{hy - 4}" width="8" height="8" fill="#ffd166" stroke="#7a5c00"/>')
    add(f'<text x="{hx + 4}" y="{hy - 9}" font-size="10" font-weight="bold" fill="#fff" transform="rotate(-90 {hx + 4} {hy - 9})">{n}</text>')


def wire(points, color, w=4):
    d = "M " + " L ".join(f"{px},{py}" for px, py in points)
    add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>')
    for px, py in (points[0], points[-1]):
        add(f'<circle cx="{px}" cy="{py}" r="4.5" fill="{color}" stroke="#222" stroke-width="1"/>')


# ---- parts in the a-e half, left of the display ----
def resistor(c0, c1, r):
    (x0, y), (x1, _) = hole(c0, r), hole(c1, r)
    lo, hi = min(x0, x1), max(x0, x1)
    add(f'<line x1="{lo}" y1="{y}" x2="{hi}" y2="{y}" stroke="#9aa0a6" stroke-width="3"/>')
    add(f'<rect x="{lo + 12}" y="{y - 7}" width="{hi - lo - 24}" height="14" rx="5" fill="#ecd3a8" stroke="#8a6d3b"/>')
    for k, col in enumerate(("#8b4513", "#000", "#8b4513")):     # brown black brown = 100R
        add(f'<rect x="{lo + 20 + k * 7}" y="{y - 7}" width="3" height="14" fill="{col}"/>')


def led(ca, cc, r, name):
    (xa, y), (xc, _) = hole(ca, r), hole(cc, r)
    for xx in (xa, xc):
        add(f'<line x1="{xx}" y1="{y}" x2="{xx}" y2="{y - 14}" stroke="#777" stroke-width="2"/>')
    add(f'<circle cx="{(xa + xc) / 2}" cy="{y - 22}" r="12" fill="#ef4444" stroke="#333"/>')
    add(f'<line x1="{xc - 4}" y1="{y - 32}" x2="{xc - 4}" y2="{y - 12}" stroke="#333" stroke-width="2"/>')
    add(f'<text x="{(xa + xc) / 2}" y="{y - 40}" font-size="12" font-weight="bold" fill="#222" text-anchor="middle">{name}</text>')


resistor(40, 44, "b"); led(44, 45, "c", "LED1")
add(f'<text x="{x(42)}" y="{ROW["b"] + 20}" font-size="10" fill="#333" text-anchor="middle">100 Ω</text>')
resistor(48, 52, "b"); led(52, 53, "c", "LED2")
add(f'<text x="{x(50)}" y="{ROW["b"] + 20}" font-size="10" fill="#333" text-anchor="middle">100 Ω</text>')
wire([hole(45, "a"), (x(45), BOT_M)], "#222")
wire([hole(53, "a"), (x(53), BOT_M)], "#222")
(b0x, b0y), (b1x, b1y) = hole(58, "f"), hole(56, "e")
add(f'<rect x="{b0x - 8}" y="{b0y - 8}" width="{b1x - b0x + 16}" height="{b1y - b0y + 16}" rx="4" fill="#2f2f2f"/>')
add(f'<circle cx="{(b0x + b1x) / 2}" cy="{(b0y + b1y) / 2}" r="12" fill="#666" stroke="#111"/>')
for c in (56, 58):
    for r in ("e", "f"):
        hx, hy = hole(c, r)
        add(f'<rect x="{hx - 3}" y="{hy - 3}" width="6" height="6" fill="#c0c0c0"/>')
add(f'<text x="{(b0x + b1x) / 2}" y="{b0y - 14}" font-size="12" font-weight="bold" fill="#222" text-anchor="middle">button</text>')
wire([hole(58, "a"), (x(58), BOT_M)], "#222")

# ---- power ----
wire([hole(col_of["3V3"], "a"), (x(col_of["3V3"]), BOT_P)], "#d62828")
wire([hole(col_of["GND"], "a"), (x(col_of["GND"]), BOT_M)], "#222")
wire([hole(dcol["VCC"], "i"), (x(dcol["VCC"]), BOT_P)], "#d62828")
wire([hole(dcol["GND"], "i"), (x(dcol["GND"]), BOT_M)], "#222")

# ---- signal wires: from row a under each J1 pin, below the board, to the parts ----
SIG = [  # (gpio, dest col, dest row, colour, label, lane y)
    ("6", 56, "a", "#e85d04", "GPIO6 → button", 650),
    ("7", 40, "a", "#db2777", "GPIO7 → LED1 resistor", 672),
    ("8", 48, "a", "#0f766e", "GPIO8 → LED2 resistor", 694),
    ("9", dcol["DC"], "h", "#7e3fd6", "GPIO9 → DC", 724),
    ("10", dcol["CS"], "h", "#ef6c00", "GPIO10 → CS", 746),
    ("11", dcol["SDA"], "h", "#1565c0", "GPIO11 → SDA", 768),
    ("12", dcol["SCL"], "h", "#c99700", "GPIO12 → SCL", 790),
    ("14", dcol["RST"], "h", "#7a7f87", "GPIO14 → RST", 812),
]
for g, dc, dr, colr, label, ly in SIG:
    sc = col_of[g]
    wire([hole(sc, "a"), (x(sc), ly), (x(dc), ly), hole(dc, dr)], colr)
    add(f'<text x="{x(25)}" y="{ly - 5}" font-size="12" font-weight="bold" fill="{colr}">{label}</text>')

# ---- notes ----
notes = [
    "Check before you plug in (unplug USB while you wire):",
    "• Bottom rails: follow the red (+) and blue (−) lines on YOUR board. + = 3V3 from the ESP32, − = GND. Never 5V.",
    "• J1 pins are in the row next to the bottom rails. Use the one free hole beside each pin (row a here).",
    "• Display: each pin has 4 free holes toward the centre gap. Wire into any of them.",
    "• Match each wire by the printed labels. Column numbers are read from your photo and can be off by one.",
    "• The display has no BL pin: the backlight is always on, GPIO13 stays free.",
    "• LED: long leg toward the resistor. Button: if it acts as always pressed, turn it 90°.",
    "• GPIO4 and GPIO5 (columns 19 and 18) stay free for the encoder.",
]
add(f'<rect x="40" y="846" width="{W - 80}" height="{len(notes) * 28 + 22}" rx="10" fill="#fff4e6" stroke="#e85d04" stroke-width="2"/>')
for i, t in enumerate(notes):
    add(f'<text x="56" y="{874 + i * 28}" font-size="14" font-weight="{"bold" if i == 0 else "normal"}" fill="#222">{t}</text>')
add("</svg>")

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "display-step-protoboard.svg")
with open(path, "w") as f:
    f.write("\n".join(out))
print(path)
