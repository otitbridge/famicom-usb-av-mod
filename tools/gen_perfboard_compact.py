#!/usr/bin/env python3
"""Compact perfboard layouts (v1): A = inline on 56.5x32 mm, B = L-shape on D type 47x36 mm.

Usage: python3 tools/gen_perfboard_compact.py <out_dir>
All geometry in mm, board-relative, component-side view (x right, y down, y=0 = front edge).
"""
import os
import sys

P = 2.54
FONT = "Hiragino Sans, 'Hiragino Kaku Gothic ProN', 'Noto Sans JP', sans-serif"
COL = {
    "board": "#efe4c8", "edge": "#8a7a55", "pad": "#c9a063", "hole": "#5b4a2e",
    "VBUS": "#e67e22", "5V": "#d62728", "GND": "#222222", "VIDEO": "#b8860b",
    "AUDIO": "#1f77b4", "CC": "#8e44ad", "part": "#333333", "ghost": "#9a8f78",
    "note": "#555555", "sw": "#2a9d8f",
}

# Module geometry (approx.; see notes in the drawings)
USB_W, USB_D, USB_PIN_BACK = 20.0, 15.0, 2.3          # AE-USB2.0-TYPE-C (113080)
RCA_W, RCA_D, RCA_TOP_TO_PAD, RCA_PIN1, JACK_W, JACK_L, JACK_FRONT = 17.6, 17.1, 2.8, 5.7, 10.0, 19.5, 11.0
RCA_GND_X = 2.45                                       # GND column from left edge of AE-RCA-DIP
USB_ORDER = ["VBUS", "D-", "D+", "GND", "CC1", "CC2", "GND"]


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    def __init__(self):
        self.o = []

    def add(self, s):
        self.o.append(s)

    def text(self, x, y, t, size=1.3, color="#222", anchor="middle", weight="normal", halo=False):
        h = ' stroke="#ffffff" stroke-width="0.45" paint-order="stroke" stroke-linejoin="round"' if halo else ""
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                 f'font-weight="{weight}" font-family="{FONT}"{h}>{esc(t)}</text>')


class Design:
    def __init__(self, spec):
        self.__dict__.update(spec)

    def hx(self, c):
        return self.x0 + c * P

    def hy(self, r):
        return self.y0 + r * P


class View:
    def __init__(self, svg, d, bx, by, mirror):
        self.s, self.d, self.bx, self.by, self.m = svg, d, bx, by, mirror

    def X(self, x):
        return self.bx + (self.d.W - x if self.m else x)

    def Y(self, y):
        return self.by + y

    def H(self, c, r):
        return self.X(self.d.hx(c)), self.Y(self.d.hy(r))

    def rect(self, x, y, w, h, **kw):
        X0 = self.X(x + w) if self.m else self.X(x)
        a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
        self.s.add(f'<rect x="{X0:.2f}" y="{self.Y(y):.2f}" width="{w:.2f}" height="{h:.2f}" {a}/>')

    def circle(self, x, y, r, **kw):
        a = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
        self.s.add(f'<circle cx="{self.X(x):.2f}" cy="{self.Y(y):.2f}" r="{r}" {a}/>')

    def label(self, x, y, t, size=1.1, anchor="middle", color=None, weight="normal"):
        if self.m and anchor != "middle":
            anchor = "end" if anchor == "start" else "start"
        self.s.text(self.X(x), self.Y(y), t, size=size, color=color or COL["part"], anchor=anchor,
                    weight=weight, halo=True)


# ------------------------------------------------------------------ drawing
def draw_board(v, title):
    d, s = v.d, v.s
    v.rect(0, 0, d.W, d.H, fill=COL["board"], stroke=COL["edge"], stroke_width=0.4, rx=0.8)
    for (mx, my) in d.mounts:
        v.circle(mx, my, 1.6, fill="#ffffff", stroke=COL["edge"], stroke_width=0.3)
    for c in range(d.nc):
        for r in range(d.nr):
            if (c, r) in d.missing:
                continue
            x, y = v.H(c, r)
            if v.m:
                s.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.8" fill="{COL["pad"]}" opacity="0.5"/>')
            s.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.4" fill="{COL["hole"]}" opacity="0.5"/>')
    for c in range(d.nc):
        if c % 2 == 0 or c == d.nc - 1:
            s.text(v.X(d.hx(c)), v.Y(-10.0), str(c + 1), size=1.05, color=COL["note"])
    for r in range(d.nr):
        lx = v.bx - 6.5 if not v.m else v.bx + d.W + 6.5
        s.text(lx, v.Y(d.hy(r)) + 0.4, chr(65 + r), size=1.05, color=COL["note"])
    s.text(v.bx + d.W / 2, v.Y(-13.5), title, size=2.1, weight="bold")


def draw_modules(v, ghost):
    d = v.d
    col = COL["ghost"] if ghost else COL["part"]
    base = dict(stroke=col, stroke_width=0.25 if ghost else 0.35)
    if ghost:
        base["stroke_dasharray"] = "0.8,0.6"

    def R(x, y, w, h, fill, **kw):
        a = dict(base)
        a.update(kw)
        v.rect(x, y, w, h, fill="none" if ghost else fill, **a)

    # USB module
    u = d.usb
    if u["dir"] == "up":                       # connector toward front edge, pins in a row
        c0, r = u["col"], u["row"]
        cx = d.hx(c0 + 3)
        back = d.hy(r) + USB_PIN_BACK
        R(cx - USB_W / 2, back - USB_D, USB_W, USB_D, "#ffffff", rx=0.6)
        R(cx - 4.5, back - USB_D - 0.8, 9, 7.4, "#d9d9d9")
        if not ghost:
            v.label(cx, back - USB_D + 3.4, "USB-C", 1.3)
            v.label(cx, back - 5.6, "U1 USB-C(113080)", 1.05)
            for i, n in enumerate(USB_ORDER):
                v.label(d.hx(c0 + i), d.hy(r) - 1.3, n, 0.85)
    else:                                       # connector toward left edge, pins in a column
        c, r0 = u["col"], u["row"]
        cy = d.hy(r0 + 3)
        back = d.hx(c) + USB_PIN_BACK
        R(back - USB_D, cy - USB_W / 2, USB_D, USB_W, "#ffffff", rx=0.6)
        R(back - USB_D - 0.8, cy - 4.5, 7.4, 9, "#d9d9d9")
        if not ghost:
            v.label(back - USB_D + 3.2, cy + 0.4, "USB-C", 1.15)
            v.label(back - 11.5, cy - 6.2, "U1", 1.2)
            v.label(back - 11.5, cy + 6.6, "113080", 0.9)
            for i, n in enumerate(reversed(USB_ORDER)):
                v.label(d.hx(c) - 1.25, d.hy(r0 + i) + 0.3, n, 0.8, anchor="end")

    # RCA modules
    for g, a, name, code, fill in d.rca:
        left = d.hx(g) - RCA_GND_X
        top = d.hy(a) - 4 * P - RCA_TOP_TO_PAD
        R(left, top, RCA_W, RCA_D, "#ffffff", rx=0.6)
        jx = left + RCA_W / 2
        pin1 = top + RCA_PIN1
        R(jx - JACK_W / 2, pin1 - JACK_FRONT, JACK_W, JACK_L, fill, rx=1)
        if not ghost:
            v.label(jx, pin1 + 1.6, name, 1.2)
            v.label(jx, pin1 + 3.0, code, 0.9)
            v.label(jx, pin1 + 4.2, "+ AE-RCA-DIP", 0.9)
            v.label(d.hx(g), d.hy(a + 1) + 2.0, "GND", 0.85, color=COL["GND"])
            v.label(d.hx(g + 5), d.hy(a + 1) + 2.0, "HOT", 0.85)


def draw_parts(v, ghost):
    d, s = v.d, v.s
    col = COL["ghost"] if ghost else COL["part"]
    sw = 0.25 if ghost else 0.35
    dash = {"stroke_dasharray": "0.8,0.6"} if ghost else {}
    for p in d.parts:
        k = p["kind"]
        if k == "rstand":                                  # standing resistor: body over p["body"], lead to p["lead"]
            bc, br = p["body"]
            lc, lr = p["lead"]
            bx, by = d.hx(bc), d.hy(br)
            lx, ly = d.hx(lc), d.hy(lr)
            if not ghost:
                s.add(f'<path d="M{v.X(bx):.2f},{v.Y(by):.2f} Q{v.X((bx + lx) / 2 + (ly - by) * 0.35):.2f},'
                      f'{v.Y((by + ly) / 2 - (lx - bx) * 0.35):.2f} {v.X(lx):.2f},{v.Y(ly):.2f}" '
                      f'fill="none" stroke="{col}" stroke-width="0.3"/>')
            v.circle(bx, by, 0.95, fill="none" if ghost else "#cfe0f5", stroke=col, stroke_width=sw,
                     **({"stroke-dasharray": "0.6,0.4"} if ghost else {}))
        elif k == "ecap":
            (c1, r1), (c2, r2) = p["holes"]
            cx, cy = (d.hx(c1) + d.hx(c2)) / 2, (d.hy(r1) + d.hy(r2)) / 2
            v.circle(cx, cy, p["rad"], fill="none" if ghost else "#ffffff", stroke=col, stroke_width=sw,
                     **({"stroke-dasharray": "0.8,0.6"} if ghost else {}))
            if not ghost:
                pc, pr = p["plus"]
                v.label(d.hx(pc) + p.get("pdx", 1.3), d.hy(pr) + p.get("pdy", 0.5), "+", 1.3)
        elif k == "ccap":
            (c1, r1), (c2, r2) = p["holes"]
            cx, cy = (d.hx(c1) + d.hx(c2)) / 2, (d.hy(r1) + d.hy(r2)) / 2
            w, h = (2.4, 3.8) if c1 == c2 else (3.8, 2.4)
            v.rect(cx - w / 2, cy - h / 2, w, h, fill="none" if ghost else "#f6d7b0", stroke=col,
                   stroke_width=sw, rx=0.6, **dash)
        elif k == "ptc":
            (c1, r1), (c2, r2) = p["holes"]
            cx, cy = (d.hx(c1) + d.hx(c2)) / 2, (d.hy(r1) + d.hy(r2)) / 2
            w, h = (3.1, 13.94) if c1 == c2 else (13.94, 3.1)
            v.rect(cx - w / 2, cy - h / 2, w, h, fill="none" if ghost else "#ffffff", stroke=col,
                   stroke_width=sw, rx=0.8, **dash)
        if not ghost and "text" in p:
            for (tx, ty, t, size, anchor) in p["text"]:
                v.label(tx, ty, t, size, anchor=anchor)


def used_holes(d):
    u = set()
    for _, path in d.nets:
        u |= set(path)
    for p in d.parts:
        for key in ("body", "lead"):
            if key in p:
                u.add(p[key])
        u |= set(p.get("holes", []))
    u |= {h for h, _ in d.usb_pins}
    u |= set(d.rca_pins)
    u |= {h for h, _, _ in d.pads}
    return u


def draw_solder(v):
    d, s = v.d, v.s
    for net, path in d.nets:
        pts = " ".join(f"{v.H(c, r)[0]:.2f},{v.H(c, r)[1]:.2f}" for c, r in path)
        s.add(f'<polyline points="{pts}" fill="none" stroke="{COL[net]}" stroke-width="0.75" '
              f'stroke-linecap="round" stroke-linejoin="round" opacity="0.92"/>')
    for (c, r) in sorted(used_holes(d)):
        x, y = v.H(c, r)
        s.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.92" fill="{COL["pad"]}" stroke="#7a5a2a" stroke-width="0.2"/>')
        s.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="0.38" fill="{COL["hole"]}"/>')


def draw_pads(v, solder):
    d, s = v.d, v.s
    for (c, r), name, net in d.pads:
        x, y = v.H(c, r)
        color = COL[net]
        s.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.2" fill="none" stroke="{color}" stroke-width="0.45"/>')
    for (c, r), name, net, (dx, dy, anchor) in d.pad_labels:
        v.label(d.hx(c) + dx, d.hy(r) + dy, name, 1.0, anchor=anchor, color=COL[net], weight="bold")
    if not solder:
        for (c1, r1), (c2, r2) in d.jumpers:
            x1, y1 = v.H(c1, r1)
            x2, y2 = v.H(c2, r2)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 1.6
            s.add(f'<path d="M{x1:.2f},{y1:.2f} Q{mx:.2f},{my:.2f} {x2:.2f},{y2:.2f}" fill="none" '
                  f'stroke="{COL["sw"]}" stroke-width="0.4"/>')


def draw_pin_marks(v):
    d, s = v.d, v.s
    for (c, r) in [h for h, _ in d.usb_pins] + list(d.rca_pins):
        x, y = v.H(c, r)
        s.add(f'<rect x="{x - 0.55:.2f}" y="{y - 0.55:.2f}" width="1.1" height="1.1" fill="#555" opacity="0.85"/>')


def render(d, path):
    s = Svg()
    gap = 30
    left = 14
    top = 35
    W = left + d.W + gap + d.W + 12
    legend_h = 62
    H = top + d.H + 14 + legend_h
    W = max(W, 190)
    s.add(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.1f} {H:.1f}" width="{W * 8:.0f}" height="{H * 8:.0f}">')
    s.add(f'<title>{esc(d.title)}</title>')
    s.add(f'<rect x="0" y="0" width="{W:.1f}" height="{H:.1f}" fill="#ffffff"/>')
    s.text(6, 7, d.title, size=2.8, anchor="start", weight="bold")
    s.text(6, 11, d.subtitle, size=1.5, anchor="start", color=COL["note"])
    s.text(6, 14.2, d.orient, size=1.5, anchor="start", color=COL["note"])

    vc = View(s, d, left, top, False)
    vs = View(s, d, left + d.W + gap, top, True)
    draw_board(vc, "部品面（表）")
    draw_board(vs, "はんだ面（裏・左右反転）")
    draw_modules(vc, ghost=False)
    draw_parts(vc, ghost=False)
    draw_pin_marks(vc)
    draw_pads(vc, solder=False)
    draw_modules(vs, ghost=True)
    draw_parts(vs, ghost=True)
    draw_solder(vs)
    draw_pads(vs, solder=True)

    # legend
    ly = top + d.H + 14
    s.text(6, ly, "配線の色（はんだ面。スズめっき線・被覆線、交差なし）", size=1.6, anchor="start", weight="bold")
    items = [("VBUS", "VBUS（USB→F1→J2）"), ("5V", "+5V（J2→C1/C2→VCC）"), ("GND", "GND"),
             ("VIDEO", "映像（黄RCA→R3→C3→VIDEO）"), ("AUDIO", "音声（白RCA→R4→C4→AUDIO）"), ("CC", "CC1/CC2→R1/R2")]
    for i, (net, t) in enumerate(items):
        x = 6 + (i % 3) * 30
        y = ly + 3.6 + (i // 3) * 3.0
        s.add(f'<line x1="{x}" y1="{y - 0.45}" x2="{x + 4}" y2="{y - 0.45}" stroke="{COL[net]}" stroke-width="0.9" stroke-linecap="round"/>')
        s.text(x + 5, y, t, size=1.2, anchor="start")
    y = ly + 3.6 + 2 * 3.0
    s.add(f'<path d="M6,{y - 0.4} q2,-1.6 4,0" fill="none" stroke="{COL["sw"]}" stroke-width="0.45"/>')
    s.text(11, y, "J2 の仮ジャンパ（POWERスイッチ接続まで）", size=1.2, anchor="start")
    s.text(6, y + 4.2, "部品", size=1.5, anchor="start", weight="bold")
    plist = [
        "U1 USB-C DIP化キット 113080　F1 PTC MF-RX135/72-0　R1,R2 5.1kΩ（立て実装）",
        "C1 100µF　C2 0.1µF　C3 470µF（＋はメイン基板側）　R3 100Ω　C4 47µF（＋はメイン基板側）　R4 1kΩ",
        "J1 黄RCA / J4 白RCA（各 AE-RCA-DIP）　J2 POWERスイッチ線　J3 メイン基板への4本（VCC・GND・VIDEO・AUDIO）",
    ]
    for i, t in enumerate(plist):
        s.text(6, y + 7.2 + i * 2.6, t, size=1.15, anchor="start")
    nx = 6
    ny = y + 7.2 + 3 * 2.6 + 3.2
    s.text(nx, ny, "この図の仮定（現物で要確認）", size=1.5, anchor="start", weight="bold", color="#b03a2e")
    for i, t in enumerate(d.notes):
        s.text(nx, ny + 3.0 + i * 2.5, t, size=1.15, anchor="start")
    s.add("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(s.o))
    print("wrote", path)


# ------------------------------------------------------------------ designs
def rca_pins(rca):
    pins = []
    for g, a, *_ in rca:
        for c in (g, g + 5):
            for r in (a, a + 1):
                pins.append((c, r))
    return pins


COMMON_NOTES = [
    "・AE-RCA-DIP のピン位置は商品写真からの推定（左列GND・右列HOT、列間12.7mm）。上部の固定用パッドは使わない。",
    "・USB-C キット(113080)のピン順は 115426 の寸法図と同じと仮定。モジュール外形は図面値（20×15mm）。",
    "・抵抗は立て実装。胴体はモジュールの外側の穴に置き、折り返した足だけをモジュール寄りの穴へ入れる。",
    "・C3 は足ピッチ 3.5mm／C4 は 2mm を曲げて 2.54mm 刻みの穴へ。F1 は高さ約20mm（立て実装）。",
]

# --- A: inline on 56.5 x 32 (AE-FRSK120-UV-TH, 22 x 12 holes, phi 0.9, no mounting holes)
A = Design(dict(
    title="ユニバーサル基板 配置図 v1-A（横一列）— 56.5×32mm",
    subtitle="2026-11-22 ／ 秋月 112188 ユニバーサル基板 56.5×32mm（両面スルーホール・0.9mm厚・22×12穴・穴径0.9mm・取付穴なし）",
    orient="上辺＝ケース外側：USB-C・黄RCA・白RCA をすべて同じ面に出す",
    W=56.5, H=32.0, nc=22, nr=12, x0=(56.5 - 21 * P) / 2, y0=(32.0 - 11 * P) / 2,
    mounts=[], missing=set(),
    usb=dict(dir="up", col=0, row=4),
    rca=[(8, 4, "J1 黄 映像", "RJ-2410N/Y", "#fff7d6"), (16, 4, "J4 白 音声", "MJ-523-W", "#ffffff")],
))
A.usb_pins = [((i, 4), n) for i, n in enumerate(USB_ORDER)]
A.rca_pins = rca_pins(A.rca)
A.parts = [
    dict(kind="ptc", holes=[(0, 7), (0, 9)], text=[(A.hx(0) + 2.0, A.hy(6.4), "F1", 1.1, "start")]),
    dict(kind="rstand", body=(4, 7), lead=(4, 6)),
    dict(kind="rstand", body=(5, 7), lead=(5, 6),
         text=[(A.hx(4.5), A.hy(7) + 2.4, "R1 R2", 1.0, "middle"), (A.hx(4.5), A.hy(7) + 3.5, "5.1k", 0.9, "middle")]),
    dict(kind="ecap", holes=[(2, 9), (2, 10)], rad=2.5, plus=(2, 10), pdx=-1.6, pdy=1.0,
         text=[(A.hx(2), A.hy(9.5) + 0.4, "C1", 1.0, "middle")]),
    dict(kind="ccap", holes=[(4, 9), (4, 10)], text=[(A.hx(5.3), A.hy(9.5) + 0.4, "C2", 1.0, "start")]),
    dict(kind="rstand", body=(13, 7), lead=(13, 6), text=[(A.hx(13) + 1.5, A.hy(7) + 0.4, "R3 100Ω", 1.0, "start")]),
    dict(kind="ecap", holes=[(13, 9), (13, 10)], rad=4.0, plus=(13, 10), pdx=1.6, pdy=0.6,
         text=[(A.hx(13), A.hy(9.5), "C3", 1.2, "middle"), (A.hx(13), A.hy(9.5) + 1.4, "470µF", 0.95, "middle")]),
    dict(kind="rstand", body=(21, 7), lead=(21, 6), text=[(A.hx(21) - 1.5, A.hy(6.5) + 0.4, "R4 1kΩ", 1.0, "end")]),
    dict(kind="ecap", holes=[(20, 8), (20, 9)], rad=2.5, plus=(20, 9), pdx=1.4, pdy=0.9,
         text=[(A.hx(20) - 3.0, A.hy(8.5) + 0.4, "C4", 1.0, "end")]),
]
A.nets = [
    ("VBUS", [(0, 4), (0, 7)]), ("VBUS", [(0, 9), (0, 11)]),
    ("5V", [(1, 11), (2, 11), (2, 10), (4, 10)]), ("5V", [(2, 11), (3, 11)]),
    ("CC", [(4, 4), (4, 6)]), ("CC", [(5, 4), (5, 6)]),
    ("GND", [(4, 7), (6, 7)]), ("GND", [(6, 4), (6, 11)]), ("GND", [(2, 9), (6, 9)]),
    ("GND", [(6, 4), (8, 4)]), ("GND", [(8, 4), (8, 2), (16, 2), (16, 4)]),
    ("VIDEO", [(13, 5), (13, 6)]), ("VIDEO", [(13, 7), (13, 9)]), ("VIDEO", [(13, 10), (12, 10), (12, 11)]),
    ("AUDIO", [(21, 5), (21, 6)]), ("AUDIO", [(21, 7), (20, 7), (20, 8)]), ("AUDIO", [(20, 9), (20, 11)]),
]
A.pads = [((0, 11), "J2", "sw"), ((1, 11), "J2", "sw"), ((3, 11), "VCC", "5V"), ((6, 11), "GND", "GND"),
          ((12, 11), "VIDEO", "VIDEO"), ((20, 11), "AUDIO", "AUDIO")]
A.pad_labels = [((0.5, 11), "J2→SW", "sw", (0, 2.6, "middle")), ((3, 11), "VCC", "5V", (0, 2.6, "middle")),
                ((6, 11), "GND", "GND", (0, 2.6, "middle")), ((12, 11), "VIDEO", "VIDEO", (0, 2.6, "middle")),
                ((20, 11), "AUDIO", "AUDIO", (0, 2.6, "middle"))]
A.jumpers = [((0, 11), (1, 11))]
A.notes = COMMON_NOTES + [
    "・モジュール間のすき間は計算上 U1–J1 約0.25mm、J1–J4 約2.7mm。U1 は左へ約0.8mm、J4 は右へ約0.9mm はみ出す。",
    "・この基板は取付穴なし・穴径0.9mm。ピンヘッダは細ピン（106631）を使う。固定方法は別途検討。",
    "・C1–C3–J3 の後ろ側は 1〜2列の余裕あり。前側 A〜D 行はモジュールの下（GND の渡り線のみ）。",
]

# --- B: L-shape on D type 47 x 36 (AE-D1, 17 x 14 holes landscape, 4 holes missing near mounting holes)
B = Design(dict(
    title="ユニバーサル基板 配置図 v1-B（L字）— Dタイプ 47×36mm",
    subtitle="2026-11-22 ／ 秋月 108241 片面ユニバーサル基板 Dタイプ 47×36mm（17×14穴・取付穴2・穴径1.0mm）",
    orient="上辺＝ケース外側：黄RCA・白RCA ／ 左辺＝USB-C（側面へ出す）",
    W=47.0, H=36.0, nc=17, nr=14, x0=(47.0 - 16 * P) / 2, y0=(36.0 - 13 * P) / 2,
    mounts=[(2.5, 18.0), (44.5, 18.0)], missing={(0, 6), (0, 7), (16, 6), (16, 7)},
    usb=dict(dir="left", col=2, row=7),
    rca=[(3, 4, "J1 黄 映像", "RJ-2410N/Y", "#fff7d6"), (11, 4, "J4 白 音声", "MJ-523-W", "#ffffff")],
))
B.usb_pins = [((2, 7 + i), n) for i, n in enumerate(reversed(USB_ORDER))]   # top: GND, CC2, CC1, GND, D+, D-, VBUS
B.rca_pins = rca_pins(B.rca)
B.parts = [
    dict(kind="rstand", body=(4, 8), lead=(5, 8)),
    dict(kind="rstand", body=(4, 9), lead=(5, 9),
         text=[(B.hx(4.5), B.hy(10) + 0.9, "R2 R1", 1.0, "middle"), (B.hx(4.5), B.hy(10) + 2.0, "5.1k", 0.9, "middle")]),
    dict(kind="ptc", holes=[(5, 13), (7, 13)], text=[(B.hx(6), B.H + 2.6, "F1 PTC", 1.0, "middle")]),
    dict(kind="rstand", body=(8, 7), lead=(8, 6), text=[(B.hx(8) + 1.5, B.hy(7) + 0.4, "R3 100Ω", 1.0, "start")]),
    dict(kind="ecap", holes=[(8, 9), (8, 10)], rad=4.0, plus=(8, 10), pdx=1.6, pdy=0.6,
         text=[(B.hx(8), B.hy(9.5), "C3", 1.2, "middle"), (B.hx(8), B.hy(9.5) + 1.4, "470µF", 0.95, "middle")]),
    dict(kind="rstand", body=(15, 7), lead=(15, 6), text=[(B.hx(15) - 1.5, B.hy(7) + 0.4, "R4 1kΩ", 1.0, "end")]),
    dict(kind="ecap", holes=[(15, 8), (15, 9)], rad=2.5, plus=(15, 9), pdx=1.4, pdy=0.9,
         text=[(B.hx(15) - 2.9, B.hy(8.5) + 0.4, "C4", 1.0, "end")]),
    dict(kind="ecap", holes=[(12, 12), (12, 13)], rad=2.5, plus=(12, 13), pdx=1.3, pdy=1.1,
         text=[(B.hx(12), B.hy(12.5) + 0.4, "C1", 1.0, "middle")]),
    dict(kind="ccap", holes=[(14, 12), (14, 13)], text=[(B.hx(14), B.hy(11) - 0.3, "C2", 1.0, "middle")]),
]
B.nets = [
    ("VBUS", [(2, 13), (5, 13)]), ("VBUS", [(7, 13), (9, 13)]),
    ("5V", [(10, 13), (15, 13)]),
    ("CC", [(2, 8), (4, 8)]), ("CC", [(2, 9), (4, 9)]),
    ("GND", [(5, 9), (5, 7), (3, 7), (3, 5)]), ("GND", [(3, 6), (2, 6), (2, 7)]),
    ("GND", [(3, 4), (3, 2), (11, 2), (11, 4)]),
    ("GND", [(11, 5), (11, 6), (13, 6), (13, 12)]), ("GND", [(12, 12), (15, 12)]),
    ("VIDEO", [(8, 5), (8, 6)]), ("VIDEO", [(8, 7), (8, 9)]), ("VIDEO", [(8, 10), (8, 12)]),
    ("AUDIO", [(16, 5), (15, 5), (15, 6)]), ("AUDIO", [(15, 7), (15, 8)]), ("AUDIO", [(15, 9), (15, 11)]),
]
B.pads = [((9, 13), "J2", "sw"), ((10, 13), "J2", "sw"), ((15, 13), "VCC", "5V"), ((15, 12), "GND", "GND"),
          ((8, 12), "VIDEO", "VIDEO"), ((15, 11), "AUDIO", "AUDIO")]
B.pad_labels = [((9.5, 13), "J2→SW", "sw", (0, 3.0, "middle")), ((15, 13), "VCC", "5V", (1.6, 0.4, "start")),
                ((15, 12), "GND", "GND", (1.6, 0.4, "start")), ((8, 12), "VIDEO", "VIDEO", (-1.5, 0.4, "end")),
                ((15, 11), "AUDIO", "AUDIO", (1.6, 0.4, "start"))]
B.jumpers = [((9, 13), (10, 13))]
B.notes = COMMON_NOTES + [
    "・U1 は左辺から約4.4mm はみ出す（USB-C の口をケース側面の穴に合わせるため）。左の取付穴は U1 の下になるため使えない。",
    "・USB-C を左辺に出すと U1 のピン順は上から GND, CC2, CC1, GND, D+, D-, VBUS になる（反時計回りに90°回転）。",
    "・J4 の HOT 列（17列目）の下は取付穴のため穴がない（G・H行）。音声は 16列目へ移してから下へ。",
]

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    render(A, os.path.join(out, "perfboard_layout_v1a_inline.svg"))
    render(B, os.path.join(out, "perfboard_layout_v1b_lshape.svg"))
