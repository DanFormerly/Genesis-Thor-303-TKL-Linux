"""On-screen imitation of a few built-in effects.

The real animations are drawn by the keyboard's firmware; these are approximations made for the preview.
Only the effects listed in PREVIEWABLE are imitated.
"""
import colorsys, math, random

RESPONSE, SINGLE_RESPONSE, STEADY, RAINDROPS = 8, 15, 16, 17
PREVIEWABLE = {RESPONSE, SINGLE_RESPONSE, STEADY, RAINDROPS}
REACTIVE = {RESPONSE, SINGLE_RESPONSE}    # effects that only show something when keys are pressed
WAVE_SPEED, WAVE_TIME = 9, 2.4            # key units per second; long enough to cross the keyboard


def frame(mode, t, where, color=None, hits=()):
    """Key colors at time t.

    where: {name: (x, y)} in key units. color: "#rrggbb", or None for rainbow.
    hits: [(name, seconds since it was pressed)]. Returns {name: "#rrggbb"} for the lit keys.
    """
    out = {}

    def light(name, hue, value):
        value = min(value, 1.0)
        if value < 0.04:
            return
        if color is None:
            rgb = [c * 255 for c in colorsys.hsv_to_rgb(hue % 1, 1, value)]
        else:
            rgb = [c * value for c in bytes.fromhex(color[1:])]
        out[name] = "#" + "".join(f"{round(c):02x}" for c in rgb)

    for name, (x, y) in where.items():
        if mode == STEADY:
            light(name, 0, 1)
        elif mode == RAINDROPS:
            column = random.Random(int(x)).random()
            behind = (t * 5 + column * 13) % 11 - y
            light(name, column, 1 - behind / 2.5 if behind >= 0 else 0)
        elif mode in REACTIVE:
            best, hue = 0.0, 0.0
            for hit, age in hits:
                value = 0.0
                if mode == SINGLE_RESPONSE:              # only the pressed key, for a short time
                    if hit == name:
                        value = max(0.0, 1 - age / 1.2)
                elif age < WAVE_TIME:                    # a wave running outwards from the pressed key
                    hx, hy = where[hit]
                    ring = max(0.0, 1 - abs(math.hypot(x - hx, y - hy) - age * WAVE_SPEED) / 1.2)
                    value = ring * (1 - 0.5 * age / WAVE_TIME)
                if value > best:
                    best, hue = value, random.Random(hit).random()
            light(name, hue, best)
    return out
