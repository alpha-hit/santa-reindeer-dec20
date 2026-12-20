#!/usr/bin/env python3
"""One wordless picture, drawn from scratch with the Python standard library.

Scene: a reindeer sprawled belly-up in Santa's sleigh seat, head pillowed
on a gift box, its harness collar half on and the loose strap held by a
waiting, foot-tapping Santa on a snowy rooftop. No text anywhere.
Output: $MAKEFUN_OUTPUT_DIR/entry.png (1024x1024 PNG).
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersample factor for anti-aliased edges
SW, SH = W * SS, H * SS
buf = bytearray(SW * SH * 3)


def _set(x, y, c):
    if 0 <= x < SW and 0 <= y < SH:
        i = (y * SW + x) * 3
        buf[i:i + 3] = bytes(c)


def _row(x0, x1, y, c):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0); x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)


def poly(pts, c):
    """Scanline polygon fill. pts in 1024-space."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]; x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _row(int(xs[i]), int(xs[i + 1]), y, c)


def ellipse(cx, cy, rx, ry, c, rot=0.0):
    """Filled rotated ellipse via polygon approximation."""
    pts = []
    for i in range(72):
        a = 2 * math.pi * i / 72
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * math.cos(rot) - ey * math.sin(rot),
                    cy + ex * math.sin(rot) + ey * math.cos(rot)))
    poly(pts, c)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def thick(pts, width, c):
    """Polyline with round joints/caps, drawn as capsules."""
    r = width / 2.0
    for (x, y) in pts:
        circle(x, y, r, c)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / d * r, dx / d * r
        poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
              (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], c)


def curve(p0, p1, p2, width, c, steps=28):
    """Quadratic bezier stroke."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    thick(pts, width, c)


def bez(p0, p1, p2, p3, steps=36):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def blend(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# palette
NAVY = (16, 27, 66); INDIGO = (38, 44, 104); TEAL = (24, 72, 96)
MOON = (250, 238, 196); STAR = (255, 246, 205)
ROOF_D = (30, 34, 74); ROOF_M = (44, 48, 96); SNOW = (238, 244, 255)
SNOW_SH = (186, 205, 240); WINDOW = (255, 196, 86)
RED = (196, 34, 44); RED_D = (140, 20, 34); RED_L = (226, 66, 70)
GOLD = (244, 183, 64); GOLD_D = (196, 132, 32)
BROWN = (146, 92, 56); BROWN_D = (104, 62, 36); BROWN_L = (178, 124, 80)
CREAM = (246, 226, 192); MUZZLE = (232, 190, 150)
ANTLER = (96, 64, 40); HOOF = (52, 40, 44); NOSE = (232, 44, 52)
SKIN = (250, 199, 160); WHITE = (252, 250, 246); BLACK = (34, 30, 38)
GREEN = (34, 116, 78); GREEN_D = (22, 84, 58); SACK = (128, 84, 48)
SACK_D = (98, 62, 34); PINK = (244, 150, 150)


def sky():
    for y in range(H):
        t = y / H
        c = blend(NAVY, INDIGO, min(1.0, t * 1.6)) if t < 0.62 else blend(INDIGO, TEAL, (t - 0.62) / 0.38)
        _row(0, SW - 1, y * SS, c)
        _row(0, SW - 1, y * SS + 1, c)
    # moon + halo, top right
    for r, c in ((132, (44, 54, 112)), (98, MOON)):
        circle(852, 158, r, c)
    circle(818, 128, 16, (232, 214, 168)); circle(884, 196, 12, (232, 214, 168))
    circle(862, 108, 9, (236, 220, 176))
    # stars (fixed pseudo-random scatter)
    seed = 12345
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1000 + 12
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 560 + 14
        if math.hypot(x - 852, y - 158) < 165:
            continue
        r = 2.2 if seed % 5 else 3.6
        circle(x, y, r, STAR)
        if seed % 7 == 0:
            thick([(x - 8, y), (x + 8, y)], 2.4, STAR)
            thick([(x, y - 8), (x, y + 8)], 2.4, STAR)


def rooftops():
    # distant houses
    houses = [(-30, 690, 230, 150), (170, 724, 200, 130), (700, 706, 220, 140),
              (880, 738, 210, 130)]
    for x, y, w, h in houses:
        poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], ROOF_D)
        poly([(x - 18, y + 6), (x + w / 2, y - 74), (x + w + 18, y + 6)], ROOF_M)
        thick([(x - 18, y + 6), (x + w / 2, y - 74), (x + w + 18, y + 6)], 13, SNOW_SH)
        for wx in (x + 34, x + w - 66):
            poly([(wx, y + 38), (wx + 34, y + 38), (wx + 34, y + 82), (wx, y + 82)], WINDOW)
            thick([(wx + 17, y + 38), (wx + 17, y + 82)], 4, ROOF_D)
    # foreground snowy roof the sleigh rests on
    poly([(-20, 880), (1044, 800), (1044, 1044), (-20, 1044)], SNOW)
    poly([(-20, 880), (1044, 800), (1044, 838), (-20, 920)], SNOW_SH)
    ellipse(210, 946, 260, 40, (250, 252, 255))
    ellipse(820, 900, 300, 36, (250, 252, 255))
    # boot prints trailing to Santa + a dropped present in the snow
    for i, (fx, fy) in enumerate(((560, 922), (628, 906), (696, 922), (762, 900))):
        ellipse(fx, fy, 26, 11, SNOW_SH, 0.12 if i % 2 else -0.12)
    ellipse(150, 982, 58, 12, SNOW_SH)
    gift(150, 946, 86, 68, (52, 96, 178), GOLD, -0.1)
    ellipse(902, 992, 50, 11, SNOW_SH)
    gift(902, 962, 72, 58, GREEN, PINK, 0.14)
    # chimney, left
    poly([(66, 700), (150, 700), (150, 884), (66, 900)], (116, 62, 66))
    poly([(52, 676), (164, 676), (164, 706), (52, 706)], (140, 78, 80))
    ellipse(108, 678, 62, 15, SNOW)


def gift(x, y, w, h, body, ribbon, rot=0.0):
    ca, sa = math.cos(rot), math.sin(rot)
    def tr(px, py):
        return (x + px * ca - py * sa, y + px * sa + py * ca)
    poly([tr(-w/2, -h/2), tr(w/2, -h/2), tr(w/2, h/2), tr(-w/2, h/2)], body)
    poly([tr(-7, -h/2), tr(7, -h/2), tr(7, h/2), tr(-7, h/2)], ribbon)
    poly([tr(-w/2, -7), tr(w/2, -7), tr(w/2, 7), tr(-w/2, 7)], ribbon)
    ellipse(*tr(-14, -h/2 - 8), 16, 9, ribbon, rot - 0.6)
    ellipse(*tr(14, -h/2 - 8), 16, 9, ribbon, rot + 0.6)


def sleigh_and_sack():
    # runners
    curve((196, 852), (430, 884), (724, 856), 15, GOLD_D)
    curve((724, 856), (796, 848), (806, 788), 15, GOLD_D)
    curve((806, 788), (806, 744), (762, 736), 15, GOLD_D)
    thick([(300, 812), (288, 856)], 13, GOLD_D)
    thick([(620, 806), (632, 858)], 13, GOLD_D)
    # sleigh body: big red boat shape, front curl at left
    body = (bez((196, 668), (180, 790), (300, 842), (470, 844)) +
            bez((470, 844), (640, 846), (748, 800), (762, 690)) +
            bez((762, 690), (640, 648), (330, 640), (232, 652)) +
            bez((232, 652), (206, 654), (198, 660), (196, 668)))
    poly(body, RED)
    # shading + gold trim along the top edge
    shade = (bez((210, 760), (300, 830), (620, 838), (738, 756)) +
             bez((738, 756), (620, 800), (320, 802), (228, 748)))
    poly(shade, RED_D)
    trim = bez((196, 668), (330, 632), (640, 640), (762, 690))
    thick(trim, 17, GOLD)
    # front curl scroll
    curve((212, 664), (138, 640), (128, 566), 30, RED)
    curve((128, 566), (126, 514), (182, 502), 30, RED)
    circle(196, 518, 30, RED_L); circle(196, 518, 15, GOLD)
    # side medallion
    circle(492, 742, 44, GOLD); circle(492, 742, 32, RED_D)
    for i in range(5):
        a = -math.pi / 2 + i * 2 * math.pi / 5
        circle(492 + 19 * math.cos(a), 742 + 19 * math.sin(a), 8, GOLD)
    # gift sack at the back (right) end of the seat, spilling presents
    ellipse(676, 584, 104, 92, SACK)
    ellipse(676, 546, 80, 58, SACK_D)
    gift(630, 492, 80, 70, GREEN, GOLD, -0.18)
    gift(716, 486, 72, 62, (52, 96, 178), PINK, 0.22)
    gift(674, 448, 62, 54, RED_L, WHITE, 0.05)
    ellipse(676, 582, 104, 80, SACK)
    curve((594, 544), (676, 598), (758, 542), 13, SACK_D)
    ellipse(676, 626, 66, 32, SACK_D)
    # stitched patch so the sack reads as cloth, not a pot
    poly([(716, 584), (758, 574), (764, 616), (722, 626)], GREEN)
    thick([(716, 584), (758, 574), (764, 616), (722, 626), (716, 584)], 4, GOLD)


def reindeer():
    # Sprawled belly-up across the seat: body diagonal, head left on a
    # gift-box pillow, legs kicked up, one foreleg dangling over the side.
    # tail
    ellipse(640, 640, 34, 22, CREAM, 0.7)
    # hind legs kicked up (behind body)
    thick([(560, 596), (596, 492), (628, 428)], 44, BROWN_D)
    ellipse(636, 414, 30, 17, HOOF, -0.5)
    thick([(500, 584), (498, 470), (472, 404)], 44, BROWN)
    ellipse(466, 390, 30, 17, HOOF, 0.35)
    # body
    ellipse(470, 622, 196, 96, BROWN, -0.10)
    ellipse(486, 606, 138, 62, CREAM, -0.10)      # pale belly facing up
    ellipse(492, 596, 100, 42, (250, 238, 214), -0.10)
    # foreleg dangling limp over the sleigh side (front of body)
    thick([(356, 646), (330, 730), (338, 800)], 42, BROWN)
    ellipse(342, 816, 28, 16, HOOF, 0.2)
    # other foreleg flopped across the belly, hoof up: fast asleep
    thick([(372, 596), (452, 578), (520, 596)], 48, BROWN_D)
    thick([(372, 596), (452, 578), (520, 596)], 36, BROWN_L)
    ellipse(542, 600, 26, 15, HOOF, -0.3)
    # gift-box pillow under the head, big and clear of the muzzle
    gift(252, 640, 150, 104, GREEN, GOLD, -0.06)
    # neck + head drooping left, chin on the pillow
    thick([(340, 600), (282, 566)], 78, BROWN)
    ellipse(238, 552, 86, 66, BROWN, 0.28)          # head
    ellipse(176, 586, 52, 38, MUZZLE, 0.28)        # muzzle
    circle(138, 606, 21, (255, 120, 120))          # nose glow
    circle(138, 606, 15, NOSE)
    circle(132, 600, 5, (255, 210, 210))
    # ear flopped down
    ellipse(292, 516, 40, 18, BROWN_D, 0.85)
    ellipse(296, 522, 26, 10, PINK, 0.85)
    # closed eye: a happy downward arc + lashes
    curve((196, 540), (222, 560), (250, 542), 9, HOOF)
    thick([(206, 552), (198, 564)], 6, HOOF)
    thick([(240, 552), (248, 564)], 6, HOOF)
    # open snoring mouth + tongue
    ellipse(196, 622, 20, 14, (120, 44, 48), 0.2)
    ellipse(204, 632, 14, 8, PINK, 0.2)
    # cheek blush
    ellipse(262, 586, 22, 13, (238, 160, 140), 0.2)
    # antlers: big branching, one tangled with a string of lights
    for base, sgn in (((268, 500), 1), ((226, 492), -1)):
        bx, by = base
        main = [(bx, by), (bx + 26 * sgn, by - 66), (bx + 66 * sgn, by - 118),
                (bx + 118 * sgn, by - 146)]
        thick(main, 17, ANTLER)
        thick([(bx + 20 * sgn, by - 52), (bx + 6 * sgn, by - 112)], 12, ANTLER)
        thick([(bx + 52 * sgn, by - 102), (bx + 52 * sgn, by - 164)], 12, ANTLER)
        thick([(bx + 92 * sgn, by - 132), (bx + 128 * sgn, by - 180)], 11, ANTLER)
    # fairy-light string snagged on the right antler
    pts = bez((292, 448), (360, 492), (420, 452), (478, 486))
    thick(pts, 5, GREEN_D)
    bulb_cols = [RED_L, GOLD, (96, 200, 255), PINK, (140, 230, 150)]
    for i, (x, y) in enumerate(pts[::5]):
        circle(x, y + 11, 10, bulb_cols[i % len(bulb_cols)])
        circle(x - 3, y + 8, 3.4, WHITE)
    # harness collar half on: red/gold band round the neck, buckle open,
    # one strap dangling with bells, the long strap trailing to Santa
    curve((318, 540), (356, 612), (330, 678), 34, RED)
    curve((318, 540), (356, 612), (330, 678), 12, GOLD)
    for bx, by in ((338, 576), (344, 616), (338, 652)):
        circle(bx, by, 13, GOLD); circle(bx - 4, by - 4, 4, WHITE)
    # unbuckled short strap flopping down the chest
    curve((332, 668), (392, 712), (452, 700), 20, RED_D)
    circle(458, 698, 14, GOLD); circle(454, 694, 4.5, WHITE)
    # sleep breath puffs drifting up from the muzzle (shapes, no letters)
    for cx, cy, r in ((104, 556, 12), (86, 512, 17), (76, 460, 23)):
        circle(cx, cy, r, (206, 224, 250))
        circle(cx + r * 0.55, cy + r * 0.3, r * 0.62, (206, 224, 250))


def santa():
    # Standing right of the sleigh on the roof, holding the loose harness
    # strap, other hand on hip, one boot tapping.
    x = 866
    # legs + boots (right boot raised mid-tap, motion arcs)
    thick([(x - 26, 742), (x - 34, 838)], 46, RED_D)
    poly([(x - 62, 838), (x - 6, 838), (x - 2, 872), (x - 74, 872)], BLACK)
    thick([(x + 34, 742), (x + 66, 800)], 46, RED)
    poly([(x + 42, 796), (x + 98, 782), (x + 112, 818), (x + 50, 834)], BLACK)
    for r in (34, 54):
        pts = [(x + 116 + r * math.cos(a), 848 - r * math.sin(a) * 0.55)
               for a in [i * 0.16 for i in range(9)]]
        thick(pts, 7, (120, 150, 210))
    # coat body
    ellipse(x, 648, 92, 118, RED)
    poly([(x - 92, 700), (x + 92, 700), (x + 78, 772), (x - 78, 772)], RED)
    poly([(x - 84, 740), (x + 84, 740), (x + 78, 772), (x - 78, 772)], WHITE)  # hem band
    poly([(x - 88, 668), (x + 88, 668), (x + 88, 706), (x - 88, 706)], BLACK)  # belt
    poly([(x - 26, 664), (x + 26, 664), (x + 26, 710), (x - 26, 710)], GOLD)
    poly([(x - 15, 675), (x + 15, 675), (x + 15, 699), (x - 15, 699)], BLACK)
    thick([(x, 638), (x, 664)], 20, WHITE)              # fur trim below beard
    # arm reaching left-down to grip the loose strap, clear of the coat
    thick([(x - 72, 596), (x - 108, 632), (782, 652)], 42, RED)
    circle(788, 650, 23, WHITE)                          # cuff
    circle(776, 654, 18, SKIN)                           # hand gripping strap
    # arm on hip
    thick([(x + 74, 592), (x + 118, 648), (x + 84, 700)], 42, RED)
    circle(x + 84, 700, 23, WHITE)
    circle(x + 80, 706, 18, SKIN)
    # beard: tapered, over the coat top
    poly(bez((x - 72, 486), (x - 82, 566), (x - 38, 620), (x, 630)) +
         bez((x, 630), (x + 38, 620), (x + 82, 566), (x + 72, 486)) +
         bez((x + 72, 486), (x + 30, 462), (x - 30, 462), (x - 72, 486)), WHITE)
    circle(x, 478, 54, SKIN)
    ellipse(x - 34, 500, 17, 11, PINK); ellipse(x + 34, 500, 17, 11, PINK)
    circle(x, 492, 13, (240, 160, 140))                  # nose
    # exasperated eyes looking left at the reindeer + raised brow
    circle(x - 24, 472, 6.5, BLACK); circle(x + 18, 472, 6.5, BLACK)
    thick([(x - 40, 452), (x - 10, 444)], 8, WHITE)
    thick([(x + 6, 446), (x + 36, 454)], 8, WHITE)
    # moustache + flat unimpressed mouth
    ellipse(x - 24, 516, 28, 13, WHITE, 0.35)
    ellipse(x + 24, 516, 28, 13, WHITE, -0.35)
    thick([(x - 15, 536), (x + 15, 536)], 6, (150, 84, 84))
    # hat flopped sideways
    poly([(x - 58, 448), (x + 58, 448), (x + 30, 372), (x - 34, 388)], RED)
    curve((x + 30, 372), (x + 96, 356), (x + 104, 420), 34, RED)
    circle(x + 106, 436, 24, WHITE)
    ellipse(x, 450, 62, 20, WHITE)


def loose_strap():
    """The unbuckled harness strap, sagging from the collar across the
    sleigh side into Santa's gripping hand, bells along it."""
    curve((344, 656), (540, 724), (776, 654), 19, RED_D)
    curve((344, 656), (540, 724), (776, 654), 7, GOLD)
    for bx, by in ((452, 694), (568, 706), (678, 688)):
        circle(bx, by + 16, 14, GOLD); circle(bx - 4, by + 12, 4.5, WHITE)
    circle(776, 654, 18, SKIN)          # hand over the strap end
    thick([(762, 642), (790, 666)], 7, (226, 172, 132))


def snowflakes():
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1000 + 10
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 980 + 16
        circle(x, y, 3.4 if seed % 4 else 5.2, (255, 255, 255))


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        r0 = (2 * y) * SW * 3
        r1 = (2 * y + 1) * SW * 3
        o = y * W * 3
        for x in range(W):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x
            out[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            out[o + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            out[o + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
            o += 3
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


def main():
    sky()
    rooftops()
    sleigh_and_sack()
    santa()
    reindeer()
    loose_strap()
    snowflakes()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
