"""
Paint the combat effects for Unity: the melee danger ring, the spore bolt, the Kitsunebi flames,
the stance ring under the hero, the Stance Burst and the flames on a burning enemy.
    blender --background --factory-startup --python paint_attack_fx.py
"""
import math
import os

import bpy
import numpy as np

SS = 3
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../Assets/_Game/Art/Textures"))


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32) / 255


INK = rgb("15161B")


def grid(cell, margin=1.0):
    n = cell * SS
    axis = ((np.arange(n, dtype=np.float32) + 0.5) / n * 2 - 1) * margin
    return np.meshgrid(axis, axis)


def shrink(col, a, cell):
    small = lambda v: v.reshape(cell, SS, cell, SS, -1).mean(axis=(1, 3))
    alpha = small(a)
    return np.concatenate([np.where(alpha > 0, small(col * a[..., None]) / np.maximum(alpha, 1e-4), INK), alpha], axis=2)


def save(name, sheet):
    h, w = sheet.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels.foreach_set(sheet.astype(np.float32).ravel())
    img.filepath_raw, img.file_format = os.path.join(OUT, name + ".png"), "PNG"
    img.save()
    print("[kit] FX", name, w, h)


def danger_ring():
    """One row. The fill reaches the rim in the last frame. Nothing is painted outside the hit radius."""
    cell, frames, margin = 448, 12, 1.06                 # MeleeDangerRing.SheetFrames, SheetMargin
    blood, red, hot = rgb("7E1420"), rgb("D8342C"), rgb("FFB08A")
    x, y = grid(cell, margin)
    r, th = np.hypot(x, y), np.arctan2(y, x)
    depth = 1.0 - r
    # Thorns grow inwards from the rim, every third one longer, all hooked the same way
    count = 30
    turn = (th + 0.9 * depth) / math.tau * count
    slot = np.floor(turn)
    length = np.where(slot % 3 == 0, 0.17, 0.09)
    side = np.abs(turn - slot - 0.5) * math.tau / count
    thorn = (depth < 0.05 + length) & (side < 0.065 * (1 - (depth - 0.05) / length))
    thorn_ink = (depth < 0.05 + length + 0.03) & (side < 0.065 * (1 - (depth - 0.05) / (length + 0.03)) + 0.012)
    brush = 0.050 + 0.012 * np.sin(3 * th + 0.7) + 0.006 * np.sin(8 * th)
    out = []
    for f in range(frames):
        p = (f + 1) / frames
        col, a = np.empty(x.shape + (3,), np.float32), np.zeros_like(x)
        col[:], a[r < 1] = blood, 0.26
        fill = r < p
        col[fill], a[fill] = red, 0.44
        wave = fill & (r > p - 0.035)
        col[wave], a[wave] = hot, 0.85
        for mask, c in ((thorn_ink, INK), (thorn, red), (depth < brush + 0.022, INK), (depth < brush, red), (depth < 0.014, INK)):
            m = mask & (r < 1)
            col[m], a[m] = c, 0.96
        out.append(shrink(col, a, cell))
    save("Hazard_DangerRing", np.concatenate(out, axis=1))


def spore_bolt():
    """Flies towards +x. Rows from the top: spore, Koi reflection, Komainu reflection."""
    cell, frames, head, radius = 192, 6, 0.42, 0.34      # CombatProjectile.SheetFrames, SheetHeadX
    looks = [("3C6A22", "86C232", "D2F25A", "FBFFDC"), ("12566E", "1FB4CC", "8CF0F2", "F2FFFF"), ("8A5414", "EBB23A", "FFE48A", "FFFBE6")]
    x, y = grid(cell)
    rows = []
    for dark, body, light, shine in [[rgb(h) for h in look] for look in looks]:
        row = []
        for f in range(frames):
            t = math.tau * f / frames
            back = np.clip((x + 0.94) / (head + 0.94), 0, 1)
            sway = 0.09 * (1 - back) * np.sin(7 * x + t)
            flick = 1 + 0.16 * (1 - back) * np.sin(15 * x + 2 * t)
            tail = np.where(x < head, radius * back ** 0.85 * flick - np.abs(y - sway), -1)
            ball = radius - np.hypot(x - head, y)
            d = np.maximum(tail, ball)
            d[(x < -0.94)] = -1
            col, a = np.empty(x.shape + (3,), np.float32), np.zeros_like(x)
            col[:] = INK

            def put(mask, c):
                col[mask], a[mask] = c, 1

            # Loose spores drift back and shrink; each wraps once per loop
            for i, (sy, size, phase) in enumerate(((0.30, 0.075, 0.0), (-0.33, 0.065, 0.45), (0.22, 0.05, 0.7), (-0.24, 0.055, 0.15))):
                k = (f / frames + phase) % 1
                s = np.hypot(x - (0.25 - 1.0 * k), y - sy * (1 - 0.25 * k)) - size * (1 - 0.6 * k)
                put(s < 0.035, INK)
                put(s < 0, light)
            put(d > 0, INK)
            put(d > 0.055, dark)
            put(d > 0.095, body)
            inner = np.where(x < head, 0.5 * radius * np.clip((x + 0.45) / (head + 0.45), 0, 1) - np.abs(y - sway), 0.5 * radius - np.hypot(x - head, y))
            put(inner > 0, light)
            put(np.hypot(x - head - 0.05, y) < 0.085 + 0.015 * math.sin(t), shine)
            row.append(shrink(col, a, cell))
        rows.append(np.concatenate(row, axis=1))
    save("Proj_SporeBolt", np.concatenate(rows[::-1], axis=0))   # image rows start at the bottom


def kitsunebi():
    """Fox-eared flame, one per stack. Rows from the top: burning, and white-hot when the next hit explodes."""
    cell, frames = 96, 6                                 # KitsunebiMarks.SheetFrames, SheetRows
    x, y = grid(cell)
    rows = []
    for looks in (("A8321A", "F07A1E", "FFC24A"), ("E8641A", "FFC83C", "FFF8D8")):
        dark, body, light = [rgb(h) for h in looks]
        row = []
        for f in range(frames):
            t = math.tau * f / frames

            def lick(cy, base, half, height, lean, phase):
                k = np.clip((y - cy) / height, 0, 1)     # 0 at the cheeks, 1 at the tip
                mid = base + lean * k ** 1.5 + 0.12 * k * np.sin(t + 3.0 * k + phase)
                return np.where((y > cy) & (k < 1), half * (1 - k) ** 0.75 - np.abs(x - mid), -1)

            def flame(cy, r, height):
                chin = np.where(y < cy, 1.0 + 0.9 * np.abs(x) / r, 1.0)
                d = r - np.hypot(x, (y - cy) * chin)
                for side in (-1, 1):
                    d = np.maximum(d, lick(cy, side * r * 0.52, r * 0.48, height * 0.72, side * 0.24, side))
                return np.maximum(d, lick(cy, 0, r * 0.62, height, 0, 2.0))

            col, a = np.empty(x.shape + (3,), np.float32), np.zeros_like(x)
            col[:] = INK

            def put(mask, c):
                col[mask], a[mask] = c, 1

            grow = 0.05 * math.sin(t)
            outer = flame(-0.30, 0.60, 1.20 + grow)
            put(outer > 0, INK)
            put(outer > 0.09, dark)
            put(outer > 0.15, body)
            put(flame(-0.36, 0.33, 0.66 + grow) > 0, light)
            for side in (-1, 1):                         # slanted fox eyes
                ex, ey = x - side * 0.17, y + 0.33
                u, v = ex * 0.88 + side * ey * 0.47, ey * 0.88 - side * ex * 0.47
                put((u / 0.115) ** 2 + (v / 0.055) ** 2 < 1, INK)
            row.append(shrink(col, a, cell))
        rows.append(np.concatenate(row, axis=1))
    save("Fx_Kitsunebi", np.concatenate(rows[::-1], axis=0))


def stance_ring():
    """Three cells, turned in the game: Kitsune's nine tails, Koi's circling fish, and the Koi parry window."""
    cell = 384                                           # StanceRing.SheetColumns
    x, y = grid(cell)
    r, th = np.hypot(x, y), np.arctan2(y, x)

    def canvas():
        col, a = np.empty(x.shape + (3,), np.float32), np.zeros_like(x)
        col[:] = INK

        def put(mask, c, alpha=1.0):
            col[mask], a[mask] = c, alpha
        return col, a, put

    def spokes(count, lean, inner, outer, width):
        """Distance inside curved spikes that lean as they reach out from the band."""
        k = np.clip((r - inner) / (outer - inner), 0, 1)
        turn = (th - lean * k ** 1.3) / math.tau * count
        off = (turn - np.floor(turn) - 0.5) * math.tau / count * r
        return np.where((r > inner) & (k < 1), width * (1 - k) ** 0.7 - np.abs(off), -1)

    red, orange, gold, cream = [rgb(h) for h in ("A8321A", "F07A1E", "FFC24A", "FFF3CF")]
    col, a, put = canvas()
    put(r < 0.62, orange, 0.24)
    tails = spokes(9, 0.62, 0.55, 0.99, 0.185)
    put(tails > 0, INK)
    put(tails > 0.030, red)
    put(tails > 0.055, orange)
    put(spokes(9, 0.50, 0.55, 0.84, 0.085) > 0, gold)
    put(np.abs(r - 0.58) < 0.075, INK)
    put(np.abs(r - 0.58) < 0.045, gold)
    put(np.abs(r - 0.42) < 0.012, orange, 0.8)
    kitsune = shrink(col, a, cell)

    def waves(count, inner, outer):
        turn = th / math.tau * count
        off = (turn - np.floor(turn) - 0.5) * 2
        return inner + (outer - inner) * np.sqrt(np.clip(1 - off ** 2, 0, 1)) - r

    navy, blue, sky, foam = [rgb(h) for h in ("17406E", "2E80D9", "7CC4F5", "EAF8FF")]
    col, a, put = canvas()
    crest = waves(14, 0.80, 0.98)
    put(crest > 0, INK)
    put(crest > 0.030, blue)
    put(crest > 0.085, navy)
    put(r < 0.76, blue)
    put(r < 0.76, navy, 0.55)
    put(r < 0.42, blue, 0.24)
    put(np.abs(r - 0.43) < 0.035, INK)
    put(np.abs(r - 0.43) < 0.015, sky)
    put(np.abs(r - 0.78) < 0.035, INK)
    put(np.abs(r - 0.78) < 0.015, foam)
    for start, main, patch in ((0.0, foam, rgb("D8342C")), (math.pi, rgb("D8342C"), foam)):
        along = np.angle(np.exp(1j * (th - start))) / 0.80    # -1 at the tail, 1 at the nose
        across = (r - 0.605) + 0.030 * np.sin(4 * along)
        k = np.clip((along + 0.62) / 1.62, 0, 1)
        body = np.where((along > -0.62) & (along < 1), 0.40 * k ** 0.75 * (1 - k) ** 0.42, -1) * 0.40 - np.abs(across)
        t = np.clip((-0.45 - along) / 0.55, 0, 1)
        fan = np.where((along < -0.45) & (along > -1), 0.02 + 0.105 * t - np.abs(across), -1)
        fan = np.where(np.abs(across) < 0.055 * np.clip((t - 0.45) / 0.55, 0, 1), -1, fan)
        fin = 0.045 - np.hypot((along - 0.30) * 0.45 + 0.6 * (np.abs(across) - 0.10), (np.abs(across) - 0.10) * 0.8)
        fish = np.maximum(np.maximum(body, fan), fin)
        put(fish > -0.022, INK)
        put(fish > 0, main)
        put((body > 0) & (np.hypot((along - 0.02) * 0.48, across - 0.02) < 0.075), patch)
        put(np.hypot((along - 0.74) * 0.48, np.abs(across) - 0.035) < 0.016, INK)
    koi = shrink(col, a, cell)

    teal, cyan = rgb("0E7F8C"), rgb("35DDE6")
    col, a, put = canvas()
    crest = waves(14, 0.84, 0.99)
    put(crest > 0, INK)
    put(crest > 0.025, cyan)
    put(r < 0.80, cyan, 0.38)
    put(np.abs(r - 0.82) < 0.055, INK)
    put(np.abs(r - 0.82) < 0.035, foam)
    scales = waves(14, 0.60, 0.72)
    put((scales > 0) & (scales < 0.035), foam, 0.95)
    scales = waves(14, 0.44, 0.56)
    put((scales > 0) & (scales < 0.028), cyan, 0.95)
    put(np.abs(r - 0.36) < 0.014, teal, 0.9)
    parry = shrink(col, a, cell)
    save("Hero_StanceRing", np.concatenate([kitsune, koi, parry], axis=1))


def stance_burst():
    """Rows from the top: Kitsune fire, Koi wave. The outer edge is the burst radius from the third frame on."""
    cell, frames, margin = 448, 8, 1.04                  # StanceBurstFx.SheetFrames, SheetMargin
    x, y = grid(cell, margin)
    r, th = np.hypot(x, y), np.arctan2(y, x)
    reach = (0.72, 0.92, 1, 1, 1, 1, 1, 1)
    width = (0.60, 0.62, 0.56, 0.46, 0.36, 0.27, 0.19, 0.12)
    gap = (0, 0, 0, 0.06, 0.16, 0.28, 0.42, 0.56)        # the ring breaks up as it dies
    rng = np.random.default_rng(3)
    sparks = [(rng.uniform(0, math.tau), rng.uniform(0.35, 0.85), rng.uniform(0.014, 0.030)) for _ in range(26)]
    rows = []
    for fire, looks in ((True, ("A8321A", "F07A1E", "FFC24A", "FFF3CF")), (False, ("17406E", "2E80D9", "7CC4F5", "EAF8FF"))):
        dark, body, light, hot = [rgb(h) for h in looks]
        row = []
        for f in range(frames):
            big, w = reach[f], width[f]
            k = (big - r) / w                            # 0 at the outer edge, 1 at the deepest tongue

            def tongues(count, lean, phase):
                turn = (th + lean * np.clip(k, 0, 1) + phase) / math.tau * count
                t = 1 - np.abs(2 * (turn - np.floor(turn)) - 1)
                tall = 0.62 + 0.38 * np.sin(np.floor(turn) % count * 2.4)
                shape = t ** 1.6 if fire else np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * 0.75
                return 0.24 + 0.76 * tall * shape - gap[f]

            deep = np.maximum(tongues(13 if fire else 15, 0.75 if fire else -0.35, 0.09 * f), 0)
            col, a = np.empty(x.shape + (3,), np.float32), np.zeros_like(x)
            col[:] = INK

            def put(mask, c, alpha=1.0):
                col[mask], a[mask] = c, alpha

            if f < 3:
                put(r < big, light, (0.60, 0.38, 0.16)[f])
            if not fire:
                put(np.abs(r - big * (0.40 + 0.05 * f)) < 0.016, hot, 0.8)
            for ang, dist, size in sparks:
                d = np.hypot(x - math.cos(ang) * dist * big, y - math.sin(ang) * dist * big) - size * (1 - f / frames)
                if 0 < f < 6:
                    put(d < 0.011, INK)
                    put(d < 0, light if fire else hot)
            inside = (k > 0) & (deep > 0)
            line = 0.016 / w
            put(inside & (k < deep), INK)
            bands = ((dark, 0, 1), (body, 0.05, 0.80), (light, 0.12, 0.52)) if fire else ((dark, 0, 1), (body, 0.05, 0.72), (light, 0.05, 0.40))
            for c, start, end in bands:
                put(inside & (k > line + start) & (k < deep * end - line), c)
            put(inside & (k > line) & (k < line + (0.16 if f < 5 else 0.10)) & (k < deep - line), hot)
            row.append(shrink(col, a, cell))
        rows.append(np.concatenate(row, axis=1))
    save("Fx_StanceBurst", np.concatenate(rows[::-1], axis=0))


def burn():
    """Looping flame that stands on its bottom edge."""
    cell, frames = 128, 6                                # BurnFlames.SheetFrames
    x, y = grid(cell)
    red, orange, gold, cream = [rgb(h) for h in ("A8321A", "F07A1E", "FFC24A", "FFF3CF")]
    row = []
    for f in range(frames):
        t = math.tau * f / frames

        def flame(size, lift):
            d = np.full_like(x, -1)
            # base x, half width, height, phase; each sways on its own beat
            for bx, half, tall, phase in ((0, 0.50, 1.72, 0.0), (-0.40, 0.34, 1.12, 2.1), (0.42, 0.32, 1.26, 4.0)):
                h = tall * size * (1 + 0.09 * math.sin(t + phase))
                k = (y + 0.90 - lift) / h
                kk = np.clip(k, 0, 1)
                mid = bx * (0.6 + 0.4 * size) + 0.15 * kk * np.sin(t + 3.4 * kk + phase)
                body = half * size * np.sin(math.pi * np.clip(0.09 + 0.91 * kk ** 0.62, 0, 1)) ** 0.9 * 1.05
                d = np.maximum(d, np.where((k > 0) & (k < 1), body - np.abs(x - mid), -1))
            return d

        col, a = np.empty(x.shape + (3,), np.float32), np.zeros_like(x)
        col[:] = INK

        def put(mask, c):
            col[mask], a[mask] = c, 1

        outer = flame(1.0, 0.0)
        put(outer > 0, INK)
        put((outer > 0.055) & (y > -0.86), red)
        put((outer > 0.11) & (y > -0.86), orange)
        put(flame(0.62, 0.05) > 0, gold)
        put(flame(0.34, 0.07) > 0, cream)
        for i, (sx, phase) in enumerate(((-0.55, 0.0), (0.62, 0.5))):
            q = (f / frames + phase) % 1
            s = np.hypot(x - sx - 0.08 * math.sin(6 * q), y - (0.05 + 0.80 * q)) - 0.075 * (1 - 0.7 * q)
            put(s < 0.04, INK)
            put(s < 0, gold)
        row.append(shrink(col, a, cell))
    save("Fx_Burn", np.concatenate(row, axis=1))


danger_ring()
spore_bolt()
kitsunebi()
stance_ring()
stance_burst()
burn()
