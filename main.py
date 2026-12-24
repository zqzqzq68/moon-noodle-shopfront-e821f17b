#!/usr/bin/env python3
"""Moon Noodle Co. - a shopfront shaped like a steaming bowl of noodles.

Pure standard library. Draws one 600x800 portrait PNG: a single building
that is itself a giant noodle bowl, chopsticks lifting noodles from its
roof, the shop name on the sign band and the number 27 beside the door.
Writes /output/entry.png (falls back to ./entry.png when /output is absent).
"""

import math
import os
import struct
import sys
import zlib

W, H = 600, 800
PIX = bytearray(W * H * 3)


def blend(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            PIX[i], PIX[i + 1], PIX[i + 2] = color
        else:
            PIX[i] = int(PIX[i] * (1 - alpha) + color[0] * alpha)
            PIX[i + 1] = int(PIX[i + 1] * (1 - alpha) + color[1] * alpha)
            PIX[i + 2] = int(PIX[i + 2] * (1 - alpha) + color[2] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, y0), min(H, y1)):
        for x in range(max(0, x0), min(W, x1)):
            blend(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def ring(cx, cy, r, width, color, alpha=1.0):
    for y in range(int(cy - r - width), int(cy + r + width) + 1):
        for x in range(int(cx - r - width), int(cx + r + width) + 1):
            d = math.hypot(x - cx, y - cy)
            if r - width / 2 <= d <= r + width / 2:
                blend(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                blend(x, y, color, alpha)


def thick_line(x1, y1, x2, y2, width, color, alpha=1.0):
    steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color, alpha)


def wavy_line(x, y0, y1, amp, period, width, color, alpha=1.0, phase=0.0):
    steps = max(2, int(abs(y1 - y0) * 2))
    prev = None
    for s in range(steps + 1):
        t = s / steps
        y = y0 + (y1 - y0) * t
        xx = x + amp * math.sin(phase + 2 * math.pi * (y - y0) / period)
        if prev is not None:
            thick_line(prev[0], prev[1], xx, y, width, color, alpha)
        prev = (xx, y)


def rounded_rect(x0, y0, x1, y1, r, color, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


# 5x7 bitmap glyphs, only the characters this sign needs.
GLYPHS = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    " ": ["....."] * 7,
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
}


def text_width(s, scale, spacing=2):
    return len(s) * (5 * scale + spacing) - spacing


def draw_text(s, cx, y, scale, color, spacing=2):
    x = int(cx - text_width(s, scale, spacing) / 2)
    for ch in s.upper():
        glyph = GLYPHS.get(ch, GLYPHS[" "])
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale, y + (row + 1) * scale, color)
        x += 5 * scale + spacing


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# palette
INK = (24, 26, 54)
CREAM = (255, 243, 214)
NOODLE = (255, 205, 92)
NOODLE_D = (232, 164, 52)
CORAL = (222, 64, 62)
CORAL_D = (172, 38, 48)
TEAL = (13, 92, 99)
TEAL_D = (8, 62, 72)
GOLD = (255, 178, 64)
WOOD = (146, 90, 48)
WOOD_D = (104, 60, 30)


def sky():
    top, mid, low = (16, 20, 58), (38, 52, 110), (64, 120, 140)
    for y in range(0, 680):
        t = y / 680
        c = lerp(top, mid, t * 2) if t < 0.5 else lerp(mid, low, (t - 0.5) * 2)
        rect(0, y, W, y + 1, c)
    # deterministic stars
    seed = 1234567
    for _ in range(110):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % W
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 430
        r = 1 + (seed >> 8) % 2
        circle(x, y, r, (255, 250, 220), 0.85)
    # crescent moon, top left
    circle(84, 92, 42, (255, 232, 160))
    circle(108, 78, 38, (24, 30, 76))
    circle(84, 92, 52, (255, 232, 160), 0.10)


def pavement():
    rect(0, 668, W, H, (74, 72, 96))
    rect(0, 668, W, 682, (96, 94, 122))
    for i, y in enumerate(range(700, 800, 26)):
        rect(0, y, W, y + 3, (52, 50, 74))
        offset = 40 if i % 2 else 0
        for x in range(offset, W, 92):
            rect(x, y - 24, x + 3, y, (52, 50, 74))
    ellipse(300, 692, 248, 26, (30, 28, 52), 0.45)


def bowl_building():
    # foot of the bowl
    polygon([(212, 640), (388, 640), (404, 676), (196, 676)], TEAL_D)
    rect(196, 664, 404, 676, TEAL)
    # bowl body: curved sides built from stacked ellipses
    for y in range(352, 648):
        t = (y - 352) / 296
        half = 232 * math.sqrt(max(0.05, 1 - 0.72 * t * t)) if t < 1 else 120
        c = lerp(CORAL, CORAL_D, t)
        rect(int(300 - half), y, int(300 + half), y + 1, c)
    # cream wave pattern low on the bowl, kept inside its curve
    for row, yy in enumerate((592, 622)):
        for cx in range(150, 470, 56):
            ring(cx + (28 if row else 0), yy, 20, 5, CREAM, 0.38)
    # rim
    ellipse(300, 352, 240, 54, CREAM)
    ellipse(300, 348, 240, 54, (255, 252, 238))
    ellipse(300, 348, 214, 42, (255, 226, 170))
    ellipse(300, 350, 214, 42, (244, 178, 84))


def noodles_and_chopsticks():
    # noodle mound heaped above the rim
    for cx, cy, r in ((180, 322, 58), (250, 292, 70), (330, 288, 74),
                      (410, 318, 60), (300, 322, 78), (220, 340, 52),
                      (382, 342, 52)):
        circle(cx, cy, r, NOODLE)
    for cx, cy, r in ((250, 292, 46), (330, 288, 48), (300, 322, 52)):
        ring(cx, cy, r * 0.62, 7, NOODLE_D, 0.8)
        ring(cx, cy, r * 0.34, 6, NOODLE_D, 0.8)
    # spring-onion flecks and chilli dots
    seed = 987654
    for _ in range(46):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = 150 + seed % 300
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 252 + seed % 104
        if ((x - 300) / 185) ** 2 + ((y - 316) / 78) ** 2 < 1:
            circle(x, y, 4, (64, 168, 92))
    for x, y in ((212, 300), (356, 268), (418, 330), (276, 348)):
        circle(x, y, 9, CORAL)
        circle(x - 3, y - 3, 3, (255, 160, 140))
    # lifted noodle strands hanging from the chopsticks
    for i, x in enumerate(range(356, 428, 12)):
        wavy_line(x, 168, 292 - abs(i - 3) * 8, 7, 46, 7, NOODLE,
                  phase=i * 1.3)
        wavy_line(x, 168, 292 - abs(i - 3) * 8, 7, 46, 2, NOODLE_D,
                  alpha=0.7, phase=i * 1.3)
    ellipse(392, 160, 52, 26, NOODLE)
    ring(392, 160, 30, 6, NOODLE_D, 0.8)
    # chopsticks, tapered, from top right
    polygon([(556, 52), (574, 66), (408, 176), (394, 162)], WOOD)
    polygon([(540, 30), (558, 42), (386, 158), (374, 144)], WOOD_D)
    circle(565, 59, 9, GOLD)
    circle(549, 36, 9, GOLD)
    # steam curls
    for x, phase in ((168, 0.0), (238, 2.0), (470, 4.0)):
        wavy_line(x, 238, 138, 16, 72, 9, (255, 255, 255), alpha=0.55,
                  phase=phase)


def sign_and_door():
    # sign band across the bowl
    rounded_rect(92, 400, 508, 504, 26, TEAL_D)
    rounded_rect(102, 410, 498, 494, 20, TEAL)
    for x in range(122, 490, 36):
        circle(x, 420, 4, GOLD)
    draw_text("MOON NOODLE", 300, 428, 6, CREAM, spacing=4)
    draw_text("MIDNIGHT RAMEN", 300, 476, 2, GOLD, spacing=3)
    # arched glowing door, squared off at the pavement
    rounded_rect(252, 520, 348, 668, 44, WOOD_D)
    rect(252, 624, 348, 668, WOOD_D)
    rounded_rect(262, 530, 338, 668, 36, (255, 196, 92))
    rect(262, 624, 338, 668, (255, 196, 92))
    # stone step up to the door
    polygon([(240, 668), (360, 668), (376, 688), (224, 688)], (96, 94, 122))
    rect(224, 684, 376, 690, (52, 50, 74))
    rect(296, 536, 304, 668, WOOD_D)
    circle(288, 606, 6, TEAL_D)
    circle(312, 606, 6, TEAL_D)
    # noren curtain strips over the door
    for i, x in enumerate(range(258, 338, 20)):
        rect(x, 516, x + 16, 566, CORAL if i % 2 else TEAL)
        circle(x + 8, 540, 5, CREAM)
    # egg windows either side of the door
    for cx in (172, 428):
        circle(cx, 566, 46, CREAM)
        circle(cx, 566, 38, (255, 252, 240))
        circle(cx, 566, 21, GOLD)
        circle(cx - 7, 558, 7, (255, 220, 140))
        ring(cx, 566, 46, 6, TEAL_D)
    # number plaque beside the door
    rounded_rect(362, 596, 438, 660, 14, CREAM)
    rounded_rect(368, 602, 432, 654, 10, TEAL)
    draw_text("27", 400, 610, 5, CREAM, spacing=4)


def lanterns_and_props():
    for cx, cy, c in ((66, 420, CORAL), (534, 420, GOLD),
                      (84, 520, GOLD), (516, 520, CORAL)):
        thick_line(cx, cy - 74, cx, cy - 34, 4, INK)
        ellipse(cx, cy, 30, 38, c)
        for dy in (-20, 0, 20):
            ellipse(cx, cy + dy, 30 - abs(dy) // 2, 6, (0, 0, 0), 0.12)
        rect(cx - 10, cy - 44, cx + 10, cy - 34, TEAL_D)
        rect(cx - 10, cy + 34, cx + 10, cy + 44, TEAL_D)
        circle(cx, cy, 46, c, 0.12)
    # menu board on the pavement
    polygon([(96, 700), (156, 700), (166, 772), (86, 772)], WOOD_D)
    polygon([(104, 708), (148, 708), (155, 764), (97, 764)], CREAM)
    draw_text("OPEN", 126, 714, 2, TEAL_D, spacing=2)
    for i, yy in enumerate(range(738, 762, 9)):
        rect(108, yy, 146 - i * 8, yy + 4, CORAL)
    # potted spring onions
    for cx in (486, 540):
        polygon([(cx - 24, 724), (cx + 24, 724), (cx + 16, 770),
                 (cx - 16, 770)], CORAL_D)
        rect(cx - 26, 716, cx + 26, 730, CORAL)
        for dx, lean in ((-14, -18), (0, 0), (14, 18)):
            thick_line(cx + dx, 720, cx + dx + lean, 664, 8, (64, 168, 92))
            thick_line(cx + dx, 720, cx + dx + lean, 664, 3, (120, 210, 130))


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw.extend(PIX[y * W * 3:(y + 1) * W * 3])

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    sky()
    pavement()
    bowl_building()
    noodles_and_chopsticks()
    sign_and_door()
    lanterns_and_props()
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    try:
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        size = save_png(out)
    except OSError:
        out = "entry.png"
        size = save_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
