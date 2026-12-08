# SPDX-License-Identifier: GPL-3.0-or-later
"""More presets. Entrances: p from 0 to 1 (rest). Loops: t counts periods and whole periods are the rest pose."""
import math
import random

from mathutils import Vector

TAU = math.tau


def state(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return Vector(loc), Vector(rot), Vector(scale)


def zoom(p, c):
    s = 1 + (1 - p) * 3
    return state(scale=(s, s, s)) if p > 0 else state(scale=(0, 0, 0))


def roll(p, c):
    side = c['distance'] * (1 - p)
    return state(loc=(-side, 0, 0), rot=(0, -c['turns'] * TAU * (1 - p), 0), scale=(min(1, p * 4),) * 3)


def twist(p, c):
    return state(rot=(0, 0, math.pi * (1 - p)), scale=(p, p, 1 + (1 - p) if p > 0 else 0))


def unfold(p, c):
    a, b = min(1, p * 2), max(0, p * 2 - 1)
    return state(scale=(a, a * (0.05 + 0.95 * b), a * (0.05 + 0.95 * b)))


def whip(p, c):
    return state(loc=Vector((c['distance'] * 2 * (1 - p), 0, 0)), rot=(0, 0, c['angle'] * (1 - p)),
                 scale=(1 + (1 - p) if p > 0 else 0, min(1, p * 3), min(1, p * 3)))


def glitch(p, c):
    rng = random.Random(c['seed'] * 977 + int(p * 18))
    k = 1 - p
    v = [rng.uniform(-1, 1) * k for _ in range(6)]
    visible = 0 if p <= 0 or (p < 0.7 and rng.random() < 0.25) else 1
    return state(loc=Vector(v[:3]) * c['distance'] * 0.3,
                 scale=(visible * (1 + v[3]), visible * (1 + v[4] * 0.5), visible * (1 + v[5] * 0.5)))


def sink(p, c):
    s = p * (1 + (1 - p))
    return state(loc=(0, 0, c['distance'] * (1 - p)), scale=(s, s, s))


def corkscrew(p, c):
    return state(loc=(0, 0, -c['distance'] * (1 - p)), rot=(0, 0, -c['turns'] * TAU * 2 * (1 - p)),
                 scale=(p, p, min(1, p * 2)))


def rubber(p, c):
    k = math.sin(p * math.pi * 3) * (1 - p)
    return state(scale=(p * (1 + k), p * (1 + k), p * (1 - k)))


def hinge(p, c):
    return state(loc=(0, c['distance'] * 0.3 * (1 - p), 0), rot=(-c['angle'] * (1 - p), 0, 0),
                 scale=(min(1, p * 5),) * 3)


def arc(p, c):
    d = c['distance']
    return state(loc=(-d * 2 * (1 - p), 0, d * math.sin(math.pi * (1 - p))), rot=(0, -c['angle'] * (1 - p), 0),
                 scale=(min(1, p * 4),) * 3)


def zigzag(p, c):
    k = 1 - p
    return state(loc=(math.sin(k * math.pi * 5) * k * c['distance'] * 0.4, 0, c['distance'] * k),
                 scale=(min(1, p * 3),) * 3)


def appear(p, c):
    """No motion at all, for pure fades."""
    return state()


def shake(t, c):
    return state(loc=(math.sin(TAU * t * 7) * c['distance'] * 0.03, math.sin(TAU * t * 5) * c['distance'] * 0.02, 0))


def figure_eight(t, c):
    r = c['distance'] * 0.3
    return state(loc=(math.sin(TAU * t) * r, 0, math.sin(TAU * t * 2) * r * 0.5))


def jelly(t, c):
    k = math.sin(TAU * t * 2) * 0.18
    return state(scale=(1 + k, 1 + k, 1 - k))


def tumble(t, c):
    return state(rot=(TAU * t, 0, 0))


def sway(t, c):
    k = math.sin(TAU * t)
    return state(loc=(k * c['distance'] * 0.2, 0, 0), rot=(0, k * c['angle'] * 0.12, 0))


def nod(t, c):
    return state(rot=(math.sin(TAU * t) * c['angle'] * 0.25, 0, 0))


def breathe(t, c):
    k = (1 - math.cos(TAU * t)) / 2
    return state(loc=(0, 0, k * c['distance'] * 0.05), scale=(1 + k * 0.04, 1 + k * 0.04, 1 + k * 0.09))


def elevator(t, c):
    f = t % 1.0
    x = min(1, max(0, f * 4)) - min(1, max(0, (f - 0.5) * 4))
    return state(loc=(0, 0, x * x * (3 - 2 * x) * c['distance'] * 0.5))


def vibrate(t, c):
    return state(rot=(0, 0, math.sin(TAU * t * 12) * c['angle'] * 0.04))


def quarter_turns(t, c):
    whole = math.floor(t * 4)
    f = min(1.0, (t * 4 - whole) * 2)
    return state(rot=(0, 0, (whole + f * f * (3 - 2 * f)) * TAU / 4))


ENTRANCES = {
    'ZOOM': ("Zoom Down", zoom, 'EXPO'), 'ROLL': ("Roll In", roll, 'OUT'), 'TWIST': ("Twist", twist, 'BACK'),
    'UNFOLD': ("Unfold", unfold, 'SMOOTH'), 'WHIP': ("Whip", whip, 'EXPO'), 'GLITCH': ("Glitch", glitch, 'LINEAR'),
    'SINK': ("Drop Shrink", sink, 'OUT'), 'CORKSCREW': ("Corkscrew", corkscrew, 'OUT'),
    'RUBBER': ("Rubber", rubber, 'OUT'), 'HINGE': ("Hinge", hinge, 'BOUNCE'), 'ARC': ("Arc", arc, 'SMOOTH'),
    'ZIGZAG': ("Zigzag", zigzag, 'OUT'), 'APPEAR': ("Fade Only", appear, 'SMOOTH'),
}
LOOPS = {
    'SHAKE': ("Shake", shake), 'EIGHT': ("Figure Eight", figure_eight), 'JELLY': ("Jelly", jelly),
    'TUMBLE': ("Tumble", tumble), 'SWAY': ("Sway", sway), 'NOD': ("Nod", nod), 'BREATHE': ("Breathe", breathe),
    'ELEVATOR': ("Elevator", elevator), 'VIBRATE': ("Vibrate", vibrate), 'QUARTER': ("Quarter Turns", quarter_turns),
}


def balloon(p, c):
    k = 1 - p
    return state(loc=(math.sin(k * TAU) * k * 0.5, 0, -c['distance'] * k), scale=(p, p, p * (1 + k * 0.3)))


def swoop(p, c):
    k, d = 1 - p, c['distance']
    return state(loc=(-d * 2 * k, -d * k * k, d * k * k), rot=(0, 0, c['angle'] * k), scale=(min(1, p * 4),) * 3)


def meteor(p, c):
    d = c['distance'] * 2 * (1 - p)
    return state(loc=(d, 0, d), scale=(p, p, p))


def boomerang(p, c):
    a, d = (1 - p) * math.pi, c['distance']
    return state(loc=(d * math.sin(a), d * (1 - math.cos(a)) * 0.5, 0), rot=(0, 0, a * 2), scale=(min(1, p * 3),) * 3)


def door(p, c):
    k = 1 - p
    return state(loc=(-c['distance'] * 0.3 * k, 0, 0), rot=(0, 0, c['angle'] * k), scale=(min(1, p * 4),) * 3)


def drill(p, c):
    k = 1 - p
    return state(loc=(0, 0, c['distance'] * k), rot=(0, 0, c['turns'] * TAU * 3 * k), scale=(min(1, p * 3),) * 3)


def stamp(p, c):
    k = 1 - p
    s = 1 + 2 * k * k if p > 0 else 0
    return state(loc=(0, 0, c['distance'] * 0.5 * k), rot=(0, 0, c['angle'] * 0.3 * k), scale=(s, s, s))


def pinwheel(p, c):
    return state(rot=(0, c['turns'] * TAU * (1 - p), 0), scale=(p, p, p))


def blinds(p, c):
    return state(rot=(c['angle'] * (1 - p), 0, 0), scale=(min(1, p * 5), min(1, p * 5), p))


def snake(p, c):
    k, d = 1 - p, c['distance']
    return state(loc=(-d * 1.5 * k, math.sin(k * math.pi * 4) * k * d * 0.3, 0), scale=(min(1, p * 3),) * 3)


def metronome(t, c):
    k = math.sin(TAU * t)
    return state(rot=(0, math.copysign(abs(k) ** 0.4, k) * c['angle'] * 0.2, 0))


def float_spin(t, c):
    return state(loc=(0, 0, math.sin(TAU * t * 2) * c['distance'] * 0.1), rot=(0, 0, TAU * t))


def orbit_loop(t, c):
    r = c['distance'] * 0.2
    return state(loc=(r * math.sin(TAU * t), r * (math.cos(TAU * t) - 1), r * math.sin(TAU * t * 2) * 0.5))


def flicker(t, c):
    f = t % 1.0
    off = 0.50 < f < 0.56 or 0.62 < f < 0.68
    return state(scale=(0, 0, 0) if off else (1, 1, 1))


def twist_loop(t, c):
    return state(rot=(0, 0, math.sin(TAU * t) * c['angle'] * 0.5))


def stretchy(t, c):
    k = math.sin(TAU * t) * 0.3
    return state(scale=(1 - k * 0.5, 1 - k * 0.5, 1 + k))


ENTRANCES.update({
    'BALLOON': ("Balloon", balloon, 'OUT'), 'SWOOP': ("Swoop", swoop, 'OUT'), 'METEOR': ("Meteor", meteor, 'EXPO'),
    'BOOMERANG': ("Boomerang", boomerang, 'SMOOTH'), 'DOOR': ("Door", door, 'BACK'), 'DRILL': ("Drill", drill, 'OUT'),
    'STAMP': ("Stamp", stamp, 'IN'), 'PINWHEEL': ("Pinwheel", pinwheel, 'BACK'), 'BLINDS': ("Blinds", blinds, 'OUT'),
    'SNAKE': ("Snake", snake, 'SMOOTH'),
})
LOOPS.update({
    'METRONOME': ("Metronome", metronome), 'FLOATSPIN': ("Float and Spin", float_spin),
    'ORBIT3D': ("Zero Gravity", orbit_loop), 'FLICKER': ("Flicker", flicker),
    'TWISTLOOP': ("Twist Loop", twist_loop), 'STRETCHY': ("Stretchy", stretchy),
})
