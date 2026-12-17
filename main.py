#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

A frantic red alarm clock with four busy arms -- megaphone, clashing
cymbal, tickling feather, tipping water bucket -- throws everything it
has at a huge orange cat that sleeps on in an eye mask and earplugs,
dawn already up in the window. No text anywhere. Rendered
deterministically with a small supersampling polygon rasteriser
(Python standard library only), 1024x1024 PNG to /output/entry.png.
"""
import math
import os
import random
import struct
import zlib

SS = 2
W = 1024 * SS
H = 1024 * SS
buf = bytearray(W * H * 3)


def C(h):
    return (int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


OUT = C("#33222e")        # deep plum outline
RED = C("#e03a2f")
RED_D = C("#b0271f")
RED_L = C("#f2664f")
CREAM = C("#fff3da")
GOLD = C("#f6b93b")
GOLD_D = C("#d98f1d")
ORANGE = C("#f58a2a")
ORANGE_D = C("#d96c14")
ORANGE_L = C("#ffb15e")
CREAM_CAT = C("#ffe8c8")
PINK = C("#f7a8b8")
PURPLE = C("#7b4fa6")
PURPLE_D = C("#5d3885")
TEAL = C("#2e8b8b")
TEAL_D = C("#1f6b6e")
TEAL_L = C("#5fb8ad")
WOOD = C("#8a5a36")
WOOD_D = C("#6e4525")
WATER = C("#5ec8e8")
WATER_D = C("#2f9fd8")
GREY = C("#9aa3b5")


def poly(pts, color):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(H - 1, int(math.ceil(max(ys))))
    row = bytes(color)
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, y1e = p[i]
            x2, y2e = p[(i + 1) % n]
            if (y1e <= yc < y2e) or (y2e <= yc < y1e):
                xs.append(x1 + (yc - y1e) * (x2 - x1) / (y2e - y1e))
        if len(xs) < 2:
            continue
        xs.sort()
        base = y * W * 3
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[i] - 0.5)))
            xb = min(W - 1, int(math.floor(xs[i + 1] - 0.5)))
            if xb >= xa:
                s = base + xa * 3
                buf[s:base + (xb + 1) * 3] = row * (xb - xa + 1)


def ellipse(cx, cy, rx, ry, color, rot=0.0, seg=72):
    cr, sr = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    poly(pts, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color, seg=56)


def capsule(p1, p2, w, color):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    poly([(p1[0] + nx, p1[1] + ny), (p2[0] + nx, p2[1] + ny),
          (p2[0] - nx, p2[1] - ny), (p1[0] - nx, p1[1] - ny)], color)
    circle(p1[0], p1[1], w / 2, color)
    circle(p2[0], p2[1], w / 2, color)


def stroke(pts, w, color):
    for a, b in zip(pts, pts[1:]):
        capsule(a, b, w, color)


def bez(p0, p1, p2, p3, n=28):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def rrect(x, y, w, h, r, color):
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                       (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(13):
            a = math.radians(a0 + 90 * i / 12)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    poly(pts, color)


def blob(pts, color):
    out = []
    n = len(pts)
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for j in range(10):
            t = j / 10
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t +
                       (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2 +
                       (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    poly(out, color)
    return out


def arc(cx, cy, r, a0, a1, w, color, squash=1.0):
    pts = [(cx + r * math.cos(a), cy + r * squash * math.sin(a))
           for a in [a0 + (a1 - a0) * i / 24 for i in range(25)]]
    stroke(pts, w, color)


def star(cx, cy, r, color):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    poly(pts, color)


# ---- scene ---------------------------------------------------------------
def background():
    top, bot = C("#2e3a6e"), C("#7d8fc4")
    for y in range(1024):
        poly([(0, y), (1024, y), (1024, y + 1), (0, y + 1)],
             mix(top, bot, y / 1023))
    # dawn window top-right: the sun is already UP and the cat still sleeps
    rrect(706, 56, 262, 300, 26, OUT)
    rrect(718, 68, 238, 276, 20, C("#f7c873"))
    circle(878, 150, 52, C("#fff0b8"))               # risen sun
    circle(878, 150, 40, C("#ffd95e"))
    for a in range(0, 360, 45):                     # sun rays
        r = math.radians(a)
        capsule((878 + 60 * math.cos(r), 150 + 60 * math.sin(r)),
                (878 + 78 * math.cos(r), 150 + 78 * math.sin(r)), 8, GOLD)
    blob([(718, 300), (800, 252), (880, 292), (956, 262), (956, 344),
          (718, 344)], C("#e8905a"))                # dawn hills
    capsule((837, 68), (837, 344), 12, OUT)         # window cross
    capsule((718, 206), (956, 206), 12, OUT)
    # a few fading stars, left
    rng = random.Random(5)
    for _ in range(26):
        x, y = rng.uniform(30, 660), rng.uniform(30, 330)
        circle(x, y, rng.uniform(2, 4.5), mix(C("#7d8fc4"), C("#ffffff"), 0.75))
    star(120, 110, 16, C("#ffe9a8"))
    star(560, 80, 13, C("#ffe9a8"))
    # floor
    poly([(0, 846), (1024, 846), (1024, 1024), (0, 1024)], WOOD)
    poly([(0, 846), (1024, 846), (1024, 864), (0, 864)], WOOD_D)
    for x in (150, 380, 610, 840):
        capsule((x, 870), (x - 52, 1024), 6, WOOD_D)
    capsule((0, 940), (1024, 940), 5, WOOD_D)
    # rug under clock + bed
    ellipse(520, 946, 440, 56, PURPLE_D)
    ellipse(520, 942, 414, 48, PURPLE)
    ellipse(520, 942, 330, 36, mix(PURPLE, C("#ffffff"), 0.14))


def bed():
    # headboard (right), mattress, blanket
    rrect(892, 372, 84, 420, 30, OUT)
    rrect(902, 382, 64, 400, 24, WOOD)
    rrect(916, 404, 36, 150, 16, WOOD_D)
    rrect(916, 580, 36, 150, 16, WOOD_D)
    circle(934, 366, 26, OUT)
    circle(934, 366, 19, GOLD)
    # mattress with a shake wobble (motion arcs at its left end)
    rrect(428, 668, 548, 96, 34, OUT)
    rrect(438, 676, 528, 80, 28, CREAM)
    for r in (34, 58):
        arc(420, 716, r, math.radians(120), math.radians(240), 8,
            mix(C("#7d8fc4"), OUT, 0.4))
    # bed legs
    rrect(462, 756, 30, 96, 10, WOOD_D)
    rrect(918, 756, 30, 96, 10, WOOD_D)
    # pillow under the cat's head, peeking out on both sides
    blob([(676, 612), (736, 524), (910, 516), (966, 586), (948, 668),
          (820, 696), (694, 664)], OUT)
    blob([(688, 610), (744, 534), (904, 526), (954, 588), (936, 656),
          (822, 682), (706, 652)], C("#fdf6ff"))
    ellipse(700, 600, 34, 52, C("#ead9f7"), rot=0.3)


def blanket():
    # drawn OVER the cat's lower body so the cat is tucked in, not floating;
    # wavy top edge + a folded cuff so it never reads as a bathtub rim
    blob([(448, 724), (520, 664), (616, 690), (712, 650), (820, 682),
          (942, 668), (968, 736), (932, 806), (700, 828), (516, 812),
          (448, 766)], OUT)
    blob([(458, 722), (526, 674), (616, 700), (712, 660), (820, 692),
          (932, 678), (956, 734), (922, 794), (702, 816), (524, 800),
          (460, 762)], TEAL)
    stroke(bez((466, 726), (560, 682), (640, 712), (716, 674)), 30, TEAL_L)
    stroke(bez((716, 674), (800, 700), (880, 686), (946, 692)), 30, TEAL_L)
    stroke(bez((466, 740), (560, 696), (640, 726), (716, 688)), 8, TEAL_D)
    stroke(bez((716, 688), (800, 714), (880, 700), (946, 706)), 8, TEAL_D)
    for (x, y) in ((612, 742), (726, 766), (852, 738), (668, 794),
                   (806, 798), (562, 784)):
        star(x, y, 15, mix(TEAL, C("#ffffff"), 0.55))   # blanket stars


def cat():
    # huge sprawled body sunk into the mattress (blanket tucks over it later)
    ellipse(682, 592, 248, 140, OUT)
    ellipse(682, 582, 238, 132, ORANGE)
    ellipse(632, 530, 168, 80, ORANGE_L, rot=-0.12)     # lit back
    ellipse(648, 636, 138, 50, CREAM_CAT)               # cream belly
    # short back stripes (kept small so the body never reads as a loaf)
    for (x, y, r) in ((548, 506, 0.5), (620, 486, 0.25), (696, 482, 0.0)):
        capsule((x, y), (x + 18 * math.sin(r), y + 36), 15, ORANGE_D)
    # head resting on the pillow
    # ears (one flopped)
    poly([(742, 452), (724, 348), (816, 404)], OUT)
    poly([(750, 440), (738, 366), (802, 406)], ORANGE)
    poly([(752, 424), (746, 382), (784, 406)], PINK)
    poly([(892, 420), (962, 356), (950, 468)], OUT)
    poly([(896, 422), (946, 378), (938, 452)], ORANGE)
    poly([(904, 424), (934, 394), (928, 440)], PINK)
    circle(836, 508, 132, OUT)
    circle(836, 500, 124, ORANGE)
    ellipse(796, 446, 84, 52, ORANGE_L, rot=-0.3)
    # forehead stripes
    for dx in (-44, 0, 44):
        capsule((836 + dx, 392), (836 + dx, 428), 14, ORANGE_D)
    # cream muzzle + cheeks
    ellipse(836, 566, 78, 52, CREAM_CAT)
    ellipse(772, 540, 40, 30, ORANGE_L)
    ellipse(900, 540, 40, 30, ORANGE_L)
    # eye mask: purple, star-speckled, strap around the head
    capsule((716, 486), (956, 486), 26, PURPLE_D)
    blob([(744, 470), (800, 446), (872, 446), (928, 470), (920, 522),
          (864, 540), (808, 540), (752, 522)], OUT)
    blob([(752, 472), (802, 454), (870, 454), (920, 472), (912, 516),
          (862, 532), (810, 532), (760, 516)], PURPLE)
    for (x, y) in ((792, 488), (836, 478), (880, 488)):
        star(x, y, 13, GOLD)
    # earplug plugged into the near ear, big and unmistakable
    capsule((756, 398), (736, 372), 30, OUT)
    capsule((756, 398), (738, 374), 21, PINK)
    circle(734, 370, 15, OUT)
    circle(734, 370, 10, C("#ff8fab"))
    # blissful closed smile, tiny nose, whiskers drooping
    poly([(822, 548), (850, 548), (836, 564)], C("#e56b8a"))
    arc(820, 566, 20, math.radians(15), math.radians(150), 8, OUT)
    arc(852, 566, 20, math.radians(30), math.radians(165), 8, OUT)
    ellipse(748, 576, 30, 16, PINK, rot=0.2)        # blush
    ellipse(924, 576, 30, 16, PINK, rot=-0.2)
    for (x1, y1, x2, y2) in ((762, 552, 690, 538), (762, 570, 694, 574),
                             (910, 552, 978, 538), (910, 570, 974, 576)):
        capsule((x1, y1), (x2, y2), 6, C("#ffffff"))
    # sleep bubbles rising from the nose (no letters, ever)
    for (x, y, r) in ((884, 414, 13), (908, 366, 19), (938, 306, 26)):
        circle(x, y, r, mix(C("#7d8fc4"), C("#ffffff"), 0.55))
        circle(x - r // 3, y - r // 3, max(4, r // 3), C("#ffffff"))


def cat_front():
    # tail curling over the blanket's left corner, striped, tip up
    stroke(bez((540, 752), (452, 762), (430, 676), (492, 640)), 54, OUT)
    stroke(bez((540, 752), (452, 762), (430, 676), (492, 640)), 42, ORANGE)
    for t in (0.3, 0.55, 0.8):
        p = bez((540, 752), (452, 762), (430, 676), (492, 640))[int(t * 28)]
        capsule((p[0] - 15, p[1] - 15), (p[0] + 15, p[1] + 15), 13, ORANGE_D)
    circle(492, 640, 22, CREAM_CAT)                 # cream tail tip
    # hind paw kicked out over the blanket, toe beans up, totally relaxed
    ellipse(648, 768, 68, 45, OUT, rot=0.45)
    ellipse(648, 762, 60, 38, ORANGE, rot=0.45)
    ellipse(626, 744, 31, 23, CREAM_CAT, rot=0.45)
    for dx, dy in ((-27, -16), (0, -25), (27, -14)):
        ellipse(626 + dx, 744 + dy, 11, 13, PINK)
    ellipse(626, 750, 16, 12, PINK)
    # front paw draped limply over the blanket's front edge
    capsule((806, 668), (820, 780), 58, OUT)
    capsule((806, 668), (820, 780), 46, ORANGE)
    ellipse(822, 796, 40, 34, OUT)
    ellipse(822, 790, 34, 28, ORANGE_L)
    for dx in (-16, 0, 16):
        capsule((822 + dx, 806), (822 + dx, 820), 6, ORANGE_D)


def clock_arms_back():
    # left arm up high clashing a cymbal; lower-left arm tipping a bucket
    capsule((150, 470), (72, 302), 40, OUT)
    capsule((150, 470), (72, 302), 30, RED)
    capsule((150, 640), (96, 756), 40, OUT)
    capsule((150, 640), (96, 756), 30, RED)


def clock():
    cx, cy, r = 292, 548, 196
    # legs: one planted, one braced against the bed frame, pushing
    capsule((228, 716), (196, 836), 42, OUT)
    capsule((228, 716), (196, 836), 32, RED_D)
    ellipse(186, 856, 58, 26, OUT)
    ellipse(186, 850, 52, 21, RED)
    capsule((362, 712), (444, 756), 42, OUT)
    capsule((362, 712), (444, 756), 32, RED_D)
    ellipse(466, 764, 50, 25, OUT, rot=0.7)
    ellipse(466, 758, 44, 20, RED, rot=0.7)
    # twin bells + hammer, ringing hard (motion arcs)
    for bx, tilt in ((168, -0.6), (416, 0.6)):
        capsule((cx + (bx - cx) * 0.55, cy - 150), (bx, cy - 196), 26, OUT)
        ellipse(bx, cy - 214, 78, 52, OUT, rot=tilt)
        ellipse(bx, cy - 220, 70, 45, C("#cfd8e6"), rot=tilt)   # silver bells
        ellipse(bx - 18, cy - 240, 34, 18, C("#ffffff"), rot=tilt)
    capsule((cx, cy - 196), (cx + 26, cy - 262), 20, OUT)   # hammer arm
    circle(cx + 32, cy - 268, 24, OUT)
    circle(cx + 32, cy - 268, 18, RED)
    for (bx, sgn) in ((168, -1), (416, 1)):
        for rr in (104, 134):
            arc(bx, cy - 214, rr, math.radians(-160 if sgn < 0 else -20),
                math.radians(-95 if sgn < 0 else -85), 9, GOLD)
    # body
    circle(cx, cy, r + 8, OUT)
    circle(cx, cy, r, RED)
    ellipse(cx - 62, cy - 84, 96, 70, RED_L, rot=-0.5)
    circle(cx, cy, r - 34, OUT)
    circle(cx, cy, r - 42, CREAM)
    # dot ticks only -- no numerals, no text
    for i in range(12):
        a = math.radians(i * 30)
        rr = r - 66
        circle(cx + rr * math.sin(a), cy - rr * math.cos(a),
               11 if i % 3 == 0 else 7, RED_D)
    # hands: long past wake-up, both straining toward the cat side
    capsule((cx, cy), (cx + 96, cy - 62), 20, OUT)          # minute hand
    capsule((cx, cy), (cx + 40, cy + 84), 26, OUT)          # hour hand
    circle(cx, cy, 20, OUT)
    circle(cx, cy, 13, GOLD)
    # frantic face: bulging eyes locked on the cat, shouting mouth
    for ex in (cx - 62, cx + 66):
        ellipse(ex, cy - 58, 40, 46, OUT)
        ellipse(ex, cy - 58, 34, 40, C("#ffffff"))
        circle(ex + 16, cy - 66, 15, OUT)                   # pupils -> cat
        circle(ex + 21, cy - 72, 5, C("#ffffff"))
    stroke(bez((cx - 104, cy - 118), (cx - 66, cy - 140),
               (cx - 30, cy - 132), (cx - 22, cy - 108)), 13, OUT)
    stroke(bez((cx + 30, cy - 108), (cx + 44, cy - 136),
               (cx + 82, cy - 142), (cx + 108, cy - 118)), 13, OUT)
    blob([(cx - 44, cy + 66), (cx + 52, cy + 60), (cx + 44, cy + 132),
          (cx + 2, cy + 148), (cx - 38, cy + 128)], OUT)    # open shout
    blob([(cx - 34, cy + 72), (cx + 42, cy + 67), (cx + 36, cy + 124),
          (cx + 2, cy + 138), (cx - 28, cy + 120)], C("#8a2a20"))
    ellipse(cx + 2, cy + 124, 26, 13, C("#e88a7a"))         # tongue
    rrect(cx - 30, cy + 64, 62, 16, 7, C("#ffffff"))        # top teeth
    ellipse(cx - 118, cy + 40, 30, 17, PINK, rot=0.2)       # strained blush
    ellipse(cx + 122, cy + 40, 30, 17, PINK, rot=-0.2)
    # sweat drops flying off
    for (x, y, s) in ((96, 420, 1.0), (492, 430, 0.85), (128, 300, 0.7)):
        blob([(x, y - 26 * s), (x - 16 * s, y + 8 * s), (x, y + 22 * s),
              (x + 16 * s, y + 8 * s)], WATER)
        ellipse(x - 5 * s, y + 6 * s, 5 * s, 8 * s, C("#dff4fc"), rot=0.3)
    # strain / rattle lines around the body
    for a in (200, 225, 250, 290, 315, 340):
        r1 = math.radians(a)
        capsule((cx + 222 * math.cos(r1), cy + 222 * math.sin(r1)),
                (cx + 252 * math.cos(r1), cy + 252 * math.sin(r1)), 10, GOLD)


def clock_arms_front():
    # upper-right arm: megaphone aimed straight at the cat's ear
    capsule((452, 470), (528, 428), 40, OUT)
    capsule((452, 470), (528, 428), 30, RED)
    circle(534, 426, 26, OUT)
    circle(534, 426, 20, CREAM)
    poly([(540, 402), (540, 452), (648, 492), (648, 362)], OUT)
    poly([(548, 408), (548, 446), (640, 480), (640, 374)], C("#e8eef7"))
    poly([(596, 388), (596, 466), (640, 480), (640, 374)], RED)
    ellipse(648, 427, 17, 65, OUT)
    ellipse(648, 427, 11, 56, RED_D)
    # sound arcs blasting toward the earplug (and bouncing off the mask)
    for rr in (42, 74):
        arc(656, 427, rr, math.radians(-36), math.radians(36), 11, GOLD)
    # lower-right arm: feather tickling the cat's draped paw
    capsule((452, 636), (700, 742), 40, OUT)
    capsule((452, 636), (700, 742), 30, RED)
    circle(706, 744, 24, OUT)
    circle(706, 744, 18, CREAM)
    # one big white feather: leaf-shaped vane, barbs, long shaft to the paw
    blob([(706, 736), (756, 692), (824, 700), (838, 742), (792, 786),
          (724, 780)], OUT)
    blob([(714, 738), (760, 702), (816, 708), (828, 742), (788, 776),
          (730, 772)], C("#ffffff"))
    capsule((712, 742), (822, 740), 7, C("#d9c9a8"))        # shaft
    for i in range(6):
        x = 736 + 15 * i
        capsule((x, 741), (x + 18, 712 + 4 * i), 6, C("#cfe3ee"))
        capsule((x, 743), (x + 18, 770 - 3 * i), 6, C("#cfe3ee"))
    star(852, 726, 15, GOLD)                                # tickle sparkle
    star(846, 792, 11, GOLD)


def props():
    # cymbal pair mid-clash in the raised left hand, clear of the silver bell
    ellipse(64, 262, 64, 29, OUT, rot=-0.55)
    ellipse(64, 258, 57, 24, GOLD, rot=-0.55)
    ellipse(64, 256, 21, 10, GOLD_D, rot=-0.55)
    circle(72, 300, 24, OUT)
    circle(72, 300, 18, CREAM)
    ellipse(150, 196, 58, 26, OUT, rot=0.5)
    ellipse(150, 192, 51, 21, GOLD, rot=0.5)
    ellipse(150, 190, 19, 9, GOLD_D, rot=0.5)
    for (x, y, r) in ((104, 176, 20), (196, 240, 15), (36, 196, 14)):
        star(x, y, r, C("#ffe9a8"))                         # clash sparks
    # bucket tipped right over in the lower-left hand, water pouring out
    # in a clear stream onto a puddle -- already tried, already failed
    blob([(30, 706), (122, 738), (104, 842), (22, 820)], OUT)
    blob([(40, 714), (114, 742), (98, 830), (32, 810)], GREY)
    ellipse(78, 724, 54, 19, OUT, rot=0.34)
    ellipse(78, 722, 47, 15, WATER, rot=0.34)
    capsule((36, 756), (112, 784), 10, WATER_D)
    stroke(bez((118, 748), (168, 792), (176, 852), (196, 896)), 17, WATER)
    stroke(bez((118, 748), (168, 792), (176, 852), (196, 896)), 8,
           C("#bdeafc"))
    ellipse(212, 904, 74, 17, WATER_D)              # puddle
    ellipse(212, 900, 62, 13, WATER)
    for (x, y, r) in ((150, 724, 9), (196, 800, 8), (252, 884, 7),
                      (168, 886, 7)):
        blob([(x, y - r * 1.5), (x - r, y + r * 0.5), (x, y + r * 1.2),
              (x + r, y + r * 0.5)], WATER)
    # evidence of earlier failures on the floor: trumpet + rubber chicken
    capsule((268, 928), (392, 908), 17, GOLD_D)
    poly([(392, 884), (392, 934), (452, 958), (452, 860)], OUT)
    poly([(398, 890), (398, 928), (444, 948), (444, 870)], GOLD)
    ellipse(452, 909, 13, 49, OUT)
    ellipse(452, 909, 8, 41, GOLD_D)
    for vx in (312, 344):
        rrect(vx, 884, 17, 30, 7, OUT)
        rrect(vx + 3, 887, 11, 24, 5, GOLD)
    ellipse(596, 922, 46, 32, OUT, rot=-0.3)                # rubber chicken
    ellipse(596, 918, 40, 26, C("#ffd93b"), rot=-0.3)
    circle(640, 896, 21, OUT)
    circle(640, 896, 16, C("#ffd93b"))
    poly([(654, 890), (680, 898), (654, 906)], C("#f58a2a"))
    circle(636, 890, 4, OUT)
    capsule((566, 944), (548, 966), 8, C("#f58a2a"))
    capsule((592, 950), (584, 972), 8, C("#f58a2a"))


def render():
    background()
    bed()
    cat()
    blanket()
    cat_front()
    clock_arms_back()
    clock()
    clock_arms_front()
    props()
    out = bytearray(1024 * 1024 * 3)
    stride = W * 3
    for y in range(1024):
        r0 = (2 * y) * stride
        r1 = r0 + stride
        o = y * 1024 * 3
        for x in range(1024):
            i = r0 + 6 * x
            j = r1 + 6 * x
            k = o + 3 * x
            out[k] = (buf[i] + buf[i + 3] + buf[j] + buf[j + 3] + 2) >> 2
            out[k + 1] = (buf[i + 1] + buf[i + 4] + buf[j + 1] + buf[j + 4] + 2) >> 2
            out[k + 2] = (buf[i + 2] + buf[i + 5] + buf[j + 2] + buf[j + 5] + 2) >> 2
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * 3072:(y + 1) * 3072] for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


if __name__ == "__main__":
    n = write_png("/output/entry.png", render())
    print(f"wrote /output/entry.png ({n} bytes)")
