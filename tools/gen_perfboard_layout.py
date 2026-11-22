#!/usr/bin/env python3
"""Generate a tentative perfboard layout SVG (component side + mirrored solder side)."""
import sys

OUT = sys.argv[1]

P = 2.54
BW, BH = 72.0, 47.0           # Akizuki C type
NC, NR = 25, 15               # assumed hole grid (to be checked on the real board)
MX = (BW - (NC - 1) * P) / 2  # grid margin x
MY = (BH - (NR - 1) * P) / 2  # grid margin y
HOLE_MOUNT = [(3, 3), (69, 3), (3, 44), (69, 44)]

FONT = "Hiragino Sans, 'Hiragino Kaku Gothic ProN', 'Noto Sans JP', sans-serif"

C = {
    "board": "#efe4c8", "edge": "#8a7a55", "pad": "#c9a063", "hole": "#5b4a2e",
    "VBUS": "#e67e22", "5V": "#d62728", "GND": "#222222", "VIDEO": "#b8860b",
    "AUDIO": "#1f77b4", "CC": "#8e44ad", "part": "#333333", "ghost": "#9a8f78",
    "note": "#555555",
}

out = []
def add(s): out.append(s)

def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def text(x, y, t, size=1.4, color="#222", anchor="middle", weight="normal", halo=False):
    h = ' stroke="#ffffff" stroke-width="0.45" paint-order="stroke" stroke-linejoin="round"' if halo else ""
    add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" '
        f'text-anchor="{anchor}" font-weight="{weight}" font-family="{FONT}"{h}>{esc(t)}</text>')

class View:
    def __init__(self, bx, by, mirror):
        self.bx, self.by, self.mirror = bx, by, mirror
    def x(self, xr):          # board-relative x (component-side coords) -> canvas
        return self.bx + (BW - xr if self.mirror else xr)
    def y(self, yr):
        return self.by + yr
    def hx(self, c):
        return self.x(MX + c * P)
    def hy(self, r):
        return self.y(MY + r * P)
    def h(self, c, r):
        return self.hx(c), self.hy(r)
    def rect(self, x0, y0, w, h, **kw):   # board-relative rect, mirrored as needed
        X0 = self.x(x0 + w) if self.mirror else self.x(x0)
        attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
        add(f'<rect x="{X0:.2f}" y="{self.y(y0):.2f}" width="{w:.2f}" height="{h:.2f}" {attrs}/>')

def gx(c): return MX + c * P   # board-relative hole coords
def gy(r): return MY + r * P

# ---------------------------------------------------------------- nets
# segments in grid coords (col, row), 0-based; row 0 = output edge (top)
NETS = [
    ("VBUS", [((1, 4), (1, 7))]),                                   # USB VBUS -> F1
    ("VBUS", [((1, 9), (1, 11))]),                                  # F1 out -> J2-1 (fused, before switch)
    ("5V",   [((2, 11), (2, 12)), ((2, 12), (5, 12)), ((5, 12), (5, 13)),
              ((3, 12), (3, 13)), ((5, 13), (6, 13))]),
    ("GND",  [((7, 4), (7, 14)), ((3, 14), (18, 14)), ((5, 10), (7, 10)),
              ((10, 5), (10, 14)), ((18, 5), (18, 14))]),
    ("CC",   [((5, 4), (5, 6)), ((6, 4), (6, 6))]),
    ("VIDEO", [((15, 5), (15, 7)), ((15, 9), (15, 10)), ((15, 12), (15, 13))]),
    ("AUDIO", [((23, 5), (23, 7)), ((23, 9), (23, 10)), ((23, 11), (23, 13))]),
]

# pins used by parts (for pads drawn on solder side)
USB_PINS = {1: "VBUS", 2: "D-", 3: "D+", 4: "GND", 5: "CC1", 6: "CC2", 7: "GND"}
# AE-RCA-DIP (from product photo): output pins GND = left column, HOT = right column,
# 2 pins each at 2.54 mm, columns 12.7 mm (5 pitch) apart, at the rear edge.
# Upper pad pairs (mechanical / unknown) sit 4 pitches above the output pins.
RCA = [(10, "J1 RCA黄 映像", "RJ-2410N/Y"), (18, "J4 RCA白 音声", "MJ-523-W")]
RCA_OUT_ROWS = (5, 6)
RCA_TOP_ROWS = (1, 2)
J3 = [(5, "VCC(+5V)", "5V"), (7, "GND", "GND"), (15, "VIDEO", "VIDEO"), (23, "AUDIO", "AUDIO")]

# ---------------------------------------------------------------- drawing helpers
def board(v, title):
    v.rect(0, 0, BW, BH, fill=C["board"], stroke=C["edge"], stroke_width=0.4, rx=1)
    for (mx, my) in HOLE_MOUNT:
        add(f'<circle cx="{v.x(mx):.2f}" cy="{v.y(my):.2f}" r="1.6" fill="#fff" stroke="{C["edge"]}" stroke-width="0.3"/>')
    for c in range(NC):
        for r in range(NR):
            x, y = v.h(c, r)
            if v.mirror:
                add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.85" fill="{C["pad"]}" opacity="0.55"/>')
            add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.42" fill="{C["hole"]}" opacity="0.55"/>')
    # grid labels: columns 1..25 on top, rows A..O on the outer side
    for c in range(NC):
        if c % 2 == 0 or c == NC - 1:
            text(v.hx(c), v.y(-1.2), str(c + 1), size=1.15, color=C["note"])
    for r in range(NR):
        lx = v.bx - 1.6 if not v.mirror else v.bx + BW + 1.6
        text(lx, v.hy(r) + 0.45, chr(65 + r), size=1.15, color=C["note"])
    text(v.bx + BW / 2, v.y(-4.2), title, size=2.3, weight="bold")
    # output edge marker
    add(f'<line x1="{v.bx:.2f}" y1="{v.y(-2.6):.2f}" x2="{v.bx + BW:.2f}" y2="{v.y(-2.6):.2f}" '
        f'stroke="{C["note"]}" stroke-width="0.25" stroke-dasharray="1,1"/>')

def part_outline(v, ghost=False):
    col = C["ghost"] if ghost else C["part"]
    sw = 0.25 if ghost else 0.35
    dash = ' stroke-dasharray="0.8,0.6"' if ghost else ""
    fill_body = "none" if ghost else "#ffffff"
    o = dict(fill=fill_body, stroke=col, stroke_width=sw)
    def R(x0, y0, w, h, **kw):
        d = dict(o); d.update(kw)
        attrs = " ".join(f'{k.replace("_", "-")}="{val}"' for k, val in d.items())
        X0 = v.x(x0 + w) if v.mirror else v.x(x0)
        add(f'<rect x="{X0:.2f}" y="{v.y(y0):.2f}" width="{w:.2f}" height="{h:.2f}" {attrs}{dash}/>')
    def circ(cx, cy, r):
        add(f'<circle cx="{v.x(cx):.2f}" cy="{v.y(cy):.2f}" r="{r}" fill="{fill_body}" stroke="{col}" stroke-width="{sw}"{dash}/>')
    def lbl(cx, cy, t, size=1.3, anchor="middle"):
        if not ghost:
            text(v.x(cx), v.y(cy), t, size=size, color=C["part"], anchor=anchor, halo=True)

    # U1: USB-C DIP kit (approx. 20 x 15 mm), pin row at row E (r=4), cols 2..8
    ux = gx(4); pin_y = gy(4)
    ub = pin_y + 1.9
    R(ux - 10, ub - 15, 20, 15, rx=0.6)
    R(ux - 4.5, ub - 15 - 0.8, 9, 7.4, fill="#d9d9d9" if not ghost else "none")
    lbl(ux, ub - 15 + 3.6, "USB-C", 1.4)
    lbl(ux, ub - 5.0, "U1 USB-C DIP化キット(113080)", 1.15)
    if not ghost:
        for c, name in USB_PINS.items():
            text(v.hx(c), v.hy(4) - 1.3, name, size=0.95, color=C["part"])

    # RCA jacks on AE-RCA-DIP (17.6 x 17.1), DIP8 pins rows C/F (r=2,5)
    for c0, name, code in RCA:
        cx = gx(c0 + 2.5)
        top = gy(RCA_TOP_ROWS[0]) - 2.8          # DIP board top edge (approx. from photo)
        R(cx - 8.8, top, 17.6, 17.1, rx=0.6)
        pin1 = top + 5.7                         # jack GND (barrel) lead, approx.
        R(cx - 5, pin1 - 11.0, 10, 19.5, rx=1,
          fill="#fff7d6" if (not ghost and "黄" in name) else ("#ffffff" if not ghost else "none"))
        lbl(cx, pin1 + 1.0, name, 1.3)
        lbl(cx, pin1 + 2.6, code, 1.0)
        lbl(cx, pin1 + 3.9, "+ AE-RCA-DIP", 1.0)
        if not ghost:
            text(v.hx(c0), v.hy(RCA_OUT_ROWS[1]) + 2.0, "GND", size=0.95, color=C["GND"], halo=True)
            text(v.hx(c0 + 5), v.hy(RCA_OUT_ROWS[1]) + 2.0, "HOT", size=0.95, color=C["part"], halo=True)
        # upper pad pairs: mechanical, exact offset unknown -> dashed markers
        for d in (0, 5):
            for r in RCA_TOP_ROWS:
                add(f'<rect x="{v.hx(c0 + d) - 0.7:.2f}" y="{v.hy(r) - 0.7:.2f}" width="1.4" height="1.4" '
                    f'fill="none" stroke="{col}" stroke-width="0.2" stroke-dasharray="0.4,0.3"/>')

    # F1 PTC (standing, 13.9 x 3.1 footprint), leads at (1,7)-(1,9)
    R(gx(1) - 1.55, gy(8) - 6.97, 3.1, 13.94, rx=0.8)
    lbl(gx(1) + 2.2, gy(6.2), "F1", 1.3, anchor="start")
    lbl(gx(1) + 2.2, gy(6.2) + 1.6, "PTC", 1.0, anchor="start")
    lbl(gx(1) + 2.2, gy(6.2) + 2.9, "MF-RX135", 1.0, anchor="start")

    # resistors (vertical, 4 pitch)
    for c, r0, r1, name in [(5, 6, 10, "R1 5.1k"), (6, 6, 10, "R2 5.1k"), (15, 7, 9, "R3 100Ω"), (23, 7, 9, "R4 1kΩ")]:
        if not ghost:
            add(f'<line x1="{v.hx(c):.2f}" y1="{v.hy(r0):.2f}" x2="{v.hx(c):.2f}" y2="{v.hy(r1):.2f}" stroke="{col}" stroke-width="0.3"/>')
        mid = (gy(r0) + gy(r1)) / 2
        R(gx(c) - 0.9, mid - 1.65, 1.8, 3.3, rx=0.5, fill="#cfe0f5" if not ghost else "none")
    lbl(gx(5.5), gy(10) + 2.2, "R1 R2", 1.1)
    lbl(gx(5.5), gy(10) + 3.5, "5.1kΩ", 1.0)
    lbl(gx(15) - 1.4, gy(8) + 0.4, "R3 100Ω", 1.1, anchor="end")
    lbl(gx(23) - 1.4, gy(8) + 0.4, "R4 1kΩ", 1.1, anchor="end")

    # C3 470uF (phi 8) between (9,10)-(9,12)
    circ(gx(15), gy(11), 4.0)
    lbl(gx(15), gy(11) - 0.2, "C3", 1.3)
    lbl(gx(15), gy(11) + 1.3, "470µF", 1.0)
    lbl(gx(15) + 1.6, gy(12) + 0.2, "+", 1.5)
    # C4 47uF (phi 5) between (19,11)-(19,12)
    circ(gx(23), gy(10.5), 2.5)
    lbl(gx(23) - 3.2, gy(10.5) + 0.4, "C4 47µF", 1.1, anchor="end")
    lbl(gx(23) + 1.3, gy(11) + 0.6, "+", 1.4)
    # C1 100uF (phi 5) between (3,13)-(3,14)
    circ(gx(3), gy(13.5), 2.5)
    lbl(gx(3) - 3.0, gy(13.5) + 0.4, "C1", 1.2, anchor="end")
    lbl(gx(3) - 3.0, gy(13.5) + 1.8, "100µF", 1.0, anchor="end")
    lbl(gx(3) + 1.2, gy(13) - 0.6, "+", 1.4)
    # C2 0.1uF ceramic between (6,13)-(6,14)
    R(gx(6) - 1.25, gy(13.5) - 2.0, 2.5, 4.0, rx=0.6, fill="#f6d7b0" if not ghost else "none")
    lbl(gx(6), gy(12) + 0.3, "C2 0.1µF", 1.1)
    # J2 POWER SW 2-pin (1,11)-(2,11)
    R(gx(1) - 1.27, gy(11) - 1.27, 2 * P, P, rx=0.3, fill="#eeeeee" if not ghost else "none")
    lbl(gx(1.5), gy(11) + 2.9, "J2", 1.1)

    if not ghost:
        # J2 temporary jumper
        add(f'<path d="M{v.hx(1):.2f},{v.hy(11):.2f} q{(1.27 if not v.mirror else -1.27):.2f},-2 {(P if not v.mirror else -P):.2f},0" '
            f'fill="none" stroke="#2a9d8f" stroke-width="0.4"/>')

def pads_and_nets(v):
    used = set()
    for net, segs in NETS:
        for a, b in segs:
            used.add(a); used.add(b)
    # extra used pins (part leads with no wire on that hole listed)
    extra = [(c, 4) for c in USB_PINS] \
        + [(c0 + d, r) for c0, _, _ in RCA for d in (0, 5) for r in RCA_OUT_ROWS] \
        + [(1, 7), (1, 9), (2, 11), (1, 11),
        (5, 6), (5, 10), (6, 6), (6, 10), (15, 7), (15, 9), (23, 7), (23, 9), (15, 10), (15, 12),
        (23, 10), (23, 11), (3, 13), (3, 14), (6, 13), (6, 14)] + [(c, 13) for c, _, _ in J3]
    used |= set(extra)
    for net, segs in NETS:
        for a, b in segs:
            x1, y1 = v.h(*a); x2, y2 = v.h(*b)
            add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{C[net]}" '
                f'stroke-width="0.75" stroke-linecap="round" opacity="0.92"/>')
    for (c, r) in sorted(used):
        x, y = v.h(c, r)
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.95" fill="{C["pad"]}" stroke="#7a5a2a" stroke-width="0.2"/>')
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.4" fill="{C["hole"]}"/>')
    # J3 wire pads emphasised
    for c, name, net in J3:
        x, y = v.h(c, 13)
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.25" fill="none" stroke="{C[net]}" stroke-width="0.45"/>')

def j3_labels(v):
    for c, name, net in J3:
        x = v.hx(c)
        add(f'<line x1="{x:.2f}" y1="{v.hy(13) + 1.3:.2f}" x2="{x:.2f}" y2="{v.y(BH) + 2.0:.2f}" stroke="{C[net]}" stroke-width="0.35" stroke-dasharray="0.8,0.5"/>')
    names = {5: "VCC", 7: "GND", 15: "VIDEO", 23: "AUDIO"}
    for c, name, net in J3:
        text(v.hx(c), v.y(BH) + 3.6, names[c], size=1.15, color=C[net], weight="bold")
    xm = (v.hx(5) + v.hx(23)) / 2
    text(xm, v.y(BH) + 5.4, "J3：メイン基板（旧RF基板の接続部）へ", size=1.2, color=C["note"])
    # J2 wire note
    x = v.hx(1.5)
    text(x, v.y(BH) + 3.6, "J2", size=1.15, color="#2a9d8f", weight="bold")
    text(x, v.y(BH) + 5.4, "→POWER SW", size=1.05, color="#2a9d8f")

def solder_labels(v):
    # a few net labels on the solder side
    def L(c, r, t, net, dx=0.0, dy=-1.4, anchor="middle"):
        x, y = v.h(c, r)
        text(x + (dx if not v.mirror else -dx), y + dy, t, size=1.0, color=C[net], anchor=anchor, weight="bold", halo=True)
    L(1, 5.5, "VBUS", "VBUS", dx=-1.6, dy=0.3, anchor="end" if not v.mirror else "start")
    L(3.5, 12, "+5V", "5V", dy=-0.9)
    L(12.5, 14, "GND", "GND", dy=-0.9)
    L(23, 12, "AUDIO", "AUDIO", dx=1.4, dy=0.4, anchor="end")
    L(15, 6.5, "VIDEO", "VIDEO", dx=1.4, dy=0.4, anchor="end")
    L(5.5, 5, "CC", "CC", dy=0.2)

# ---------------------------------------------------------------- canvas
W, H = 186, 150
add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W * 8}" height="{H * 8}">')
add(f'<title>ユニバーサル基板 配置図（仮）</title>')
add(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#ffffff"/>')
text(6, 7, "ユニバーサル基板 配置図（仮 v0）— HVC-CPU-07 USB-C給電・コンポジットAV", size=3.0, anchor="start", weight="bold")
text(6, 11, "2026-11-22 ／ 秋月 Cタイプ 72×47mm ／ 2.54mmピッチ ／ 上辺＝ケース外側（コネクタを出す側）", size=1.6, anchor="start", color=C["note"])

top = 21
vc = View(8, top, mirror=False)
vs = View(100, top, mirror=True)
board(vc, "部品面（表）")
board(vs, "はんだ面（裏・左右反転）")
part_outline(vc)
part_outline(vs, ghost=True)
pads_and_nets(vs)
for (c, r) in [(c, 4) for c in USB_PINS] + [(c0 + d, r) for c0, _, _ in RCA for d in (0, 5) for r in RCA_OUT_ROWS]:
    x, y = vc.h(c, r)
    add(f'<rect x="{x - 0.6:.2f}" y="{y - 0.6:.2f}" width="1.2" height="1.2" fill="#555" opacity="0.8"/>')
solder_labels(vs)
# component side: show used holes subtly + jumper already drawn
j3_labels(vc)
j3_labels(vs)

# ---------------------------------------------------------------- legend
ly = top + BH + 12
text(8, ly, "配線の色（はんだ面。スズめっき線・被覆線で配線、交差なし）", size=1.7, anchor="start", weight="bold")
items = [("VBUS", "VBUS（USB → F1 → J2-1）"), ("5V", "+5V（J2-2 → C1/C2 → J3 VCC）"),
         ("GND", "GND（USB・RCAのGND列・C1/C2・J3）"), ("VIDEO", "映像（J3 → C3 → R3 → 黄RCA）"),
         ("AUDIO", "音声（J3 → C4 → R4 → 白RCA）"), ("CC", "CC1/CC2 → R1/R2 → GND")]
for i, (net, t) in enumerate(items):
    x = 8 + (i % 2) * 44
    y = ly + 4 + (i // 2) * 3.4
    add(f'<line x1="{x}" y1="{y - 0.5}" x2="{x + 5}" y2="{y - 0.5}" stroke="{C[net]}" stroke-width="0.9" stroke-linecap="round"/>')
    text(x + 6.5, y, t, size=1.35, anchor="start")
y = ly + 4 + 3 * 3.4
add(f'<path d="M8,{y - 0.5} q2.5,-2 5,0" fill="none" stroke="#2a9d8f" stroke-width="0.5"/>')
text(14.5, y, "J2 の仮ジャンパ（POWERスイッチ接続まで）", size=1.35, anchor="start")

text(8, y + 6, "部品", size=1.7, anchor="start", weight="bold")
parts = [
    "U1  USB-C DIP化キット 113080（ピン: VBUS, D-, D+, GND, CC1, CC2, GND）",
    "F1  PTC MF-RX135/72-0　　R1, R2  5.1kΩ（CC1/CC2 → GND）",
    "C1  100µF/16V　C2  0.1µF　（+5V–GND、J3の近く）",
    "C3  470µF/16V ＋ R3  100Ω → J1 黄RCA（C3の＋はメイン基板側）",
    "C4  47µF/16V ＋ R4  1kΩ → J4 白RCA（C4の＋はメイン基板側）",
    "J1/J4  RCAジャック ＋ AE-RCA-DIP　J2  POWER SW　J3  メイン基板への4本",
]
for i, t in enumerate(parts):
    text(8, y + 9.5 + i * 2.9, t, size=1.3, anchor="start")

nx = 100
text(nx, ly, "この図の仮定（現物で要確認）", size=1.7, anchor="start", weight="bold", color="#b03a2e")
notes = [
    "1. 穴数を 25列×15行（A〜O）と仮定。実物の穴数・位置で修正する。",
    "2. U1 のピン順は 115426 の寸法図と同じと仮定。113080 の現物で確認。",
    "3. AE-RCA-DIP は商品写真から推定（左列GND・右列HOT、列間12.7mm）。",
    "    上部の固定用パッド（点線）は位置・接続先が未確認。現物で確認。",
    "4. U1・RCA の前面と基板端の位置関係は現物合わせ。基板は切断も可。",
    "5. F1（PTC）は高さ約20mm。ケース高さが足りなければ寝かせて実装。",
    "6. C3・C4 は足ピッチ 3.5mm／2mm を曲げて 2.54mm 刻みの穴へ。",
    "7. U1 の D-/D+ と GND（4番）は固定用（配線なし）。",
    "8. USBの2本のGNDは基板内で接続済み（秋月資料）のため7番のみ配線。",
    "9. ケース内の置き場所・POWERスイッチ位置が決まったら配置を見直す。",
]
for i, t in enumerate(notes):
    text(nx, ly + 4 + i * 2.9, t, size=1.3, anchor="start")

add('</svg>')
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("wrote", OUT)
