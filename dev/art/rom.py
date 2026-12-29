# Copyright (c) 2026 Benjamin Gorman and memROMry contributors
# SPDX-License-Identifier: GPL-3.0-only (the author credit must be kept: see NOTICE)
"""ROM himself, drawn from parts so that he is the same character in every pose.

Everything is placed by hand on a 44 x 40 grid. Each part is outlined on its own and stacked,
the way a sprite artist would layer it, then baked into memromry/art/rom.png.
"""

from __future__ import annotations

import math

import pygame

W, H = 44, 40
MID, FLOOR = 22, 38                     # centre line, and where his boots stand

OUTLINE = (92, 32, 84)
PINKS = [(168, 62, 124), (214, 96, 150), (244, 134, 178), (255, 170, 203), (255, 211, 228)]
PUPIL, SHINE = (44, 16, 58), (255, 255, 255)
BLUSH = (255, 112, 160)
MOUTH, TONGUE, TEETH = (92, 20, 62), (255, 128, 150), (255, 250, 252)
BOOT, BOOT_LIT, SOLE = (122, 222, 186), (190, 250, 224), (62, 140, 122)
GLASS, LENS = (255, 214, 120), (190, 226, 255)
WATER, WATER_LIT = (124, 200, 255), (222, 244, 255)
PAPER, PAPER_LINE, WOOD = (250, 244, 255), (176, 150, 226), (196, 156, 255)

# The folds: overlapping lobes (x, y, width, height). Their edges become the creases.
LOBES = [(11.0, 18, 5.0, 6.0), (13.0, 12.5, 5.2, 4.8), (18.2, 9.6, 5.0, 4.4),
         (25.8, 9.6, 5.0, 4.4), (31.0, 12.5, 5.2, 4.8), (33.0, 18, 5.0, 6.0),
         (12.6, 23.8, 5.6, 5.0), (31.4, 23.8, 5.6, 5.0), (22, 26.4, 8.5, 4.6)]
FACE = (22, 20.2, 11.6, 8.2)
LIGHT = (-0.42, -0.68, 0.60)


def sheet() -> pygame.Surface:
    return pygame.Surface((W, H), pygame.SRCALPHA)


def outlined(part: pygame.Surface, colour=OUTLINE) -> pygame.Surface:
    wide, tall = part.get_size()
    done = pygame.Surface((wide, tall), pygame.SRCALPHA)
    solid = pygame.mask.from_surface(part, 1)
    for x in range(wide):
        for y in range(tall):
            if not solid.get_at((x, y)) and any(
                    0 <= a < wide and 0 <= b < tall and solid.get_at((a, b))
                    for a, b in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))):
                done.set_at((x, y), colour)
    done.blit(part, (0, 0))
    return done


def _bump(x: float, y: float, lobe: tuple) -> tuple[float, float] | None:
    """Height and light on a rounded lobe, or None outside it."""
    dx, dy = (x - lobe[0]) / lobe[2], (y - lobe[1]) / lobe[3]
    rest = 1 - dx * dx - dy * dy
    if rest < 0:
        return None
    z = math.sqrt(rest)
    return z, dx * LIGHT[0] + dy * LIGHT[1] + z * LIGHT[2]


def brain(squash: int = 0) -> pygame.Surface:
    part, owner = sheet(), {}
    for x in range(W):
        for y in range(H):
            py = MID + (y - MID - squash) * (1 + squash * 0.045)
            face = _bump(x, py, FACE)
            best = max(((b, i) for i, lobe in enumerate(LOBES) if (b := _bump(x, py, lobe))),
                       default=None)
            if face and face[0] > 0.30:
                owner[x, y], light = "face", 0.30 + 0.62 * face[1]
            elif best:
                owner[x, y], light = best[1], best[0][1]
            elif face:
                owner[x, y], light = "face", 0.2
            else:
                continue
            tone = sum(light > step for step in (0.05, 0.36, 0.62, 0.90))
            part.set_at((x, y), PINKS[tone])
    for (x, y), lobe in owner.items():          # creases, with a lit lip underneath
        for other in ((x + 1, y), (x, y + 1)):
            if owner.get(other, lobe) != lobe and "face" not in (lobe, owner[other]):
                part.set_at((x, y), PINKS[0])
    top = min(y for (x, y) in owner if x == MID)
    for y in range(top, top + 6):               # the split between the two halves
        part.set_at((MID - (y - top) // 4, y), PINKS[0])
    for path in FOLDS:
        for x, y in path:
            if (x, y + squash) in owner:
                part.set_at((x, y + squash), PINKS[1])
    return outlined(part)


FOLDS = [[(16, 8), (17, 9), (18, 9), (19, 8)], [(11, 12), (12, 13), (13, 13), (14, 12)],
         [(26, 9), (27, 10), (28, 9)], [(30, 13), (31, 12), (32, 12), (33, 13)],
         [(9, 18), (10, 17), (10, 19)], [(34, 17), (35, 18), (34, 19)],
         [(10, 25), (11, 26), (12, 26)], [(32, 26), (33, 26), (34, 25)]]


def limb(points: list[tuple], thick: int = 2, tone: int = 2) -> pygame.Surface:
    part = sheet()
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        steps = max(abs(bx - ax), abs(by - ay), 1)
        for i in range(int(steps) + 1):
            x, y = round(ax + (bx - ax) * i / steps), round(ay + (by - ay) * i / steps)
            for dx in range(thick):
                for dy in range(thick):
                    if 0 <= x + dx < W and 0 <= y + dy < H:
                        part.set_at((x + dx, y + dy), PINKS[tone + 1 if dy == 0 and dx == 0 else tone])
    return part


def arm(points: list[tuple]) -> pygame.Surface:
    part = limb(points)
    x, y = points[-1]
    for dx, dy, tone in ((0, -1, 4), (1, -1, 3), (-1, 0, 3), (0, 0, 3), (1, 0, 3), (2, 0, 2),
                         (-1, 1, 3), (0, 1, 3), (1, 1, 2), (2, 1, 2), (0, 2, 2), (1, 2, 1)):
        if 0 <= x + dx < W and 0 <= y + dy < H:
            part.set_at((int(x + dx), int(y + dy)), PINKS[tone])
    return outlined(part)


def leg(hip: tuple, foot: tuple, side: int) -> pygame.Surface:
    """side is -1 for a boot that points left and 1 for right."""
    part = limb([hip, foot], 2, 1)
    x, y = foot
    left = x - 2 if side < 0 else x - 1
    for dx in range(5):
        part.set_at((left + dx, y + 1), BOOT)
        part.set_at((left + dx, y + 2), SOLE)
        if 0 < dx < 4:
            part.set_at((left + dx, y), BOOT_LIT if dx == 1 else BOOT)
    return outlined(part)


def stamp(part: pygame.Surface, rows: str, x: int, y: int, colours: dict) -> None:
    for dy, row in enumerate(rows.split()):
        for dx, key in enumerate(row):
            if key != "." and 0 <= x + dx < W and 0 <= y + dy < H:
                part.set_at((x + dx, y + dy), colours[key])


# Plain dark eyes. All the expression comes from their shape, the brows and the mouth.
EYES = {"open": ".PP. PPPP PPPP PPPP PPPP .PP.", "wide": ".PPP. PPPPP PPPPP PPPPP PPPPP PPPPP PPPPP .PPP.",
        "shut": "P....P PP..PP .PPPP.", "joy": "..PP.. .PPPP. PP..PP P....P"}
MOUTHS = {
    "smile": "M.......M MM.....MM .MMMMMMM. ..MMMMM..",
    "grin": "MMMMMMMMM MWWWWWWWM MMMMMMMMM .MRRRRRM. ..MMMMM..",
    "small": ".MMMM. M....M",
    "wobble": ".MM..MM. M..MM..M",
    "grit": ".MMMMMMMMM. MWMWWMWWMWM MWMWWMWWMWM .MMMMMMMMM.",
    "oh": ".MMM. MRRRM MRRRM .MMM.",
    "flat": "MMMMMM",
    "skew": "....MM .MMM.. M.....",
}


def face(eyes: str = "open", look: tuple = (0, 0), mouth: str = "smile", brows: str = "",
         down: int = 0, blush: bool = True) -> pygame.Surface:
    lines = sheet()
    top = 13 + down
    rows = EYES[eyes]
    wide, tall = len(rows.split()[0]), len(rows.split())
    for middle in (17, 27):
        x = middle - wide // 2 + look[0]
        y = top + 5 - tall // 2 + look[1]
        stamp(lines, rows, x, y, {"P": PUPIL})
    shapes = {"worried": ((14, 1), (15, 0), (16, 0), (17, -1), (18, -1), (19, -2)),
              "cross": ((14, -2), (15, -2), (16, -1), (17, -1), (18, 0), (19, 0)),
              "raised": ((14, -1), (15, -2), (16, -2), (17, -2), (18, -2), (19, -1))}
    for x, dy in shapes.get(brows.split("-")[0], ()):
        for thick in (0, 1):
            lines.set_at((x, top - 3 + dy + thick), OUTLINE)
            if not brows.endswith("-one"):
                lines.set_at((44 - x, top - 3 + dy + thick), OUTLINE)
    rows = MOUTHS[mouth]
    stamp(lines, rows, MID - len(rows.split()[0]) // 2, 23 + down,
          {"M": MOUTH, "R": TONGUE, "W": TEETH})
    if blush:
        for x in (12, 13, 30, 31):
            lines.set_at((x, 22 + down), BLUSH)
    return lines


# Props ---------------------------------------------------------------------------------------

def glasses(down: int = 0) -> pygame.Surface:
    part = sheet()
    part.set_at((22, 16 + down), GLASS)
    for x in (13, 23):
        pygame.draw.rect(part, GLASS, (x, 14 + down, 9, 8), 1)
        for corner in ((x, 14 + down), (x + 8, 14 + down), (x, 21 + down), (x + 8, 21 + down)):
            part.set_at(corner, (0, 0, 0, 0))
        part.set_at((x + 6, 15 + down), LENS)
        part.set_at((x + 7, 16 + down), LENS)
    for x in (10, 11, 12, 32, 33, 34):
        part.set_at((x, 16 + down), GLASS)
    return part


def magnifier(x: int, y: int) -> pygame.Surface:
    part = sheet()
    pygame.draw.line(part, WOOD, (x + 8, y + 8), (x + 11, y + 11), 2)
    pygame.draw.circle(part, (*LENS, 55), (x + 4, y + 4), 5)
    pygame.draw.circle(part, GLASS, (x + 4, y + 4), 6, 1)
    pygame.draw.circle(part, GLASS, (x + 4, y + 4), 5, 1)
    part.set_at((x + 2, y + 1), SHINE)
    part.set_at((x + 1, y + 2), SHINE)
    return outlined(part)


def clipboard(x: int, y: int) -> pygame.Surface:
    part = sheet()
    pygame.draw.rect(part, WOOD, (x, y, 11, 9))
    pygame.draw.rect(part, PAPER, (x + 1, y + 2, 9, 6))
    pygame.draw.rect(part, GLASS, (x + 4, y, 3, 2))
    for row, wide in ((3, 7), (5, 5)):
        pygame.draw.line(part, PAPER_LINE, (x + 2, y + row), (x + 1 + wide, y + row))
    return outlined(part)


HEART = ".HH.HH. HLHHHHH HHHHHHH HHHHHHD .HHHHD. ..HHD.. ...D..."
DROP = ".W. .W. WLW WWW .W."
QUESTION = ".QQQ. QQ.QQ ...QQ ..QQ. ..QQ. ..... ..QQ."
SPARK = ".S. SSS .S."


def prop(rows: str, x: int, y: int, border: bool = True) -> pygame.Surface:
    part = sheet()
    stamp(part, rows, x, y, {
        "H": (255, 104, 150), "L": (255, 220, 232), "D": (206, 58, 112), "W": WATER,
        "Q": (255, 224, 130), "S": (190, 250, 224)} | ({"L": WATER_LIT} if "W" in rows else {}))
    return outlined(part) if border else part


# Poses ---------------------------------------------------------------------------------------

def compose(*layers: pygame.Surface) -> pygame.Surface:
    frame = sheet()
    for layer in layers:
        frame.blit(layer, (0, 0))
    return frame


def shifted(layer: pygame.Surface, dx: int, dy: int) -> pygame.Surface:
    moved = sheet()
    moved.blit(layer, (dx, dy))
    return moved


STANDING = [leg((17, 28), (17, 35), -1), leg((25, 28), (25, 35), 1)]
DOWN_LEFT, DOWN_RIGHT = [(9, 21), (6, 24), (6, 26)], [(33, 21), (36, 24), (36, 26)]


def stand(expression: pygame.Surface, left=DOWN_LEFT, right=DOWN_RIGHT, breath: int = 0,
          front: bool = False, *, extra=()) -> pygame.Surface:
    arms = [shifted(arm(points), 0, breath) for points in (left, right) if points]
    body = [brain(breath), shifted(expression, 0, breath)]
    return compose(*STANDING, *((*body, *arms) if front else (*arms, *body)), *extra)


def sit(expression: pygame.Surface, swing: int = 0, left=None, right=None, breath: int = 0,
        front: bool = True, *, extra=()) -> pygame.Surface:
    """Perched on a ledge. His seat is level with y = 29; his boots dangle below it."""
    legs = [leg((16, 28), (16 - max(0, swing), 34 - abs(max(0, swing))), -1),
            leg((26, 28), (26 - min(0, swing), 34 - abs(min(0, swing))), 1)]
    left = left or [(9, 22), (6, 25), (7, 28)]
    right = right or [(33, 22), (36, 25), (35, 28)]
    arms = [arm(left), arm(right)]
    body = [brain(breath), shifted(expression, 0, breath)]
    return compose(*((*body, *legs, *arms) if front else (*arms, *body, *legs)), *extra)


def animations() -> dict[str, list[tuple[pygame.Surface, int, int]]]:
    """name -> frames of (picture, milliseconds, height off the ground)."""
    happy, shut = face(), face("shut")
    worry = dict(mouth="wobble", brows="worried")
    chin = [(33, 22), (34, 27), (27, 28)]
    up_left, up_right = [(9, 18), (5, 13), (4, 9)], [(33, 18), (37, 13), (38, 9)]
    reading = dict(mouth="small", brows="raised", blush=False)
    hold = dict(left=[(9, 22), (11, 28), (15, 30)], right=[(33, 22), (32, 28), (27, 30)], front=True)
    board = clipboard(16, 26)
    lens = [(33, 20), (37, 24), (37, 26)]

    def swinging(*faces, **more) -> list:
        """Slow leg swing with a blink; faces are (open, shut)."""
        opened, closed = faces
        return [(sit(opened, 0, **more), 900, 0), (sit(opened, 2, breath=0, **more), 420, 0),
                (sit(opened, 0, **more), 500, 0), (sit(opened, -2, **more), 420, 0),
                (sit(opened, 0, **more), 900, 0), (sit(closed, 0, **more), 130, 0),
                (sit(opened, 0, breath=1, **more), 700, 0)]

    return {
        "happy": [(stand(happy), 900, 0), (stand(happy, breath=1), 700, 0), (stand(happy), 900, 0),
                  (stand(shut), 130, 0), (stand(happy), 500, 0), (stand(happy, breath=1), 700, 0),
                  (stand(face(look=(1, 0))), 900, 0), (stand(face(look=(-1, 0))), 700, 0)],
        "worried": [(stand(face(look=(1, -1), **worry), right=chin, front=True), 1100, 0),
                    (stand(face(look=(1, -1), **worry), right=chin, front=True, breath=1), 700, 0),
                    (stand(face("shut", **worry), right=chin, front=True), 130, 0),
                    (stand(face(look=(-1, 0), **worry), right=chin, front=True), 1000, 0)],
        "panic": [(stand(face("wide", mouth="grit", brows="worried", blush=False),
                         [(9, 18), (6 - n, 13), (9, 9)], [(33, 18), (36 + n, 13), (33, 9)], front=True,
                         extra=[prop(DROP, 2 + n, 3 + 4 * n), prop(DROP, 38 - n, 7 - 4 * n)]), 190, 0)
                  for n in (0, 1)],
        "scan": [(stand(face(look=(dx, 1), **reading), breath=b, extra=[glasses(b), shifted(board, 0, 0)],
                        **hold), ms, 0)
                 for dx, b, ms in ((-1, 0, 420), (0, 0, 300), (1, 0, 420), (-1, 1, 380), (0, 1, 300),
                                   (1, 1, 420))],
        "jump": [(stand(face("shut", mouth="grin"), breath=2), 130, 0),
                 (stand(face("joy", mouth="grin"), up_left, up_right), 90, 3),
                 (stand(face("joy", mouth="grin"), up_left, up_right,
                        extra=[prop(SPARK, 1, 1, False), prop(SPARK, 40, 4, False)]), 230, 5),
                 (stand(face("joy", mouth="grin"), up_left, up_right,
                        extra=[prop(SPARK, 6, 4, False), prop(SPARK, 36, 0, False)]), 100, 3),
                 (stand(face("shut", mouth="grin"), breath=2), 120, 0),
                 (stand(face("joy", mouth="grin"), up_left, up_right), 420, 0)],
        "confused": [(stand(face(look=(-1, -1), mouth="skew", brows="raised-one"),
                            right=[(33, 18), (37, 12), (33 + n, 7)], front=True,
                            extra=[prop(QUESTION, 3, 2 + n)]), 260 if n else 340, 0) for n in (0, 1)],
        "sit": swinging(happy, shut),
        "sit-worried": swinging(face(look=(-1, 0), **worry), face("shut", **worry)),
        "sit-panic": [(sit(face("wide", mouth="grit", brows="worried", blush=False), n * 2 - 1,
                           [(9, 18), (6 - n, 13), (9, 9)], [(33, 18), (36 + n, 13), (33, 9)],
                           extra=[prop(DROP, 2 + n, 3 + 4 * n), prop(DROP, 38 - n, 7 - 4 * n)]), 190, 0)
                      for n in (0, 1)],
        "sit-think": swinging(face(look=(-1, -1), mouth="flat", brows="raised-one"),
                              face("shut", mouth="flat", brows="raised-one"), right=chin),
        "sit-search": [(sit(face("wide", look=(dx, 0), mouth="oh", brows="raised", blush=False), 0,
                            right=[(33, 22), (36, 26), (34 + dx, 26)],
                            extra=[magnifier(22 + dx, 13)]), ms, 0)
                       for dx, ms in ((-1, 700), (0, 260), (1, 700), (0, 260))],
        "sit-read": [(sit(face(look=(dx, 1), **reading), 0, hold["left"], hold["right"],
                          extra=[glasses(), board]), ms, 0)
                     for dx, ms in ((-1, 800), (0, 500), (1, 800), (0, 400))],
        "sit-love": [(sit(face(eyes, mouth="smile"), 0, [(9, 22), (12, 27), (15, 28)],
                          [(33, 22), (32, 27), (27, 28)], breath=0,
                          extra=[prop(HEART, 18, 25 - n)]), ms, 0)
                     for eyes, n, ms in (("joy", 0, 900), ("joy", 1, 500), ("open", 0, 1200))],
        "sit-joy": swinging(face("joy", mouth="grin"), face("joy", mouth="grin")),
    }
