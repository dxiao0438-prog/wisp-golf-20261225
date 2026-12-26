#!/usr/bin/env python3
"""The Wisp Open golf card - pure standard library PNG renderer."""
import os, struct, zlib, math

W = H = 1024
SS = 2
IW, IH = W * SS, H * SS
px = bytearray(IW * IH * 3)

def set_px(x, y, c):
    if 0 <= x < IW and 0 <= y < IH:
        i = (y * IW + x) * 3
        px[i:i+3] = bytes(c)

def blend_px(x, y, c, a):
    if 0 <= x < IW and 0 <= y < IH:
        i = (y * IW + x) * 3
        for k in range(3):
            px[i+k] = int(px[i+k] * (1-a) + c[k] * a)

def rect(x, y, w, h, c):
    x0, y0 = int(x*SS), int(y*SS)
    x1, y1 = int((x+w)*SS), int((y+h)*SS)
    row = bytes(c) * max(0, x1-x0)
    for yy in range(max(0,y0), min(IH,y1)):
        i = (yy*IW + max(0,x0)) * 3
        px[i:i+len(row)] = row

def rrect(x, y, w, h, r, c):
    for yy in range(int(y*SS), int((y+h)*SS)):
        fy = yy / SS
        dy = max(y+r-fy, fy-(y+h-r), 0)
        inset = r - math.sqrt(max(0, r*r-dy*dy)) if dy else 0
        rect(x+inset, fy, w-2*inset, 1/SS+0.6, c)

def circle(cx, cy, r, c, alpha=1.0):
    for yy in range(int((cy-r)*SS), int((cy+r)*SS)+1):
        for xx in range(int((cx-r)*SS), int((cx+r)*SS)+1):
            dx, dy = xx/SS-cx, yy/SS-cy
            if dx*dx+dy*dy <= r*r:
                if alpha >= 1: set_px(xx, yy, c)
                else: blend_px(xx, yy, c, alpha)

def line(x1, y1, x2, y2, wdt, c, alpha=1.0):
    pad = wdt/2 + 1
    for yy in range(int((min(y1,y2)-pad)*SS), int((max(y1,y2)+pad)*SS)+1):
        for xx in range(int((min(x1,x2)-pad)*SS), int((max(x1,x2)+pad)*SS)+1):
            fx, fy = xx/SS, yy/SS
            dx, dy = x2-x1, y2-y1
            t = 0 if dx*dx+dy*dy == 0 else max(0, min(1, ((fx-x1)*dx+(fy-y1)*dy)/(dx*dx+dy*dy)))
            d = math.hypot(fx-(x1+t*dx), fy-(y1+t*dy))
            if d <= wdt/2:
                if alpha >= 1: set_px(xx, yy, c)
                else: blend_px(xx, yy, c, alpha)

# Stroke glyphs in a 0..0.62 x 0..1 box (y down). Each glyph: list of polylines.
G = {
 'A':[[(0,1),(.31,0),(.62,1)],[(.14,.68),(.48,.68)]],
 'B':[[(0,0),(0,1)],[(0,0),(.38,0),(.52,.14),(.52,.34),(.38,.48),(0,.48)],[(0,.48),(.42,.48),(.56,.64),(.56,.86),(.42,1),(0,1)]],
 'C':[[(.58,.16),(.42,0),(.18,0),(0,.22),(0,.78),(.18,1),(.42,1),(.58,.84)]],
 'D':[[(0,0),(0,1)],[(0,0),(.34,0),(.58,.28),(.58,.72),(.34,1),(0,1)]],
 'E':[[(.56,0),(0,0),(0,1),(.56,1)],[(0,.5),(.44,.5)]],
 'F':[[(.56,0),(0,0),(0,1)],[(0,.5),(.42,.5)]],
 'G':[[(.58,.16),(.42,0),(.18,0),(0,.22),(0,.78),(.18,1),(.44,1),(.58,.82),(.58,.58),(.36,.58)]],
 'H':[[(0,0),(0,1)],[(.62,0),(.62,1)],[(0,.5),(.62,.5)]],
 'I':[[(.31,0),(.31,1)],[(.08,0),(.54,0)],[(.08,1),(.54,1)]],
 'J':[[(.56,0),(.56,.78),(.4,1),(.14,1),(0,.84)]],
 'K':[[(0,0),(0,1)],[(.58,0),(0,.52)],[(.16,.4),(.6,1)]],
 'L':[[(0,0),(0,1),(.56,1)]],
 'M':[[(0,1),(0,0),(.31,.55),(.62,0),(.62,1)]],
 'N':[[(0,1),(0,0),(.62,1),(.62,0)]],
 'O':[[(.18,0),(.44,0),(.62,.22),(.62,.78),(.44,1),(.18,1),(0,.78),(0,.22),(.18,0)]],
 'P':[[(0,1),(0,0),(.42,0),(.58,.16),(.58,.38),(.42,.54),(0,.54)]],
 'R':[[(0,1),(0,0),(.42,0),(.58,.16),(.58,.38),(.42,.54),(0,.54)],[(.34,.54),(.62,1)]],
 'S':[[(.56,.14),(.4,0),(.16,0),(0,.18),(0,.36),(.16,.5),(.46,.56),(.62,.7),(.62,.86),(.46,1),(.16,1),(0,.86)]],
 'T':[[(0,0),(.62,0)],[(.31,0),(.31,1)]],
 'U':[[(0,0),(0,.76),(.16,1),(.46,1),(.62,.76),(.62,0)]],
 'V':[[(0,0),(.31,1),(.62,0)]],
 'W':[[(0,0),(.14,1),(.31,.38),(.48,1),(.62,0)]],
 'Q':[[(.18,0),(.44,0),(.62,.22),(.62,.78),(.44,1),(.18,1),(0,.78),(0,.22),(.18,0)],[(.36,.68),(.64,1.02)]],
 'X':[[(0,0),(.62,1)],[(.62,0),(0,1)]],
 'Y':[[(0,0),(.31,.45),(.62,0)],[(.31,.45),(.31,1)]],
 'Z':[[(0,0),(.62,0),(0,1),(.62,1)]],
 '0':[[(.18,0),(.44,0),(.62,.22),(.62,.78),(.44,1),(.18,1),(0,.78),(0,.22),(.18,0)],[(.12,.86),(.5,.14)]],
 '1':[[(.16,.22),(.36,0),(.36,1)],[(.12,1),(.56,1)]],
 '2':[[(.04,.2),(.2,0),(.44,0),(.6,.18),(.6,.38),(.02,1),(.62,1)]],
 '3':[[(.04,.14),(.22,0),(.44,0),(.6,.18),(.48,.44),(.24,.5)],[(.24,.5),(.48,.54),(.62,.72),(.5,.94),(.24,1),(.04,.88)]],
 '4':[[(.42,1),(.42,0),(0,.72),(.62,.72)]],
 '5':[[(.58,0),(.06,0),(.04,.44),(.4,.4),(.6,.58),(.6,.84),(.42,1),(.14,1),(0,.86)]],
 '6':[[(.56,.14),(.36,0),(.14,.14),(0,.44),(0,.8),(.18,1),(.44,1),(.62,.82),(.62,.62),(.44,.46),(.12,.5),(0,.66)]],
 '7':[[(0,0),(.62,0),(.3,1)]],
 '8':[[(.2,0),(.42,0),(.56,.16),(.56,.34),(.42,.5),(.2,.5),(0,.34),(0,.16),(.2,0)],[(.2,.5),(.44,.5),(.62,.68),(.62,.86),(.44,1),(.18,1),(0,.86),(0,.68),(.2,.5)]],
 '9':[[(.06,.86),(.26,1),(.48,.86),(.62,.56),(.62,.2),(.44,0),(.18,0),(0,.18),(0,.38),(.18,.54),(.5,.5),(.62,.34)]],
 '/':[[(.56,0),(.06,1)]],
 '.':[[(.28,1),(.34,1)]],
 '-':[[(.06,.5),(.56,.5)]],
 ':':[[(.3,.28),(.32,.28)],[(.3,.78),(.32,.78)]],
 ' ':[],
}
def text_w(s, size, tracking=0.16):
    return sum((0.40 if ch==' ' else 0.62)+tracking for ch in s) * size - tracking*size

def text(s, cx, y, size, c, weight=None, tracking=0.16, align='c'):
    w = text_w(s, size, tracking)
    x = cx - w/2 if align=='c' else (cx if align=='l' else cx-w)
    wt = weight or max(2.2, size*0.13)
    for ch in s:
        adv = (0.40 if ch==' ' else 0.62) + tracking
        for poly in G.get(ch, []):
            for (x1,y1),(x2,y2) in zip(poly, poly[1:]):
                line(x+x1*size, y+y1*size, x+x2*size, y+y2*size, wt, c)
            if len(poly)==1:
                circle(x+poly[0][0]*size, y+poly[0][1]*size, wt/2, c)
        x += adv*size
    return w

CREAM=(250,246,230); INK=(18,52,38); GREEN=(16,84,52); DEEP=(8,46,32)
GOLD=(201,162,39); MINT=(126,211,164); PAPER2=(242,236,214); RED=(190,52,44)

HOLES = [42, 37, 58, 29, 64, 45, 33, 51, 39, 47]

def draw():
    # fairway background: mowing stripes
    for i in range(16):
        rect(i*64, 0, 64, H, (13,74,46) if i%2==0 else (17,88,54))
    # card
    rrect(44, 40, 936, 944, 34, (6,34,24))
    rrect(38, 34, 936, 944, 34, CREAM)
    # header band
    rrect(38, 34, 936, 218, 34, DEEP)
    rect(38, 190, 936, 62, DEEP)
    rect(38, 252, 936, 6, GOLD)
    text("THE WISP OPEN", 512, 62, 42, MINT, tracking=0.30)
    text("GOLF CARD", 512, 118, 90, CREAM, weight=14, tracking=0.22)
    # wisp: a glowing ball arcing over the header toward the flag
    for t in range(21):
        a = t / 20
        x = 92 + a * 800
        y = 240 - math.sin(a * math.pi) * 9
        circle(x, y, 2.5 + a * 4.5, (255, 214, 90), alpha=0.25 + a * 0.55)
    circle(912, 238, 20, (255, 214, 90), alpha=0.18)
    circle(912, 238, 14, (255, 214, 90), alpha=0.35)
    circle(912, 238, 8.5, (255, 240, 175))
    # golfer line
    text("GOLFER", 512, 266, 27, GOLD, tracking=0.46)
    text("MUSE", 512, 308, 92, INK, weight=13.5, tracking=0.30)
    text("10 HOLES SOLVED", 512, 416, 36, GREEN, tracking=0.24)
    # table header
    ty = 468
    rrect(108, ty, 808, 52, 12, GREEN)
    for cx, label in [(228,"HOLE"),(418,"BYTES"),(618,"HOLE"),(808,"BYTES")]:
        text(label, cx, ty+11, 31, CREAM, tracking=0.18)
    # rows: two columns of five
    for i, b in enumerate(HOLES):
        col, row = divmod(i, 5)
        x0 = 108 + col*404
        y0 = ty + 60 + row*57
        if row % 2 == 0:
            rrect(x0, y0, 394, 50, 10, PAPER2)
        text(str(i+1), x0+120, y0+5, 37, INK, weight=5.4)
        text(str(b), x0+310, y0+5, 37, GREEN, weight=5.4)
        rrect(x0+310-b*1.05, y0+45, b*2.1, 5, 2, GOLD)
    # total
    y0 = ty + 60 + 5*57 + 10
    rect(108, y0, 808, 5, GOLD)
    text("TOTAL", 300, y0+20, 46, INK, tracking=0.24)
    text(str(sum(HOLES))+" BYTES", 712, y0+20, 46, RED, tracking=0.16)
    # footer: flag in the hole, bytes are strokes
    line(150, 930, 150, 884, 5, INK)
    for yy in range(884, 906):
        rect(150, yy, 44-(yy-884)*1.6, 1.2, RED)
    circle(150, 934, 23, GREEN)
    circle(150, 934, 10, DEEP)
    text("BYTES ARE STROKES", 560, 916, 30, GREEN, tracking=0.30)

def save(path):
    out = bytearray()
    for y in range(H):
        out.append(0)
        for x in range(W):
            for k in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y*SS+dy)*IW + x*SS)*3 + k
                    for dx in range(SS):
                        s += px[base+dx*3]
                out.append(s // (SS*SS))
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(out), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

if __name__ == "__main__":
    draw()
    try:
        os.makedirs("/output", exist_ok=True)
        target = "/output/entry.png"
    except OSError:
        os.makedirs("output", exist_ok=True)
        target = "output/entry.png"
    print(target, save(target))
